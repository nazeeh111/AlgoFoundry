# AlgoFoundry

Can a learned discovery policy produce shorter exact algorithms for unfamiliar
neighborhood reductions? The first experiment trains a small network to choose
which translated expressions a compiler should extract and reuse.

## Run a discovery

A C++17 compiler, Make and Python 3.10+ suffice for inference.

    make
    python3 - <<'PY'
    from algofoundry.core import Task, discover
    t = Task.create("disk", [[(x,y,0) for x in range(-4,5)
        for y in range(-4,5) if x*x + y*y <= 16]])
    p, = discover([t], "net", "checkpoints/pilot/pilot.af")
    print(t.direct, "direct additions,", len(p["ops"]), "synthesized")
    print(p)
    PY
    make check

Instruction [a,b,x,y,z] creates a new array by adding array a to a translated
copy of b. Array zero is the input. The final [a,x,y,z] selects a translated
output. Each program is checked independently by expanding all integer
coefficients. The objective counts additions per site on an infinite lattice.
It excludes memory traffic, boundary treatment and hardware effects.

## Recreate the pilot

    python3 -m pip install -r requirements.txt
    python3 -m algofoundry.train --out build/pilot

The pilot's 1,088 parameters score structural features for up to ten legal
merges. The compiler supplies the grammar, matching, proposal set and final
reduction. Counterfactual rollouts supply costs. The network has no access to
task names or stored programs. See [pilot results](checkpoints/pilot/pilot.json).
The development split informed further work. Its scores are exploratory.
