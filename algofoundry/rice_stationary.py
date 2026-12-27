"""Clock-free mergeable Rice summaries with a one-bit redundancy bound.

A fixed length n and symbol width b are public. A stored integer is the
entire state, including across joins. There is no dependency on the
number of samples in either child. Join only disjoint fragments whose
combined length is at most n. A zero costs no update. The caller controls
framing and asks for the final answer after n arrivals.
"""
from argparse import ArgumentParser
from bisect import bisect_right
from itertools import accumulate
import json
from .rice_summary import check,dimensions


def _weight(j):
    return 1 if not j else 1<<(j-1)


def _counts(n,d,save=None):
    """Sizes A_m(n) for the first d tiers. Stop once every new digit is zero."""
    row=[1]*(n+1)
    if save is not None:
        save.append(row[:])
    for j in range(min(d,n.bit_length()+1)):
        w=_weight(j)
        for x in range(w,n+1):
            row[x]+=row[x-w]
        if save is not None:
            save.append(row[:])
        yield row[-1]


def capacity(n,b,*,joint):
    """Number of IDs, including completed blocks. No dependence on log alphabet beyond saturation."""
    dimensions(n,b,0)
    d=b-1+int(joint)
    a=list(_counts(n,d))
    if not d:
        return 1
    return 1+int(not joint)+sum(v-1 for v in a)+(d-len(a))*(a[-1]-1)


class Stationary:
    """Rank by bottom shift, then by descending digit significance.

    The table is shared. A state contains only an ID. In index mode
    reserve the last ID for shift b-1. The removed high column was
    added to every lower live digit before ranking.
    """
    def __init__(self,n,b,*,joint=True):
        dimensions(n,b,0)
        self.n,self.b,self.joint=n,b,joint
        self.d=b-1+int(joint)
        self.rows=[]
        sizes=list(_counts(n,self.d,self.rows))
        if self.d:
            sizes.extend([sizes[-1]]*(self.d-len(sizes)))
            sizes.reverse()
            sizes[0]+=1
        self.offsets=list(accumulate((k-1 for k in sizes),initial=0))
        self.width=self.offsets[-1]+int(not joint)
        self.bits=(self.width-1).bit_length()
        check(self.width==capacity(n,b,joint=joint),"inconsistent state count")

    def encode(self,low,digits):
        """Convert live low-to-high column counts into one enumerative ID."""
        m=min(self.d-low,len(self.rows)-1)
        check(0<=low<self.b and len(digits)==m,"tier")
        if low==self.d:
            return self.offsets[-1]
        budget=self.n
        value=0
        for j in range(m-1,-1,-1):
            v=digits[j]
            check(type(v) is int and 0<=v<=budget//_weight(j),"digit budget")
            row=self.rows[j+1]
            after=budget-v*_weight(j)
            value+=row[budget]-row[after]
            budget=after
        check(low==0 or value>0,"empty shifted tier")
        return self.offsets[low]+value-int(low>0)

    def decode(self,key):
        check(type(key) is int and 0<=key<self.width,"state ID")
        low=bisect_right(self.offsets,key)-1
        if low==self.d:
            return low,()
        value=key-self.offsets[low]+int(low>0)
        budget=self.n
        m=min(self.d-low,len(self.rows)-1)
        digits=[0]*m
        for j in range(m-1,-1,-1):
            w=_weight(j)
            row=self.rows[j+1]
            a,z=0,budget//w+1
            while a+1<z:
                mid=(a+z)//2
                if row[budget]-row[budget-w*mid]<=value:
                    a=mid
                else:
                    z=mid
            digits[j]=a
            after=budget-a*w
            value-=row[budget]-row[after]
            budget=after
        check(value==0,"trailing rank")
        return low,tuple(digits)

    def one(self,x):
        check(type(x) is int and x>=0 and x.bit_length()<=self.b,"unsigned symbol")
        low=(x//(2*self.n+1)).bit_length()
        # At low, x >> low is at most 2*n. All higher digits
        # beyond the public table are necessarily zero.
        top=0 if self.joint else x>>(self.b-1)
        m=min(self.d-low,len(self.rows)-1)
        return self.encode(low,tuple(((x>>(i+low))&1)+top for i in range(m)))

    def join(self,left,right):
        if not left:
            return right
        if not right:
            return left
        l,a=self.decode(left)
        r,c=self.decode(right)
        k=max(l,r)
        if k==self.d:
            return self.offsets[-1]
        # The child with bottom k provides a full length template.
        a,c=a[k-l:],c[k-r:]
        if len(a)<len(c):
            a,c=c,a
        digits=list(a)
        for j,x in enumerate(c):
            digits[j]+=x
        total=sum(x<<j for j,x in enumerate(digits))
        while k<self.d and total+digits[0]>2*self.n:
            k+=1
            total=(total-digits[0])>>1
            digits=digits[1:]
            if len(digits)<min(self.d-k,len(self.rows)-1):
                digits.append(0)
        return self.encode(k,digits)

    def finish(self,key):
        k,digits=self.decode(key)
        if not self.joint:
            return k
        return k,self.n*(1+k)+sum(x<<j for j,x in enumerate(digits))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("samples",type=int)
    p.add_argument("bits",type=int)
    p.add_argument("values",nargs="*",type=int)
    args=p.parse_args()
    if args.values:
        check(len(args.values)==args.samples,"need a complete block")
    report={}
    for mode in ("index","joint"):
        length=capacity(args.samples,args.bits,joint=mode=="joint")
        report[mode]=dict(width=length,bits=(length-1).bit_length())
        if args.values:
            book=Stationary(args.samples,args.bits,joint=mode=="joint")
            key=0
            for x in args.values:
                key=book.join(key,book.one(x))
            report[mode].update(key=key,answer=book.finish(key))
    print(json.dumps(report,sort_keys=True))
