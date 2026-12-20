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
base=Path("paper/experiments")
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


def counts():
    data=read("results/radius.json")
    graphs=read("results/hosts.json")
    f,(a,b)=plt.subplots(1,2,figsize=(6.38,2.43),gridspec_kw={"wspace":.30})
    for ax in (a,b):
        ax.set_yscale("log")
        ax.set_yticks([10,100,1000],["10","100","1,000"])
        ax.minorticks_off()
        ax.grid(axis="y",color=faint,lw=.6)
        ax.set_ylim(2.8,5200)
    x=[z["m"] for z in data]
    a.plot(x,[z["answer"]["order"] for z in data],lw=1.5,marker="o",ms=3,color=blue)
    a.plot(x,[len(z["answer"]["nodes"]) for z in data],lw=1.1,ls=(0,(3,2)),
           marker="s",ms=2.6,color=warm)
    a.set_title("A    Extremal scores",loc="left",fontsize=9,pad=7,fontweight="bold")
    a.set_xticks([1,4,7,10,13,16,18])
    a.set_xlim(.5,18.6)
    a.set_xlabel("Residual dimension")
    a.text(7.6,1460,"Tree vertices",fontsize=8,color=blue)
    a.text(8.2,6.3,"Basis states",fontsize=8,color=warm)
    x=[z["stats"]["n"] for z in graphs]
    y=[z["answer"]["order"] for z in graphs]
    b.plot(x,y,lw=1.5,marker="o",ms=3.5,color=blue)
    b.plot(x,[len(z["refinement"]) for z in graphs],lw=1.1,ls=(0,(3,2)),marker="s",ms=3,color=warm)
    b.set_title("B    Simple graph pairs",loc="left",fontsize=9,pad=7,fontweight="bold")
    b.set_xticks(x)
    b.set_xlim(12,92)
    b.set_xlabel("Vertices per graph")
    b.text(30,685,"Tree vertices",fontsize=8,color=blue)
    b.text(38,5.5,"Refinement rounds",fontsize=8,color=warm)
    b.text(88,1980,f"{y[-1]:,}",ha="right",color=blue,fontsize=8)
    save(f,"orders")


def wiring():
    row=read("results/hosts.json")[1]
    assert row["m"]==2 and row["stats"]["n"]==28
    f,axes=plt.subplots(2,1,figsize=(6.42,3.22),gridspec_kw={"hspace":.10})
    sizes=[2,4,2,2,4,4,2,2,4,2]
    layers=["L","$A_1$","$B_1$","$C_1$","$D_1$","$A_2$","$B_2$","$C_2$","$D_2$","E"]
    pos=[(i,j) for i,k in enumerate(sizes) for j in ([-1.5,-.5,.5,1.5] if k==4 else [-1,1])]
    for ix,(ax,g) in enumerate(zip(axes,row["hosts"])):
        ax.axis("off")
        ax.set_xlim(-.28,9.28)
        ax.set_ylim(1.78,-2.6)
        for i,n in enumerate(layers):
            ax.text(i,-2.25,n,ha="center",va="center",fontsize=9,
                    fontweight="bold" if i in (0,9) else "normal")
        for i,ends in enumerate(g):
            for j in ends:
                if j<i:
                    continue
                highlighted=j>=26
                ax.plot(*zip(pos[i],pos[j]),lw=1.55 if highlighted else .95,
                        color=(warm if ix else blue) if highlighted else "#738797")
        for i,(x,y) in enumerate(pos):
            shade=(warm if ix else blue) if x>=8 else ink
            ax.scatter(x,y,s=27,facecolor=shade if len(g[i])==3 else "white",
                       edgecolor=shade,linewidths=1.1,zorder=4)
        ax.text(-.49,0,"1" if ix else "0",ha="right",va="center",
                fontweight="bold",fontsize=10,color=warm if ix else blue)
    save(f,"layers")


def line_tree(ax,points,edges,theta=(),centers=()):
    for u,v in edges:
        ax.plot(*zip(points[u],points[v]),color="#687f90",lw=1.45,zorder=1)
    for i,(x,y) in enumerate(points):
        c=warm if i in theta else blue if i in centers else ink
        ax.scatter(x,y,s=36 if i in centers or i in theta else 25,
                   facecolor=c if i in centers or i in theta else "white",
                   edgecolor=c,linewidths=1.15,zorder=2)


def probes():
    f,ax=plt.subplots(figsize=(6.42,2.47))
    ax.axis("off")
    ax.set_xlim(-1.62,13)
    ax.set_ylim(-.7,5.4)
    for y,name in ((4.2,"Shared"),(2.15,"Path"),(.04,"Star")):
        ax.text(-1.52,y,name,fontweight="bold",va="center")
    def shape(x,y,arms,label,kind=None):
        pos=[(x,y)]
        edges=[]
        angles={1:[0],2:[np.pi,0],3:[np.pi/2,7*np.pi/6,-np.pi/6],
                4:[np.pi/4+i*np.pi/2 for i in range(4)],
                5:[np.pi/2+i*np.pi/2.5 for i in range(5)]}
        if arms:
            for theta,n in zip(angles[len(arms)],arms):
                u=0
                for j in range(1,n+1):
                    edges.append((u,len(pos)))
                    pos.append((x+.41*j*np.cos(theta),y+.40*j*np.sin(theta)))
                    u=len(pos)-1
        if kind=="double":
            pos=[(x-.33,y),(x+.33,y),(x-.64,y+.32),(x-.64,y-.32),(x+.64,y+.32),(x+.64,y-.32)]
            edges=[(0,1),(0,2),(0,3),(1,4),(1,5)]
        middle=[u for u in range(len(pos)) if sum(u in e for e in edges)>=2]
        line_tree(ax,pos,edges,middle if kind else (),() if kind else middle)
        ax.text(x,y-.79,label,ha="center",va="center",fontsize=8.2,color=warm if kind else ink)
    for i,(arms,k) in enumerate(zip([[],[1],[1,1],[1,2],[1,1,1]],
                                    ["$P_1$","$P_2$","$P_3$","$P_4$","$S_3$"])):
        shape(.76+2.73*i,4.2,arms,k)
    for i,(arms,k) in enumerate(zip([[2,2],[1,1,2],[2,3],[1,2,2],[2,2,2]],
                                    ["$P_5$","$Y_{112}$","$P_6$","$Y_{122}$","$Y_{222}$"])):
        shape(.76+2.73*i-(.14 if i==2 else 0),2.15,arms,k,"guess" if i>=3 else None)
    for i,(arms,k) in enumerate(zip([[1]*4,[1,1,2],[1]*5,[]],
                                    ["$S_4$","$Y_{112}$","$S_5$","$D$"])):
        shape(.76+2.73*i,.04,arms,k,"double" if i==3 else None)
    ax.plot([-1.5,12.83],[3.17,3.17],color=faint,lw=.7)
    ax.plot([7.66,7.66],[-.92,2.84],color=warm,lw=.7,ls="--")
    ax.text(10.5,.02,"Inferred",ha="left",color=warm,fontsize=8.6,fontweight="bold")
    save(f,"probes")


def progress():
    f,(a,b)=plt.subplots(1,2,figsize=(6.33,2.22),gridspec_kw=dict(width_ratios=[1.2,1],wspace=.30))
    a.set_title("A    Remaining weight dimensions",fontweight="bold",loc="left",fontsize=8.6,pad=7)
    for label,style,c in [("raw","-",warm),("repeat",":",muted),("connected","-",blue)]:
        v=read("results/laws/"+label+".json")
        a.plot(range(161),[v["versions"]["0"]["remaining"]]+[k["left"] for k in v["history"]],
               linestyle=style,lw=1.55,color=c)
    a.set_ylim(-4,164);a.set_xlim(-2,162)
    a.set_yticks([0,40,80,120,160]);a.set_xticks([0,40,80,120,160])
    a.grid(axis="y",color=faint,lw=.55)
    a.set_xlabel("Profiles observed")
    a.text(62,113,"Raw",color=warm,fontsize=8)
    a.text(105,72,"Repeated",color=muted,fontsize=8)
    a.text(14,9,"Connected",color=blue,fontsize=7.9)
    b.set_title("B    Correct within eight labels",fontweight="bold",loc="left",fontsize=8.6,pad=7)
    tests=["initial","stage75","stage76","raw","aligned160","formula"]
    labels=["Initial","Fit 75","Fit 76","Raw","Aligned","Analytic"]
    cases=read("results/law-output/summary.json")["totals"]
    for j,(test,name) in enumerate(zip(tests,labels)):
        y=len(tests)-j-1
        value=sum(cases[family][test]["at_eight"] for family in
                  ("split","tangent","rotation","star-only","path-only","reversal"))
        b.barh(y,value,height=.51,color=warm if test=="raw" else blue if test=="stage76" else "#8097a7")
        b.text(-4,y,name,ha="right",va="center",fontsize=8.15)
        b.text(4+value,y,str(value),va="center",color=ink,fontsize=8.1)
    b.plot([0,0],[-.5,5.5],color=faint,lw=.7)
    b.set_xlim(-2,122);b.set_ylim(-.5,5.5);b.set_yticks([]);b.spines["left"].set_visible(False)
    b.set_xticks([0,24,48,72,96])
    b.set_xlabel("Targets identified")
    save(f,"progress")


def policy():
    data=read("results/law-output/summary.json")["policy"]
    f,ax=plt.subplots(figsize=(6.30,2.12))
    cases=["regular","scaled","signed","tangent","rotation","reversal"]
    for k,label,color,marker,offset in [
        (0,"Initial",muted,"o",-.24),(1024,"Trained",blue,"s",-.08),
        ("prior","Finite prior",warm,"D",.08),("smaller","Smaller magnitude",teal,"^",.24)]:
        vals=[np.mean([data[name][f"{seed}-{k}"] for seed in (101,211,307,401,503)])
              if type(k)==int else data[name][k] for name in cases]
        ax.scatter(np.arange(6)+offset,vals,marker=marker,color=color,s=24,label=label,zorder=4,lw=.25)
    ax.axhline(128,color=muted,lw=.7,ls="--")
    ax.grid(axis="y",color=faint,lw=.55)
    ax.set_ylim(-10,267);ax.set_yticks([0,64,128,192,256])
    ax.set_xlim(-.5,5.5)
    ax.set_xticks(range(6),["Source","Scaled","Signed","Derivative","Conjugate","Reversed"])
    ax.set_ylabel("Correct probes")
    ax.legend(loc="lower center",bbox_to_anchor=(.5,1.00),ncol=4,fontsize=8.3,handletextpad=.28,columnspacing=1.5)
    save(f,"policy")


if __name__=="__main__":
    counts()
    wiring()
    probes()
    progress()
    policy()
