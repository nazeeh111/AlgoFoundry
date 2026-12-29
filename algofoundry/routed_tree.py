"""Compile a score table into adaptive membership tests over its declared domain."""
from functools import lru_cache
from algofoundry.routed import require


def compile_tree(levels,mask):
    """Minimize worst query depth for a fixed table, breaking ties by total nodes."""
    require(type(mask) is int and 0<=mask<256 and levels and
            all(type(x) is int and x&mask==x and type(y) is int for x,y in levels.items()),
            "invalid score table")

    @lru_cache(None)
    def visit(subset,budget):
        values={levels[x] for x in subset}
        if len(values)==1:
            return 0,values.pop()
        if budget==0 or len(values)>2**budget:
            return None
        options=[]
        for bit in range(8):
            if not mask>>bit&1:
                continue
            no=tuple(x for x in subset if not x>>bit&1)
            yes=tuple(x for x in subset if x>>bit&1)
            if no and yes:
                left=visit(no,budget-1)
                right=visit(yes,budget-1)
                if left and right:
                    options.append((1+left[0]+right[0],[bit,left[1],right[1]]))
        return min(options,key=lambda t:(t[0],t[1][0]),default=None)
    for depth in range(mask.bit_count()+1):
        result=visit(tuple(sorted(levels)),depth)
        if result is not None:
            return depth,*result
    raise ValueError("indistinguishable scores")


def execute(tree,query):
    """Apply the tree to one symbol. A query tests one subset membership."""
    while type(tree) is list:
        bit,low,high=tree
        tree=high if query(bit) else low
    require(type(tree) is int,"invalid terminal")
    return tree
