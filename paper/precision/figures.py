"""Regenerate the vector figures from the checkout root."""
import json
import os
from pathlib import Path
os.environ["MPL_IGNORE_SYSTEM_FONTS"]="1"
import matplotlib
matplotlib.use("pdf")
from matplotlib import pyplot as plt
import numpy as np

ink="#182733"
muted="#576979"
blue="#195c8e"
warm="#a64b26"
faint="#d6dfe6"
teal="#147268"
base=Path("paper/precision")
plt.rcParams.update({"pdf.fonttype":42,"ps.fonttype":42,"font.size":8.7,
                     "font.sans-serif":["DejaVu Sans"],"text.color":ink,
                     "axes.labelcolor":ink,"xtick.color":muted,"ytick.color":muted,
                     "axes.edgecolor":"#a6b1bc","axes.spines.right":False,
                     "axes.spines.top":False,"axes.linewidth":.7,"axes.axisbelow":True,
                     "xtick.major.width":.6,"ytick.major.width":.6,
                     "legend.frameon":False,"xtick.major.size":3,"ytick.major.size":3})


def read(path):
    return json.loads(Path(path).read_bytes())


def save(f,name):
    f.savefig(base/(name+".pdf"),bbox_inches="tight",pad_inches=.035,
              metadata={"Creator":"Matplotlib","CreationDate":None,"ModDate":None})
    plt.close(f)


data=read("results/missing-verified.json")
window=read("results/window-verified.json")
ordering=read("results/round-report.json")
marginal=read("results/marginal-report.json")
envelope=read("results/envelope-report.json")


def pair(title1,title2,height=2.22,space=.31,ratio=(1,1)):
    f,(a,b)=plt.subplots(1,2,figsize=(6.34,height),gridspec_kw={"wspace":space,"width_ratios":ratio})
    for ax,title in zip([a,b],(title1,title2)):
        ax.set_title(title,loc="left",fontsize=9,pad=8,fontweight="bold")
        ax.grid(axis="y",color=faint,lw=.6)
        ax.tick_params(labelsize=8.1)
    return f,a,b


def jumps():
    f,a,b=pair("A    One missing site","B    The same dip at larger scales",ratio=(1.18,1))
    xs=np.arange(1525,1550)
    ys=[data["widths"][str(v)]["bits"] for v in xs]
    a.plot(xs,ys,color=blue,lw=1.03,marker="o",ms=2.8)
    a.scatter([1537],[20],color=warm,zorder=5,s=24)
    a.text(1537.9,20.06,"20 bits",color=warm,va="center",fontsize=8)
    a.set_xticks([1525,1531,1537,1543,1549])
    a.set_xlabel("Number of observations")
    a.set_ylabel("Minimum fractional bits")
    a.set_ylim(19,28.3)
    a.set_yticks([20,22,24,26,27])
    triples=window["triples"]
    x=[v["r"] for v in triples]
    for j,col,mark in ((0,blue,"s"),(1,warm,"o")):
        y=[v["actual"][j] for v in triples]
        b.plot(x,y,lw=1.3,marker=mark,color=col,ms=3.8)
    b.text(9.0,41,"Neighbors",color=blue,fontsize=8.5)
    b.text(15.1,25,"Center",color=warm,fontsize=8.5)
    b.set_xticks([8,10,12,14,16,19])
    b.set_yticks([18,26,34,42,50])
    b.set_xlabel("Exponent  r")
    b.set_ylim(15,52)
    b.set_ylabel("Minimum fractional bits")
    save(f,"jumps")


def cumulative():
    f,a,b=pair("A    Distribution of the required gain","B    Largest error at sampled depths",space=.32,ratio=(1.14,1))
    t=data["critical_approx"]
    x=np.linspace(-5.5,3.5,241)
    c=4*t*2**x
    y=np.clip(c**.4,1,2)
    f0=(y-1)+(2/3)*c*(y**(-1.5)-2**(-1.5))
    a.plot(x,f0,lw=1.4,color=ink,label="Limit")
    for lower,color,marker in ((64,warm,"s"),(1024,teal,"o")):
        rows=data["cumulative"][str(lower)]
        a.plot([np.log2(z["normalized"]) for z in rows],[z["fraction"] for z in rows],
               lw=0,marker=marker,color=color,ms=4,mfc="white" if lower==64 else color,
               label="X = %d"%lower)
    a.set_xlim(x[0],x[-1])
    a.set_ylim(-.035,1.05)
    a.set_yticks([0,.25,.5,.75,1])
    a.set_xticks([-5,-3,-1,1,3])
    a.set_xlabel(r"Relative depth  $a-\frac{5}{2}\log_2 X$")
    a.set_ylabel("Share feasible")
    a.legend(loc="upper left",fontsize=7.5,handlelength=1.5,borderpad=0,labelspacing=.25)
    base=sorted(map(int,data["cumulative"]))
    error=[max(abs(r["fraction"]-r["limit"]) for r in data["cumulative"][str(x)]) for x in base]
    b.bar(range(len(base)),error,color=blue,width=.66)
    b.text(6,error[-1]+.008,f"{error[-1]:.3f}",ha="center",color=blue,fontsize=7.8)
    b.set_xticks(range(len(base)),[str(x) if i%2==0 else "" for i,x in enumerate(base)])
    b.set_xlabel("Band start  X")
    b.set_yticks([0,.05,.10,.15,.20,.25,.30])
    b.set_ylabel("Absolute difference")
    save(f,"cumulative")


def arithmetic():
    f,a,b=pair("A    Same solve, two median routines","B    Revisiting the 74 upper bounds",space=.36,ratio=(1.13,1))
    a.set_yscale("log")
    a.set_xscale("log",base=2)
    a.set_yticks([3,10,30,100,300,1000],["3","10","30","100","300","1,000"])
    a.minorticks_off()
    for method,col,mark in (("rank",teal,"o"),("sort",warm,"s")):
        points=[(int(k),v[method]["cpu"]*1000) for k,v in data["timing"].items() if method in v]
        x,y=zip(*sorted(points))
        a.plot(x,y,lw=1.2,color=col,marker=mark,ms=3.5)
    a.set_xticks([20,68,260,1028,4100],["20","68","260","1,028","4,100"])
    a.set_xlabel("Number of observations")
    a.set_ylabel("Median process time (ms)")
    a.text(67,117,"Sort",color=warm)
    a.text(590,6.3,"Rank",color=teal)
    y=np.bincount([r["upper"]-r["bits"] for r in window["additional"]])
    b.bar(range(len(y)),y,color=[muted]+[blue]*(len(y)-1),width=.72)
    for i,v in enumerate(y):
        if v:
            b.text(i,v+.7,str(v),ha="center",fontsize=8,color=ink)
    b.set_xticks(range(len(y)))
    b.set_ylim(0,29)
    b.set_xlabel("Bits saved upon exact resolution")
    b.set_ylabel("Number of widths")
    save(f,"arithmetic")


def mixture():
    f,axes=plt.subplots(2,2,figsize=(6.34,3.88),gridspec_kw={"hspace":.56,"wspace":.19})
    for i,(key,title) in enumerate([("change","A    Exterior change"),("missing","B    Missing value"),
                                     ("cycle","C    Cyclic drift"),("surface","D    Polynomial surface")]):
        ax=axes.flat[i]
        old=i<2
        record=ordering["single"][key] if old else marginal["panels"][key]
        Y=np.asarray(record["curves"]["learn"] if old else record["curve"])
        method="penalty" if old else "ridge-0.01"
        base=record["scores"][method]
        x=np.arange(4)
        for j in range(1,5):
            ax.plot(x,Y[:,j],lw=.92,color="#a1b2bd",marker=".",ms=3)
        ax.axhline(base,ls=(0,(4,2.4)),color=warm,lw=1.15,zorder=2.7)
        ax.plot(x,Y[:,0],lw=1.55,color=blue,marker="o",ms=3.9,zorder=3)
        ax.set_xticks(x,["0","96","192","288"])
        ax.set_ylim((20,79) if old else (40,82))
        ax.set_yticks([25,40,55,70] if old else [45,55,65,75])
        ax.grid(axis="y",color=faint,lw=.6)
        ax.set_title(title,loc="left",fontsize=9.1,pad=6,fontweight="bold")
        ax.tick_params(labelsize=8.1)
        if i%2==0:
            ax.set_ylabel("Hits out of "+("105" if old else "90"))
        if i>1:
            ax.set_xlabel("Weight updates")
        ax.set_xlim(-.16,3.28)
    save(f,"mixture")


def guarantees():
    f,a,b=pair("A    Excess in a sufficient depth","B    Cost of planning",space=.36)
    sizes=[4,5,6,7,8]
    for k,col,marker in (("ordinary",warm,"^"),("savings",blue,"o"),("optimal",teal,"s")):
        v=[envelope[str(s)] for s in sizes]
        y=[(r["methods"][k]["bits"]-r["minimum"])/r["count"] for r in v]
        a.plot(sizes,y,lw=1.2,color=col,ms=3.6,marker=marker)
    for i,(col,title) in enumerate(((warm,"Direct"),(blue,"Greedy"),(teal,"Optimal"))):
        a.plot([],[],color=col,lw=1.5,label=title)
    a.legend(fontsize=7.6,loc="upper left",labelspacing=.25,handlelength=1.4)
    a.set_ylabel("Mean bits above minimum")
    a.set_ylim(0,7.1)
    b.set_yscale("log")
    for k,col,marker in (("savings",blue,"o"),("optimal",teal,"s")):
        z=[1000*envelope[str(s)]["timing"][k]["median_cpu"] for s in sizes]
        b.plot(sizes,z,color=col,lw=1.3,ms=3.5,marker=marker)
    b.set_yticks([.5,1,2,5,10,25,50,100],["0.5","1","2","5","10","25","50","100"])
    b.minorticks_off()
    b.set_ylabel("Median process time (ms)")
    for ax in (a,b):
        ax.set_xlabel("Free coordinates")
        ax.set_xticks(sizes)
        ax.set_xlim(3.82,8.18)
    save(f,"guarantees")


def shift():
    signed=read("results/sensitivity-verified.json")
    f,a,b=pair("A    Dependence on the phase sign","B    Resolution of near-critical widths",space=.34)
    roots=sorted(map(int,signed["profiles"]))
    mids=[sum(signed["profiles"][str(r)]["scaled"])/(2*10**12) for r in roots]
    limit=sum(signed["constants"]["limit"])/(2*10**12)
    a.plot(roots,mids,color=blue,lw=1.18,marker="o",ms=3.9)
    a.axhline(limit,color=warm,ls=(0,(4,2)),lw=1.2)
    a.text(40,limit+.002,"Limit",fontsize=8.1,color=warm)
    a.set_xlabel("Exponent  r")
    a.set_xticks([12,20,32,40,48,56])
    a.set_ylabel("Scaled cost difference")
    a.set_ylim(min(.284,min(mids)-.0015),max(limit+.006,max(mids)+.002))
    result=read("results/compressed-verified.json")["results"]
    roots=list(range(24,65,8))
    for i,marker,col,title in ((2,"^",ink,"+1"),(1,"s",warm,"0"),(0,"o",teal,"−1")):
        rows=[result[f"critical-{r}-{i}"] for r in roots]
        valid=[q.get("p32",q["p16"])[1] for q in rows]
        b.plot(roots,[np.nan if v is None else v-2*r for v,r in zip(valid,roots)],
               color=col,lw=1.05,ls=(0,(4,2)) if i==1 else "-",marker=marker,ms=4.2 if i==1 else 4.7,
               mfc="white" if i!=1 else col,label=title)
    b.set_xticks(roots)
    b.set_xlabel("Exponent  r")
    b.set_ylabel("Bits above  2r")
    b.legend(fontsize=7.4,loc="upper left",labelspacing=.2,handlelength=1.4,ncol=3,columnspacing=.75)
    b.set_ylim(-2,41)
    save(f,"shift")


if __name__=="__main__":
    jumps()
    cumulative()
    arithmetic()
    mixture()
    guarantees()
    if (Path("results/sensitivity-verified.json").exists()
            and Path("results/compressed-verified.json").exists()):
        shift()
