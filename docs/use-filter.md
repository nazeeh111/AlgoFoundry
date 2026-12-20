# Design a filter and check the precision proof

For a known polynomial response and bounded reading errors, this tool
finds a binary coefficient denominator, constructs an integer formula
and proves that a smaller binary denominator cannot meet the same noise
limit. The default search uses the 338 trained weights. A second
implementation checks the proof directly on the original samples.
The checker has no model or solver dependency.

## Predict the next reading

From the repository root, use Python 3.12 with the packages pinned in
[requirements-verify.txt](../requirements-verify.txt). Reading zero is
the most recent. Each further sample is one step older.

```sh
python3 -m algofoundry.design --degree 5 --samples 11 --future 1 \
  --input 100 96 94 94 96 100 106 114 124 136 150 \
  --proof build/next.json --header build/next.h
python3 -I verification/noise.py build/next.json
```

The predicted value is **106**. The formula is exact on every
polynomial through degree five. These sample values are
$100-5i+i^2$ at offsets i and its value at $-1$ is 106. The
[certificate](../examples/precision/forecast.json) uses
$(238,-260,2,105,6,-1,0,-57,0,53,-22)/64$.
If each input may independently vary by up to one, the worst possible
error of the prediction is $93/8$. This is within one percent of
the best real-weight bound $81/7$. The certificate proves no
denominator of 32 or a smaller power of two suffices.

Use `--future 1 2 3` to predict the **sum** of the next three values.
Use `--noise` followed by one positive integer per input for unequal
absolute reading-error limits. For example, readings with bounds
0.1, 0.2 and 0.3 in a common unit can be expressed as 1, 2 and 3,
with the resulting error bound divided by ten. Use `--tolerance 1/200`
for half a percent of slack. All checks treat rational inputs exactly.

## Differentiate at unit spacing

Omit `--future`. In this mode degree k requests the kth derivative and
the inputs are in order $f(0),f(1),\ldots$. Use the same spacing between
all readings. Divide the output by $h^k$ for nonunit spacing h.

```sh
python3 -m algofoundry.design --degree 8 --samples 16 \
  --proof build/eighth.json --header build/eighth.h
python3 -I verification/noise.py build/eighth.json
```

This [example](../examples/precision/derivative.json) has denominator
8192, norm $81/128$ after normalization, and needs a signed 29-bit
accumulator for signed 16-bit inputs. Multiple numerators can meet the
budget at the same least bit depth. The [earlier enumeration](bit-results.md)
and the trained solver made different choices and produced the same
norm here. The sign for an odd derivative is included automatically in
the command's returned numerator. The certificate itself uses the
positive generating-polynomial convention explained in the
[proof guide](noise-certificates.md).

The [C11 example](../examples/precision/filter.h) computes the exact
numerator in a signed 64-bit accumulator. Divide by `AF_DENOMINATOR`
with the rounding convention of the application. For input words in
$[-32768,32767]$ the header is generated only when all partial sums
fit. The maximum and minimum are computed by independent endpoint
choices. Any omitted term can be set to zero, so each partial range
is contained in the full range. The [compiled-output audit](../verification/filter_c.py)
compares all input impulses at both extremes, extremizing sign
patterns, fixed examples and random rows with Python integers. It
checked 23,414 outputs across 22 filters. This is an interoperability
test. It does not claim superiority over a hardware-specific FIR library.

## Reuse and limits

```sh
python3 -m algofoundry.design --read examples/precision/forecast.json \
  --input 100 96 94 94 96 100 106 114 124 136 150
python3 -m algofoundry.design --method corner --degree 5 --samples 11 --future 1
```

The first command checks an existing proof and evaluates its formula.
The second uses a fixed decision rule. No signal or weight file is sent
anywhere. If an output already exists the tool requires identical bytes.
The reference studies cover small surplus width and relatively low
polynomial degree. Work can grow sharply outside this range. A search
cap or an inconclusive solve is never reported as a proof.

**Model limitation.** Polynomial exactness and the noise bound are the
contract. A discontinuity, strong curvature beyond the specified
polynomial class, an incorrect noise model or an inappropriate time
step can make the prediction poor. For unrestricted real coefficients,
use the interpolating support in the certificate for the true minimum.
