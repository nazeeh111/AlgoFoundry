"""Rebuild the transfer figures from the archived experimental records."""
from pathlib import Path
import json
import os

os.environ["MPL_IGNORE_SYSTEM_FONTS"]="1"
import matplotlib
matplotlib.use("pdf")
from matplotlib import pyplot as plt

folder=Path("paper/transfer")
blue="#124e78"
orange="#a24316"
green="#006859"
line="#d7dfe4"
ink="#1a303e"
plt.rcParams.update({"pdf.fonttype":42,"font.size":9,"font.sans-serif":["DejaVu Sans"],
    "text.color":ink,"axes.labelcolor":ink,"axes.edgecolor":"#b1bcc0",
    "axes.spines.right":False,"axes.spines.top":False,"axes.linewidth":.65,
    "xtick.color":ink,"ytick.color":ink,"xtick.major.width":.6,"ytick.major.width":.6,
    "axes.axisbelow":True,"legend.frameon":False})


def get(name):
    return json.loads(Path("results",name+".json").read_bytes())


def save(fig,name):
    fig.savefig(folder/(name+".pdf"),bbox_inches="tight",pad_inches=.045,
                metadata={"Creator":"Matplotlib","CreationDate":None,"ModDate":None})
    plt.close(fig)


def switch():
    game=get("proof-game")
    enabled=[set(),{0},{52},{0,52}]
    def evaluate(terms,proofs):
        return terms["base"]-sum(n for s,n in terms["reductions"] if proofs.intersection(s))
    x,y=[[evaluate(row,s) for s in enabled] for row in game["reductions"]]
    assert x==[4666,4665,4666,4665] and y==[5696,5164,5167,4635]
    fig,(a,b)=plt.subplots(2,1,figsize=(6.08,3.78),gridspec_kw={"height_ratios":[2,1.03],"hspace":.40})
    a.set_title("A. Reads under a fixed acquisition program",loc="left",fontsize=9.3,weight="bold",pad=9)
    for j,(p,q) in enumerate(zip(x,y)):
        a.plot([j,j],[p,q],lw=2,color="#99aeb7")
        a.scatter(j,p,color=blue,s=34,edgecolors="white",linewidths=.55,zorder=4)
        a.scatter(j,q,marker="s",color=orange,s=32,edgecolors="white",linewidths=.55,zorder=4)
        a.annotate(f"{p:,}",(j,p),color=blue,ha="right",va="center",xytext=(-8,0),textcoords="offset points")
        a.annotate(f"{q:,}",(j,q),color=orange,ha="left",va="center",xytext=(8,0),textcoords="offset points")
    a.set(xlim=(-.55,3.55),ylim=(4485,5830),xticks=[],yticks=[4600,5000,5400,5800])
    a.grid(axis="y",color=line)
    a.scatter([],[],s=32,color=blue,label="Half step first (a)")
    a.scatter([],[],s=32,color=orange,marker="s",label="Wide average first (b)")
    a.legend(loc="upper right",ncol=2,fontsize=8,columnspacing=1.2,handletextpad=.2)
    b.set_title("B. Reads saved by training with the selected rules",fontsize=9.3,loc="left",weight="bold",pad=9)
    for j,(p,q) in enumerate(zip(x,y)):
        count=x[0]-min(p,q)
        col=orange if q<p else blue
        b.bar(j,count,width=.32,color=col)
        b.text(j,count+1.25,str(count),ha="center",va="bottom",color=col,weight="bold")
    b.set(xticks=range(4),xticklabels=["Neither","U alone","L alone","U and L"],
          xlim=(-.55,3.55),yticks=[0,10,20,30],ylim=(0,41))
    b.grid(axis="y",color=line)
    b.tick_params(axis='x',length=0,pad=5)
    save(fig,"switch")


def separation():
    old=get("positive-check")["field"]
    fresh=get("signed-reads/summary")["groups"]
    values=[(k.title(),q["old_worst"],q["bound"]["scaled"],q["bills"]["stage-5"],216*256)
        for k,q in [(k,old[k]) for k in ("heat","aperture")]]
    values.extend((k.title(),q["original_range"]["worst"],q["scaled"]["compulsory"],
                   q["scaled"]["full/refit"],192*256) for k,q in [(k,fresh[k]) for k in ("wave","fringe")])
    fig,a=plt.subplots(figsize=(6.08,2.95))
    a.axhline(1.5,color=line,lw=1.15)
    for r,(k,lo,hi,u,n) in enumerate(values):
        y=3-r
        assert hi>lo and u>=hi
        a.plot([lo/n,hi/n],[y,y],color="#7598a2",lw=2.3,zorder=2)
        a.plot([hi/n,u/n],[y,y],color=orange,lw=1,linestyle=":")
        a.scatter(lo/n,y,edgecolors=blue,facecolors=blue,s=28,zorder=3)
        a.vlines(hi/n,y-.16,y+.16,colors=orange,lw=2.2,zorder=3)
        a.scatter(u/n,y,marker="D",facecolors="none",edgecolors=orange,s=44,linewidths=1.1,zorder=3)
        a.text((lo+hi)/2/n,y+.105,f"+{(hi-lo)/n:.3f}",ha="center",va="bottom",color=green,
               size=8.3,weight="bold")
        a.text(1.965,y,k,ha="right",va="center",size=9,weight="medium")
    a.text(1.813,3.45,"Exploratory",ha="left",va="center",size=8.5,weight="bold",color=green)
    a.text(1.813,1.16,"Prospective",ha="left",va="center",size=8.5,weight="bold",color=green)
    a.scatter([],[],s=25,color=blue,label="Old upper bound")
    a.plot([],[],marker="|",markersize=9,markeredgewidth=2,color=orange,ls="none",label="New lower bound")
    a.scatter([],[],s=32,facecolors="none",edgecolors=orange,marker="D",label="Actual refit")
    a.legend(loc="lower center",ncol=3,bbox_to_anchor=(.5,1.005),fontsize=8.3,handletextpad=.25)
    a.set(xlim=(1.80,2.25),ylim=(-.36,3.75),xticks=[2,2.05,2.1,2.15,2.2,2.25],yticks=[],
          xlabel="Mean reads per candidate, weighted equally by task")
    a.spines["left"].set_visible(False)
    a.spines["bottom"].set_bounds(1.98,2.25)
    a.grid(axis="x",color=line,lw=.6)
    save(fig,"separation")


if __name__=="__main__":
    switch()
    separation()
