"""Find the site of a marked event A when B and C are routed independently.

Bit 0 of a source subset denotes A. Bits 1 and 2 denote B and C. A
codebook maps each subset to all symbols it can emit at one site. Symbols
are hashable. An empty site has a single possible symbol. Each of the
three events goes to exactly one site and emissions at different sites
are independent conditional on the routing.
"""
from dataclasses import dataclass
from itertools import product

SUBSETS = ("empty","A","B","AB","C","AC","BC","ABC")


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def additive(letters,modulus=None):
    """Construct the full codebook for an additive instrument, for certification."""
    require(len(letters)==3 and all(letters),"three nonempty value sets")
    require(modulus is None or type(modulus) is int and modulus>=2,"invalid period")
    require(all(type(x) is int for a in letters for x in a),"noninteger alphabet")
    table=[]
    for mask in range(8):
        values = {sum(v) for v in product(*(A for i,A in enumerate(letters) if mask & (1<<i)))}
        table.append(frozenset(values if modulus is None else {x%modulus for x in values}))
    return tuple(table)


def validate(table):
    require(len(table)==8 and all(isinstance(v,(set,frozenset)) and v for v in table)
            and len(table[0])==1,"expected eight alphabets and one quiet symbol")


def signatures(table):
    """For each symbol, one bit per source subset capable of emitting it."""
    validate(table)
    out={}
    for i,letters in enumerate(table):
        for x in letters:
            out[x]=out.get(x,0)|(1<<i)
    return out


def features(signature):
    return tuple((signature>>i)&1 for i in range(8))


def weights(policy):
    require(type(policy) is dict and set(policy)=={"subsets","weights","mask"}
            and policy["subsets"]==list(SUBSETS),"wrong feature order")
    w,mask=policy["weights"],policy["mask"]
    require(type(mask) is int and 0<=mask<256 and type(w) is list and len(w)==8
            and all(type(v) is int and (v==0 or mask>>j&1) for j,v in enumerate(w)),
            "invalid coefficients")
    return tuple(w)


@dataclass(frozen=True)
class Decoder:
    table: dict

    def select(self,signals):
        """One pass through the readings. The input must be a legal observation."""
        best=None
        answer=None
        count=0
        for i,x in enumerate(signals):
            value=self.table.get(x,0)
            if best is None or value>best:
                best,answer=value,i
            elif value==best:
                answer=None
            count+=1
        require(count>=3 and answer is not None,"need at least three sites and a unique winner")
        return answer


def build(policy,read):
    """Compile a score from a callback supplying only the selected alphabets.

    This is for certified weights and a decodable instrument. Use checked
    when the application has a complete codebook and needs a certificate.
    """
    scores={}
    for i,c in enumerate(weights(policy)):
        if c:
            letters=read(i)
            require(isinstance(letters,(set,frozenset)) and letters,"expected a nonempty set")
            for x in letters:
                scores[x]=scores.get(x,0)+c
    return Decoder(scores)


def checked(policy,table):
    """Certify strict selection on all legal observations at any number of sites >= 3."""
    validate(table)
    program=build(policy,table.__getitem__)
    ranges=[]
    for values in table:
        scores=[program.table.get(x,0) for x in values]
        ranges.append((min(scores),max(scores)))
    for i in (1,3,5,7):
        for j in (0,2,4,6):
            if i&j==0:
                require(ranges[i][0]>ranges[j][1],("failed comparison",SUBSETS[i],SUBSETS[j]))
    return program


def conflict(table):
    """Return two incompatible three-site explanations of one observation, or None."""
    validate(table)
    def example(left,right):
        symbols=tuple(next(iter(table[i]&table[j])) for i,j in zip(left,right,strict=True))
        return left,right,symbols
    for i in (1,3,5,7):
        for j in (0,2,4,6):
            if not i&j and table[i]&table[j]:
                rest=7-i-j
                return example((i,j,rest),(j,i,rest))
    if table[2]&table[3] and table[4]&table[5]:
        return example((3,4,0),(2,5,0))
    return None
