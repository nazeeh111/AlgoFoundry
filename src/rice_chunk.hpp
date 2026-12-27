#pragma once
// Bulk construction of the exact 64-bit state for a fragment already
// available in memory. Read the fragment twice. The call owns no copy.
// Use the one-symbol update in rice.hpp if it cannot be replayed.
#include "rice.hpp"
#include <cstddef>

namespace rice {
struct Chunk {
    using State=Word::State;
    inline static constexpr auto entries=[] {
        std::array<uint64_t,256> result{};
        for (unsigned i=0;i<256;++i) result[i]=detail::rounded(i);
        return result;
    }();
    static constexpr unsigned table_bytes=sizeof(entries);

    // Sum <= 64*65535 fits. S >> base is at most 255. A positive
    // base shifts away only comparisons that must already have fired.
    static unsigned base(unsigned sum) {
        unsigned high=sum>>8;
        if (!high) return 0;
#if defined(__clang__) || defined(__GNUC__)
        return 8*sizeof(unsigned)-__builtin_clz(high);
#else
        unsigned k=0;
        do { ++k; } while ((high>>=1)!=0);
        return k;
#endif
    }

    template<unsigned N=64>
    static inline State fold(const std::uint16_t* data,std::size_t count) {
        static_assert(N>0 && N<=64);
        assert(count<=N);
        unsigned sum=0;
        for (std::size_t i=0;i<count;++i) sum+=data[i];
        unsigned k=base(sum);
        State q=0;
        for (std::size_t i=0;i<count;++i) q+=entries[data[i]>>k];
        // For N=64 at most two more shifts are useful. For shorter
        // blocks retain the eight-byte representation and scan live lanes.
        unsigned jump=0;
        if constexpr (N==64) {
            jump=unsigned(detail::digit(q,0)>N)+unsigned(detail::digit(q,1)>N);
        } else {
            while (detail::digit(q,jump)>N) ++jump;
        }
        assert(k+jump<16 && detail::slide(q,jump)<=detail::mask);
        return (State(k+jump)<<57)|detail::slide(q,jump);
    }
};
static_assert(Chunk::table_bytes==2048);
} // namespace rice
