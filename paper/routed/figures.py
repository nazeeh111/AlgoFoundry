"""Vector figures generated from the two recorded fits, graph and interventions."""
from collections import Counter
from pathlib import Path
import csv
import json
import os
import sys

os.environ["MPL_IGNORE_SYSTEM_FONTS"]="1"
import matplotlib
matplotlib.use("pdf")
from matplotlib import pyplot as plt
from matplotlib.patches import FancyBboxPatch,Rectangle

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
from verification.routed import archive,universe,errors,ranks
from bench.routed_train import pool

TEAL="#007566"
RUST="#a53c1f"
NAVY="#163343"
BLUE="#315e98"
MUTED="#466073"
LINE="#c3d2d4"
GREY="#ecf1f1"
PALE="#cedde9"
plt.rcParams.update({"pdf.fonttype":42,"font.family":"DejaVu Sans","font.size":9,
    "text.color":NAVY,"axes.labelcolor":NAVY,"axes.titlecolor":NAVY,
    "axes.spines.right":False,"axes.spines.top":False,"axes.edgecolor":MUTED,
    "axes.linewidth":.65,"xtick.color":MUTED,"ytick.color":MUTED,
    "legend.frameon":False,"legend.fontsize":8,"legend.handlelength":2,
    "ytick.labelsize":8,"xtick.labelsize":8,"axes.axisbelow":True,
    "axes.titleweight":"bold","axes.titlesize":10,"axes.unicode_minus":True})


def save(fig,name):
    fig.savefig(HERE/(name+".pdf"),pad_inches=.055,bbox_inches="tight",
                metadata={"CreationDate":None,"ModDate":None,"Creator":"Matplotlib"})
    plt.close(fig)


def frame(ax,title,grid="y"):
    ax.set_title(title,loc="left",pad=10)
    ax.tick_params(length=2.5)
    ax.grid(axis=grid,color=LINE,linewidth=.42)


def opening(data):
    fig,(a,b)=plt.subplots(1,2,figsize=(6.4,1.93),gridspec_kw=dict(wspace=.40,width_ratios=[1.32,1]))
    a.set_title("A   Two readings, one comparison",loc="left",pad=10)
    a.set(xlim=(0,12),ylim=(0,6))
    a.axis("off")
    for label,y,txt,mask in [("Signed sum",4.9,"3 − 1 − 1 = 1",148),("Step 58",2.8,"−5 + 1 + 2 = −2",212)]:
        a.text(0,y,label,size=8.6,color=MUTED,va="center")
        a.text(4.35,y,txt,size=9,weight="bold",va="center")
        a.text(11.96,y,str(mask),color=BLUE,ha="right",va="center",size=8.4)
        a.plot([0,12],[y-.87,y-.87],color=LINE,lw=.55)
    for i,(name,on) in enumerate(zip(("Quiet","A","B","AB","C"),(0,0,1,0,1))):
        x=.05+2.40*i
        a.add_patch(FancyBboxPatch((x,.08),2.10,1.26,boxstyle="round,pad=.04,rounding_size=.07",
                                  facecolor=TEAL if on else GREY,edgecolor="none"))
        a.text(x+1.05,.72,name,size=8.4,ha="center",va="center",weight="bold" if on else "normal",
               color="white" if on else MUTED)
    b.set_title("B   The ranking flips",loc="left",pad=10)
    b.spines["bottom"].set_visible(False)
    b.spines["left"].set_visible(False)
    b.set(xlim=(-.5,1.55),ylim=(-6.5,-3.55))
    for m,label,color,sty in [(1,"Quiet",RUST,"--"),(20,"Signal",TEAL,"-")]:
        v=[sum(w for j,w in enumerate(data["policies"][k]["weights"]) if (m>>j)&1)
           for k in ("no_replay","final")]
        b.plot([0,1],v,color=color,lw=2,ls=sty,marker="o",ms=5.5,solid_capstyle="round")
        b.text(-.10,v[0],label,ha="right",va="center",color=color,size=8.5)
        b.text(1.10,v[1],label,ha="left",va="center",color=color,size=8.5)
    b.set_xticks([0,1],["Omit","Replay"])
    b.set_yticks([-6,-5,-4])
    b.tick_params(length=0)
    for y in (-6,-5,-4):
        b.plot([0,1],[y,y],color=LINE,lw=.55,zorder=0)
    save(fig,"lesson")


def landscape(data):
    pairs=universe()
    full=set(pool(sum(data["blocks"],[])))
    omitted=set(tuple(x) for x in errors(data["policies"]["no_replay"]["weights"],pairs))
    symbols=sorted({m for e in pairs for m in e})
    idx={v:i for i,v in enumerate(symbols)}
    fig,(a,b)=plt.subplots(1,2,figsize=(6.45,2.71),gridspec_kw={"wspace":.50,"width_ratios":[1.17,1]})
    a.set_title("A   Possible comparisons",loc="left",pad=10)
    for label,items,c,s,mark in [("Other",pairs,PALE,7,"s"),("Observed",full,BLUE,8,"s"),
                                 ("Missed without replay",omitted,RUST,26,"o")]:
        a.scatter([idx[y] for x,y in sorted(items)],[idx[x] for x,y in sorted(items)],color=c,
                  marker=mark,s=s,edgecolors="none",label=label)
    a.set(xlim=(-1,51),ylim=(-1,51),xlabel="Rival signature",ylabel="Winning signature")
    a.set_xticks([idx[v] for v in (1,65,132,240)],[1,65,132,240])
    a.set_yticks([idx[v] for v in (1,65,148,212,240)],[1,65,148,212,240])
    a.tick_params(length=2)
    a.legend(loc="upper left",bbox_to_anchor=(-.2,-.26),ncol=3,columnspacing=.8,
             handlelength=1,handletextpad=.4,markerscale=1.2,borderaxespad=0)
    frame(b,"B   How many tests suffice?")
    masks=[(i.bit_count(),ranks(i,pairs)) for i in range(256)]
    tally=Counter((k,max(v.values())+1) for k,v in masks if v)
    xx=list(range(4,9))
    for lev,color in [(6,BLUE),(5,TEAL)]:
        amounts=[tally[k,lev] for k in xx]
        base=[0 if lev==6 else tally[k,6] for k in xx]
        b.bar(xx,amounts,width=.59,bottom=base,color=color,label=str(lev)+" levels")
        for x,val,z in zip(xx,amounts,base):
            if val:b.text(x,z+val/2,str(val),color="white",ha="center",va="center",weight="bold",size=8)
    b.text(4,.3,"0",ha="center",color=MUTED,size=8)
    b.set(xlim=(3.5,8.5),ylim=(0,16.3),xlabel="Fixed tests",ylabel="Feasible subsets")
    b.set_xticks(xx);b.set_yticks([0,4,8,12,16])
    b.legend(loc="upper right",borderaxespad=0,bbox_to_anchor=(1.08,-.26),ncol=2,
             handlelength=1,handletextpad=.4,columnspacing=1)
    save(fig,"coverage")


def progress(data):
    fig,(a,b)=plt.subplots(1,2,figsize=(6.4,2.05),gridspec_kw=dict(wspace=.43))
    frame(a,"A   Margin on the missing pair")
    frame(b,"B   Failed comparisons")
    pairs=universe()
    for key,col,style,title in (("final",TEAL,"-","Full replay"),("no_replay",RUST,"--","Final block only")):
        record=data["search"][key]
        weights=[record["initial"]]+[state[-1] for state in record["rounds"][-1][2]]
        gap=[w[2]+w[4]-w[0] for w in weights]
        missing=[len(errors(w,pairs)) for w in weights]
        for ax,series in ((a,gap),(b,missing)):
            ax.plot(range(len(weights)),series,ls=style,color=col,lw=1.35,label=title)
            ax.plot(len(weights)-1,series[-1],marker="o",color=col,ms=4)
    a.set(ylim=(-2.5,3.6),ylabel="Signal minus quiet")
    a.axhline(0,color=NAVY,linewidth=.7)
    a.set_yticks([-2,-1,0,1,2,3])
    a.legend(loc="lower left",bbox_to_anchor=(-.16,-.53),ncol=2)
    b.set(ylim=(-11,256),ylabel="Count out of 752")
    b.set_yticks([0,60,120,180,240])
    for ax in (a,b):
        ax.set(xlim=(0,46),xlabel="Update in the final fit")
        ax.set_xticks([0,10,20,28,36,44])
    save(fig,"updates")


def radii(data):
    fig,(a,b)=plt.subplots(1,2,figsize=(6.65,2.22),gridspec_kw=dict(wspace=.48))
    frame(a,"A   A radial rule needs a gap")
    frame(b,"B   Competing site pairs")
    def distance(x):
        return abs(x-round(x))
    xx=[v/5600 for v in range(2801)]
    target=[min(distance(x),distance(2*x)) for x in xx]
    rival=[sum(max(distance(k*x),distance(2*k*x)) for k in (4,14)) for x in xx]
    if min(y-x for x,y in zip(target,rival))< -1e-10:
        raise ArithmeticError("uncovered scale")
    a.plot(xx,rival,color=RUST,lw=1.25,label="Nuisance sum")
    a.plot(xx,target,color=TEAL,lw=1.9,label="Target")
    a.set(xlim=(0,.5),ylim=(-.025,1.04),xlabel="Scale divided by period",ylabel="Distance in turns")
    a.set_xticks([0,.125,.25,.375,.5],["0","1/8","1/4","3/8","1/2"])
    a.legend(loc="upper left",bbox_to_anchor=(-.2,-.26),ncol=2,columnspacing=.8,handletextpad=.5)
    rows=data["competing_filters"]
    p=[r[0] for r in rows]
    m=[r[1] for r in rows]
    b.plot(p,[(x-1)/3 for x in p],color=RUST,ls="--",lw=1.4,label="Sufficient count")
    b.scatter(p,m,s=13,color=BLUE,label="Rival minimum",zorder=4)
    b.axhline(2,color=TEAL,lw=1.8)
    b.text(158,11,"Chosen pair",size=8,color=TEAL)
    b.set(xlim=(31,260),ylim=(-6,268),xlabel="Prime period",ylabel="Earlier nonzero terms")
    b.set_xticks([41,97,149,199,251])
    b.set_yticks([0,60,120,180,240])
    b.legend(loc="upper left",bbox_to_anchor=(-.17,-.26),ncol=2,columnspacing=.8,
             handlelength=1.4,handletextpad=.45)
    save(fig,"limits")


def controller():
    with (ROOT/"results/response-test/comparison.csv").open() as f:
        rows={(r["stratum"],r["method"]):r for r in csv.DictReader(f)}
    methods=["initial","counts","paths","final","pooled","paths_alone","shift","neural"]
    names=["Untrained","First","Second","Final","Pooled","Paths only","Shift rule","Network"]
    labels=["Series","Nodes","Layers","Mixture"]
    fig,(a,b)=plt.subplots(1,2,figsize=(6.55,2.52),gridspec_kw=dict(wspace=.28,width_ratios=[1.35,1]))
    frame(a,"A   Excess reads after one purchase","x")
    b.set_title("B   Excess by family",loc="left",pad=10)
    for i,mode in enumerate(methods):
        r=rows["fixed",mode]
        d=int(r["after_one"])-int(r["optimum"])
        col=TEAL if mode=="final" else RUST if mode=="paths_alone" else BLUE
        a.plot([0,d],[i,i],lw=1.25,color=col)
        a.plot(d,i,"o",color=col,ms=4.5)
        a.text(d+7,i,str(d),color=col,size=8.3,va="center",weight="bold")
        for j,k in enumerate(labels):
            v=rows[k.lower()+"-fixed",mode]
            h=int(v["after_one"])-int(v["optimum"])
            b.add_patch(Rectangle((j-.49,i-.47),.98,.94,facecolor=plt.cm.Blues(min(.95,.07+.87*h/125)),edgecolor="none"))
            b.text(j,i,str(h),ha="center",va="center",size=8.6,
                   color="white" if h>78 else NAVY,weight="bold" if mode=="final" else "normal")
    a.set_yticks(list(range(8)),names)
    a.set_xlim(0,223)
    a.set_xticks([0,50,100,150,200])
    a.tick_params(axis="y",length=0)
    a.set_ylim(7.5,-.5)
    b.set_xlim(-.5,3.5)
    b.set_ylim(7.5,-.5)
    b.set_xticks(range(4),labels)
    b.set_yticks([])
    b.tick_params(length=0,labelsize=7.6,pad=5)
    for s in b.spines.values():
        s.set_visible(False)
    save(fig,"earlier")


if __name__=="__main__":
    data=archive()
    opening(data)
    landscape(data)
    progress(data)
    radii(json.loads((ROOT/"results/routed/physical.json").read_bytes()))
    controller()
