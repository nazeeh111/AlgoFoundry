"""Post hoc application of a learned decoder to coefficient programs.

All original comparisons remain frozen. Compute the effect of trying the
same deletion on the first returned program of every registered method.
"""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from algofoundry.response_search import compile_program
from algofoundry.routed import checked,conflict,require
from algofoundry.weighted_edge import book,discover,forward,omit_origin,replay_medium
from bench.response_panel import instrument
from bench.routed_train import pack
from tools.response_lock import ROOT,SEED,digest,verify_events
from verification.response_oracle import archive

DEST=Path("results/routed/filters.json")
PRIMES=(41,43,47,53,59,61,67,71,73,79,83,89,97,101,103,107,109,113,127)


def checkpoint(file,key):
    policies=archive(Path("results")/key/"training.zlib")["policies"]
    require(pack(policies["final"])==Path(file).read_bytes(),"weight mismatch")
    return policies


def measured(panel,rules):
    summary={}
    effects=[]
    for spec,versions in panel:
        case=spec[0]
        matrix=instrument(case.split("-")[0],spec[2],spec[1])
        require(digest(matrix)==spec[5],"changed matrix")
        record=versions[0]
        cache={}
        for mode,(purchases,_,stages) in record[-1].items():
            tally=summary.setdefault(mode,Counter())
            cost,t,p,u=stages[0]
            tally.update(cases=1,reads=cost,after=cost)
            if t<=0:
                continue
            require(purchases and purchases[0]==t,"unpaid filter")
            if (t,p,u) not in cache:
                previous=compile_program(matrix[-1],p,t,u,matrix[t])
                updated=omit_origin(previous,matrix[-1],matrix[t],rules["final"])
                cache[t,p,u]=(previous,updated)
            old,new=cache[t,p,u]
            require(old.reads==cost,"wrong original price")
            if old.taps[0][0]!=0:
                continue
            tally["eligible"]+=1
            if new is not None:
                require(new.taps==old.taps[1:],"changed surviving taps")
                tally["after"]-=1
                tally["success"]+=1
                tally["below_old_optimum"]+=int(cost==record[2])
                effects.append([case,mode,t,p,u,old.taps])
    return dict(summary=summary,improved=effects)


def systems(which,selector,decoder):
    tests=[]
    for p in ((29,31,37)+PRIMES if which=="replay" else PRIMES):
        medium=replay_medium(p) if which=="replay" else (2,2,9)
        a,b,c=medium
        n=2*p
        terminal,earlier=forward(n,medium),forward(p,medium)
        scale=-pow(a+b,-1,p)%p
        known=compile_program(terminal,p,p,scale,earlier)
        direct=omit_origin(known,terminal,earlier,decoder["final"])
        require(known.reads==3 and direct is not None and direct.taps==
                ((n-2,(-c*scale)%p),(n,scale)),"missing identity")
        previous,changed,log=discover(p,selector["final"],decoder["final"],medium)
        table=book(p,(scale,1,-known.taps[0][1]))
        require(conflict(table) is None,"invalid symbols")
        accepted=[]
        for name,policy in sorted(decoder.items()):
            try:
                checked(policy,table)
            except ValueError as e:
                require(e.args[0][0]=="failed comparison","malformed checkpoint")
            else:
                accepted.append(name)
        tests.append(dict(p=p,medium=medium,history=log,original=previous.taps,
                          learned=changed.taps if changed else None,
                          calibrated=known.taps,certified=accepted))
    return tests


def compute():
    selector=checkpoint("model/response.json","response")
    decoder=checkpoint("model/routed.json","routed")
    require(sha256(pack(selector["final"])).hexdigest()==
            "4ab2b806a03d330999907109850d83cab7d506d3cc216bbc197668fbf790f6cc","wrong selector")
    require(sha256(pack(decoder["final"])).hexdigest()==
            "cc40f70da87f4c078ec9993cb1b29be02d1d79eb3e6748c66da44d9626a5152b","wrong decoder")
    panel=archive(ROOT/"panel.zlib")
    verify_events(SEED.read_text().strip(),panel)
    study=measured(panel,decoder)
    for name in ("weighted","replay"):
        observations=systems(name,selector,decoder)
        study[name]=observations
        print(name,len(observations),"automatic reduction",
              [x["p"] for x in observations if x["learned"]])
        print("certified at the formula-selected row",dict(Counter(k for x in observations for k in x["certified"])))
    for row in study["improved"]:
        if row[1]=="final":
            print(row[0],"reads",len(row[-1]),"to",len(row[-1])-1)
    return pack(study)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true")
    args=parser.parse_args()
    data=compute()
    if args.record:
        with DEST.open("xb") as out:
            out.write(data)
    require(data==DEST.read_bytes(),"different effects")
    print("verified filter record",len(data),sha256(data).hexdigest())
