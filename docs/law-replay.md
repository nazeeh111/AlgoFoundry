# Run record for the frozen measurement study

The seed is `26979764a0ea468c4f9d9dc5596b9538d5e05bca`. The first
attempt stopped at the JSON writer for the first task, after evaluating
that task. Python rejected a `Fraction` in the list of marked answers.
The original [input manifest](../results/law-trial/inputs.json) was
the only file written by the evaluation. No score was saved.

We passed the marked answer list through the existing exact scalar
encoder, as already done for the other model outputs. Integers print as
integers and other rational values as numerator/denominator strings.
The rerun keeps the same seed, generator, model bytes, targets,
competitors, scores and stopping rules. It includes the first test
again. The code digest therefore changes. The recovered output goes to
`results/law-output`. The timing records cover the recovered evaluation.
