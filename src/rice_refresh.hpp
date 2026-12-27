#pragma once
// Fixed 64-sample streams of unsigned 16-bit values. Carry only a
// 22-bit ID across samples. A common signal identifies the first phase,
// the designated boundary on sample S (one-based), the second phase and
// the last sample. Ordinary zero updates do not even read the tables.
#include "rice.hpp"
#include <algorithm>
#include <stdexcept>

namespace rice {

class Refresh {
public:
    using State=std::uint32_t;
private:
    // Table rows count higher columns given one quotient at the bottom.
    // After seven steps even a quotient of 128 is at most one. For
    // shifts 0..7 there is enough room to make the rows identical.
    using Row=std::array<State,130>;
    struct Band {
        unsigned l=0;
        std::array<unsigned,16> q{};
        void add(std::uint16_t x) {
            for (unsigned j=l;j<16;++j) q[j]+=unsigned(x)>>j;
            while (l<15 && q[l]-q[l+1]>64) ++l;
        }
    };

    class Book {
        std::array<Row,9> prefix{};
        std::array<State,17> start{};
        int p,limit;

        const Row& row(int j) const { return prefix[std::max(0,j-7)]; }
        int bottom(int j) const { return j ? 65-p : 0; }
        int min_next(int x) const { return std::max({0,x-64,(x-p+1)/2}); }
        int max_next(int j,int x) const { return j==14 ? std::min(x/2,x-limit-1) : x/2; }
        bool can_end(int j,int x) const {
            return j==15 ? x<=p : (j==14 && x<=2*limit);
        }
    public:
        Book(int capacity,int edge):p(capacity),limit(edge) {
            // The only possible early top in the second phase is 14.
            // In the first phase every path reaches 15.
            for (int j=15;j>=0;--j) {
                Row sums{};
                for (int x=0;x<=128;++x) {
                    State ways=can_end(j,x);
                    if (j<15) {
                        int a=min_next(x),z=max_next(j,x);
                        if (a<=z) ways+=row(j+1)[z+1]-row(j+1)[a];
                    }
                    sums[x+1]=sums[x]+ways;
                }
                if (j>=7) prefix[j-7]=sums;
                else if (sums!=prefix[0]) throw std::logic_error("row compression");
                start[j+1]=sums.back()-sums[bottom(j)];
            }
            for (int j=0;j<16;++j) start[j+1]+=start[j];
            if (size()>(1U<<22)) throw std::logic_error("state overflow");
        }
        State size() const { return start.back(); }

        Band unpack(State code) const {
            if (code>=size()) throw std::invalid_argument("invalid public state ID");
            Band result{};
            int j=int(std::upper_bound(start.begin(),start.end(),code)-start.begin())-1;
            result.l=unsigned(j);
            code=code-start[j]+row(j)[bottom(j)];
            for (;;) {
                auto& c=row(j);
                int x=int(std::upper_bound(c.begin(),c.end(),code)-c.begin())-1;
                assert(x<=128);
                result.q[j]=unsigned(x);
                code-=c[x];
                if (can_end(j,x)) {
                    if (!code) {
                        // Supply one possible higher column, regardless
                        // of how many samples have already arrived.
                        if (j==14) result.q[15]=unsigned(x/2);
                        return result;
                    }
                    --code;
                }
                ++j;
                assert(j<=15);
                code+=row(j)[min_next(x)];
            }
        }

        State pack(const Band& x) const {
            int l=int(x.l);
            State index=start[l]+row(l)[x.q[l]]-row(l)[bottom(l)];
            for (int j=l;j<15;++j) {
                int q=int(x.q[j]),v=int(x.q[j+1]);
                if (j==14 && q-v<=limit) break;
                int a=min_next(q);
                assert(v>=a && v<=max_next(j,q));
                index+=State(can_end(j,q))+row(j+1)[v]-row(j+1)[a];
            }
            if (index>=size()) throw std::logic_error("unrepresentable state");
            return index;
        }
    };

    Book before,after;
    static int valid(unsigned s) {
        if (s<34 || s>39) throw std::invalid_argument("choose a refresh from 34 to 39");
        return int(s);
    }
public:
    explicit Refresh(unsigned s=36):before(valid(s)-1,-1),after(63,2*valid(s)-64) {}

    State begin() const { return before.pack(Band{}); }
    State early(State id,std::uint16_t sample) const {
        if (!sample) return id;
        auto v=before.unpack(id);
        v.add(sample);
        return before.pack(v);
    }
    State boundary(State id,std::uint16_t sample) const {
        auto v=before.unpack(id);
        v.add(sample);
        return after.pack(v);
    }
    State late(State id,std::uint16_t sample) const {
        if (!sample) return id;
        auto v=after.unpack(id);
        v.add(sample);
        return after.pack(v);
    }
    Choice finish(State id,std::uint16_t sample) const {
        auto v=after.unpack(id);
        v.add(sample);
        return {v.l,64*(v.l+1)+v.q[v.l]};
    }
    State size(bool second) const { return (second ? after:before).size(); }
    State invert(State id,bool second) const {
        auto& b=second ? after:before;
        return b.pack(b.unpack(id));
    }
};
} // namespace rice
