// An independent static comparison based on historical extrema per
// x-interval, following the aim of Lau and Ritossa, full version, Lemma 8.2.
// We use persistent starting columns and merge chronological prefix profiles.
// This is a separate implementation and also returns counts and witnesses.
#pragma once
#include "../kernels/grid_min.hpp"

namespace af::rect::control {
struct Change {Index x,y,end; Cost w;};

// A range-add version tree on y. A version represents one sweep column.
class Columns {
    struct Slot {
        Index left,right;
        Cost shift;
        Best value;
    };
    vector<Slot> data;
    vector<Index> ys;
    Index put(Slot s) {
        if (data.size()>=std::numeric_limits<Index>::max())
            throw std::length_error("comparison column pool exhausted");
        data.push_back(s);
        return Index(data.size()-1);
    }
    Index create(Index a, Index b) {
        Index p=0,q=0;
        if (b>a+1) {
            Index mid=(a+b)/2;
            p=create(a,mid);
            q=create(mid,b);
        }
        return put({p,q,0,{0,ys[b]-ys[a],0,ys[a]}});
    }
    Index change(Index j, Index a, Index b, Change e) {
        auto s=data[j];
        if (e.y<=ys[a] && ys[b]<=e.end) {
            s.shift+=e.w;
            s.value.value+=e.w;
        } else {
            Index mid=(a+b)/2;
            if (e.y<ys[mid]) s.left=change(s.left,a,mid,e);
            if (e.end>ys[mid]) s.right=change(s.right,mid,b,e);
            s.value=plus(merge(data[s.left].value,data[s.right].value),s.shift);
        }
        return put(s);
    }
    Best find(Index j, Index a, Index b, Index l, Index r) const {
        const auto& s=data[j];
        if (l<=ys[a] && ys[b]<=r) return s.value;
        if (b==a+1) {
            Index y=std::max(ys[a],l);
            return {s.shift,std::min(r,ys[b])-y,0,y};
        }
        Index mid=(a+b)/2;
        Best v;
        if (l<ys[mid]) v=find(s.left,a,mid,l,r);
        if (r>ys[mid]) v=merge(v,find(s.right,mid,b,l,r));
        return plus(v,s.shift);
    }
public:
    Index init(Index h,const vector<Change>& events) {
        ys = {0,h};
        for (auto e:events) {
            ys.push_back(e.y);
            ys.push_back(e.end);
        }
        std::sort(ys.begin(),ys.end());
        ys.erase(std::unique(ys.begin(),ys.end()),ys.end());
        return create(0,Index(ys.size()-1));
    }
    Index add(Index id, Change e) {return change(id,0,Index(ys.size()-1),e);}
    Best query(Index id, Index l, Index r) const {return find(id,0,Index(ys.size()-1),l,r);}
    std::size_t bytes() const {return detail::payload(data)+detail::payload(ys);}
};

// Prefixes start AFTER the first change at the interval's left boundary.
// The empty prefix is never eligible. A profile is relative to the column
// before those changes. Each piece starts at y and ends at the next cut.
struct Prefix {
    Index y;
    Cost net;
    Best low;
};
using Profile = vector<Prefix>;
inline Profile join(const Profile& a,const Profile& b) {
    Profile z;
    Index i=0,j=0;
    for (;;) {
        const auto& p=a[i];
        const auto& q=b[j];
        z.push_back({std::max(p.y,q.y),p.net+q.net,merge(p.low,plus(q.low,p.net))});
        if (i+1==a.size() && j+1==b.size()) break;
        if (j+1==b.size() || (i+1<a.size() && a[i+1].y<b[j+1].y)) ++i;
        else if (i+1==a.size() || b[j+1].y<a[i+1].y) ++j;
        else {++i; ++j;}
    }
    return z;
}

class History {
    struct Segment {
        Index x0,xend,version;
        Index first=0,second=0;
        vector<Index> ys;
        vector<Best> offset;
        detail::BinaryRange table;
        Best span(const Columns& c, Index lo, Index end) const {
            Index i=Index(std::upper_bound(ys.begin(),ys.end(),lo)-ys.begin()-1);
            Index j=Index(std::lower_bound(ys.begin(),ys.end(),end)-ys.begin()-1);
            if (i==j) return cross(offset[i],c.query(version,lo,end));
            Best v=cross(offset[i],c.query(version,lo,ys[i+1]));
            v=merge(v,cross(offset[j],c.query(version,ys[j],end)));
            if (i+1<j) v=merge(v,table.get(i+1,j));
            return v;
        }
    };
    Index width,height;
    Columns cols;
    vector<Segment> nodes;

    Profile build(const vector<Index>& xs, const vector<Change>& events, Index a, Index b,
                  Index& position, Index& sweep) {
        Index id=Index(nodes.size());
        nodes.emplace_back();
        nodes[id].x0=xs[a];
        nodes[id].xend=xs[b];
        nodes[id].version=sweep;
        if (b==a+1) {
            vector<std::pair<Index,Cost>> changes{{0,0}};
            while (position<events.size() && events[position].x==xs[a]) {
                auto e=events[position++];
                changes.emplace_back(e.y,e.w);
                changes.emplace_back(e.end,-e.w);
                sweep=cols.add(sweep,e);
            }
            // The leaf needs only the actual column, never its history.
            nodes[id].version=sweep;
            std::sort(changes.begin(),changes.end());
            Profile out;
            Cost running=0;
            for (Index i=0; i<changes.size();) {
                Index y=changes[i].first;
                if (y==height) break;
                do { running+=changes[i++].second; }
                while (i<changes.size() && changes[i].first==y);
                out.push_back({y,running,{running,xs[b]-xs[a],xs[a],0}});
            }
            return out;
        }
        Index mid=(a+b)/2;
        nodes[id].first=Index(nodes.size());
        auto left=build(xs,events,a,mid,position,sweep);
        nodes[id].second=Index(nodes.size());
        auto right=build(xs,events,mid,b,position,sweep);
        auto merged=join(left,right);
        auto& u=nodes[id];
        vector<Best> parts;
        u.ys.reserve(merged.size());
        u.offset.reserve(merged.size());
        parts.reserve(merged.size());
        for (Index i=0; i<merged.size(); ++i) {
            Index y=merged[i].y;
            Index end=i+1<merged.size()?merged[i+1].y:height;
            auto prefix=merged[i].low;
            u.ys.push_back(y);
            u.offset.push_back(prefix);
            parts.push_back(cross(prefix,cols.query(u.version,y,end)));
        }
        u.table.build(std::move(parts));
        return merged;
    }
    Best visit(Index id,Box b) const {
        const auto& u=nodes[id];
        if (!u.first) {
            Index l=std::max(u.x0,b.x0),r=std::min(u.xend,b.x1+1);
            return cross({0,r-l,l,0},cols.query(u.version,b.y0,b.y1+1));
        }
        if (b.x0<=u.x0 && u.xend<=b.x1+1) return u.span(cols,b.y0,b.y1+1);
        Best v;
        if (b.x0<nodes[u.first].xend) v=visit(u.first,b);
        if (b.x1>=nodes[u.second].x0) v=merge(v,visit(u.second,b));
        return v;
    }
public:
    History(Index w,Index h,const vector<Add>& updates) : width(w),height(h) {
        detail::validate(w,h,updates);
        vector<Index> xs{0,w};
        vector<Change> events;
        for (auto [b,s]:updates) if (s) {
            xs.push_back(b.x0);
            events.push_back({b.x0,b.y0,b.y1+1,s});
            if (b.x1+1<w) {
                xs.push_back(b.x1+1);
                events.push_back({b.x1+1,b.y0,b.y1+1,-s});
            }
        }
        std::sort(xs.begin(),xs.end());
        xs.erase(std::unique(xs.begin(),xs.end()),xs.end());
        std::sort(events.begin(),events.end(),[](auto p, auto q){return p.x<q.x;});
        nodes.reserve(xs.size()*2-3);
        Index position=0,version=cols.init(h,events);
        build(xs,events,0,Index(xs.size()-1),position,version);
    }
    Best query(Box b) const {
        b.check(width,height);
        return visit(0,b);
    }
    std::size_t bytes() const {
        std::size_t result=sizeof(*this)+cols.bytes()+detail::payload(nodes);
        for (const auto& u:nodes)
            result+=detail::payload(u.ys)+detail::payload(u.offset)+u.table.bytes();
        return result;
    }
};
} // af::rect::control
