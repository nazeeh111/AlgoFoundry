These exploratory results helped choose the representation. No final scores
are in this directory. Recreate them with the following commands after make.

    python3 -m algofoundry.learn
    python3 -m algofoundry.local_pilot

The residual scorer builds a successor for each proposal. The local scorer
uses only existing incidence statistics. Both are 48-wide ReLU networks.
The former's 755 total jagged-filter additions and the latter's 771 after
the last update compare with 752 for eight greedy starts, a caution about
interpreting a win over the initial parameters as a competitive result.
Wall load and CPU timings vary. Each call uses one worker.
