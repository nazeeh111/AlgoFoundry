"""Regenerate the four vector figures from the checkout root."""
import json
import os
from pathlib import Path
import runpy
os.environ["MPL_IGNORE_SYSTEM_FONTS"]="1"
import matplotlib
matplotlib.use("pdf")
from matplotlib import pyplot as plt
from matplotlib import patches
import numpy as np

ink="#182733"
muted="#576979"
blue="#195c8e"
warm="#a64b26"
faint="#d6dfe6"
teal="#147268"
base=Path("paper/transition")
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


def witness():
    v=runpy.run_path("verification/contrast.py")
    links=v["A"]["topology"](2,"chain")
    profiles=[read(f"model/{name}.json")["code"] for name in ("contrast","second")]
    pos=np.asarray([[1.2,.9],[2.8,.9],[.13,1.58],[.13,.22],[3.87,1.58],[3.87,.22]])
    f,axes=plt.subplots(1,2,figsize=(6.38,2.27),gridspec_kw=dict(wspace=.19))
    for ax,mask,title in zip(axes,[6,10],["A   Both long links at one fork","B   One at each fork"]):
        ax.set_aspect("equal")
        ax.set_xlim(-.13,4.13);ax.set_ylim(-1.12,2.2);ax.axis("off")
        ax.text(2,2.01,title,ha="center",fontweight="bold")
        for j,(u,w) in enumerate(links):
            long=(mask>>j)&1
            q=5+long
            color=blue if long else "#99a7b1"
            a,b=pos[u],pos[w]
            ax.plot([a[0],b[0]],[a[1],b[1]],lw=1.7 if long else 1,color=color)
            for i in range(1,q):
                x,y=a+(b-a)*i/q
                ax.scatter(x,y,s=17 if long else 12,facecolor=color,linewidths=0,zorder=3)
        ax.scatter(pos[:2,0],pos[:2,1],s=45,facecolor=ink,zorder=5)
        ax.scatter(pos[2:,0],pos[2:,1],s=72,facecolor="white",edgecolor=ink,lw=1.3,zorder=5)
        table=v["fields"](2,links,mask)
        for r,(code,label) in enumerate(zip(profiles,["First","Second"])):
            counts=table[v["ENC"].index(tuple(code[:3]))]
            bit=v["outputs"](counts)[v["MACHINES"].index(tuple(code))%96]
            y=-.32-.48*r
            ax.text(-.06,y,label,va="center",fontsize=8.1,color=muted)
            ax.text(2.1,y,"( "+",  ".join(map(str,counts))+" )",ha="center",va="center",
                    fontsize=8.4,color=ink if r==0 else blue)
            ax.text(4.03,y,"→  "+str(bit),ha="right",va="center",color=ink if r==0 else blue)
    save(f,"witness")


def scores():
    r=read("results/second/scores.json")["by_seed"]["101"]
    colors=["#8497a5",warm,blue]
    labs=["All pairs","Same first answer","Same first histogram"]
    tests=["repeat","answer","hidden"]
    names=["Constant 0","AND","OR","Constant 1"]
    grid=[]
    for key in tests:
        x=r[key]
        scores=np.asarray(x["scores"]).reshape(2,6,4,96)
        mx=scores.max(axis=(0,3))
        expected=[1,3] if key=="hidden" else [0,1,3,5]
        if np.argwhere(mx>0).tolist()!=[[i,2] for i in expected]:
            raise ValueError("transition support differs from the independent census")
        grid.append(100*mx[[0,1,3,5],2]/x["pairs"])
    f,axes=plt.subplots(1,3,figsize=(6.18,1.51),gridspec_kw=dict(wspace=.22))
    for j,(ax,values,color,name) in enumerate(zip(axes,grid,colors,labs)):
        ax.barh(range(4),values,color=color,height=.42)
        ax.set_ylim(3.55,-.55)
        ax.set_yticks(range(4),names if j==0 else [""]*4)
        ax.tick_params(axis="y",length=0,pad=5)
        ax.spines["left"].set_color(faint)
        ax.set_xlim(0,66);ax.set_xticks([0,25,50],["0","25","50%"])
        ax.grid(axis="x",color="#e0e7ed",lw=.55)
        ax.set_title(name,fontsize=8.7,fontweight="bold",pad=7)
        for i,x in enumerate(values):
            text="0" if x==0 else f"{x:.2f}" if x<1 else f"{x:.1f}"
            ax.text(x+1.5,i,text,va="center",fontsize=7.6,color=color if x else muted)
    save(f,"dispersion")


def lake():
    item=read("results/edit-examples/21.json")
    data=item["geometry"]
    pts=np.array(data["vertices"],float)/10**data["places"]
    pts[:,0]*=np.cos(np.deg2rad(pts[:,1].mean()))
    pts-=pts.min(axis=0)
    f,(ax,bx)=plt.subplots(1,2,figsize=(6.37,2.1),gridspec_kw=dict(width_ratios=(.93,1.25),wspace=.16))
    ax.set_aspect("equal")
    ax.axis("off")
    for i,tri in enumerate(data["triangles"]):
        region=pts[tri]
        ax.add_patch(patches.Polygon(region,fc=["#d0e6f3","#eef5fa"][i%2],edgecolor=blue,lw=.85))
        x,y=region.mean(axis=0)
        sx,sy=[(-.12,-.18),(-.0,.74),(.61,.26),(2.2,.6),(1.53,.41)][i]
        ax.annotate(str(i),(x,y),xytext=(sx,sy),fontsize=8.4,va="center",ha="center",
                    arrowprops=dict(arrowstyle="-",lw=.65,color=muted))
        ax.scatter(x,y,s=5,c=ink,zorder=3)
    ax.set_xlim(-.22,2.55);ax.set_ylim(-.35,1.6)
    ax.text(1.16,1.48,"Lake Athabasca",ha="center",fontweight="bold")
    ax.text(1.16,-.34,"Five face neighborhoods",ha="center",color=muted,fontsize=8)
    bx.set_xlim(-1.58,5.1);bx.set_ylim(-.87,3.94);bx.axis("off")
    ids=[0,1,2,4,3]
    for x,i in enumerate(ids):
        bx.text(x,3.68,str(i),ha="center",va="center",fontsize=8.2,color=muted)
    bx.text(-1.55,3.68,"Blocked",fontsize=8.1,color=muted,va="center")
    bx.text(5.07,3.68,"Cost",fontsize=8.1,color=muted,ha="right",va="center")
    for i,(r,name) in enumerate(zip(item["outputs"],["None","0 + 1","1 + 2","Both"])):
        y=2.97-.96*i
        bx.text(-1.55,y,name,va="center",fontsize=8.3)
        bx.text(4.97,y,str(r["minimum"]),ha="right",va="center",fontweight="bold",
                color=warm if i==3 else ink)
        for x,(u,v) in enumerate(zip(ids,ids[1:])):
            edge=sorted([u,v])
            off=edge in r["forbidden"];hit=edge in r["matching"]
            bx.plot([x,x+1],[y,y],lw=3.15 if hit else .95,color=blue if hit else warm if off else faint,
                    ls=(0,(2,2)) if off else "-")
            if off:
                bx.scatter(x+.5,y,s=20,lw=1,marker="x",c=warm,zorder=5)
        for x,u in enumerate(ids):
            bx.scatter(x,y,s=42,edgecolor=ink,lw=1,facecolor=ink if u in r["cover"] else "white",zorder=4)
    bx.text(1.8,-.67,"Solid nodes cover every allowed link",ha="center",fontsize=7.8,color=muted)
    save(f,"lake")


def cost():
    raw=read("results/binary-time/times.json")["summary"]
    f,axes=plt.subplots(1,3,figsize=(6.40,2.34),gridspec_kw=dict(wspace=.17))
    choices=[("specialized","Two sorts",muted,"o"),("generic","One sort",blue,"s"),
             ("ordered","Ordered",teal,"^"),("incremental","Propagate",warm,"x"),("unary","Unary jumps","#6e448c","D")]
    for j,(ax,k) in enumerate(zip(axes,["path","series","binary"])):
        sizes=[2,8,32,128]
        for code,name,c,marker in choices:
            vals=[raw[k]["query"][str(n)][code]["cpu"]/1000 for n in sizes]
            ax.plot(range(4),vals,marker=marker,color=c,ms=3.8,label=name,lw=1.1,markeredgewidth=.8,
                    markerfacecolor="white" if marker!="x" else c,clip_on=False)
        ax.set_yscale("log")
        ax.set_ylim(.025,2900);ax.set_xlim(-.12,3.12);ax.set_xticks(range(4),sizes)
        ax.set_yticks([.1,1,10,100,1000],["0.1","1","10","100","1,000"] if not j else [""]*5)
        ax.minorticks_off();ax.grid(axis="y",color="#e1e7ec",lw=.6)
        ax.set_title(k.capitalize(),fontsize=8.7,fontweight="bold")
        if j==0:ax.set_ylabel("CPU µs per query",fontsize=8.5)
        if j==1:ax.set_xlabel("Edges disabled together",fontsize=8.3,labelpad=3)
    f.legend(*axes[0].get_legend_handles_labels(),loc="lower center",bbox_to_anchor=(.515,1.012),
             ncol=5,fontsize=7.65,handlelength=1.4,handletextpad=.38,columnspacing=1.4)
    save(f,"cost")


if __name__=="__main__":
    witness()
    scores()
    lake()
    cost()
