"""Additional vector figures. Render from the project root with PYTHONPATH=."""
from fractions import Fraction
from figures import plt, np, finish, load, blue, rust, grey, ink, faint
from matplotlib.patches import Circle


def selectors():
    pool=load("selector-test/structured-chain.json")[0]["instances"]
    yes=next(x for x in pool if x["success"])
    no=next(x for x in pool if not x["success"])
    assert yes["vote_sha256"]==no["vote_sha256"]
    fig,ax=plt.subplots(figsize=(6.65,1.63))
    ax.set_axis_off()
    n=yes["spec"]["n"]
    for row,ex in enumerate([no,yes]):
        y=1-row
        bad={v for v,w,z in ex["spec"]["links"] if z%2==0}
        good=set(range(n))-bad
        ax.plot([0,n-1],[y,y],color="#b6c1ca",lw=1,zorder=1)
        for u in sorted(bad):
            ax.scatter(u,y,s=40,color="white",edgecolor=grey,lw=1,zorder=3)
            ax.plot([u-.061*n/12,u+.061*n/12],[y-.058,y+.058],color=grey,lw=.85,zorder=4)
        runs=[]
        for v in sorted(good):
            if not runs or runs[-1][-1]+1!=v:
                runs.append([])
            runs[-1].append(v)
        leftover=[]
        for comp in runs:
            if len(comp)%2:
                leftover.append(comp[-1])
            for a,b in zip(comp[::2],comp[1::2]):
                ax.plot([a,b],[y,y],lw=3.0,color=blue,zorder=2)
        for u in sorted(good):
            color=rust if u in leftover else blue
            ax.scatter(u,y,s=56,color=color,marker="D" if u in leftover else "o",edgecolor="white",lw=.5,zorder=4)
        ax.text(-.24,y+.26,("a    Perfect matching" if not row else "b    Two unmatched junctions"),fontsize=9,weight="bold",ha="left",va="bottom")
        ax.text(n-.75,y+.26,str(ex["remaining"])+" surviving programs",ha="right",va="bottom",fontsize=9,color=ink)
    ax.set_xlim(-.32,n-.66)
    ax.set_ylim(-.27,1.6)
    fig.subplots_adjust(left=0,right=1,bottom=0,top=1)
    finish(fig,"queries")


def acquisition():
    scores=load("selector-test/summary.json")["groups"]
    names=["After two lessons","Disagreement","Odd-link count","After three lessons","Exact matching"]
    keys=["learn-2-101","disagreement","odd_count","learn-3-101","matching"]
    fig,axes=plt.subplots(ncols=2,figsize=(6.7,1.86))
    for col,(ax,tag,title) in enumerate(zip(axes,["structured","random"],["a   Matched structure","b   Permuted lengths"])):
        ax.set_title(title,loc="left",fontsize=9.3,weight="bold",pad=9)
        for j,key in enumerate(keys):
            rate=float(Fraction(scores[tag][key]))
            color=blue if j==3 else ink if j==4 else grey
            ax.barh(4-j,1,.48,color="#eaf0f3")
            ax.barh(4-j,rate,.48,color=color)
            ax.text(1.05,4-j,format(rate*100,".3g")+"%",fontsize=8.3,ha="left",va="center")
        ax.set_yticks(range(4,-1,-1),names if not col else [""]*5)
        ax.tick_params(axis="y",length=0)
        ax.set_xticks([0,.5,1],["0","50%","100%"])
        ax.set_xlim(0,1.31)
        ax.set_ylim(-.52,4.52)
        ax.spines.left.set_visible(False)
        ax.spines.bottom.set_visible(False)
        ax.tick_params(axis="x",length=0,labelsize=8)
    fig.subplots_adjust(left=.24,right=.99,bottom=.15,top=.81,wspace=.15)
    finish(fig,"acquisition")


def teachers():
    fig,ax=plt.subplots(figsize=(6.62,2.24))
    ax.set_aspect("equal")
    ax.set_axis_off()
    def edge(a,b):
        ax.plot([a[0],b[0]],[a[1],b[1]],color=ink,lw=1.05,zorder=1)
    def dot(point,label="",color=ink,dy=.17):
        x,y=point
        ax.scatter(x,y,s=46 if label else 21,c=color,lw=0,zorder=4)
        if label:
            ax.text(x,y+dy,label,ha="center",va="bottom" if dy>0 else "top",fontsize=8.5,color=color,weight="bold")
    def loop(start,end,n,side):
        end=np.array(end)
        edge(start,end)
        for j in range(1,n):
            dot(start+(end-start)*(j/n))
        dot(end,color=blue)
        center=end+np.array([.36*side,0])
        ax.add_patch(Circle(center,.36,fill=False,edgecolor=blue,lw=1.3,zorder=2))
        ax.text(*center,"L",ha="center",va="center",weight="bold",color=blue,fontsize=8)
    def cycle(pts):
        for a,b in zip(pts,pts[1:]+pts[:1]):
            edge(a,b)
    def hexagon(a,direction):
        pts=[a]+[a+np.array([direction*dx,dy]) for dx,dy in [(.48,.28),(1,.28),(1.48,0),(1,-.28),(.48,-.28)]]
        cycle(pts)
        for j in [1,2,4,5]:
            dot(pts[j])
        return pts[3]
    x,v,z,y=map(np.array,[(3.0,2.72),(2.54,1.84),(3.0,.96),(3.74,1.84)])
    cycle([x,v,z,y])
    for point,label in [(x,"x"),(v,"v"),(z,"z"),(y,"y")]:
        if label=="v":
            dot(point)
            ax.text(point[0]-.16,point[1],label,ha="right",va="center",fontsize=8.5,weight="bold")
        else:
            dot(point,label,dy=-.18 if label=="z" else .18)
    p=hexagon(x,-1)
    q=hexagon(z,-1)
    h=np.array([4.8,1.84])
    edge(y,h)
    dot(h,"h")
    w=hexagon(h,1)
    dot(w,"w")
    u=p+np.array([-.65,0])
    b=u+np.array([0,-.65])
    c=p+np.array([0,-.65])
    cycle([p,u,b,c])
    dot(b); dot(c); dot(u,"u"); dot(p,"p"); dot(q,"q")
    loop(u,(-.28,2.72),3,-1)
    loop(q,(-.28,.96),4,-1)
    loop(w,(7.4,1.84),4,1)
    loop(h,(5.35,.57),3,1)
    ax.plot([8.55,8.55],[.24,3.17],color=faint,lw=1)
    r,t,o,d=map(np.array,[(10.38,2.3),(9.58,2.3),(9.58,1.42),(10.38,1.42)])
    cycle([r,t,o,d])
    dot(r,"x"); dot(d,"z",dy=-.16); dot(o);dot(t)
    loop(r,(11.95,2.96),3,1)
    loop(d,(11.95,.76),4,1)
    ax.text(-1,3.6,"a    Four terminal cycles",fontsize=9.5,weight="bold")
    ax.text(8.95,3.6,"b    Two terminal cycles",fontsize=9.5,weight="bold")
    ax.set_xlim(-1.15,12.95)
    ax.set_ylim(.05,3.95)
    fig.subplots_adjust(left=.01,right=.99,bottom=0,top=1)
    finish(fig,"horizon")


if __name__=="__main__":
    selectors()
    teachers()
    acquisition()
