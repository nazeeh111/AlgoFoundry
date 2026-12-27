"""Rebuild the paper's vector figures. Run from the repository root."""
from itertools import accumulate
from pathlib import Path
import json
import os
os.environ["MPL_IGNORE_SYSTEM_FONTS"]="1"
import matplotlib
matplotlib.use("pdf")
from matplotlib import pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

root=Path("paper/rice")
ink="#142c3c"
blue="#155c88"
green="#006962"
orange="#a14313"
grey="#50616d"
light="#d1dbe1"
plt.rcParams.update({"font.size":9,"font.sans-serif":["DejaVu Sans"],
    "pdf.fonttype":42,"mathtext.fontset":"dejavusans","axes.linewidth":.65,
    "axes.edgecolor":"#9dabb4","legend.frameon":False,"text.color":ink,
    "axes.spines.top":False,"axes.spines.right":False,"xtick.color":grey,
    "ytick.color":grey,"axes.labelcolor":ink,"xtick.major.width":.6,
    "ytick.major.width":.6,"axes.axisbelow":True,"axes.titlecolor":ink})


def get(file):
    return json.loads((Path("results/rice")/(file+".json")).read_bytes())


def save(fig,name):
    fig.savefig(root/(name+".pdf"),bbox_inches="tight",pad_inches=.045,
                metadata={"Creator":"Matplotlib","CreationDate":None,"ModDate":None})
    plt.close(fig)


def profiles():
    book=get("states")
    timing=get("clock")
    n=book["samples"]
    x=range(n)
    I,J=(book[k]["layers"][:-1] for k in ("index","joint"))
    Z=list(accumulate(timing["new"]))
    assert J==timing["widths"] and max(J)==3988872 and max(Z)==4320575
    fig,ax=plt.subplots(figsize=(6.22,2.78))
    ax.grid(axis="y",color=light,linewidth=.6)
    ax.set(xlim=(-.3,64.6),ylim=(0,4.92),xlabel="Samples already received",
           ylabel="Millions of state IDs",xticks=[0,8,16,24,32,40,48,56,63],yticks=[0,1,2,3,4])
    ax.axhline(2**22/1e6,color=grey,ls=(0,(2,2)),lw=.9)
    ax.annotate("22-bit capacity",xy=(.6,2**22/1e6),xytext=(0,4),textcoords="offset points",color=grey)
    ax.fill_between(x,[v/1e6 for v in J],[v/1e6 for v in Z],color="#f6e7da")
    for vec,c,style in ((Z,orange,"-"),(J,blue,"-"),(I,green,(0,(3,1.8)))):
        ax.plot(x,[v/1e6 for v in vec],color=c,ls=style,lw=1.65)
    ax.scatter(32,max(J)/1e6,color=blue,s=28,edgecolor="white",lw=.6,zorder=6)
    ax.annotate("Zero unchanged",xy=(56,Z[56]/1e6),xytext=(41.4,4.63),
        color=orange,arrowprops=dict(arrowstyle="-",color=orange,lw=.9))
    ax.annotate("Parameter and cost",xy=(47,J[47]/1e6),xytext=(30,2.32),
        color=blue,arrowprops=dict(arrowstyle="-",color=blue,lw=.8))
    ax.annotate("Parameter only",xy=(53,I[53]/1e6),xytext=(41.2,1.22),
        color=green,arrowprops=dict(arrowstyle="-",color=green,lw=.8))
    save(fig,"widths")


def boundaries():
    d=get("clock")
    Y=list(accumulate(d["new"]))
    x=list(range(30,45))
    a=[Y[s-1] for s in x]
    b=[d["widths"][s]+Y[-1]-Y[s] for s in x]
    assert list(map(max,a,b))==d["one_reset"][29:44]
    cap=d["cap"]
    assert [s for s,p,q in zip(x,a,b) if max(p,q)<=cap]==list(range(34,40))
    fig,ax=plt.subplots(figsize=(6.15,2.84))
    ax.set(xlim=(29.8,44.2),ylim=(3.744,4.382),xticks=x,yticks=[3.8,3.9,4.0,4.1,4.2,4.3],
           xlabel="Position of the one permitted refresh",ylabel="Millions of state IDs")
    ax.axvspan(33.5,39.5,color="#e4f3ed")
    ax.grid(axis="y",color=light,lw=.55)
    ax.axhline(cap/1e6,color=ink,lw=1,ls=(0,(3,2)))
    ax.text(30.13,cap/1e6+.022,"22-bit limit",color=ink,bbox=dict(facecolor="white",edgecolor="none",pad=.2))
    for values,c,marker in ((a,blue,"o"),(b,orange,"s")):
        ax.plot(x,[v/1e6 for v in values],color=c,lw=1.6,marker=marker,markersize=4.8,
                markerfacecolor="white",markeredgewidth=1.1)
    ax.text(30.15,4.017,"First phase",color=blue)
    ax.text(40.37,4.061,"Second phase",color=orange)
    ax.text(36.5,4.315,"Feasible at 34–39",color=green,ha="center",weight="bold",fontsize=8.7)
    ax.scatter(36,a[6]/1e6,s=37,facecolor=blue,edgecolor="white",zorder=7,lw=.8)
    ax.annotate("Best at 36",xy=(36,a[6]/1e6),xytext=(34.1,3.83),color=ink,
                arrowprops=dict(arrowstyle="->",color=ink,lw=.85,shrinkB=4))
    save(fig,"refresh")


def labels():
    fig,ax=plt.subplots(figsize=(6.18,2.18))
    ax.axis("off")
    ax.set_xlim(-2.6,9)
    ax.set_ylim(-.65,3.32)
    def pad(x,y,w,h):
        ax.add_patch(FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle="round,pad=0.02,rounding_size=.16",
                     linewidth=.8,edgecolor="#a0adba",facecolor="#f6f8fa",zorder=0))
    def arc(x,y,X,Y):
        ax.add_patch(FancyArrowPatch((x,y),(X,Y),arrowstyle="-|>",mutation_scale=8,
                                   color=grey,shrinkA=9,shrinkB=9,lw=.85))
    def point(x,y,v,color=blue):
        ax.scatter(x,y,s=128,facecolor=color,edgecolor="none",zorder=3)
        ax.text(x,y-.01,v,ha="center",va="center",fontsize=8,color="white",weight="bold")
    # n=3, b=2, index only. E=(R0 clipped), t=0,1,2.
    # t=1 has 0,1,2. t=2 floor 1 has 1,2,3,4.
    for j,v in enumerate(("Empty","One symbol","Two symbols")):
        ax.text(-2.5,2.24-1.08*j,v,ha="left",va="center",fontsize=9.2)
    for x,y,w in [(0,2.24,.8),(0,1.16,.8),(1.26,1.16,.8),(3.12,1.16,.8),
                  (.63,.08,2.08),(3.12,.08,.8),(4.98,.08,.8),(6.84,.08,.8)]:
        pad(x,y,w,.78)
    for x,y,X,Y in [(0,2.24,0,1.16),(0,1.16,0,.08),(1.26,1.16,1.26,.08),(3.12,1.16,3.12,.08)]:
        arc(x,y,X,Y)
    for x,y,c in [(0,2.24,"A"),(0,1.16,"A"),(1.26,1.16,"B"),(3.12,1.16,"C"),
                  (0,.08,"A"),(1.26,.08,"B"),(3.12,.08,"C"),(4.98,.08,"D"),(6.84,.08,"E")]:
        point(x,y,c,orange if c in ("D","E") else blue)
    for x,y,s in [(.63,.08,"1"),(3.12,.08,"2"),(4.98,.08,"3"),(6.84,.08,"4")]:
        ax.text(x,y-.61,s,ha="center",va="center",fontsize=8,color=grey)
    ax.text(5.38,2.28,"A zero keeps the same label.",fontsize=8.7,ha="center",color=blue)
    ax.text(6.18,1.15,"Two new labels",color=orange,fontsize=8.7,ha="center")
    ax.text(-2.5,-.53,"Clipped value",color=grey,fontsize=8,va="center")
    save(fig,"labels")


def trade():
    d=get("mixed")
    data=d["median_ns"]["pm25"]
    methods=[("all","16 counters",64,0,grey),("clip","Saturating",16,0,grey),
             ("word","One word",8,1032,blue),("half","Paired",4,662,blue),
             ("tile23","23 bits",23/8,262288,green),("mixed23","23 bits",23/8,98200,orange),
             ("tile24","24 bits",3,22248,green),("mixed24","24 bits",3,11856,orange),
             ("id","Ranked",22/8,545220,grey)]
    fig,(a,b)=plt.subplots(1,2,figsize=(6.22,2.86),gridspec_kw=dict(width_ratios=(1.08,1),wspace=.4))
    a.set_title("A   Join and answer",loc="left",weight="bold",fontsize=9.4,pad=9)
    b.set_title("B   Three-byte implementations",loc="left",weight="bold",fontsize=9.4,pad=9)
    a.set_xscale("log",base=2)
    a.set_yscale("log")
    a.set_xticks([3,4,8,16,32,64],labels=[3,4,8,16,32,64])
    a.set_yticks([5,10,20,50,100,500,1000],labels=[5,10,20,50,100,500,"1k"])
    a.minorticks_off()
    a.set(xlim=(2.15,84),ylim=(3.3,1800),xlabel="Retained bytes per fragment",ylabel="CPU ns per block")
    b.set_xscale("log",base=2)
    b.set_xticks([12,24,48,96,192],labels=[12,24,48,96,192])
    b.set(xlim=(7.2,352),ylim=(13,37),xlabel="Shared table size (KiB)",ylabel="CPU ns per block")
    for ax in (a,b):ax.grid(axis="y",color=light,lw=.6)
    for key,label,size,tab,c in methods:
        y=data["join-"+key]
        a.scatter(size,y,s=22,color=c,marker="s" if c==orange else "o",zorder=3,edgecolor="white",lw=.4)
        if size>3 or key=="id":
            params={"word":(2,5),"all":(-52,-6),"clip":(-11,6),"id":(6,-2),"half":(6,12)}
            a.annotate(label,(size,y),xytext=params[key],textcoords="offset points",fontsize=7.6,color=ink)
        elif key=="tile23":
            a.annotate("Four layouts",(size,26),xytext=(7.3,99),fontsize=7.6,ha="center",
                       arrowprops=dict(arrowstyle="-",color=ink,lw=.65))
    for j,idx in enumerate(("23","24")):
        rows=[(s/1024,data["join-"+k],c) for k,l,w,s,c in methods if k.endswith(idx)]
        b.plot([u for u,v,c in rows],[v for u,v,c in rows],color=light,lw=1.2)
        for x,y,c in rows:
            b.scatter(x,y,s=31,marker="s" if c==orange else "o",color=c,zorder=3)
            b.annotate(idx+" bits",(x,y),xytext=(-24 if x>200 else -8,6),textcoords="offset points",fontsize=8,color=c)
    b.text(35,34,"Mixed radices",color=orange,fontsize=8.2)
    b.text(15,14.3,"Powers of two",color=green,fontsize=8.2)
    save(fig,"trade")


if __name__=="__main__":
    profiles()
    labels()
    boundaries()
    trade()
