"""Exact repeated empirical minimization on small batches of search schedules."""
import numpy as np
from .center_fit import CHARTS,SENSORS,Guide,constant,pair
from .two_attempts import require


class SmallFit:
    """Keep all distinct ordered proposal vectors in canonical priority order.

    Fixing the columns and cuts upfront permits reuse across label queries
    without updating any policy on the basis of unpurchased outcomes.
    """

    def __init__(self,rows):
        n=len(rows)
        require(0<n<=256,"small batch expected")
        unit=rows[0]["unit"]
        require(all(r["unit"]==unit for r in rows),"incompatible units")
        self.unit=unit
        self.index={}
        for i,r in enumerate(rows):
            for branch in r["ranges"]:
                for _,a,b in branch:
                    for j in (a,b):
                        self.index.setdefault((i,j),len(self.index))
        self.shape=len(self.index)
        choices=[]
        for k,name in enumerate(CHARTS):
            start=0
            for last in sorted({p for r in rows for p,_,_ in r["ranges"][k]}):
                tick=min(max(start,unit),last)
                choices.append((abs(tick-unit),k,tick,name))
                start=last+1
            require(start==2*unit+1,"missing action")
        seen={}
        for _,_,tick,name in sorted(choices):
            ids=tuple(tuple(self.index[i,j] for j in pair(r,(name,tick)))
                      for i,r in enumerate(rows))
            seen.setdefault(ids,(name,tick))
        self.actions=list(seen.values())
        self.first,self.second=np.ascontiguousarray(np.asarray(list(seen),dtype=np.intp).T)
        self.cuts=[]
        for s,field in enumerate(SENSORS):
            rank=sorted((r["features"][field],i) for i,r in enumerate(rows))
            for k in range(1,n):
                if rank[k-1][0]==rank[k][0]:
                    continue
                cutoff=(rank[k-1][0]+rank[k][0])//2
                self.cuts.append((abs(n-2*k),s,k,field,cutoff))
        self.cuts.sort()
        self.subset=np.array([[r["features"][field]<=cut for r in rows]
                              for _,_,_,field,cut in self.cuts],dtype=np.int16)

    def solve(self,failures):
        flag=np.zeros(self.shape,dtype=np.int16)
        for u in failures:
            flag[self.index[u]]=1
        loss=flag[self.first]*(1+flag[self.second])
        costs=loss.sum(axis=0,dtype=np.int16)
        a=int(costs.argmin())
        score=int(costs[a])
        if score and self.cuts:
            left=self.subset@loss
            right=costs-left
            v=left.min(1)+right.min(1)
            j=int(v.argmin())
            if v[j]<score:
                _,_,_,field,cut=self.cuts[j]
                return int(v[j]),Guide(field,cut,self.actions[left[j].argmin()],
                                        self.actions[right[j].argmin()],self.unit)
        return score,constant(self.actions[a],self.unit)
