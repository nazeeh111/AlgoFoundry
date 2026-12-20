# Resolution of the independent inverse-search review

The [fresh review](scan-review.md) of packet
`5f88374f5f788e9634689659012980568590f9db17c30b10470d765f3e846807`
found an overstatement in the graph proof. The reviewer was given
the fixed artifacts without the lead's earlier conversation.

**Constancy across signs. Accepted.** In [the proof](../docs/scan-graphs.md)
the unrestricted equality concerns vertices of a fixed sign and type.
Only below the variation bound is the middle-layer entry a polynomial
in the type alone. We constructed the suggested 19-vertex example and
applied opposite wirings in both orders. The relay values were 99 and
93, followed by 297 and 279 for two vertices of type zero. Independent
checking of the emitted graph record still certifies minimum order
nine, degree three and a difference of 144. The [new regression](../tests/test_scan.py)
also rejects a corrupted adjacency digest and three different mutations
of the 592-vertex certificate. The first fixture passed an in-memory
tuple to a checker of JSON lists. The rerun uses the same serialized
format as the released records.

**Causal scope. Confirmed.** The inverse generator never uses the pass
limit. Removing saturation alone gives the unrestricted trajectory.
The earlier fourth checkpoint already generates that trajectory in the
smaller model. The stronger designs at k=10 and k=14 come from the
separate exact optimization. No assertion that they were learned or
globally minimal over all graphs is supported by this review.
