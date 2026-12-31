"""One-to-one station sorting and alignment reference. Print landscape A4."""
import matplotlib
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.patches import Circle,FancyBboxPatch
from motor_cradle import FAB,STATIONS,BOLTS


def build():
    fig=plt.figure(figsize=(297/25.4,210/25.4))
    ax=fig.add_axes((0,0,1,1),xlim=(0,297),ylim=(210,0))
    ax.axis("off")
    ink="#142d3a"
    teal="#006959"
    orange="#b14400"
    gray="#4c616e"
    def text(x,y,value,size=9,c=ink,bold=False,align="left"):
        ax.text(x,y,value,fontsize=size,color=c,weight="bold" if bold else "normal",ha=align,va="center")
    def line(x,y,u,v,c=gray,w=.65):
        ax.plot([x,u],[y,v],color=c,lw=w)
    def block(x,y,w,h,fc,ec,r=1):
        ax.add_patch(FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle=f"round,pad=0,rounding_size={r}",lw=.75,ec=ec,fc=fc))
    text(12,13,"TITANBOT   /   MOTOR FIT",17,ink,True)
    text(285,13,"AH01     •     PROTOTYPE     /     A4 LANDSCAPE",9,teal,True,"right")
    text(12,24,"Sort upright from above. Mark each roof before turning the part over for assembly.",11,gray)
    line(12,30,285,30)
    X,Y=148.5,90.
    block(X,Y,264,86,"#f4f7f9","#79909d",3)
    line(X-129,Y,X+129,Y,"#96a5ad")
    text(17,39,"REAR    /    SWITCHES",9,gray,True)
    text(280,39,"GRIPPER    /    FRONT   →",9,teal,True,"right")
    text(X,39,"ROBOT LEFT",9,gray,True,"center")
    text(X,142,"ROBOT RIGHT",9,gray,True,"center")
    for tag,(sx,sy,code) in STATIONS.items():
        def x(a):return X+sx*a
        def y(a):return Y-sy*25.5-a
        block(x(69.5),y(0),30,16.8,"#ffe6c1",orange)
        block(x(68.0),y(0),47,18.6,"none","#90a0a9")
        block(x(70.75),y(0),33.5,25.6,"#deefea",teal,2)
        for a,b in BOLTS:
            block(x(a),y(b),7.8,7.8,"#ffffff",ink,1)
            ax.add_patch(Circle((x(a),y(b)),1.7,fc="none",ec=ink,lw=.8))
            line(x(a)-2.2,y(b),x(a)+2.2,y(b))
            line(x(a),y(b)-2.2,x(a),y(b)+2.2)
        # Gearbox registration peg faces chassis -Y even on the right pair.
        ax.add_patch(Circle((x(71.65),y(-10.3)),2.,fc=orange,ec="none"))
        ax.add_patch(Circle((x(60.4),y(0)),1.,fc=teal,ec="none"))
        line(x(60.4),y(-18),x(60.4),y(18),teal)
        text(x(75),y(3),tag+"   /   G"+str(code+4),10,ink,True,"center")
        text(x(75),y(-3),f"{.95+code*.025:.2f} mm",9,teal,True,"center")
        text(x(115),y(3),"Wheel",9,ink,True,"center")
        text(x(115),y(-3),"heads "+("↑" if sy>0 else "↓"),8,gray,False,"center")
    text(X,65,"Shaft centerline",9,teal,True,"center")
    text(X,72,"±60.40 from center",8,ink,False,"center")
    text(X,105,"●   Boss side",9,orange,True,"center")
    text(X,112,"Always toward robot right",8,ink,False,"center")
    for x0,title,rows in [
        (12,"01    LOCATE",["Roof down. Heads toward bench edge.","Guide the boss into its slot.","Check both screws slide freely."]),
        (106,"02    START BOTH",["Seat inboard nuts. Use a 2 mm driver.","Start both M2.5 × 30 by one turn each.","If either binds, back out and reseat."]),
        (200,"03    CLOSE",["Seat heads. Check shaft. Center shim.","Hold the four M3 nuts in their slots.","Start M3 × 8 from the keel. Fit wheels last."])]:
        text(x0,154,title,10,teal,True)
        for k,t in enumerate(rows):text(x0,162+6*k,t,9)
    line(12,182,285,182)
    text(12,192,"Print at 100% and check the scale bar. Use measured seat thicknesses. Do not drill from paper.",9,gray)
    line(235,193,285,193,ink,1)
    for m in range(6):line(235+10*m,193,235+10*m,190,ink,1)
    text(260,198,"50 mm",8,ink,True,"center")
    fig.savefig(FAB/"Motor-fit.pdf",metadata={"Title":"AH01 | Motor fit","CreationDate":None})
    plt.close(fig)
    files=[FAB/"Cradle.md",FAB/"Motor-fit.pdf",*sorted(FAB.glob("AH01-*.stl")),
           *sorted(FAB.glob("AH0?-*.step")),*sorted(FAB.glob("AH02-*.dxf"))]
    assert len(files)==14
    with ZipFile(FAB/"Motor-kit.zip","w") as out:
        for f in files:
            data=f.read_bytes()
            if f.suffix in {".md",".dxf",".step"}:
                data=data.replace(b"\r\n",b"\n")
            out.writestr(ZipInfo(f.name),data,compress_type=ZIP_DEFLATED)


if __name__=="__main__":
    build()
