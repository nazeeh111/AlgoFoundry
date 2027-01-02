"""An integer risk model for the cost of a nine-point hypothesis on a full tile."""
from algofoundry.gatecodec import shape
from algofoundry.gatesearch import REGULAR, sparse_fit

SCALE = 128
FEATURES = ("sample_width", "relative_spread", "spread", "largest_residual",
            "range", "variation", "roughness", "turns", "chord_imbalance",
            "center_bias", "shape_curvature", "largest_shape", "adjustment",
            "change_in_range", "change_in_roughness", "peak_location",
            "inner_quantization", "steps", "slope_residue", "left_outer",
            "right_outer", "relative_roughness", "fractional_skew")


def analyze(y, h):
    sample = REGULAR
    x = [64*y[i]-h[i] for i in sample]
    delta = x[-1]-x[0]
    z = [v-x[0]-(delta*i)//63 for i, v in zip(sample, x, strict=True)]
    d = [b-a for a, b in zip(z, z[1:])]
    k = [b-a for a, b in zip(d, d[1:])]
    return z, d, k


def features(y, pair, base):
    h = shape(pair)
    z, d, k = analyze(y, h)
    s = sparse_fit(y, h, REGULAR)
    width = min(16, (s//64).bit_length())
    a, b, c = base
    adjust = max(abs(l-r) for l, r in zip(a, z))
    largest = max(map(abs, z))
    scale = 1 << width
    sp = max(z)-min(z)
    amp = max(map(abs, k))
    drift = (64*(y[-1]-y[0])+h[0]-h[-1])
    u = ((drift+31)//63) % 64
    return (width, (s+1)//scale, s, largest,
            sp, sum(map(abs, d))//4, amp, sum(t*v < 0 for t, v in zip(d, d[1:])),
            abs(min(z)+max(z)), abs(sum(z))//4,
            max(abs(t-v) for t, v in zip(k, c)), max(map(abs, h)).bit_length(), adjust,
            64+sp-(max(a)-min(a)), 64+amp-max(map(abs, c)),
            max(range(9), key=lambda i: abs(z[i])),
            sum(abs(q) <= 16 for q in d), sum(abs(t) >= 64 for t in k),
            min(u, 64-u), abs(z[1]), abs(z[-2]), amp//scale, abs(z[2]-z[-3]))


def row(y, library):
    base = analyze(y, (0,)*64)
    return [tuple(min(127, max(0, t)) for t in features(y, pair, base)) for pair in library]


def predict(x, weights):
    """Predict bits per sample in units of 1/128, breaking ties by sampled spread."""
    cost = x[0]*SCALE
    for tree in weights:
        node = 0
        while node >= 0:
            feature, cut, left, right = tree[node]
            node = right if x[feature] > cut else left
        cost += -node-513
    return cost, x[0], x[1], x[2]


def order(y, library, model):
    design = row(y, library)
    return sorted(range(len(library)), key=lambda j: predict(design[j], model))
