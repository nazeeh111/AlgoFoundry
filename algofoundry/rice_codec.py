"""Small lossless predictive codec for arrays of nullable signed 16-bit integers.

There are 32 fully specified prediction rules. The wire format begins
with a 16-bit count, 5-bit rule, 1-bit factor and a validity map. The
first three observed symbols are literal. Subsequent signed residuals
are folded to unsigned words, in groups of at most 64. Each group uses
the least optimal 4-bit Rice parameter. All fields are MSB-first.
"""
from itertools import islice
from .rice_summary import check


# Thirty quarter-step coefficients, a third difference and a median.
LINEAR=tuple((a,b) for a in range(-4,6) for b in range(-1,2))+((8,-4),)
ORDER=tuple(range(32))
LAST=LINEAR.index((0,0))
SECOND=LINEAR.index((4,0))
THIRD=LINEAR.index((8,-4))
MEDIAN=31


def signed(x):
    return (x+32768)%65536-32768


def predict(i,a,b,c):
    """a is oldest. The non-integral forecast rounds halves upward."""
    if i==MEDIAN:
        return sorted((a,b,c))[1]
    w,v=LINEAR[i]
    return c+(w*(c-b)+v*(b-a)+2)//4


def errors(values,rule):
    for i in range(3,len(values)):
        a,b,c=values[i-3],values[i-2],values[i-1]
        difference=signed(values[i]-predict(rule,a,b,c))
        yield 2*difference if difference>=0 else -2*difference-1


def parameter(block):
    """Exact price, breaking ties toward a smaller parameter.

    Only the adjacent difference is needed. This ordinary baseline
    has random access to the residuals, with no persistent state limit.
    """
    n=len(block)
    check(1<=n<=64,"group length")
    lo,hi=0,15
    while lo<hi:
        k=(lo+hi)//2
        if sum((x+(1<<k))>>(k+1) for x in block)>n:
            lo=k+1
        else:
            hi=k
    return n*(lo+1)+sum(x>>lo for x in block),lo


def reduced(observed):
    factor=10 if all(v%10==0 for v in observed) else 1
    return factor,[v//factor for v in observed]


def frame(values,rule,*,select=parameter):
    check(1<=len(values)<=65535 and type(rule) is int and rule in ORDER,"codec header")
    readings=[x for x in values if x is not None]
    check(all(type(x) is int and -32768<=x<=32767 for x in readings),"int16 readings")
    scale,recs=reduced(readings)
    output=[f"{len(values):016b}{rule:05b}{int(scale==10)}",
            "".join("0" if x is None else "1" for x in values)]
    for u in recs[:3]:
        output.append(f"{u%65536:016b}")
    stream=errors(recs,rule)
    costs=[]
    while block:=tuple(islice(stream,64)):
        length,k=select(block)
        check(0<=k<=15 and length==len(block)*(1+k)+sum(x>>k for x in block),
              "declared price does not match residuals")
        costs.append((length,k))
        output.append(f"{k:04b}")
        for word in block:
            output.append("0"*(word>>k)+"1")
            if k:
                output.append(f"{word%(1<<k):0{k}b}")
    bits="".join(output)
    suffix=(-len(bits))%8
    return int(bits+"0"*suffix,2).to_bytes((len(bits)+7)//8,"big"),costs


def restore(packet):
    """Decode one canonical frame. Reject truncation and extra bits."""
    check(isinstance(packet,bytes) and 3<=len(packet)<250000,"packet size")
    bits="".join(f"{x:08b}" for x in packet)
    cursor=0
    def take(count):
        nonlocal cursor
        check(cursor+count<=len(bits),"truncated frame")
        pos=cursor
        cursor+=count
        return int(bits[pos:cursor],2) if count else 0
    size=take(16)
    check(size>0,"empty frame")
    rule=take(5)
    scale=10 if take(1) else 1
    mask=[take(1) for _ in range(size)]
    used=sum(mask)
    data=[signed(take(16)) for _ in range(min(used,3))]
    while len(data)<used:
        k=take(4)
        block=[]
        for _ in range(min(64,used-len(data))):
            end=bits.find("1",cursor)
            check(end>=cursor and end-cursor<=65535>>k,"invalid unary quotient")
            q=end-cursor
            cursor=end+1
            word=(q<<k)+take(k)
            e=word//2 if word%2==0 else -(word+1)//2
            data.append(signed(predict(rule,*data[-3:])+e))
            block.append(word)
        check(k==parameter(block)[1],"noncanonical rice parameter")
    check(len(bits)-cursor<8 and not bits[cursor:].strip("0"),"bad end of frame")
    check(all(-32768<=x*scale<=32767 for x in data),"scale overflow")
    check(scale==10 or any(x%10 for x in data),"noncanonical factor")
    it=iter(data)
    return tuple(next(it)*scale if present else None for present in mask),rule
