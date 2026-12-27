"""Recompute the three vector figures from the definitions in the manuscript."""
from pathlib import Path
import os
os.environ["MPL_IGNORE_SYSTEM_FONTS"]="1"
import matplotlib
matplotlib.use("pdf")
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle

out=Path(__file__).resolve().parent
ink="#102f41"
grey="#496172"
teal="#08776e"
orange="#a13a0d"
ice="#b7e2dd"
warm="#f9c78f"
line="#a2b4b9"
soft="#edf2f3"
plt.rcParams.update({"pdf.fonttype":42,"font.size":9,"font.family":"DejaVu Sans",
    "mathtext.fontset":"dejavusans","text.color":ink,"axes.titlecolor":ink,
    "xtick.color":grey,"ytick.color":grey,"axes.labelcolor":ink,
    "axes.spines.top":False,"axes.spines.right":False,
    "axes.linewidth":.6,"axes.edgecolor":line,"legend.frameon":False})


def save(fig,tag):
    fig.savefig(out/(tag+".pdf"),bbox_inches="tight",pad_inches=.04,
                metadata={"Creator":"Matplotlib","CreationDate":None,"ModDate":None})
    plt.close(fig)


def field(ax,shape,u,v):
    points={(x,y) for x,h in enumerate(shape) for y in range(h)}
    tiles={(x//u,y//v) for x,y in points}
    for x,y in points:
        ax.add_patch(Rectangle((x,y),1,1,fc=ice,ec="none"))
    for x,y in tiles:
        for i in range(u*x,(x+1)*u):
            for j in range(v*y,(y+1)*v):
                if (i,j) not in points:
                    ax.add_patch(Rectangle((i,j),1,1,fc=warm,ec=orange,hatch="///",lw=.24))
        ax.add_patch(Rectangle((x*u,y*v),u,v,fc="none",ec=ink,lw=.55))
    ax.set(xlim=(-.2,16.2),ylim=(-.2,16.2),aspect="equal")
    ax.set_axis_off()
    ax.set_title(f"{u} × {v}",fontsize=11,fontweight="bold",pad=4)
    n=len(tiles)
    ax.text(.5,-.05,f"{n} entries",ha="center",va="top",weight="bold",fontsize=10,transform=ax.transAxes)
    ax.text(.5,-.155,f"{u*v*n} slots   ·   {u*v*n-len(points)} padding",ha="center",va="top",
            color=grey,fontsize=8,transform=ax.transAxes)
    return n


def fork():
    fig,axes=plt.subplots(1,3,figsize=(6.18,2.13),gridspec_kw={"wspace":.23})
    shape=[15]+[7]*13+[5]
    assert sum(shape)==111
    assert [field(ax,shape,u,v) for ax,(u,v) in zip(axes,[(2,1),(1,2),(1,8)])]==[62,63,16]
    save(fig,"fork")


def parity():
    fig,axes=plt.subplots(1,2,figsize=(6.15,2.20),gridspec_kw={"wspace":.38})
    z=[7,5,5,2,1]
    high=[4*((h+3)//4) for h in z]
    assert high==[8,8,8,4,4]
    for idx,ax in enumerate(axes):
        ax.set_xlim(-.85,5.05)
        ax.set_ylim(-.3,8.5)
        ax.set_xticks([.45+i for i in range(5)],[str(i+1) for i in range(5)])
        ax.set_yticks([])
        ax.tick_params(axis='x',length=0,pad=0)
        ax.set_xlabel("Column",labelpad=2)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.set_title("Original heights" if not idx else "Rounded to multiples of four",pad=5,weight="bold",fontsize=9.2)
        for y in range(8):
            length=sum(h>y for h in (z if not idx else high))
            if length%2:
                ax.text(-.2,y+.5,"+",color=teal,ha="right",va="center",fontweight="bold")
            elif length:
                ax.text(-.2,y+.5,"0",color=grey,ha="right",va="center",fontsize=7)
        for x,h in enumerate(z):
            for y in range(h if not idx else high[x]):
                added=y>=h
                color=(warm if x%2 else soft) if added else (ice if x%2==0 else "#8caebc")
                ax.add_patch(Rectangle((x,y),.91,.96,fc=color,ec="white",lw=.5))
                if added and x%2:
                    ax.plot([x+.22,x+.68],[y+.24,y+.72],color=orange,lw=.85)
            ax.text(x+.45,(high[x] if idx else h)+.06,str(high[x] if idx else h),
                    ha="center",va="bottom",fontsize=8.5,color=ink,weight="bold")
        if idx:
            ax.axhline(4,color=ink,lw=.7,dashes=(2,2))
    save(fig,"parity")


def ratios():
    fig,ax=plt.subplots(figsize=(6.12,2.62))
    bits=list(range(5,22))
    def d(k):return 2**((k-1)//2)
    ax.set_yscale("log",base=2)
    ax.set_xlim(4.6,21.4)
    ax.set_ylim(1.1,2**21)
    ax.set_xticks(range(5,22,2))
    labels=list(range(1,21,3))
    ax.set_yticks([2**v for v in labels],[f"$2^{{{v}}}$" for v in labels])
    ax.grid(axis="y",lw=.55,color="#c9d7db")
    ax.set_xlabel("Slot budget in bits")
    ax.set_ylabel("Worst ratio")
    ax.plot(bits,[2**(i-1) for i in bits],c=orange,lw=1.5,label="Arbitrary support")
    ax.plot(bits,[(2**(i-1)-1)/4 for i in bits],color=orange,ls=(0,(4,2)),lw=1.2,
            label="Arbitrary, strict")
    ax.plot(bits,[d(i)/2 for i in bits],color=teal,marker="o",markersize=3.5,lw=1.5,
            label="Lower set")
    ax.plot(bits,[d(i)/2-1/(d(i)*(1 if i%2 else 4)) for i in bits],color=ink,lw=.85,ls=(0,(2,2)),
            label="Lower set, strict")
    ax.legend(loc="upper left",ncols=1,fontsize=8,borderaxespad=.4,handlelength=2.2,
              facecolor="white",framealpha=1,frameon=True,edgecolor="none")
    ax.scatter([15],[64],s=35,fc="white",ec=teal,zorder=6)
    ax.annotate("64 at 15 bits",(15,64),xytext=(15.9,9),color=teal,fontsize=8,
                arrowprops=dict(arrowstyle="-",lw=.7,color=teal))
    save(fig,"ratios")


if __name__=="__main__":
    fork()
    parity()
    ratios()
