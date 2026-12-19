# Component review

A fresh-context model reviewer read packet
91c88caf3e87851a52043e412b8d3a24864dfbd287536a284fd53d67705e8783.
This was a bounded Stack+ review. The attached return records the scope
of the independent checks. The authors' native tests are separate.

* R1 accepted. Normal solver calls keep the direction fixed. The lower-level
  child API now rebuilds when its parent has a different direction. The
  eight-point regression compares the new frontier to full enumeration.
* R2 accepted. The theorem concerns sets, while the heuristic uses the
  multiplicity of pair descriptions. Both conventions are documented and
  regression-tested. No panel score changed because of this clarification.

The native audit completed 16,366 transition checks with the revised code,
in addition to its fixed switching and multiplicity examples. The Python
oracle compares all binary partitions against the independently constructed
component bound on tiny inputs. No claim here extends to subtractive methods.
