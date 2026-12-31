"""One-to-one station sorting and alignment reference. Print landscape A4."""
import matplotlib
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.patches import Circle,FancyBboxPatch,Rectangle
from matplotlib.backends.backend_pdf import PdfPages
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
        (12,"01    LOCATE",["Roof down. Heads toward bench edge.","Center the boss in the slot. Leave nuts out.","Pass both M2.5 × 30 screws by hand."]),
        (106,"02    START BOTH",["Pull both back 4 mm to clear the nuts.","Seat one nut. Start one turn. Repeat.","Use a 2 mm driver. Stop if either binds."]),
        (200,"03    CLOSE",["Seat heads. Check shaft. Load M3 nuts.","Center the shim. Start all four M3 × 8.","Tighten in a cross. Fit the wheel last."])]:
        text(x0,154,title,10,teal,True)
        for k,t in enumerate(rows):text(x0,162+6*k,t,9)
    line(12,182,285,182)
    text(12,192,"Print at 100% and check the scale bar. Use measured seat thicknesses. Do not drill from paper.",9,gray)
    line(235,193,285,193,ink,1)
    for m in range(6):line(235+10*m,193,235+10*m,190,ink,1)
    text(260,198,"50 mm",8,ink,True,"center")
    with PdfPages(FAB/"Motor-fit.pdf",metadata={"Title":"AH01 | Motor fit","CreationDate":None}) as pdf:
        pdf.savefig(fig)
        ax.clear()
        ax.set(xlim=(0,297),ylim=(210,0))
        ax.axis("off")
        text(12,13,"TITANBOT   /   STARTING THE SCREWS",17,ink,True)
        text(285,13,"AH01     •     ENLARGED SECTIONS     /     mm",9,teal,True,"right")
        text(12,24,"Keep the roof flat. Start nearest the roof. Repeat each step at the other bore before moving on.",11,gray)
        line(12,30,285,30)
        # A local axial section through the upper bore. Show thread envelopes
        # and call out the under-head distance at each stop in the animation.
        for k,(gap,title,detail,action) in enumerate([
            (0,"01    Pass both by hand","Nuts out   /   Tips visible","Stop if either screw needs force or shifts the case."),
            (4,"02    Clear both pockets","4 mm under head   /   1 mm to seat","Check the tips sit inside the holes. Keep the screws in."),
            (2.55,"03    Start one turn each","2.55 mm under head   /   0.45 mm advance","Withdraw the pilot after one turn. Repeat with tool inverted."),
            (0,"04    Bring heads to contact","1 mm beyond nut   /   Nominal fit","Check for binding, free shaft rotation and case distortion.")
        ]):
            left=12+140*(k%2)
            top=40+74*(k//2)
            x0,y=left+59,top+30
            scale=2.94
            def rect(a,b,h,t,fill,edge=ink):
                ax.add_patch(Rectangle((x0+scale*a,y+scale*h),scale*(b-a),scale*(t-h),
                                       facecolor=fill,edgecolor=edge,lw=.55))
            text(left,top,title,12,teal,True)
            text(left+4,top+11,"INBOARD",8,gray,True)
            text(x0,top+11,"GEARBOX",8,gray,True,"center")
            text(left+126,top+11,"WHEEL SIDE",8,gray,True,"right")
            for s in (-1,1):
                def wall(a,b,r,fill,extent=4.7):
                    rect(a,b,*sorted([s*r,s*extent]),fill)
                wall(-9.3,9.3,1.5,"#ffe6c1")
                wall(9.45,14.65,1.4,"#b5c7ce")
                wall(-12.35,-9.45,1.4,"#b5c7ce")
                wall(-14.65,-12.35,2.62,"#b5c7ce")
                if k>=2:
                    wall(-14.35,-12.35,1.25,"#28ae9b",2.5)
            rect(-15.35+gap,14.65+gap,-1.25,1.25,ink)
            rect(14.65+gap,17.15+gap,-2.25,2.25,ink)
            rect(16.05+gap,17.15+gap,-1,1,"#ffffff")
            if gap:
                for u in (14.65,14.65+gap):
                    line(x0+scale*u,y+2,x0+scale*u,y+15,orange)
                line(x0+scale*14.65,y+12,x0+scale*(14.65+gap),y+12,orange,1.5)
            text(left,top+51,detail,10,orange,True)
            text(left,top+58,action,9,gray)
        line(12,182,285,182)
        text(12,190,"M2.5 × 30    /    2 mm hex driver    /    Green shows the nut. Threads are simplified. Check actual parts before tightening.",10,ink,True)
        text(12,198,"If a screw catches, withdraw both. Keep the roof flat. Center the boss in its slot, sight both holes and retry by hand. Never force it.",10,gray)
        pdf.savefig(fig)
        ax.clear()
        ax.set(xlim=(0,297),ylim=(210,0))
        ax.axis("off")
        text(12,13,"TITANBOT   /   HOLD THE NUT SQUARE",17,ink,True)
        text(285,13,"AH05     •     OPTIONAL BENCH TOOL     /     mm",9,teal,True,"right")
        text(12,24,"Use the same flat bench for the inverted roof and the holder. Keep the wheel off. Disconnect the pack.",11,gray)
        line(12,30,285,30)
        for j,(x,title,info) in enumerate([(12,"01    Pilot low","Start nearest the roof."),(152,"02    Pilot high","Flip the tool for the other nut.")]):
            text(x,40,title,12,teal,True)
            text(x,48,info,10,gray)
            y=111
            base=x+71
            h=26.2 if j else 8.6
            center=y-1.55*h
            # Side elevation. Pin enlarged for clarity. Measure before loading.
            line(x,y,x+131,y,ink,1.1)
            block(base+14,y-27,28,54,"#d7f1ec",teal,3)
            block(base+14,y-27,18,44,"#ffffff",teal,2)
            for off in (-3,3):
                ax.add_patch(Circle((base+25.5,y-27+off),1.2,ec=teal,fc="white"))
            block(base-6,center,12,8,"#d7f1ec",teal,.4)
            block(base-13.5,center,3,3,teal,teal,.1)
            line(x+20,center-1.5,base-13.5,center-1.5,orange)
            ax.annotate("",xy=(x+29,center-1.5),xytext=(x+29,y),
                        arrowprops=dict(arrowstyle="<->",color=orange,shrinkA=0,shrinkB=0))
            text(x+20,center-5,"Top of bare pilot",9,orange,True)
            text(x+33,(center-1.5+y)/2,"Height",9,orange,True)
            text(x,119,"G2    FL + RR    /    2 holes",9,ink,True)
            text(x+128,119,f"{h+.975:.3f} mm",10,teal,True,"right")
            text(x,127,"G6    FR + RL    /    6 holes",9,ink,True)
            text(x+128,127,f"{h-.1+.975:.3f} mm",10,teal,True,"right")
        line(12,134,285,134)
        text(12,143,"Before use",11,teal,True)
        text(151,143,"For each nut",11,teal,True)
        for x,lines in [(12,[
                "Print one blank per grade. Cure fully. Keep both soles flat.",
                "Finish each sole to the height above, measured from bench",
                "to top of the Ø1.82 pin. Target ±0.02 after finishing.",
                "Reject a damaged pin, a rocking tool or a nut that catches.",
                "If you cannot verify the fit, use a removable tape tab."]),
                (151,[
                "Keep both screws through the motor, 4 mm under head.",
                "Place a nut on the pin with a flat down. Slide it into its seat.",
                "Start one easy turn with a 2 mm hex driver. Stop at resistance.",
                "Slide the holder out before any further turns. Repeat.",
                "Check both nuts before bringing the heads into contact."])]:
            for k,s in enumerate(lines):text(x,151+6*k,s,9)
        line(12,182,285,182)
        text(12,191,"The holder supports the nut during thread start. Leaving the pilot in can break it inside the nut.",10,orange,True)
        text(12,199,"Illustrations are schematic. Confirm the actual nut, cured print and height match on a spare motor before repeating the build.",9,gray)
        pdf.savefig(fig)
        ax.clear()
        ax.set(xlim=(0,297),ylim=(210,0))
        ax.axis("off")
        text(12,13,"TITANBOT   /   MOTOR TRAY CARDS",17,ink,True)
        text(285,13,"AH01     •     DRIVER VIEW     /     SCHEMATIC",9,teal,True,"right")
        text(12,23,"Cut along the borders. Keep one card with each dry parts tray. Match the printed grade before fitting the motor.",10,gray)
        for tag,(sx,sy,code) in STATIONS.items():
            # Looking from the wheel toward the nuts with roof on bench.
            # Flipping the opposite face reverses the apparent shaft side.
            sign=sx*sy
            left=12 if sx<0 else 151
            top=30 if sy>0 else 116
            grade=code+4
            name=("Front" if sx>0 else "Rear")+(" left" if sy>0 else " right")
            block(left+67,top+41,134,82,"#ffffff",gray)
            text(left+6,top+9,tag+"    "+name,15,ink,True)
            text(left+128,top+9,f"G{grade}   /   {.95+code*.025:.2f} mm shim",11,teal,True,"right")
            line(left+6,top+15,left+128,top+15)
            text(left+6,top+21,"Roof down. Socket heads toward you. Leave the wheel off.",9,gray)
            x,y=left+67,top+42
            # Two screws in the upright cheek, shaft and terminal end.
            block(x-sign*5,y,47,23,"#fbe6bd",orange)
            block(x+sign*30,y,25,19,"#e1e8eb",gray)
            block(x,y,14,28,"#c6e4de",teal)
            block(x-sign*8,y+13,37,4,"#c6e4de",teal)
            ax.add_patch(Circle((x-20.6*sign,y),4.3,fc="#ffffff",ec=ink))
            ax.add_patch(Circle((x-20.6*sign,y),2.1,fc=ink,ec=ink))
            for step in (1,2):
                yy=y+(8.8 if step==1 else -8.8)
                ax.add_patch(Circle((x,yy),3.25,fc=ink,ec=ink))
                text(x,yy,str(step),9,"#ffffff",True,"center")
            for offset in (-4,4):
                line(x+sign*42.5,y+offset,x+sign*46,y+offset,orange,1.4)
            text(x-sign*45,y,"SHAFT",9,ink,True,"center")
            text(x+sign*54,y,"LEADS",8,gray,True,"center")
            line(left+6,y+15.2,left+128,y+15.2)
            where="far side, by nuts" if sy>0 else "near side, by heads"
            text(left+6,top+63,"Round boss on "+where+".",10,orange,True)
            text(left+128,top+63,f"Holder with {grade} holes",9,teal,True,"right")
            text(left+6,top+70,"Center boss. Sight both holes. Slide in M2.5 x 30 screws by hand. Stop if tight.",9,ink)
            text(left+6,top+76,"Pull both back 4 mm. Start each nut one turn. Remove the holder each time.",9,ink)
        pdf.savefig(fig)
        ax.clear()
        ax.set(xlim=(0,297),ylim=(210,0))
        ax.axis("off")
        text(12,13,"TITANBOT   /   FIND BOTH MOTOR HOLES",17,ink,True)
        text(285,13,"3777    •    OPTIONAL AH06    /    mm",9,teal,True,"right")
        text(12,24,"Keep the pack disconnected. Leave the wheel, disk and nuts off for this check.",11,gray)
        line(12,30,285,30)
        text(12,40,"01    Pick the pair",12,teal,True)
        text(12,48,"Driver side   /   FL and RR shown. Mirror for FR and RL.",9,gray)
        # Side view, 1.8x, coordinates referenced to shaft.
        def bore(x,y,r,fc,ec):
            ax.add_patch(Circle((x,y),r,fc=fc,ec=ec,lw=1.25))
        s=1.8
        block(49+45*s,82,17*s,19*s,"#bbc9d4",gray,2)
        block(49+12.8*s,82,48*s,22.4*s,"#ffeac1","#c58a31",4)
        block(49-13.5*s,82,5*s,5*s,"#ffeac1","#c58a31",.5)
        bore(49,82,2.7*s,"white",ink)
        bore(49-14*s,82,1.5*s,"white",orange)
        line(49-14*s,87,49-14*s,109,orange)
        text(17,114,"Leave free",9,orange,True)
        text(49,94,"Shaft",9,ink,True,"center")
        for j,y in enumerate((82+8.8*s,82-8.8*s)):
            bore(49+20.6*s,y,1.5*s,"white",teal)
            text(92,y,("1   Roof","2   Foot")[j],9,teal,True)
        text(12,124,"Use both Ø3 holes through the 18.6 mm case.",10,ink,True)
        text(12,131,"The hole beyond the shaft is in a 2.8 mm tab.",10,gray)
        text(157,40,"02    Center the round boss",12,teal,True)
        text(157,48,"Section through the slot   /   Enlarged",9,gray)
        # Inverted Ø4 boss with the two 30 degree faces in contact.
        from math import sqrt
        x,y,r=188,102,10
        a=y-4*r/sqrt(3)
        for sign in (-1,1):
            block(x+sign*27,y-12,10,63,"#dce4ea",gray,.3)
        bore(x,y,2*r,"#ffcb61",orange)
        pts=[(-2.1,-2),(2.1,-2),(2.1,.953),(1.65,.953),(0,0),(-1.65,.953),(-2.1,.953)]
        ax.fill([x+u*r for u,v in pts],[a+v*r for u,v in pts],fc="#69daca",ec=teal)
        for sign in (-1,1):bore(x+sign*r,y-r*sqrt(3),1.1,ink,ink)
        for j,label in enumerate(("AH06 blade","4.20 × 1.60","120° V","4.40 slot","Ø4 boss")):
            text(232,64+j*12,label,10,teal if j<3 else ink,True)
        line(12,138,285,138)
        for x,heading,rows in [
            (12,"03    Lower by hand",["Seat the motor. Keep the roof flat.","Use the same fork for every grade.","Let the V touch both sides of the boss.","If the case sticks, lift out and inspect."]),
            (106,"04    Check both tips",["Keep the fork square. Use no driver.","Pass the roof screw, then the foot screw.","Each tip must appear without force.","If either binds, withdraw both and retry."]),
            (200,"05    Remove the fork",["Leave both screws through the motor.","Lift the fork straight out. Check the tip.","Clear both nut seats as on page two.","Start both nuts before seating heads."])]:
            text(x,147,heading,10,teal,True)
            for j,value in enumerate(rows):text(x,155+j*6,value,9)
        line(12,182,285,182)
        text(12,190,"AH06 is a bench aid. Try the cured tool in the empty slot first. Reject any chipped V, rocking fit or tight slide.",10,ink,True)
        text(12,198,"If you need another hand, put the fork aside and use the backlight check. Diagrams are schematic. Verify actual dimensions.",9,gray)
        pdf.savefig(fig)
    plt.close(fig)
    kit()


def kit():
    files=[FAB/"Cradle.md",FAB/"Connectors.md",FAB/"harness.csv",FAB/"Motor-fit.pdf",*sorted(FAB.glob("AH01-*.stl")),
           *sorted(FAB.glob("AH0?-*.step")),*sorted(FAB.glob("AH02-*.dxf"))]
    files.extend(sorted(FAB.glob("AH05-*.stl")))
    files.extend([FAB/"AH06.step",FAB/"AH06.stl"])
    assert len(files)==26
    with ZipFile(FAB/"Motor-kit.zip","w") as out:
        for f in files:
            data=f.read_bytes()
            if f.suffix in {".md",".dxf",".step",".csv"}:
                data=data.replace(b"\r\n",b"\n")
            out.writestr(ZipInfo(f.name),data,compress_type=ZIP_DEFLATED)


if __name__=="__main__":
    build()
