"""Reconstruct the incidence problem and independent-set objective from scratch."""
from collections import defaultdict
from itertools import combinations, product
from functools import lru_cache
from heapq import heapify, heappop, heappush
import json
from pathlib import Path
from .forest import require


def graph_of_squares(matrix):
    by_row=defaultdict(set)
    for r,c,*p in matrix:
        require(p==[0,0,0],"nonzero shift")
        require(c not in by_row[r],"repeated input")
        by_row[r].add(c)
    squares=[]
    for r,s in combinations(sorted(by_row),2):
        for i,j in combinations(sorted(by_row[r]&by_row[s]),2):
            squares.append(frozenset(product([r,s],[i,j])))
    adj=[set() for _ in squares]
    for i,j in combinations(range(len(squares)),2):
        overlap=squares[i]&squares[j]
        require(len(overlap)<=1,"not linear")
        if overlap:
            adj[i].add(j)
            adj[j].add(i)
    return squares,adj


def independent(adj):
    """Compute all forced values by include/exclude on vertex bitsets."""
    masks=[sum(1<<x for x in ns) for ns in adj]
    @lru_cache(None)
    def visit(live):
        if not live:
            return 0
        # Split disconnected subproblems first.
        seen=todo=live&-live
        while todo:
            u=todo&-todo
            todo-=u
            add=masks[u.bit_length()-1]&live&~seen
            todo|=add
            seen|=add
        if seen!=live:
            return visit(seen)+visit(live^seen)
        i=max((i for i in range(len(adj)) if live>>i&1),key=lambda i:(masks[i]&live).bit_count())
        rem=live^(1<<i)
        return max(visit(rem),1+visit(rem&~masks[i]))
    full=(1<<len(adj))-1
    return visit(full),[1+visit(full&~(m|(1<<i))) for i,m in enumerate(masks)]


def decode(tree):
    """Parse a cycle-block description. Also compute cycle memberships."""
    adj=[]
    cycles=[]
    def node():
        adj.append(set())
        return len(adj)-1
    def link(x,y):
        require(x!=y and x not in adj[y],"bad edge")
        adj[x].add(y)
        adj[y].add(x)
    def grow(u,branches):
        for seq in branches:
            require(len(seq)>0,"empty block")
            path=[u]
            for entry in seq:
                v=node()
                link(path[-1],v)
                path.append(v)
                grow(v,entry)
            if len(path)>2:
                link(u,path[-1])
                cycles.append(path)
    grow(node(),tree)
    require(max(map(len,adj))<=4,"too many ports")
    return adj,cycles


def labels(adj,cycles,feature=None):
    degree=list(map(len,adj))
    marked=set()
    if feature:
        mode,kinds,want=feature
        for cycle in cycles:
            k=sum(degree[i] in kinds for i in cycle)
            hit=dict(cycle=1,parity=k%2,count=min(k,2))[mode]
            if hit==want:
                marked.update(i for i in cycle if degree[i]==2)
    return [(int(i in marked),tuple(sorted(degree[j] for j in ns))) for i,ns in enumerate(adj)]


def check_deadlock(record):
    core={(b,tuple(sig)) for (b,sig),_ in record["core"]}
    require(core and len(core)==len(record["core"]),"missing obstruction")
    for (b,s),tree in record["core"]:
        adj,cycles=decode(tree)
        lab=labels(adj,cycles,record["feature"])
        require(lab[0]==(b,tuple(s)) and set(lab)<=core,"not a closed obstruction")
        best,forced=independent(adj)
        require(forced[0]<best,"proposed root is safe")
    return len(core)


def tree_criterion(scores):
    """Closed-form characterization independent of the minimax production system."""
    for k in (2,3,4):
        rivals=[scores[s] for s in scores if len(s)==k or (len(s)>=2 and 1 not in s)]
        if max(rivals)>=scores[(k,)]:
            return False
    return True


def small_trees(n):
    for word in product(range(n),repeat=n-2):
        degrees=[1]*n
        for i in word:
            degrees[i]+=1
        if max(degrees)>4:
            continue
        adj=[set() for _ in range(n)]
        leaves=[i for i in range(n) if degrees[i]==1]
        heapify(leaves)
        for i in word:
            j=heappop(leaves)
            adj[i].add(j)
            adj[j].add(i)
            degrees[i]-=1
            if degrees[i]==1:
                heappush(leaves,i)
        u,v=leaves
        adj[u].add(v)
        adj[v].add(u)
        yield adj


def verify_forest_corpus(root):
    from .forest import table,check
    proof_count=0
    failures=0
    for path in sorted(root.rglob("*.proof.json")):
        t=table(path.with_name(path.name.replace(".proof.json",".table.json")))
        rec=json.loads(path.read_text())
        check(t,rec)
        require(tree_criterion(t)==rec["safe"],"closed form and dynamic program differ")
        if not rec["safe"] and "matrix" in rec:
            squares,g=graph_of_squares(rec["matrix"])
            require(len(squares)==len(rec["parents"]),"unexpected square")
            opt,constrained=independent(g)
            sig=[t[s] for _,s in labels(g,[])]
            require(sig[0]==max(sig) and constrained[0]<opt,"not a first-step obstruction")
            require(opt==rec["optimal_size"],"optimum mismatch")
            failures+=1
        proof_count+=1
    return proof_count,failures


if __name__=="__main__":
    print(verify_forest_corpus(Path("results/forest")))
