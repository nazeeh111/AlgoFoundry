from signed import *
from algofoundry.adjacent_signals import Sensors
def run():
    out=folder/'last'
    out.mkdir(exist_ok=True)
    t=clock()
    files=sorted(Path("results/marginal-source").glob("*-*.json"))+sorted(Path("results/marginal-panel").glob("*-*.json"))
    assert len(files)==642
    for i,p in enumerate(files,1):
        target=out/(p.stem+'.npz')
        d=read(p)
        if i<=462:
            spec=Request.parse(d['spec'])
            bits=d['bits']
        else:
            spec=Prediction.parse(d['spec'])
            bits=d["reference"]["proof"]["bits"]
        if target.exists():
            with np.load(target,allow_pickle=False) as m:
                assert m['terminal'].shape==(2**(spec.size-1),spec.n+1)
                assert m['b'].shape==(spec.size,spec.n+1)
            continue
        opt=exchange(spec) if i<=462 else real(spec)[0]
        C=1<<bits
        sch=chain(frame(opt),C)
        sensors=Sensors.make(opt,C,sch)
        u,path=sch
        states=[(u,sensors.root)]
        J=[]
        I=[]
        for k,step in enumerate(path[:-1]):
            pending=[]
            for v,q in states:
                values=step.options(v)
                jump=values[1]-values[0]
                J.append(jump)
                I.append(float(F(v[step.pivot],step.den)-values[0]))
                for value in values:
                    next_u=step.child(v,value)
                    innovation=value-F(v[step.pivot],step.den)
                    w=q+float(innovation)*sensors.columns[k]
                    pending.append((next_u,w))
            states=pending
        terminal=[]
        depth=path[-1]
        for v,y in states:
            t1=nearest(v[0],depth.den)
            terminal.append(y+float(t1-F(v[0],depth.den))*sensors.columns[-1])
        y=np.asarray(terminal)
        with np.load(folder/'signed'/(p.stem+'.npz'),allow_pickle=False) as archive:
            loss=archive['costs']
        err=np.max(abs(np.sum(abs(y)-y*sensors.delta,axis=1)-loss))
        assert err<1.e-7,(p.stem,err)
        with target.open('xb') as output:
            np.savez(output,b=sensors.columns,gamma=sensors.delta,terminal=y,jumps=np.array(J),initial=np.array(I))
        if i%40==0 or i==len(files):print(i,p.stem,round(clock()-t,2),flush=True)
if __name__=='__main__':run()
