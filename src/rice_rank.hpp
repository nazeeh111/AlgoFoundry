#pragma once
// Enumerative implementation for a fixed length N and 16-bit symbols.
// Public tables are shared across streams. The state ID is an integer
// in [0, width(t)) and can be serialized in ceil(log2(width(t))) bits.
#include "rice.hpp"
#include <algorithm>
#include <stdexcept>

namespace rice {
template<unsigned N=64> class Ranked {
    static_assert(1<=N && N<=64);
public:
    using State=std::uint32_t;
private:
    static constexpr unsigned B=16;
    struct Band {
        unsigned low=0,high=0;
        std::array<unsigned,B> sum{};
    };
    struct Layer {
        std::array<std::array<State,2*N+2>,B> prefix{};
        std::array<State,B+1> starts{};
    };
    std::array<Layer,N+1> data{};

    static int floor_at(unsigned t,unsigned j) {
        return int(N)-int((N-t)<<(B-1-j));
    }
    static int first(unsigned t,unsigned j,int q) {
        return std::max(2*q,q+floor_at(t,j-1)+1);
    }
    static int last(unsigned t,int q) {
        return std::min(q+int(N),2*q+int(t));
    }
    static bool stop(unsigned t,unsigned j,unsigned q) {
        return !j || q>N-t;
    }

    State encode(unsigned t,const Band& x) const {
        const auto& r=data[t];
        const auto& p=r.prefix;
        unsigned j=x.low,q=x.sum[j];
        assert(stop(t,j,q));
        State z=0;
        while (j<x.high) {
            unsigned next=x.sum[j+1];
            z+=p[j][q]-p[j][first(t,j+1,next)]+unsigned(stop(t,j+1,next));
            q=next;
            ++j;
        }
        return z+p[j][q]+r.starts[j];
    }

    Band decode(unsigned t,State id) const {
        const auto& r=data[t];
        if (id>=r.starts.back()) throw std::invalid_argument("Rice state");
        unsigned j=unsigned(std::upper_bound(r.starts.begin(),r.starts.end(),id)-r.starts.begin()-1);
        id-=r.starts[j];
        Band x;
        x.high=j;
        while (true) {
            const auto& p=r.prefix[j];
            unsigned q=unsigned(std::upper_bound(p.begin(),p.end(),id)-p.begin()-1);
            x.sum[j]=q;
            id-=p[q];
            if (stop(t,j,q)) {
                if (!id) break;
                --id;
            }
            assert(j);
            id+=r.prefix[j-1][first(t,j,q)];
            --j;
        }
        x.low=j;
        return x;
    }
public:
    Ranked() {
        for (unsigned t=0;t<=N;++t) {
            Layer& r=data[t];
            auto& p=r.prefix;
            for (unsigned j=0;j<B;++j) {
                for (unsigned q=0;q<=2*N;++q) {
                    State f=unsigned(stop(t,j,q));
                    if (j) {
                        int a=first(t,j,q),b=last(t,q);
                        if (a<=b) f+=p[j-1][b+1]-p[j-1][a];
                    }
                    p[j][q+1]=p[j][q]+f;
                }
                int cap=j+1==B ? int(t) : 2*floor_at(t,j);
                r.starts[j+1]=r.starts[j]+(cap<0 ? 0:p[j][cap+1]);
            }
        }
    }
    State width(unsigned t) const {
        return data.at(t).starts.back();
    }
    State pack(unsigned t,State id) const {
        return encode(t,decode(t,id));
    }
    State one(std::uint16_t sample) const {
        Band v;
        v.low=detail::start(sample,N);
        for (unsigned j=v.low; j<B; ++j) {
            unsigned q=sample>>j;
            v.sum[j]=q;
            if (int((q+1)/2)<=floor_at(1,j)) {
                v.high=j;
                break;
            }
        }
        return encode(1,v);
    }
    State join(unsigned t,State x,unsigned u,State y) const {
        if (t>N || u>N-t) throw std::invalid_argument("Rice block length");
        const auto a=decode(t,x),b=decode(u,y);
        Band z;
        z.low=std::max(a.low,b.low);
        z.high=std::min(a.high,b.high);
        assert(z.low<=z.high);
        for (unsigned j=z.low;j<=z.high;++j)
            z.sum[j]=a.sum[j]+b.sum[j];
        while (z.low<z.high && z.sum[z.low]-z.sum[z.low+1]>N) ++z.low;
        while (z.high>z.low && int(z.sum[z.high-1]-z.sum[z.high])<=floor_at(t+u,z.high-1)) --z.high;
        return encode(t+u,z);
    }
    Choice finish(State x) const {
        auto v=decode(N,x);
        assert(v.low==v.high);
        return {v.low,N*(1+v.low)+v.sum[v.low]};
    }
};
} // namespace rice
