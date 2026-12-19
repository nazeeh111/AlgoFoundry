"""Generate the paper's vector figures using only released data.

Run from the repository root with matplotlib 3.11.2 and NumPy, with PYTHONPATH=.
"""
import os
from pathlib import Path
import json
import gzip
from math import cos,sin,pi
os.environ["MPL_IGNORE_SYSTEM_FONTS"]="1"
import matplotlib
matplotlib.use("pdf")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Rectangle
import numpy as np
from verification.pair import forced_values,graph,signature
from verification.structures import independent
from algofoundry.evaluation import read

plt.rcParams.update({"pdf.fonttype":42,"ps.fonttype":42,"font.size":8.6,
  "font.sans-serif":["DejaVu Sans"],"text.color":"#1c2934","axes.labelcolor":"#263642",
  "xtick.color":"#384758","ytick.color":"#384758","axes.edgecolor":"#9aa9b5",
  "axes.spines.right":False,"axes.spines.top":False,"axes.linewidth":.6,
  "xtick.major.width":.6,"ytick.major.width":.6,"axes.axisbelow":True,
  "xtick.major.size":3,"ytick.major.size":3,"legend.frameon":False,"legend.fontsize":8})
ink="#162532"
grey="#758793"
faint="#e1e8ee"
blue="#125491"
rust="#ad4827"
root=Path("results")
def load(path):
    return json.loads((root/path).read_bytes())
def finish(fig,name):
    fig.savefig("paper/"+name+".pdf",bbox_inches="tight",pad_inches=.025,
                metadata={"Creator":"Matplotlib","CreationDate":None,"ModDate":None})
    plt.close(fig)


class Drawing:
    def __init__(self):
        self.xy=[]
        self.g=[]
    def point(self,x,y,parent=None):
        i=len(self.xy)
        self.xy.append((x,y))
        self.g.append(set())
        if parent is not None:
            self.link(parent,i)
        return i
    def link(self,i,j):
        self.g[i].add(j)
        self.g[j].add(i)
    def arm(self,i,a,b,n):
        x,y=self.xy[i]
        for k in range(1,n+1):
            i=self.point(x+k*a,y+k*b,i)
        return i
    def diamond(self,i,x,y,d):
        v=self.point(x,y,i)
        u=self.point(x+d,y+.51,v)
        w=self.point(x+d,y-.51,v)
        z=self.point(x+2*d,y,w)
        self.link(z,u)
    def draw(self,ax,teacher=None,highlight=()):
        best,vals=forced_values(self.g) if teacher else independent(self.g)
        if teacher:
            def invariant(g):
                a,f=forced_values(g)
                return sorted((tuple(t),v) for t,v in zip(signature(g),f))
            assert invariant(self.g)==invariant(graph(teacher["taps"]))
        ax.add_collection(LineCollection([[self.xy[i],self.xy[j]] for i,ns in enumerate(self.g) for j in ns if i<j],
                          colors=grey,linewidths=1.2,zorder=1))
        adj=signature(self.g) if teacher else None
        for i,(x,y) in enumerate(self.xy):
            mark=(teacher and adj[i]==[2,5,162]) or i in highlight
            if mark:
                ax.scatter(x,y,s=117,facecolor="white",edgecolor=blue,linewidth=.85,zorder=2)
            ax.scatter(x,y,s=42 if teacher else 62,facecolor=(blue if mark else ink) if vals[i]==best else "white",
                       linewidth=1.2,edgecolor=blue if mark else ink,zorder=3)
        ax.axis("off")
        ax.set_aspect("equal",adjustable="datalim")
        ax.margins(.06,.11)
        return best


def teachers():
    records=load("pair/labels.json")
    f=Drawing()
    f.arm(f.point(.3,-.6),0,.6,2)
    x=f.point(2.6,0)
    y=f.arm(x,.9,0,2)
    for v,k in [(x,-1),(y,1)]:
        for dx,dy in [(.66,0),(.35,.52),(.35,-.52)]:
            f.arm(v,k*dx,dy,2)
    z=f.point(8,0)
    for i in [-1,1]:
        for j in [-1,1]:
            f.arm(z,i*.43,j*.35,3)
    h=Drawing()
    l=h.point(4.75,0)
    r=h.arm(l,1,0,2)
    h.diamond(l,3.95,-.9,-.53)
    a=h.point(3.93,.35,l)
    b=h.point(3.03,.35,a)
    c=h.point(3.03,1.12,b)
    h.link(a,h.point(3.93,1.12,c))
    h.diamond(b,1.97,.35,-.53)
    u=l
    for p in [(4.75,.65),(4.75,1.4),(4.08,1.98),(3.10,1.98)]:
        u=h.point(*p,u)
    h.diamond(u,1.97,1.98,-.53)
    for x,y in [(7.84,1.58),(8.22,.25),(7.84,-1.09)]:
        h.diamond(r,x,y,.53)
    fig,axes=plt.subplots(2,1,figsize=(6.4,4.6),gridspec_kw={"height_ratios":[1,1.59]})
    for i,(ax,task,title) in enumerate(zip(axes,[f,h],["F     Three trees   /   96 taps   /   31 choices","H     Seven squares   /   99 taps   /   35 choices"])):
        assert task.draw(ax,records[i])==18
        ax.set_title(title,loc="left",fontweight=700,fontsize=9,pad=0)
    fig.subplots_adjust(left=.02,right=.98,bottom=.02,top=.94,hspace=.19)
    finish(fig,"pair")


def limit():
    fig,(a,b)=plt.subplots(1,2,figsize=(6.45,2.15),gridspec_kw={"width_ratios":[.86,1.3]})
    h=Drawing()
    center=h.point(0,0)
    highlighted=[]
    for k in range(3):
        ang=pi/2+2*pi*k/3
        x,y=cos(ang),sin(ang)
        outer=h.arm(center,.57*x,.57*y,3)
        p=h.point(x*2.42+y*.49,y*2.42-x*.49,outer)
        q=h.point(x*2.42-y*.49,y*2.42+x*.49,outer)
        h.link(p,q)
        highlighted.extend([p,q])
    assert h.draw(a,highlight=highlighted)==7
    a.set_title("a   Anonymous obstruction",fontsize=9,loc="left",fontweight=700,pad=5)
    d=Drawing()
    for xy in [(1,0),(.5,.55),(.5,-.55),(0,0),(1.6,0),(2.2,0),(3,0),(2.2,.83),(3,.83),
               (3.6,0),(4.2,0),(4.8,0),(5.3,.55),(5.3,-.55),(5.8,0)]:
        d.point(*xy)
    d.g=graph(load("composition/teaching.json")["teachers"][2])
    assert d.draw(b,highlight=[1,2,12,13])==8
    b.set_title("b   Third teaching filter",fontsize=9,loc="left",fontweight=700,pad=5)
    b.text(.5,.10,"Two middle choices share (d, s) = (2, 5)\nbut have opposite outcomes.",ha="center",va="center",
           transform=b.transAxes,fontsize=8,color=ink)
    fig.subplots_adjust(left=.02,right=.98,bottom=.03,top=.87,wspace=.13)
    finish(fig,"limit")


def transfer():
    x=load("locked/summary.json")["primary"]["methods"]
    fig,(a,b)=plt.subplots(1,2,figsize=(6.38,2.45),gridspec_kw={"width_ratios":[1.1,1]})
    names=["start","dense","sparse","echo","repeat","shuffled"]
    for i,tag in enumerate(names):
        pts=np.array(x[tag]["per_seed_regret"])*100
        a.plot([min(pts),max(pts)],[i,i],color=grey,lw=.9)
        a.scatter(pts,i+np.linspace(-.15,.15,5),s=11,color=ink,zorder=2)
        a.scatter(x[tag]["regret"]*100,i,marker="D",s=35,color=blue,edgecolor="white",lw=.6,zorder=3)
    a.set_yticks(range(6),["Initial","Dense","Sparse","Final","Repeat","Shuffled"])
    a.set_xscale("log")
    a.set_xticks([.2,.5,1,2,5,10,30],["0.2","0.5","1","2","5","10","30"])
    a.minorticks_off()
    a.set_ylim(5.5,-.5)
    a.set_xlim(.155,46)
    a.tick_params(axis="y",length=0)
    a.grid(axis="x",lw=.7,color=faint)
    a.set_xlabel("Mean regret (%) · log scale")
    a.set_title("a   Transfer to 128 masks",fontsize=9,loc="left",fontweight=700)
    d=load("composition/teaching.json")["classes"]
    rates=[100*m["universal"]/m["perfect"] for m in d.values()]
    b.bar(range(1,6),rates,color=[blue if i<=2 else grey for i in range(1,6)],width=.59)
    for i,r in enumerate(rates,1):
        label="100" if r==100 else f"{r:.1f}"
        b.text(i,r+2.5,label,ha="center",fontsize=8)
    b.set_title("b   Universal among perfect fits",fontsize=9,loc="left",fontweight=700)
    b.set_xlabel("Integer coefficient bound")
    b.set_xticks([1,2,3,4,5])
    b.set_yticks([0,50,100],["0%","50%","100%"])
    b.set_ylim(0,118)
    b.grid(axis="y",lw=.7,color=faint)
    fig.subplots_adjust(left=.107,right=.98,bottom=.19,top=.86,wspace=.36)
    finish(fig,"transfer")


def search():
    records=[]
    for f in ["bonds","pores"]:
        cases=read(root/"locked"/(f+".jsonl.gz"))
        for row,orig in zip(read(root/"locked"/(f+"-search.jsonl.gz")),cases):
            assert row["problem"]["name"]==orig["name"]
            records.append((row,orig["optimum"]))
    fig,ax=plt.subplots(figsize=(6.35,2.28))
    for key,label,col,ls in [("final_starts","Final restarts",blue,"-"),
                   ("dense_starts","Dense restarts",ink,"--"),("frozen_starts","Local restarts",grey,":"),
                   ("adaptive","Adaptive",rust,"-."),("uct","UCT","#558e83","--")]:
        when=[]
        for row,opt in records:
            E=len(row["problem"]["edges"])
            hit=next(((t-1)/E for t,c in row["solutions"][key]["curve"] if c==opt),None)
            if hit is not None:
                when.append(hit)
        ax.step([0]+sorted(when)+[3],[0]+list(range(1,len(when)+1))+[len(when)],where="post",lw=1.5,
                color=col,ls=ls,label=label)
    ax.set_xticks([0,.5,1,1.5,2,2.5,3])
    ax.set_yticks([0,12,24,36,48])
    ax.set_xlim(0,3.02)
    ax.set_ylim(0,49)
    ax.set_xlabel("Charged states beyond the root / input entries")
    ax.set_ylabel("Optima reached")
    ax.grid(axis="y",lw=.7,color=faint)
    ax.legend(loc="center left",bbox_to_anchor=(1,.5),handlelength=2.7)
    fig.subplots_adjust(left=.115,right=.73,bottom=.22,top=.95)
    finish(fig,"search")


def coast():
    region=next(v for v in read(root/"locked/coast.jsonl.gz") if v["name"]=="japan")
    fig,(a,b)=plt.subplots(1,2,figsize=(6.45,2.55))
    active=region["selections"]["101-echo"]
    for x,y in active:
        a.add_patch(Rectangle((x,y),1,1,fc="#d6e6f5",ec="none"))
    a.add_collection(LineCollection(region["bonds"],colors="#bac5cd",linewidths=.45))
    used=[]
    for x,y in active:
        p=[(x,y),(x+1,y+1)] if (x+y)%2==region["source"] else [(x+1,y),(x,y+1)]
        used.append(p)
    a.add_collection(LineCollection(used,colors=blue,linewidths=1.05))
    a.set_aspect("equal")
    a.set_xlim(-.5,27.5);a.set_ylim(19.5,-.5)
    a.axis("off")
    a.set_title("a   Japan window · 180 reuses",fontsize=9,fontweight=700,loc="left")
    c=load("bench/summary.json")["data"]
    order=sorted(c,key=lambda k:c[k]["sum32"]["echo"]["cpu_speedup"])
    for i,k in enumerate(order):
        su,top=(c[k][q]["echo"]["cpu_speedup"] for q in ("sum32","top8"))
        b.plot([su,top],[i,i],lw=.8,color=grey)
        b.scatter(su,i,c=ink,s=18)
        b.scatter(top,i,c=blue,marker="D",s=18)
    b.axvline(1,color=rust,ls="--",lw=.8)
    b.set_yticks(range(9),[s.title() for s in order],fontsize=8)
    b.tick_params(axis="y",length=0)
    b.set_xlim(.46,1.42)
    b.set_xticks([.5,.75,1,1.25],["0.5","0.75","1","1.25"])
    b.set_xlabel("CPU time ratio, direct / learned")
    b.set_title("b   Same plan, different kernels",fontsize=9,fontweight=700,loc="left")
    fig.subplots_adjust(left=.018,right=.985,top=.85,bottom=.19,wspace=.46)
    finish(fig,"coast")


if __name__=="__main__":
    teachers()
    limit()
    transfer()
    search()
    coast()
