"""Charge cached and reset training on the same four prefixes.

The full control reveals every distinct template proposal once.
Its empirical minimization uses exactly the same machine representation.
All methods start from the partitions and stripped problem statements.
"""
from argparse import ArgumentParser
from pathlib import Path
from .centering_data import spec_for,digest
from .center_training import update,stock
from algofoundry.train_correction import read,save,clock,duration
from algofoundry.two_attempts import require


def reveal(statements,rows):
    answers = []
    for s,r in zip(statements,rows,strict=True):
        model = spec_for(s)
        g = 1<<s["bits"]
        answers.append({i:bool(model.test(model.construct(z,g),g)>r["limit"])
                        for i,z in enumerate(r["coords"])})
    return answers


def run(inputs,folder,out,timing):
    data = read(inputs)
    require(len(data)==816,"wrong history")
    rows = stock(data,folder)
    times = []
    reset,full = [],[]
    stamp = clock()
    labels = reveal(data,rows)
    acquisition = duration(stamp)
    for n in (216,432,624,816):
        stamp = clock()
        _,cold = update(data[:n],rows[:n],[],"conditional")
        hot = duration(stamp)
        stamp = clock()
        _,oracle = update(data[:n],rows[:n],labels[:n],"conditional")
        all_time = duration(stamp)
        require(cold["weights"]==oracle["weights"] and not oracle["prices"] and
                oracle["trace"][0]["loss"]==cold["trace"][-1]["loss"],"different target")
        times.append(dict(reset=hot,full=all_time))
        reset.append(cold)
        full.append(oracle)
        print(n,"reset",cold["queries"],len(cold["trace"]),"full",oracle["queries"],
              cold["weights"],times[-1],flush=True)
    doc = dict(reset=reset,full=full,inputs=digest(data),traces=digest(rows))
    save(out,doc)
    save(timing,dict(check=digest(doc),times=times,all_prices=acquisition))
    print("all prices",acquisition,flush=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("inputs","folder","out","timing"):
        p.add_argument("--"+a,type=Path,required=True)
    run(**vars(p.parse_args()))
