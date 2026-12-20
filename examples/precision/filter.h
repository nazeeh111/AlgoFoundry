/* Exact dyadic numerator on signed 16-bit readings, unit spacing.
 * Input runs from node zero to the final sample. Divide the result
 * by AF_DENOMINATOR in the caller using its own rounding policy.
 * Worst-case signed accumulator width is 29 bits. */
#ifndef ALGOFOUNDRY_FILTER_H
#define ALGOFOUNDRY_FILTER_H
#include <stdint.h>
#define AF_SAMPLES 16
#define AF_FRACTION_BITS 13
#define AF_DENOMINATOR (INT64_C(1) << AF_FRACTION_BITS)
static inline int64_t af_numerator(const int16_t x[AF_SAMPLES]) {
    int64_t total = 0;
    total += INT64_C(163) * x[0];
    total -= INT64_C(656) * x[1];
    total += INT64_C(746) * x[2];
    total += INT64_C(4) * x[3];
    total -= INT64_C(40) * x[4];
    total -= INT64_C(591) * x[5];
    total += INT64_C(1) * x[6];
    total += INT64_C(359) * x[7];
    total += INT64_C(395) * x[8];
    total += INT64_C(10) * x[9];
    total -= INT64_C(620) * x[10];
    total -= INT64_C(30) * x[11];
    total += INT64_C(10) * x[12];
    total += INT64_C(741) * x[13];
    total -= INT64_C(655) * x[14];
    total += INT64_C(163) * x[15];
    return total;
}
#endif
