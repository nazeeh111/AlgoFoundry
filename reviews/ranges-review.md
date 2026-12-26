## Independent review

**No blocking divergence found.** The pinned inputs verified as current before and after review. I independently rebuilt the firing supports from the 108 inequalities, replayed all four lookup witnesses, and recomputed both extrema using a deadline search and a separate integer subset calculation. I also searched all 3,855 distinct interior gaps of the merged readings in each direction.

| Training sample | Minimum training reads | Minimum cuts | Lookup transfer | One-comparison transfer |
|---|---:|---:|---:|---:|
| Historical | 4,497 | 218 | 3,699–4,256 | 3,706–3,709 |
| Balanced | 4,382 | 76 | 3,927–4,885 | 3,932–3,956 |

Each endpoint is attained on the 1,815 paths unique to the other sample. In both directions, one smallest optimal lookup beats every training-optimal one-comparison program, while another loses to every such program.

The training lower bound applies to arbitrary adaptive routing under the stated information restrictions. Minimum size counts thresholds only within first-reading interval tables with fixed suffixes. Equal first readings remain indivisible. Hereditary feasibility justifies the boundary scans, and independent suffix choices justify adding edge extrema. I recovered 4,156 and 814 admissible edges. The stated complexity holds for the recurrence under its word-operation assumptions.

**Low severity — the standalone one-comparison audit assumes complete upstream gaps.** It verifies optimality at supplied gaps but cannot detect an omitted optimum. For example, retaining only the first balanced gap passes that test and lowers the reported maximum from 3,956 to 3,955. The independent sweep confirmed both supplied balanced gaps and resolves this concern for the published numbers. A regression check should reject a truncated gap list by comparing it with a fresh full search.

The evaluation sample deliberately selects both extremes. These results establish retrospective sensitivity to ties on shared tasks. They provide no prospective rule for choosing the favorable lookup.
