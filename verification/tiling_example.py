"""Literal coordinate checks of the paper's two- and three-dimensional examples."""
from itertools import product
from math import prod


def verify(claim):
    if not claim:
        raise ValueError("example mismatch")


def count(points,shape):
    return len({tuple(x//u for x,u in zip(point,shape,strict=True)) for point in points})


def check():
    heights=[15]+[7]*13+[5]
    planar={(x,y) for x,h in enumerate(heights) for y in range(h)}
    verify(len(planar)==111)
    verify([count(planar,shape) for shape in [(2,1),(1,2),(1,8)]]==[62,63,16])
    expected=[(0,7),(0,6),(0,5),(0,4),(0,3),(1,3),(1,2),(1,1),(1,0),(2,0)]
    probe=[(a,b,count(planar,(2**a,2**b))) for a,b in expected]
    verify([h for a,b,h in probe if 2**(a+b)*h<=128]==[16,62])
    for (a,b,h),(u,v) in zip(probe,expected[1:]+[(2,-1)],strict=True):
        verify((u,v)==((a+1,b) if 2**(a+b)*h<=128 else (a,b-1)))
    triples={(x,y,z) for x,y,z in product(range(6),repeat=3) if x*x+y*y+2*z*z<=32}
    feasible={}
    for exponent in product(range(8),repeat=3):
        if sum(exponent)>7:
            continue
        shape=tuple(1<<i for i in exponent)
        h=count(triples,shape)
        if h*prod(shape)<=128:
            feasible[shape]=h
    verify(feasible=={(1,1,1):99,(2,1,1):55,(1,2,1):55,(1,1,2):54,(2,2,1):30,
                      (2,1,2):31,(1,2,2):31,(1,1,4):32})
    print("111 points, ten probes, eight feasible layouts in the separate 99-point example")


if __name__=="__main__":
    check()
