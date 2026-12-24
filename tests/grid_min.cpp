#include "../kernels/grid_min.hpp"
#include "../bench/grid_history.hpp"
#include <iostream>
#include <random>
#include <string>
using namespace af::rect;

void check(bool ok) {
    if (!ok) throw std::logic_error("grid mismatch");
}
template<class F> void reject(F fn) {
    try {fn();}
    catch(const std::out_of_range&) { return; }
    catch(const std::overflow_error&) { return; }
    catch(const std::invalid_argument&) { return; }
    throw std::logic_error("invalid input accepted");
}

std::mt19937 rng(60877);
Index get(Index size) { return Index(rng()%size); }
Box next_box(Index w, Index h) {
    Box r{get(w), get(w), get(h), get(h)};
    if (r.x0>r.x1) std::swap(r.x0,r.x1);
    if (r.y0>r.y1) std::swap(r.y0,r.y1);
    return r;
}
struct Truth {
    vector<vector<Cost>> a;
    Truth(Index w, Index h, const vector<Add>& rows) : a(w,vector<Cost>(h)) {
        for (auto [b,v]:rows)
            for (Index i=b.x0; i<=b.x1; ++i)
                for (Index j=b.y0; j<=b.y1; ++j)
                    a[i][j]+=v;
    }
    Best query(Box b) const {
        Best result;
        for (Index i=b.x0; i<=b.x1; ++i) {
            for (Index j=b.y0; j<=b.y1; ++j) {
                if (!result.count || a[i][j]<result.value)
                    result = {a[i][j],1,i,j};
                else if (a[i][j]==result.value)
                    ++result.count;
            }
        }
        return result;
    }
};
int main(int argc,char** argv) {
    if (argc==2 && std::string(argv[1])=="--stdin") {
        Index w,h,n,m;
        while(std::cin>>w>>h>>n>>m) {
            vector<Add> a(n);
            for (auto& [b,v] : a)
                if (!(std::cin>>b.x0>>b.x1>>b.y0>>b.y1>>v)) return 2;
            Grid index(w,h,a);
            control::History sweep(w,h,a);
            BinaryGrid other(w,h,a);
            while (m--) {
                Box b;
                if (!(std::cin>>b.x0>>b.x1>>b.y0>>b.y1)) return 2;
                auto r = index.query(b);
                check(r==sweep.query(b) && r==other.query(b));
                std::cout<<r.value<<' '<<r.count<<' '<<r.x<<' '<<r.y<<'\n';
            }
        }
        return 0;
    }
    const Index m = std::numeric_limits<Index>::max();
    const Cost z = std::numeric_limits<Cost>::max();
    Grid huge(m,m,{{{0,m-1,0,m-1},-z}});
    check(huge.query({0,m-1,0,m-1})==Best{-z,Count(m)*m,0,0});
    check(huge.query({m-2,m-1,m-1,m-1})==Best{-z,2,m-2,m-1});
    reject([&]{huge.query({0,m,0,0});});
    reject([&]{Grid bad(0,m,{});});
    reject([&]{Grid bad(1,1,{{{0,0,0,0},-z-1}});});
    reject([&]{Grid bad(1,1,{{{0,0,0,0},-z},{{0,0,0,0},1}});});
    for (Index n:{1u,8u,9u,17u,257u,1535u,4097u}) {
        for (Index s:{1u,2u,150u}) {
            vector<Best> v;
            for (Index i=0;i<n;++i) v.push_back({get(s),1+get(381),i,i});
            detail::ConstantRange r;
            r.build(v);
            for (Index j=0;j<1024;++j) {
                auto b = next_box(n,1);
                Best expected;
                for (Index i=b.x0;i<=b.x1;++i) expected=merge(expected,v[i]);
                check(expected==r.get(b.x0,b.x1+1));
            }
        }
    }
    std::size_t points=0;
    for (Index rep=0; rep<96; ++rep) {
        Index w=1+get(78),h=1+get(66);
        vector<Add> rows;
        for (Index j=0; j<rep*3; ++j) {
            Box b=next_box(w,h);
            if (j%6==1) { b.y0=0; b.y1=h-1; }
            if (j%6==2) { b.x0=0; b.x1=w-1; }
            rows.push_back({b,Cost(get(13))-6});
        }
        Truth ref(w,h,rows);
        Grid index(w,h,rows);
        BinaryGrid other(w,h,rows);
        control::History sweep(w,h,rows);
        for (Index j=0; j<512; ++j) {
            auto q=next_box(w,h);
            auto r=ref.query(q);
            check(index.query(q)==r);
            check(other.query(q)==r);
            check(sweep.query(q)==r);
            ++points;
        }
    }
    std::cout<<points<<" arbitrary queries and "<<7*3*1024<<" block queries agree\n";
}
