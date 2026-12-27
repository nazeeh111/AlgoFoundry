"""Render all figures as vector graphics from the unmodified release logs."""
import json
import os
from pathlib import Path
os.environ["MPL_IGNORE_SYSTEM_FONTS"]="1"
import matplotlib
matplotlib.use("pdf")
from matplotlib import pyplot as plt
import numpy as np

base=Path("paper/evidence")
ink="#172a3b"
sub="#405567"
blue="#075783"
orange="#b04516"
green="#147567"
rule="#d6dfe6"
plt.rcParams.update({"pdf.fonttype":42,"ps.fonttype":42,"font.size":9,
                    "font.sans-serif":["DejaVu Sans"],"text.color":ink,
                    "axes.labelcolor":ink,"xtick.color":sub,"ytick.color":sub,
                    "axes.edgecolor":"#aab6c0","axes.spines.right":False,
                    "axes.spines.top":False,"axes.linewidth":.7,"axes.axisbelow":True,
                    "xtick.major.width":.65,"ytick.major.width":.65,
                    "legend.frameon":False,"xtick.major.size":3,"ytick.major.size":3})


def read(path):
    return json.loads(Path(path).read_bytes())


def save(fig,name):
    fig.savefig(base/(name+".pdf"),bbox_inches="tight",pad_inches=.045,
                metadata={"Creator":"Matplotlib","CreationDate":None,"ModDate":None})
    plt.close(fig)


def curves():
    data=json.loads(Path("demo/bounds/data.js").read_text().split("=",1)[1].rstrip(";\n"))
    fig,axes=plt.subplots(1,2,figsize=(6.22,2.12),gridspec_kw={"wspace":.33})
    for i,(ax,row) in enumerate(zip(axes,data["pair"],strict=True)):
        a,b=88,105
        ys=row["limit"]
        val=row["example"]
        def curve(k,x):
            return sum(abs(int(u)+x*int(v)) for u,v in row[k])/int(row["scale"])
        for left,right in data["probes"]:
            assert abs(sum(curve("original",x)-curve("alternate",x) for x in (left,right)))<1e-8
        def y(p,x):
            t=(p-row["low"])/(row["high"]-row["low"])
            return (1-t)*curve("original",x)+t*curve("alternate",x)-ys
        for p in (row["low"],val):
            assert abs(y(p,100)-(p-ys))<1e-8
        knots=[-int(u)/int(v) for k in ("original","alternate") for u,v in row[k] if int(v)]
        locations=np.array(sorted([a,100,b,*[x for x in knots if a<x<b]]))
        ax.axhspan(-10,0,color="#eff5f8",zorder=-1)
        ax.axhline(0,color="#7e8a93",lw=.9)
        ax.axvline(1,color="#8997a4",lw=.8,ls=(0,(2,2)))
        for p,color,shape,style in ((row["low"],blue,"o","-"),(val,orange,"s","--")):
            ax.plot(locations/100,[y(p,x) for x in locations],lw=1.9,color=color,ls=style)
            ax.plot(1,p-ys,marker=shape,color=color,markersize=5)
            label=f"{p-ys:+d}" if p!=ys else "0"
            ax.annotate(label,(1,p-ys),xytext=(5,5 if p==val else -10),textcoords="offset points",
                        color=color,weight="bold",size=9)
        ax.set_xlim(a/100,b/100)
        ax.set_xticks([.90,.95,1,1.05])
        ax.set_ylim((-.36,1.65) if i else (-8.1,8.7))
        ax.set_yticks([0,.5,1,1.5] if i else [-6,-3,0,3,6])
        ax.set_xlabel("Fraction of final step")
        ax.set_title(("B    Cycle,  K = 10,006" if i else "A    Block,  K = 14,533"),
                     fontsize=9.6,weight="bold",loc="left",pad=10)
    axes[0].set_ylabel("Price above threshold")
    save(fig,"responses")


def learning():
    raw=read("results/blend-verified.json")["stages"]
    line=read("results/line-test/summary.json")["groups"]
    def queries(k):
        return sum(r["arms"][k]["queries"] for r in line.values())
    fig,axes=plt.subplots(1,2,figsize=(6.3,2.42),gridspec_kw={"wspace":.39})
    x=np.arange(1,6)
    profiles=[("One per side",orange,"s",[r["sparse"][0] for r in raw]),
              ("Mixed pair",green,"^",[r["min_pair_misses"] for r in raw]),
              ("Two per side",blue,"o",[r["sparse"][1] for r in raw])]
    for name,c,m,k in profiles:
        axes[0].plot(x,k,lw=1.7,color=c,marker=m,markersize=4.8,label=name)
    ax=axes[0]
    ax.set(xlim=(.85,5.15),ylim=(-.6,13.4),xticks=x,yticks=[0,3,6,9,12])
    ax.set_xlabel("Training stage")
    ax.set_ylabel("Unresolved source trials")
    ax.set_title("A    Cumulative history",loc="left",fontsize=9.7,weight="bold",pad=9)
    ax.grid(axis="y",color=rule,lw=.65)
    ax.legend(loc="upper left",bbox_to_anchor=(-.03,1.04),fontsize=7.8,handlelength=1.4)
    ax=axes[1]
    ax.set_title("B    External data",loc="left",fontsize=9.7,weight="bold",pad=9)
    for j in range(1,6):
        v=queries("k2-"+str(j))
        ax.bar(j,v,width=.54,color=blue)
        ax.text(j,v+.4,str(v),ha="center",va="bottom",color=blue,weight="bold",size=8)
    ax.axhline(queries("envelope"),color=orange,ls="--",lw=1.5)
    ax.text(3,10.5,"18 rules",ha="center",va="center",bbox=dict(facecolor="white",edgecolor="white",pad=1.5),
            fontsize=8,color=orange)
    ax.set(xticks=x,yticks=[0,5,10,15,20],ylim=(0,22))
    ax.set_xlabel("Training stage")
    ax.set_ylabel("Prices requested by four rules")
    ax.grid(axis="y",color=rule,lw=.65)
    save(fig,"rule-learning")


def limits():
    study=read("results/cover-packed/progress.json")
    fig,ax=plt.subplots(figsize=(5.95,2.04))
    budget=np.array([q["budget"] for q in study])
    at=np.linspace(8,max(budget),151)
    for k,c,m,formula,label,offset in (
        ("individual",orange,"s",lambda v:v*v+4*v+1,"Individual greedy",35),
        ("joint",blue,"o",lambda v:9*v-1,"Grouped, optimal",5)):
        size=np.array([q[k]["total"] for q in study])
        assert np.all(size==formula(budget))
        ax.plot(at,formula(at),color=c,lw=1.85)
        ax.plot(budget,size,ls="none",color=c,marker=m,markersize=5)
        ax.text(19,formula(19)+offset,color=c,s=label,ha="right",va="bottom",size=8.5,weight="bold")
        ax.annotate(f"{size[-1]:,}",(budget[-1],size[-1]),xytext=(5,0),textcoords="offset points",
                    color=c,va="center",ha="left",weight="bold")
    ax.set_xlabel("Maximum attempts per task")
    ax.set_ylabel("All retained labels")
    ax.set(xticks=budget,xlim=(7,budget[-1]+3.2),ylim=(0,1250),yticks=[0,300,600,900,1200])
    ax.grid(axis="y",color=rule,lw=.65)
    save(fig,"growth")


if __name__=="__main__":
    curves()
    learning()
    limits()
