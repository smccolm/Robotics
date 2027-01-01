"""Plot envelope of all measured phases. Read directly from the run tables."""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .landing_gate import read,OUT

def plot():
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,
        "axes.spines.top":False,"axes.spines.right":False,"axes.spines.left":False,
        "axes.edgecolor":"#abb9c2","xtick.color":"#425b70","ytick.color":"#425b70"})
    fig,axes=plt.subplots(2,2,figsize=(13,8.5))
    fig.subplots_adjust(left=.075,bottom=.14,right=.958,top=.75,hspace=.54,wspace=.19)
    fig.text(.075,.935,"Compact 4195     /     Wheel trial 5     /     200 mm onto a rigid plane",color="#206459",weight="bold")
    fig.text(.075,.875,"Axle stress stays below yield. Both flanges need more support.",size=18,color="#102b42",weight="bold")
    series=[("ribbed","Linear band","#ba4a20","-"),("nonlinear","Nonlinear band","#5e4c9a","-"),
            ("open-nonlinear","Nonlinear + seat opening","#007b7e","--"),("damped-nonlinear","Nonlinear + ideal damper","#40698e",":")]
    charts=[("axle_MPa","Axle equivalent stress   /   MPa",2275,3),
            ("pressure_MPa","Bushing pressure   /   MPa",250,3),
            ("inside_MPa","Worst flange stress   /   MPa",2275,90),
            ("compression","Maximum band compression   /   %",100,90)]
    for file,label,color,style in series:
        data={}
        for r in read(file):
            if r["mode"]=="corner":
                t=float(r["tilt_deg"])
                data.setdefault(t,[]).append(r)
        for ax,(key,title,limit,extent) in zip(axes.flat,charts):
            x=sorted(k for k in data if abs(k)<=extent)
            def demand(row):
                if key=="inside_MPa":
                    return max(float(row[key]),float(row["outside_MPa"]))
                return float(row[key])*(100 if key=="compression" else 1)
            y=[max(map(demand,data[k])) for k in x]
            ax.plot(x,y,color=color,label=label,linestyle=style,lw=2)
    fine={}
    for r in read("rib-coupled"):
        if r["mode"]=="corner" and float(r["mesh_mm"])==.17 and r["nonlinear"]=="True":
            t=float(r["tilt_deg"])
            if t<=-10:
                fine[t]=max(fine.get(t,0.),float(r["inside_MPa"]))
    xs=sorted(fine)
    axes[1,0].plot(xs,[fine[t] for t in xs],linewidth=1.1,color="#5e4c9a",linestyle=":")
    axes[1,0].annotate("0.17 mm mesh",xy=(-67,fine[-67]),xytext=(-66,2880),
                 color="#5e4c9a",size=9,arrowprops=dict(arrowstyle="-",color="#5e4c9a"))
    for ax,(key,title,limit,extent) in zip(axes.flat,charts):
        ax.grid(axis="y",color="#e1e8eb")
        ax.set_axisbelow(True)
        ax.set_title(title,weight="bold",loc="left",color="#142f45",pad=12)
        ax.axhline(limit,color="#172b3c",lw=1,ls=(0,(5,4)))
        ax.text(.985,limit*1.025,f"{limit:,}",ha="right",transform=ax.get_yaxis_transform(),color="#172b3c",size=9)
        upper=limit*1.22
        if key=="inside_MPa":
            upper=max(1.37*limit,1.10*ax.get_ylim()[1])
        ax.set(ylim=(0,upper),xlim=(-extent,extent))
        ax.set_xticks(np.linspace(-extent,extent,7))
        ax.set_xlabel("Tilt from level (degrees)",labelpad=4,color="#425b70")
        ax.tick_params(length=0,pad=5)
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc="lower center",bbox_to_anchor=(.5,.804),ncol=4,frameon=False)
    fig.text(.075,.052,"One-wheel load case. Each point is the worst sampled roller phase. Negative tilt faces inboard. Dashed black lines mark comparison limits.",color="#425b70",size=9)
    fig.text(.075,.029,"The 225 N·s/m damper is hypothetical. Predictions beyond 100% compression indicate bottoming and invalidate the contact model.",color="#425b70",size=9)
    fig.savefig(OUT/"impact.png",dpi=145)

if __name__=="__main__":plot()
