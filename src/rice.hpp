#pragma once
// Exact summaries for a block of n unsigned symbols, 1 <= n <= 64.
// Use the same announced n throughout a merge tree. Only merge states
// made from disjoint subblocks of total size <= n. Zero is the identity.
// The output is the least minimizing Rice parameter and its payload cost,
// with no header or alignment. The summaries cannot reconstruct samples.
#include <array>
#include <cassert>
#include <cstdint>
#include <utility>

namespace rice {

struct Choice {
    unsigned shift, bits;
    bool operator==(Choice rhs) const { return shift==rhs.shift && bits==rhs.bits; }
};

namespace detail {
constexpr std::uint64_t mask=(std::uint64_t(1)<<57)-1;
constexpr std::uint64_t digit(std::uint64_t w, unsigned j) {
    return (w>>(8*j))&255;
}

inline std::uint64_t slide(std::uint64_t lanes, unsigned count) {
    return count>=8 ? 0 : lanes>>(count*8);
}

// Count the smallest right shift with floor(x/2^k) <= 2*n.
inline unsigned start(std::uint64_t x,unsigned n) {
    if (x<=2*n) return 0;
    x/=2*n+1;
#if defined(__clang__) || defined(__GNUC__)
    return 64-__builtin_clzll(x);
#else
    unsigned k=0;
    do { ++k; } while ((x>>=1)!=0);
    return k;
#endif
}

constexpr std::uint64_t rounded(std::uint64_t x) {
    std::uint64_t out=0;
    for (unsigned j=0;j<8;++j) out|=(((x>>j)+1)>>1)<<(8*j);
    return out;
}
constexpr auto make_margins() {
    std::array<std::uint64_t,129> out{};
    for (unsigned x=0;x<=128;++x) out[x]=rounded(x);
    return out;
}
inline constexpr auto margins=make_margins();

constexpr std::uint64_t bits_of(unsigned x) {
    std::uint64_t lanes=0;
    for (unsigned j=0;j<8;++j) lanes|=std::uint64_t((x>>j)&1)<<(8*j);
    return lanes;
}

// Pair of nonnegative counts (p,q) with p + R*q <= M.
template<unsigned M,unsigned R> struct Pair {
    static constexpr unsigned id(unsigned p,unsigned q) {
        return p+q*(M+1+R)-R*q*(q+1)/2;
    }
    static constexpr unsigned size=id(0,M/R+1);
    static_assert(size<=128);
    static constexpr auto make() {
        std::array<std::uint16_t,size> tab{};
        for (unsigned j=0;j<=M/R;++j)
            for (unsigned i=0;i+R*j<=M;++i) tab[id(i,j)]=i+256*j;
        return tab;
    }
    inline static constexpr auto tab=make();
    static constexpr std::uint64_t lanes(unsigned word,unsigned shift,unsigned i,unsigned j) {
        auto index=(word>>shift)&127u;
        assert(index<size);
        std::uint64_t row=tab[index];
        return ((row&255)<<(8*i))|((row>>8)<<(8*j));
    }
};

// Match widely separated positions, making all four fields seven bits.
using A=Pair<64,32>;
using B=Pair<64,64>;
using C=Pair<32,8>;
using D=Pair<16,2>;

constexpr std::uint64_t unpack(std::uint32_t z) {
    return A::lanes(z,0,0,6)|B::lanes(z,7,1,7)|C::lanes(z,14,2,5)|D::lanes(z,21,3,4);
}
constexpr std::uint32_t pack(std::uint64_t q,unsigned k) {
    assert(k<16);
    return A::id(digit(q,0),digit(q,6))|(B::id(digit(q,1),digit(q,7))<<7)
        |(C::id(digit(q,2),digit(q,5))<<14)|(D::id(digit(q,3),digit(q,4))<<21)|(k<<28);
}
constexpr unsigned total(std::uint64_t q) {
    unsigned v=0;
    for (unsigned i=0;i<8;++i) v+=unsigned(digit(q,i))<<i;
    return v;
}
} // namespace detail

// 64-bit symbols. The low 57 bits contain eight consecutive marginal
// sums, the last one binary. The remaining bits hold the first live shift.
struct Word {
    using State=std::uint64_t;
    static constexpr unsigned table_bytes=sizeof(detail::margins);

    static inline State one(std::uint64_t x,unsigned n) {
        assert(n && n<=64);
        unsigned k=detail::start(x,n);
        return (State(k)<<57)|detail::margins[x>>k];
    }
    static inline State join(State left,State right,unsigned n) {
        using namespace detail;
        unsigned a=left>>57,b=right>>57;
        unsigned k=a<b ? b:a;
        State x=slide(left&mask,k-a)+slide(right&mask,k-b);
        // Each byte sums to at most 2*n. After two shifts the
        // remaining quotient total is <= n, so both tests suffice.
        unsigned jump=unsigned(digit(x,0)>n)+unsigned(digit(x,1)>n);
        State payload=slide(x,jump);
        assert(payload<=mask && k+jump<=63);
        return payload|(State(k+jump)<<57);
    }
    static inline Choice finish(State x,unsigned n) {
        unsigned k=x>>57;
        // Telescoping recovers the exact quotient. Its sum is <= 128.
        unsigned sum=((x&detail::mask)*UINT64_C(0x0101010101010101))>>56;
        return {k,n*(1+k)+sum};
    }
};

// 16-bit symbols. Charge 4 bits for the shift and 28 for the paired counts.
struct Half {
    using State=std::uint32_t;
    static constexpr unsigned table_bytes=sizeof(detail::A::tab)+sizeof(detail::B::tab)
        +sizeof(detail::C::tab)+sizeof(detail::D::tab);
    static inline State one(std::uint16_t x,unsigned n) {
        assert(n && n<=64);
        unsigned k=detail::start(x,n);
        return detail::pack(detail::bits_of(x>>k),k);
    }
    static inline State join(State left,State right,unsigned n) {
        using namespace detail;
        unsigned a=left>>28,b=right>>28;
        unsigned k=a<b ? b:a;
        auto q=slide(unpack(left),k-a)+slide(unpack(right),k-b);
        unsigned price=total(q);
        while (price+digit(q,0)>2*n) {
            price=(price-unsigned(digit(q,0)))>>1;
            q>>=8;
            ++k;
        }
        return pack(q,k);
    }
    static inline Choice finish(State x,unsigned n) {
        unsigned k=x>>28;
        return {k,n*(1+k)+detail::total(detail::unpack(x))};
    }
};

static_assert(Word::table_bytes==1032 && Half::table_bytes==662);
} // namespace rice
