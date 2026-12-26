# External data and attribution

The two data files in this directory are distributed under the
[Creative Commons Attribution 4.0 International license](https://creativecommons.org/licenses/by/4.0/).
That license applies to the records in these files. The experiment uses
the observations for numerical line searches. Neither the creators nor
the repository endorse these experiments.

## Optical Recognition of Handwritten Digits

E. Alpaydin and C. Kaynak (1998).
[Optical Recognition of Handwritten Digits](https://doi.org/10.24432/C50P49).
[UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/80/optical+recognition+of+handwritten+digits).

`digits.csv` contains the 1,797 test examples in the copy distributed
by [scikit-learn](https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_digits.html),
version 1.9.1, file `sklearn/datasets/data/digits.csv.gz`. It has
been decompressed. No numeric values have been changed. Each row
contains 64 block counts and an unused class label. This experiment
uses the counts, without fitting on either the counts or the labels.

* Compressed SHA-256 `09f66e6debdee2cd2b5ae59e0d6abbb73fc2b0e0185d2e1957e9ebb51e23aa22`
* Included SHA-256 `6ebb3d2fee246a4e99363262ddf8a00a3c41bee6014c373ed9d9216ba7f651b8`

## Airfoil Self-Noise

T. Brooks, D. Pope and M. Marcolini (1989).
[Airfoil Self-Noise](https://doi.org/10.24432/C5VW2C).
[UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/291/airfoil+self+noise).

`airfoil.tsv` contains 1,503 records, using a
[public copy](https://github.com/rupakc/UCI-Data-Analysis/blob/master/Airfoil%20Dataset/airfoil_self_noise.dat)
with Git blob `9f6fdafab6a323514c2a0407dea680fcb23d6795`. The original
UCI archive was unavailable to this runner. The copy uses LF endings.
Its numerical values and order are unchanged. Converting LF to CRLF
gives the file checksum recorded in
[Dive into Deep Learning](https://en.d2l.ai/chapter_optimization/minibatch-sgd.html).
Column order is frequency, angle of attack, chord length, free-stream
velocity, suction-side displacement thickness and scaled sound pressure
level in decibels. The analysis groups measurements into spectra and
works in thousandths of a decibel.

* Included SHA-256 `10ee06e6cfb27dae6b44213d421d217012fb1f9b697592e73a4e4016b52d425f`
* CRLF SHA-1 `76e5be1548fd8222e5074cf0faae75edff8cf93f`
