# Prospective check on mesh neighborhood sums

This extension follows the 39-page manuscript. No earlier model is
refitted. The goal is to connect the learned stopping program to a
concrete, independently optimizable sparse-array operation. It tests
the program under triple intersections at a spatial site, outside the
two-witness restriction of the earlier execution interface. We know
the matching solution. It is the strongest structural comparator.

## Registered inputs

Use the two pinned Natural Earth lakes layers in data. We inspected
their hashes, geometry type and polygon sizes before this plan. The
110m scale has 25 single-ring features. The 50m scale has 259 plus
16 with holes. Use every single-ring polygon with at least four
distinct vertices that defines a simple planar boundary. Do not fill
holes, merge lake names, or select cases on algorithm scores. Report
invalid geometries separately. These are different layers from the
earlier land masks but locations, names and individual tree shapes
may repeat. The unit of description is a polygon feature and mesh
choice. No confidence interval treating them as independent samples.

Use the coordinates exactly as planar decimal coordinates, without
a geographic projection. Drop consecutive duplicates and redundant
straight-through collinear vertices. Ear clipping may use no new
vertices. Among valid ears choose shortest squared diagonal, then
smaller area and earlier original tip index. The second panel chooses
the longest diagonal with the same tie rules. Check orientation,
nonintersection, total area, all boundary and interior edge counts,
and the tree condition of the face dual. Reject and report failures.
These two triangulations can give different operators. Neither is
claimed to be an accurate model of a lake.

## What is predicted

On each dual graph sum each triangle's own feature and the features
of triangles sharing an edge. Give every input and output a distinct
label. The graph is a subcubic tree. Its closed-neighborhood matrix
has one repeated pair per edge, and the conflicts form its line graph.
A diagonal entry may now occur in three different witnesses.
We predict that the previously learned boundary priority is still
optimal without changing any weights. Test against an independent
maximum matching with equal-size cover, after the circuit has been
chosen. Direct summation costs twice the edge count per channel.

On every accepted graph compare one pass of the native AF3 release
seed 101 at initialization, after dense training, and at the final
checkpoint. Include the earlier frozen local and frequency rules,
all with width 512. The task is sufficiently small to enumerate all
available pairs. Also compare one pass of the source, eight-round
and closure programs from the stopping study, greedy earliest edge,
minimum conflict degree, the neighboring-degree tie rule, and exact
leaf matching. For the graph policies use ascending lexicographic
endpoints and repeat with reversed ties. The compiled implementation
can choose any maximizing tie. Report direct and attained additions,
optimum counts, number of exact inputs, certificate mismatches, and
sensitivity to triangulation and ties. Validate each emitted program.
Do not interpret an arithmetic improvement as a speed claim.

## Numerical work

For each of the four panels concatenate its disjoint meshes.
Measure a C++17 CPU implementation on 1, 16, 64 and 256 features per
face, with at least nine interleaved measured repetitions after warm-up.
Use fixed reproducible signed dyadic data, all exactly representable,
rotating among at least three fields. Compare unrolled direct gathers,
a learned schedule fusing two adjacent rows around each reused pair,
and the same backend with greedy and exact matchings. Add a direct
control traversing rows in the learned schedule's order. Check every
output against independent sums. Store operation counts, CPU and
elapsed times. Planning and memory traffic are separate from arithmetic.
Show a nonassociative floating-point example if it changes the result.
Do not generalize the arithmetic guarantee to arbitrary floating-point
inputs, signed cancellation, weighted stencils, boundaries with holes
or inside vertices. The geometry and kernel are a workload built from
real outlines, with synthetic fields.

The experiment is a test of a compilation principle. Ear clipping, tree
matching and graph neighborhood aggregation are all established methods.
The algorithms have no permission to acquire additional data, paid
resources or remote services during evaluation.
