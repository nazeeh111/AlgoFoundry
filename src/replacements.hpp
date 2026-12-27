#pragma once
// Canonical optimal policy after each possible rejection, including all
// original priority ties. One machine word contains the batch's rows.
// Only a row's offer under the current policy can change that policy.
#include "committee.hpp"
#include <utility>

namespace committee {
struct Solution {
    int loss=3*N,cut=-1,left=-1,right=-1;
    bool operator==(const Solution& b) const {
        return loss==b.loss && cut==b.cut && left==b.left && right==b.right;
    }
    int select(const Input& x,int i) const {
        return cut<0 || (x.sides[cut]>>i&1) ? left:right;
    }
};

struct Responses {
    Solution centre;
    Columns pending{},moved{};
    std::array<Solution,N> after{};
};

namespace detail {
struct Min {
    int cost=3*N,id=-1;
    void visit(int price,int j) {
        if(price<cost) {cost=price;id=j;}
    }
};
struct Partition {
    Min l,r;
    int price() const {return l.cost+r.cost;}
    void consider(int cut,Solution& out) const {
        if(price()<out.loss) out=Solution{price(),cut,l.id,r.id};
    }
};
struct Masks {
    Mask missed=0,both=0,hit=0,two=0;
    int losses(Mask side) const {
        return population(missed&side)+population(both&side);
    }
};

// Record strict improvements in priority order. Once the old optimum
// is reached for a row we can never change it again. At most three
// improvements are possible for each row.
struct Choices {
    Min before;
    Mask changed,nonzero,high,unset;
    Columns choice;
    Choices(Min m,Mask rows,const std::vector<Masks>& flags):before(m),
        changed(rows&flags[m.id].hit),nonzero(changed),high(changed),unset(changed) {}
    void visit(int old,const Masks& h,int j) {
        int gap=old-before.cost;
        if(gap>2 || !nonzero)return;
        // Each row is in exactly one of the local penalty categories.
        Mask exact=~h.hit;
        Mask one=h.hit&~h.two;
        Mask better;
        if(gap==0) {
            better=(nonzero&exact)|(high&one)|(unset&h.two);
            nonzero&=h.hit;
            high&=h.two;
            unset=0;
        } else if(gap==1) {
            better=(high&exact)|(unset&one);
            high&=h.hit;
            unset&=h.two;
        } else {
            better=unset&exact;
            unset&=h.hit;
        }
        while(better) {
            int i=population((better&-better)-1);
            choice[i]=j;
            better&=better-1;
        }
    }
    Min get(int i) const {
        Mask bit=Mask(1)<<i;
        if(!(changed&bit))return before;
        check(!(unset&bit),"missing winner");
        return Min{before.cost+int((nonzero>>i)&1)+int((high>>i)&1),choice[i]};
    }
};
} // namespace detail

// The separate implementation solves the same counterfactual problems
// one by one using the same precomputed flags, side masks and ordering.
// Both algorithms include the cost of constructing all masks.
inline Responses replacements(const Input& batch,const std::vector<int>& rejected,
                              bool separate=false) {
    using namespace detail;
    const int n=batch.n,a=batch.width(),u=int(batch.sides.size());
    Mask full=(Mask(1)<<n)-1;
    std::vector<unsigned char> failed(batch.tests,0);
    for(int x:rejected) {
        check(x>=0 && x<batch.tests && !failed[x],"invalid rejection set");
        failed[x]=1;
    }
    std::vector<Masks> flags(a);
    std::vector<int> whole(a);
    Partition constant;
    constant.r={0,0};
    for(int j=0;j<a;++j) {
        auto& m=flags[j];
        const auto& h=batch.actions[j];
        for(int i=0;i<n;++i) {
            m.missed|=Mask(failed[h.a[i]])<<i;
            m.both|=Mask(failed[h.b[i]])<<i;
        }
        m.both&=m.missed;
        whole[j]=m.losses(full);
        constant.l.visit(whole[j],j);
    }
    auto first=constant.l;
    Responses result;
    result.centre=Solution{first.cost,-1,first.id,first.id};
    std::vector<Partition> base(u);
    for(int c=0;c<u;++c) {
        auto& p=base[c];
        for(int j=0;j<a;++j) {
            int left=flags[j].losses(batch.sides[c]);
            p.l.visit(left,j);
            p.r.visit(whole[j]-left,j);
        }
        p.consider(c,result.centre);
    }

    Mask live=0;
    result.pending.fill(-1);
    for(int i=0;i<n;++i) {
        const auto& h=batch.actions[result.centre.select(batch,i)];
        int ask=failed[h.a[i]]?h.b[i]:h.a[i];
        if(!failed[ask]) {
            result.pending[i]=ask;
            live|=Mask(1)<<i;
        }
    }
    if(!live)return result;
    for(int j=0;j<a;++j) {
        const auto& h=batch.actions[j];
        auto& m=flags[j];
        for(int i=0;i<n;++i) {
            int x=h.a[i],y=h.b[i];
            m.hit|=Mask((failed[x]?y:x)==result.pending[i])<<i;
            m.two|=Mask(x==result.pending[i] && failed[y])<<i;
        }
    }
    if(separate) {
        std::vector<int> delta(a);
        for(int i=0;i<n;++i)if(result.pending[i]>=0) {
            Min q;
            auto& out=result.after[i];
            for(int j=0;j<a;++j) {
                delta[j]=int(flags[j].hit>>i&1)+int(flags[j].two>>i&1);
                q.visit(whole[j]+delta[j],j);
            }
            out={q.cost,-1,q.id,q.id};
            for(int c=0;c<u;++c) {
                if(base[c].price()>=out.loss)continue;
                Mask side=batch.sides[c];
                bool left=(side>>i)&1;
                Partition p=base[c];
                Min& side_best=left?p.l:p.r;
                if(delta[side_best.id]) {
                    side_best=Min{};
                    Mask rows=left?side:full^side;
                    for(int j=0;j<a;++j)
                        side_best.visit(flags[j].losses(rows)+delta[j],j);
                }
                p.consider(c,out);
            }
        }
    } else {
        Choices q(first,live,flags);
        for(int j=0;j<a && q.nonzero;++j)q.visit(whole[j],flags[j],j);
        for(int i=0;i<n;++i)if(result.pending[i]>=0) {
            Min t=q.get(i);
            result.after[i]={t.cost,-1,t.id,t.id};
        }
        for(int c=0;c<u;++c) {
            auto& ref=base[c];
            if(ref.price()>result.centre.loss+2)continue;
            Mask useful=0;
            for(int i=0;i<n;++i)
                if(ref.price()<result.after[i].loss)useful|=Mask(1)<<i;
            useful&=live;
            if(!useful)continue;
            Mask side=batch.sides[c];
            Choices left(ref.l,side&useful,flags),right(ref.r,~side&useful,flags);
            for(int j=0;j<a && (left.nonzero || right.nonzero);++j) {
                int l=flags[j].losses(side);
                left.visit(l,flags[j],j);
                right.visit(whole[j]-l,flags[j],j);
            }
            while(useful) {
                int i=population((useful&-useful)-1);
                Partition{left.get(i),right.get(i)}.consider(c,result.after[i]);
                useful&=useful-1;
            }
        }
    }
    for(int i=0;i<n;++i)if(result.pending[i]>=0) {
        const auto& t=result.after[i];
        check(result.centre.loss<=t.loss && t.loss<=result.centre.loss+2,"bad response");
        for(int k=0;k<n;++k) {
            const auto& orig=batch.actions[result.centre.select(batch,k)];
            const auto& alt=batch.actions[t.select(batch,k)];
            result.moved[i]+=int(orig.a[k]!=alt.a[k] || orig.b[k]!=alt.b[k]);
        }
    }
    return result;
}
} // namespace committee
