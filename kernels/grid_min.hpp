// Minimum signed depth, multiplicity and lexicographically first witness.
// Offline additions to a static integer grid, online rectangle queries.
// See docs/grid-min.md for the clipped-interval invariant and proof.
#pragma once
#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <limits>
#include <memory>
#include <stdexcept>
#include <tuple>
#include <utility>
#include <vector>

namespace af::rect {
using Index = std::uint32_t;
using Cost = std::int64_t;
using Count = std::uint64_t;
using std::vector;

struct Box {
    Index x0, x1, y0, y1; // inclusive
    void check(Index width, Index height) const {
        if (x0 > x1 || x1 >= width || y0 > y1 || y1 >= height)
            throw std::out_of_range("invalid closed rectangle");
    }
};
struct Add {
    Box box;
    Cost weight;
};
struct Best {
    Cost value = 0;
    Count count = 0; // zero denotes an empty result
    Index x = 0, y = 0;
    bool operator==(const Best&) const = default;
};

inline Best merge(Best a, Best b) {
    if (!b.count || (a.count && a.value < b.value)) return a;
    if (!a.count || b.value < a.value) return b;
    if (std::tie(b.x,b.y) < std::tie(a.x,a.y)) std::swap(a,b);
    a.count += b.count;
    return a;
}
inline Best plus(Best a, Cost delta) {
    a.value += delta;
    return a;
}
inline Best cross(Best horizontal, Best vertical) {
    return {horizontal.value+vertical.value, horizontal.count*vertical.count,
            horizontal.x, vertical.y};
}

namespace detail {
template<class T> inline std::size_t payload(const vector<T>& a) {
    return a.capacity()*sizeof(T);
}

inline void validate(Index width, Index height, const vector<Add>& rows) {
    if (!width || !height || rows.size() > (1u<<29))
        throw std::invalid_argument("unsupported grid size or update count");
    // Every sum used in the construction contains each input at most once.
    Cost room = std::numeric_limits<Cost>::max();
    for (const auto& [box,w] : rows) {
        box.check(width,height);
        if (w > room || w < -room)
            throw std::overflow_error("sum of absolute weights exceeds int64");
        room -= w < 0 ? -w : w;
    }
}

// Blocked range summaries. Monotone masks recover both extreme minimizers
// in the same block. A disjoint sparse table joins whole blocks.
class ConstantRange {
    struct Masks {
        Index first, last;
        Count mass;
    };
    vector<Best> rows, cells;
    vector<Masks> masks;
    Index k = 0, blocks = 0;

    Best small(Index a, Index b) const {
        if (a+1 == b) return rows[a];
        const auto& mask = masks[b-1];
        Index offset = a%k;
        Index i = a+std::countr_zero(mask.first >> offset);
        Index j = a+std::countr_zero(mask.last >> offset);
        auto v = rows[i];
        v.count += masks[j].mass-masks[i].mass;
        return v;
    }
public:
    std::size_t bytes() const {
        return payload(rows)+payload(cells)+payload(masks);
    }
    void build(vector<Best> data) {
        rows = std::move(data);
        const Index n = Index(rows.size());
        if (n <= 8) return;
        k = std::bit_width(n);
        blocks = (n+k-1)/k;
        masks.resize(n);
        cells.resize(std::size_t(blocks)*std::bit_width(blocks-1));
        for (Index t=0; t<blocks; ++t) {
            Index a=0,b=0;
            const Index base = t*k, end = std::min(n,base+k);
            for (Index i=base; i<end; ++i) {
                Count mass = rows[i].count;
                while (a) {
                    Index j = std::bit_width(a)-1;
                    if (rows[base+j].value <= rows[i].value) {
                        if (rows[base+j].value == rows[i].value)
                            mass += masks[base+j].mass;
                        break;
                    }
                    a ^= Index{1} << j;
                }
                while (b) {
                    Index j = std::bit_width(b)-1;
                    if (rows[base+j].value < rows[i].value) break;
                    b ^= Index{1} << j;
                }
                a |= Index{1} << (i-base);
                b |= Index{1} << (i-base);
                masks[i] = {a,b,mass};
            }
            cells[t] = small(base,end);
        }
        for (Index level=1; level<Index(std::bit_width(blocks-1)); ++level) {
            Best* out = cells.data()+std::size_t(level)*blocks;
            Index half = Index{1} << level;
            for (Index mid=half; mid<blocks; mid+=2*half) {
                Best l{},r{};
                for (Index i=mid; i>mid-half; --i)
                    out[i-1] = l = merge(cells[i-1],l);
                for (Index i=mid; i<std::min(blocks,mid+half); ++i)
                    out[i] = r = merge(r,cells[i]);
            }
        }
    }
    Best get(Index left, Index end) const {
        if (!k) {
            Best z;
            for (Index i=left; i<end; ++i) z = merge(z,rows[i]);
            return z;
        }
        Index a = left/k, b = (end-1)/k;
        if (a==b) return small(left,end);
        Best v = merge(small(left,(a+1)*k),small(b*k,end));
        ++a;
        --b;
        if (a==b) return merge(v,cells[a]);
        if (a>b) return v;
        Index level = std::bit_width(a^b)-1;
        const Best* block = cells.data()+std::size_t(level)*blocks;
        return merge(v,merge(block[a],block[b]));
    }
};

// A compact ablation. Construction stays linear per node. Internal queries
// use logarithmic range reads, giving a logarithmic-squared overall bound.
class BinaryRange {
    vector<Best> cells;
    Index n = 0;
public:
    std::size_t bytes() const { return payload(cells); }
    void build(vector<Best> rows) {
        n = Index(rows.size());
        cells.resize(std::size_t(n)*2);
        std::copy(rows.begin(),rows.end(),cells.begin()+n);
        for (Index v=n; v>1; --v)
            cells[v-1] = merge(cells[2*v-2],cells[2*v-1]);
    }
    Best get(Index a, Index b) const {
        Best result;
        for (a+=n,b+=n; a<b; a/=2,b/=2) {
            if (a&1) result = merge(result,cells[a++]);
            if (b&1) result = merge(result,cells[--b]);
        }
        return result;
    }
};

struct Event {
    Index x, y, end;
    Cost weight;
};
struct Clip {
    Index i, j;
    Best left, right; // clipped ancestor minimizers
};

template<class Range> class Node {
    Index lo,hi;
    std::array<std::unique_ptr<Node>,2> children;
    vector<Index> xs,up,down;
    vector<Cost> local;
    vector<Best> inside;
    Range full, horizontal;

    void link(const vector<Index>& parent) {
        Index j = 0;
        up.reserve(xs.size());
        down.reserve(parent.size()-1);
        for (Index i=0; i+1<parent.size(); ++i) {
            if (parent[i]==xs[j]) {
                up.push_back(i);
                ++j;
            }
            down.push_back(j-1);
        }
        up.push_back(Index(parent.size()-1));
    }
    Best project(const Clip& c, Index first, Index last) const {
        // [first,last) in parent slabs, with at most two clipped ends.
        Best ans;
        if (first==c.i) {
            ans = plus(c.left,local[first]);
            ++first;
        }
        if (first<last && last==c.j+1) {
            --last;
            ans = merge(ans,plus(c.right,local[last]));
        }
        if (first<last) ans = merge(ans,horizontal.get(first,last));
        return ans;
    }
    Clip coarsen(const Clip& c, const Node& child) const {
        Index a = child.down[c.i], b = child.down[c.j];
        if (a==b) {
            Best v = project(c,c.i,c.j+1);
            return {a,b,v,v};
        }
        return {a,b,project(c,c.i,child.up[a+1]),project(c,child.up[b],c.j+1)};
    }
    Best visit(const Clip& c, Index bottom, Index end) const {
        if (bottom<=lo && hi<=end) {
            Best result = cross(c.left,inside[c.i]);
            if (c.i<c.j) result = merge(result,cross(c.right,inside[c.j]));
            if (c.i+1<c.j) result = merge(result,full.get(c.i+1,c.j));
            return result;
        }
        if (!children[0]) {
            Index y = std::max(bottom,lo);
            return cross(project(c,c.i,c.j+1),{0,std::min(end,hi)-y,0,y});
        }
        Best result;
        for (auto& p : children) {
            if (bottom<p->hi && p->lo<end)
                result = merge(result,p->visit(coarsen(c,*p),bottom,end));
        }
        return result;
    }
    void finish(vector<Best> above) {
        vector<Best> rows;
        rows.reserve(inside.size());
        for (Index i=0; i<inside.size(); ++i) {
            rows.push_back(cross(above[i],inside[i]));
            above[i].value += local[i];
        }
        full.build(std::move(rows));
        // Coarsen in linear time even for the logarithmic ablation.
        if (children[0]) {
            for (auto& p:children) {
                vector<Best> projected(p->local.size());
                for (Index i=0; i<above.size(); ++i) {
                    auto& z = projected[p->down[i]];
                    z = merge(z,above[i]);
                }
                p->finish(std::move(projected));
            }
        }
        horizontal.build(std::move(above));
    }
public:
    Node(const vector<Index>& ys, Index a, Index b, Index width, const vector<Event>& events)
        : lo(ys[a]), hi(ys[b]) {
        const Index mid = (a+b)/2;
        std::array<vector<Event>,2> split;
        xs.push_back(0);
        Cost delta=0;
        for (const Event& e:events) {
            if (e.x != xs.back()) {
                xs.push_back(e.x);
                local.push_back(delta);
            }
            if (e.y<=lo && hi<=e.end) delta += e.weight;
            else {
                if (e.y<ys[mid]) split[0].push_back(e);
                if (e.end>ys[mid]) split[1].push_back(e);
            }
        }
        if (xs.back()!=width) {
            xs.push_back(width);
            local.push_back(delta);
        }
        inside.reserve(local.size());
        if (b==a+1) {
            for (auto v:local) inside.push_back({v,hi-lo,0,lo});
            return;
        }
        children[0] = std::make_unique<Node>(ys,a,mid,width,split[0]);
        children[1] = std::make_unique<Node>(ys,mid,b,width,split[1]);
        for (auto& p:children) p->link(xs);
        auto& left=*children[0];
        auto& right=*children[1];
        for (Index i=0; i<local.size(); ++i) {
            Best z = merge(left.inside[left.down[i]], right.inside[right.down[i]]);
            inside.push_back(plus(z,local[i]));
        }
    }
    void initialize() {
        vector<Best> root;
        root.reserve(local.size());
        for (Index i=0; i<local.size(); ++i)
            root.push_back({0,xs[i+1]-xs[i],xs[i],0});
        finish(std::move(root));
    }
    Best query(Box q) const {
        Index i = Index(std::upper_bound(xs.begin(),xs.end(),q.x0)-xs.begin()-1);
        Index j = Index(std::upper_bound(xs.begin(),xs.end(),q.x1)-xs.begin()-1);
        Index b = std::max(q.x0,xs[j]);
        Clip c{i,j,{0,std::min(q.x1+1,xs[i+1])-q.x0,q.x0,0},{0,q.x1+1-b,b,0}};
        return visit(c,q.y0,q.y1+1);
    }
    std::size_t bytes() const {
        std::size_t n = sizeof(*this)+payload(xs)+payload(up)+payload(down)+
            payload(local)+payload(inside)+full.bytes()+horizontal.bytes();
        if (children[0]) n += children[0]->bytes()+children[1]->bytes();
        return n;
    }
    std::size_t slabs() const {
        return local.size()+(children[0] ? children[0]->slabs()+children[1]->slabs() : 0);
    }
};
} // detail

template<class Range=detail::ConstantRange> class StaticGrid {
    Index width,height;
    std::unique_ptr<detail::Node<Range>> root;
public:
    StaticGrid(Index w,Index h,const vector<Add>& updates) : width(w),height(h) {
        detail::validate(w,h,updates);
        vector<Index> ys{0,h};
        vector<detail::Event> events;
        for (const auto& [r,v] : updates) {
            if (!v) continue;
            ys.push_back(r.y0);
            ys.push_back(r.y1+1);
            events.push_back({r.x0,r.y0,r.y1+1,v});
            events.push_back({r.x1+1,r.y0,r.y1+1,-v});
        }
        std::sort(ys.begin(),ys.end());
        ys.erase(std::unique(ys.begin(),ys.end()),ys.end());
        std::sort(events.begin(),events.end(),[](auto a,auto b){return a.x<b.x;});
        root=std::make_unique<detail::Node<Range>>(ys,0,Index(ys.size()-1),w,events);
        root->initialize();
    }
    Best query(Box b) const {
        b.check(width,height);
        return root->query(b);
    }
    std::size_t bytes() const {return sizeof(*this)+root->bytes();}
    std::size_t slabs() const {return root->slabs();}
};
using Grid = StaticGrid<>;
using BinaryGrid = StaticGrid<detail::BinaryRange>;
} // af::rect
