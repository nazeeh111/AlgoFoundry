"""Learn a feedback rule for selecting the next geometric edit.

The neural policy samples actions at individual decisions in an actual
search. A paired leave-one-out baseline shares the input and tie order,
but no draws from the policy. Each trajectory has its own terminal reward.
"""
from dataclasses import dataclass
from time import process_time,perf_counter
from hashlib import sha256
from base64 import b64encode
import zlib
import numpy as np
from .period_search import build,random,encode
from .period_policy import compile_model,budget,library,work_inputs,BUCKETS,I
from .scan import check

SOURCE="bc3c25d5e1c9b3f87d2c228394e2391a02dddd16"
ACTIONS=("random","square:0.25","square:0.5","square:0.75","square","square:1.25","square:1.5",
         "root:0.5","root:0.75","root","white:0.5","white")
A=len(ACTIONS)
LEVELS=len(BUCKETS)
WIDTH=16
Q=1<<31
FEATURES=np.array([[1.,j/4.,s/3.] for j in BUCKETS for s in range(4)],dtype=np.float64)
SHAPES={"input":(3,WIDTH),"out":(WIDTH,A),"bias":(A,)}
GROUPS=4
REPEATS=3


def initialize(seed):
    rng=random(f"{SOURCE}/schedule/{seed}")
    prior=np.zeros(A)
    prior[4]=1.2
    prior[3]=.5
    return {"input":rng.normal(0,.72,(3,WIDTH)),
            "out":rng.normal(0,.025,(WIDTH,A)),"bias":prior}


def decode(data):
    check(set(data)==set(SHAPES),"tensor keys")
    result={key:np.asarray(data[key],dtype=np.float64) for key in SHAPES}
    check(all(a.shape==SHAPES[k] and np.isfinite(a).all() for k,a in result.items()),"weights")
    return result


def predict(w):
    h=np.tanh(FEATURES@w["input"])
    score=h@w["out"]+w["bias"]
    prob=np.exp(score-score.max(axis=1,keepdims=True))
    prob/=prob.sum(axis=1,keepdims=True)
    return prob,h


def policy(prob):
    check(prob.shape==(LEVELS*4,A) and np.isfinite(prob).all() and prob.min()>=0 and
          np.max(np.abs(prob.sum(axis=1)-1))<1.e-9,"probability table")
    return np.rint(np.cumsum(prob,axis=1)*Q).astype(I)


def derivative(w,h,dlogits):
    return {"input":FEATURES.T@((dlogits@w["out"].T)*(1.-h*h)),
            "out":h.T@dlogits,"bias":dlogits.sum(axis=0)}


@dataclass
class Engine:
    fn:object
    space:object
    mat:np.ndarray
    v:np.ndarray
    base:np.ndarray
    thresholds:np.ndarray

    def run(self,start,ties,table,draws,tenure=2):
        p=self.space.p
        count,steps=draws.shape
        check(1<=count<=256 and 1<=steps<=4096 and start.shape==(count,p)
              and ties.shape==(count,steps,3) and table.shape==(4*LEVELS,A)
              and 0<=tenure<=p-4 and draws.min()>=0 and draws.max()<Q and
              not np.any(table[:,1:]<table[:,:-1]) and (table[:,-1]==Q).all() and
              0<=ties.min() and ties.max()<=p*p and np.all(ties[:,:,2]<=p-4),"search interface")
        logs=np.full((count,steps+1,4),-1,dtype=I)
        prep=self.fn(p,p//2-1,A,count,steps,tenure,3,self.v,self.base,self.thresholds,
                     self.mat,start,ties,logs,LEVELS,table,draws)
        check(prep>=0,"kernel failure")
        return logs,prep


def engine(fn,space):
    mat=np.stack([compile_model(space,name)[0][0] for name in ACTIONS])
    v,b,levels=budget(space,mat)
    return Engine(fn,space,mat,v,b,levels)


def advantage(logs,prob,broken=False):
    n=len(logs)
    horizon=logs.shape[1]-1
    used=(logs[:,:,1]>=0).sum(axis=1)
    success=logs[np.arange(n),used,0]==0
    check(np.all(success|(used==horizon)),"incomplete trial")
    reward=success.astype(float)+(horizon-used)/horizon
    grouped=reward.reshape(-1,REPEATS)
    adv=((grouped-grouped.mean(axis=1,keepdims=True))*REPEATS/(REPEATS-1)).ravel()
    if broken:
        adv=np.roll(adv,REPEATS)
    history=logs[:,:,3]
    at=history>=0
    weights=np.broadcast_to(adv[:,None],history.shape)
    mass=np.bincount(history[at],weights=weights[at],minlength=prob.size).reshape(prob.shape)
    grad=(mass-prob*mass.sum(axis=1,keepdims=True))/n
    return reward,grad


def arrangement(seed,schedule,steps,mode):
    choice=random(f"{SOURCE}/curriculum/{seed}")
    records=[]
    for stage,periods in enumerate(schedule):
        earlier=sum(schedule[:stage],())
        for _ in range(steps):
            back=choice.random()<.2
            subset=earlier if earlier and back else periods
            if mode=="repeat":
                subset=schedule[0]
            if mode=="last":
                subset=schedule[-1]
            records.append((len(records)+1,int(choice.choice(subset))))
    if mode=="flat":
        rng=random(f"{SOURCE}/mix/{seed}")
        return [records[int(i)] for i in rng.permutation(len(records))]
    return records


def direct_grid(space):
    p=space.p
    # Rebuild squared lags by integer differences over the explicit lifts.
    v=np.asarray([space.representatives([b]*p) for b in range(p)],dtype=I).transpose(1,0,2)
    idx=(np.arange(p)[None,:]+np.arange(1,1+p//2)[:,None])%p
    return ((v[:,:,idx]-v[:,:,None,:])**2).sum(axis=3)


def validate_search(grid,start,logs):
    p=grid.shape[0]
    end=start.copy()
    for i,run in enumerate(logs):
        for value in run[:,1]:
            if value<0:
                break
            a,b=divmod(int(value),p)
            end[i,a]=b
    full=grid[np.arange(p),end].sum(axis=1)
    solved=np.ptp(full,axis=1)==0
    check(np.array_equal(solved,(logs[:,:,0]==0).any(axis=1)),"bad certificate")
    return int(solved.sum())


def learn(pool,seed,schedule,steps=64,mode="learn",grids=None):
    w=initialize(seed)
    m={k:np.zeros_like(a) for k,a in w.items()}
    v={k:np.zeros_like(a) for k,a in w.items()}
    checkpoints={0:encode(w)}
    track=[]
    episodes=arrangement(seed,schedule,steps,mode)
    if grids is None:
        grids={p:direct_grid(e.space) for p,e in pool.items()}
    for stage in range(len(schedule)):
        for j in range(steps):
            index,p=episodes[stage*steps+j]
            space=pool[p].space
            t=len(track)+1
            tag=f"{SOURCE}/inputs/{seed}/{index}"
            start,ties=work_inputs(space,tag,GROUPS,2*p)
            rng=random(f"{SOURCE}/trials/{seed}/{index}")
            draws=rng.integers(Q,size=(REPEATS*GROUPS,2*p),dtype=I)
            prob,h=predict(w)
            logs,_=pool[p].run(np.repeat(start,REPEATS,axis=0),
                               np.repeat(ties,REPEATS,axis=0),policy(prob),draws)
            count=validate_search(grids[p],np.repeat(start,REPEATS,axis=0),logs)
            reward,g=advantage(logs,prob,mode=="broken")
            grad=derivative(w,h,g)
            rate=.009 if j<steps*3//4 else .004
            for name,a in w.items():
                x=grad[name]
                m[name]=.9*m[name]+.1*x
                v[name]=.99*v[name]+.01*x*x
                a+=rate*m[name]/(1.-.9**t)/(np.sqrt(v[name]/(1.-.99**t))+1.e-7)
            # Save every choice, task return, and a commitment to energies and work.
            decisions=np.asarray(logs[:,:,3],dtype="<i2")
            track.append(dict(p=p,index=index,success=count,reward=reward.tolist(),decisions=b64encode(
                         zlib.compress(decisions.tobytes())).decode(),work=int((logs[:,:,3]>=0).sum()),
                         sha256=sha256(logs.tobytes()).hexdigest()))
            if j+1==steps:
                checkpoints[t]=encode(w)
    return dict(source=SOURCE,seed=seed,mode=mode,steps=steps,schedule=schedule,history=track,
                checkpoints=checkpoints)


def pilot():
    schedule=((11,13,17),(19,23),(29,31))
    fn=library()
    pool={p:engine(fn,build(p)) for p in sum(schedule,())}
    before=process_time()
    learned=learn(pool,101,schedule)
    print("training",process_time()-before,flush=True)
    for label,checkpoint in learned["checkpoints"].items():
        prob,h=predict(decode(checkpoint))
        print(label,"dominant",prob.argmax(axis=1).reshape(-1,4)[:6].tolist(),
              np.round(prob.max(axis=1).mean(),3),flush=True)
    for p in (17,23,29,31):
        start,ties=work_inputs(pool[p].space,f"{SOURCE}/pilot/{p}",72,2*p)
        draws=random(f"{SOURCE}/draws/{p}").integers(Q,size=(len(start),2*p),dtype=I)
        for label,checkpoint in list(learned["checkpoints"].items())+[(s,None) for s in (2,3,4,8,9,11)]:
            if checkpoint is None:
                table=policy(np.eye(A)[[label]*(4*LEVELS)])
            else:
                table=policy(predict(decode(checkpoint))[0])
            before=process_time()
            logs,_=pool[p].run(start,ties,table,draws)
            print(p,label,int(np.sum(logs[:,:,0]==0)),int((logs[:,:,1]>=0).sum()),
                  round(process_time()-before,5),flush=True)


if __name__=="__main__":
    pilot()
