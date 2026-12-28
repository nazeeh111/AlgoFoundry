# The silent sensor

[Open the experiment locally](index.html) · [What a minimum repair means](../../docs/reduction-repairs.md) ·
[All 256 tasks](../../docs/reduction-results.md)

![Actual effects of sensor 7 and 17 in the first sparse task](preview.svg)

Open `index.html` in a browser from a checkout. It needs no server,
network, external fonts, packages or account. No hidden array is
allocated. The same measured counts are computed using exact integers
and the public specification.

1. Start on **Sparse 00** at probe 2. The first fit predicts +160
   for sensor 7. Its actual terms add to zero.
2. Select sensor 17. The probe succeeds but the search still fails.
3. Reuse the choice for every two-axis pool. This repairs probe 6 as
   well. The directory drops from 17,179,802,769 to 8,589,934,592 entries.
4. Compare the final weights with the rescaled first checkpoint.
   The choices match. Try the diffuse example for a negative control.

Use the arrows to follow the questions, change any sensor choice,
inspect the final verification and save an exact JSON trace. Axes
are shown starting at one. Slot counts are strings in the export to
preserve integers above JavaScript's safe numeric range.

The four examples are the first ordinary and first shifted instance
of each layout family. The program reads the actual trained weights,
computes the signed scores and reruns the controller after interventions.
All 128 archived layout tasks are checked in the command-line replay.

```sh
python3 -IB demo/sensors/export.py
node demo/sensors/check.cjs
node demo/sensors/controls.cjs
node demo/sensors/preview.cjs
```

The first command checks the embedded inputs against the training
record and the original prices. The second matches 384 search paths
and 4,985 readings. The third exercises handlers on a document fixture.
It does not check browser rendering. The last regenerates the reference
illustration in memory and compares the bytes.
