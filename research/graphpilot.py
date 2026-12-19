from algofoundry.graph import *
from algofoundry.development import development,phase
from algofoundry.learn import score
from algofoundry.core import Task
from algofoundry.matrix import Matrix
import random
d=Path("build/graph")
d.mkdir(exist_ok=True)
dev=development()
def probe(label,policy,**kw):
    r=score(dev,policy,**kw);print(label,r,flush=True)
def sparse(n,seed):
    rng=random.Random(seed)
    for i in range(n):
        k=rng.randint(8,20)
        points=rng.sample(range(k*k),k)
        yield Matrix.masks(Task.create(f"loose-{seed}-{i}",[[(x,0,0) for x in points]]))
w=init(43)
old=d/"initial.af"
save(w,old)
probe("initial","graph",weights=old)
probe("conflict","conflict")
seen=[]
for i,trainset in enumerate([phase(0,160,612),list(sparse(400,78)),phase(1,384,401)]):
    r,info=collect(trainset,72+i,old,d/f"{i}.jsonl.gz",width=8,teacher="greedy")
    print(info,flush=True)
    b=Batch(r[:32])
    z=forward(load(old),b)[0][b.ids]
    print("max score error",max(abs(y[j]-q/1e6) for y,row in zip(z,r) for j,q in enumerate(row["score"])),flush=True)
    seen+=r
    start=time.process_time()
    print(train(w,seen,981+i,epochs=10),time.process_time()-start,flush=True)
    old=d/f"stage{i}.af"
    save(w,old)
    w=load(old)
    probe(i,"graph",weights=old)
for t in [.3,.6,1.]:
    probe(t,"graph",weights=old,attempts=8,temp=t)
