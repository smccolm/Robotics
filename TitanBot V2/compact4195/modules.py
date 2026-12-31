"""Generate the 4195 field-replaceable units, service dock plan and procurement schedules."""
from boards import HERE, ROOT, put
import csv,io,math
from urllib.parse import quote
from collections import Counter
original=ROOT/"fabrication/compact"
def read(src):
    with src.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def write(file,rows):
    out=io.StringIO()
    w=csv.DictWriter(out,list(rows[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    put(HERE/file,out.getvalue())

# Inline pairs in two through-fastened banks. The pin rows are vertical.
stations={"NT2":(-26.5,-1,4),"NT4":(-10.5,-1,4),"NT0":(0,-1,4),
          "TEMP":(10.5,-1,5),"EDGE":(26.5,-1,7),"MON":(-26.5,1,4),
          "SENSE":(-10.5,1,6),"NT3":(0,1,4),"NT1":(10.5,1,4),"VS":(26.5,1,2)}
contacts=read(ROOT/"electronics/deck/contacts.csv")
deck={(r["group"],int(r["pin"])):r for r in contacts}
def schedule():
    wires=[]
    def add(f,t,net,awg,mate,pin,mm):
        wires.append(dict(source=f,destination=t,net=net,awg=awg,disconnect=mate,pin=pin,
                          allowance_mm=mm))
    for end in "FR":
        for side in "LR":
            name=end+side
            j=2 if side=="L" else 4
            ph=name+".PH"
            for i,(net,pin) in enumerate(zip(["GND","A","B","V33"],[2,3,4,1]),1):
                add(f"{ph}.{i}",f"{end}.J{j}.{pin}",net,28,name+"-M",pin,130)
            for i,(net,pin) in enumerate(zip(["GND","V33","B","A"],[2,1,4,3]),1):
                add(f"{name}.Hub.J1.{i}",f"{end}.J{j+1}.{pin}",net,28,name+"-H",pin,105)
            for i in (1,2):
                p=deck[name,i]
                add(p["ref"]+"."+str(i),ph+"."+str(i+4),p["net"],24,name,i,90)
        for i,net in enumerate(["TX","GND","V33","ID"],1):
            p=deck["ENC"+end,i]
            add(f"{end}.J1.{i}",p["ref"]+"."+str(i),net,26,"ENC"+end,i,95)
    groups={"PAN":4,"JAW_L":5,"JAW_R":6}
    for r in read(original/"harness.csv"):
        g,ident,a,b,net,awg,nom=list(r.values())[:7]
        if g in ("FL","FR","RL","RR","ENCF","ENCR"):continue
        if g=="NTC":
            group,n,leg=ident
            i=2*(group=="Q")+1+(leg=="B")
            # Keep the fine leads local. Return cable goes to the ADC module
            # directly. The old AF01 bead fanout pads stay unpopulated.
            slot="NT"+n
            x,s,_=stations[slot]
            k=int(n)+5*(group=="Q")
            mm=math.ceil((abs(x-(65 if int(n)<2 else -98))+abs(x-100)+200)/5)*5
            add(a,f"Q01.J{k+2}.{1+(leg=='B')}",net,"38/26/30",slot,i,mm)
        elif g=="Edge":
            if ident.startswith("AA2"):
                add(a,"AA01.J3."+ident[-1],net,20,"VS",int(ident[-1]),155)
            else:
                b="AA01.J1."+ident[-1] if ident.startswith("AA1.") else "AA01.J7.1" if ident=="AA3.1" else b
                i={"AA3.1":6,"AA4.1":7}.get(ident,int(ident[-1]))
                add(a,b,net,awg,"EDGE",i,100 if i==1 else 160 if i<=5 else 220)
        elif g in groups:
            pin=int(a[-1])+1
            add(f"AA01.J{groups[g]}.{pin}",b,net,26,g,pin,5*math.ceil((float(nom)*1.05+10)/5))
        elif g=="RF":add(a,b,net,awg,g,1,nom)
        else:
            pin=int(a[-1])
            assert deck[g,pin]["net"]==net
            add(deck[g,pin]["ref"]+"."+str(pin),b,net,awg,g,pin,
                5*math.ceil((float(nom)*1.05+10+(32 if g=="PING" else 0))/5))
    for g,t,mm in [("MON","N01.J1",210),("SENSE","N01.J2",250),("TEMP","Q01.J1",260)]:
        for pin in range(1,3 if g=="MON" else 5):
            p=deck[g,pin]
            add(p['ref']+"."+str(pin),f"{t}.{pin}",p["net"],20 if g=="MON" else 26,g,pin,mm)
    # Direct, socketed board links. Long Z02 posts have a depth stop.
    for (g,i),p in deck.items():
        if g not in ("L","M","S","DRVL","DRVR","IMU","Z1","Z2"):continue
        if g in ("L","M","S") and i==1:continue
        if g in ("DRVL","DRVR") and not p["net"]:continue
        t={"L":"AGL","M":"2850","S":"AGS","Z1":"Z02.J1","Z2":"Z02.J2"}.get(g,g)
        add(p["ref"]+"."+str(i),f"{t}.{i}",p["net"] or "NC","post",g,i,0)
    assert len({(w["disconnect"],w["pin"]) for w in wires})==len(wires)
    assert len({w[k] for w in wires for k in ("source","destination")})==2*len(wires)
    count=Counter(w["disconnect"] for w in wires)
    assert sum(count[k] for k in "FL FR RL RR ENCF ENCR CAM BLE PING FAN".split())==29
    assert all(count[k]==(2 if k=="MON" else 4 if k in ["TEMP","SENSE"] else q) for k,(_,s,q) in stations.items())
    write("connections.csv",wires)
    write("docks.csv",[dict(port=k,family="MicroFit" if k in ("VS","MON") else "SM",
            ways=q,loaded=count[k],x=x,y=s*26,z=68,release_axis="+Y" if s>0 else "-Y")
            for k,(x,s,q) in stations.items()])

def drawing():
    # Coordinates are from the same placement data as the extraction sweep.
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="564" viewBox="0 0 1200 564">',
         '<title>4195 service map viewed from above, front rightward</title>',
         '<rect width="1200" height="564" fill="#102030"/>',
         '<g font-family="sans-serif" fill="#f4f7f9">',
         '<text x="37" y="46" font-size="24" font-weight="bold">Compact V2   /   4195 service ports</text>',
         '<text x="1155" y="46" text-anchor="end" font-size="15">TOP VIEW   ·   FRONT  →</text>',
         '<rect x="84" y="134" width="1026" height="310" rx="14" fill="#203a4d" stroke="#6793ac"/>']
    for x,y,w,h,title in [(-98,22.5,20.32,17.78,"S"),(-98,0,17.78,17.78,"VM"),
            (-98,-22.5,20.32,17.78,"L"),(-65,22,20,20,"N01"),
            (-35,20,13,20,"IMU"),(65,0,25.4,62.23,"AA01"),(84.75,0,19.5,58,"Z02"),
            (105,0,21,16,"Q01*"),(0,0,61,24,"Controller")]:
        cx,cy=635+x*3.6,289-y*3.6
        svg.extend([f'<rect x="{cx-w*1.8:.1f}" y="{cy-h*1.8:.1f}" width="{w*3.6}" height="{h*3.6}" rx="4" fill="#102b39" stroke="#7297aa"/>',
                    f'<text x="{cx}" y="{cy+5}" font-size="15" text-anchor="middle">{title}</text>'])
    for name,(x,s,n) in stations.items():
        cx,cy=635+x*3.6,289-s*93.6
        power=name in ("VS","MON")
        color="#ffbd63" if power else "#75dfcb"
        w=36
        svg.extend([f'<rect x="{cx-w/2:.1f}" y="{cy-17}" width="{w}" height="34" rx="6" fill="{color}"/>',
                    f'<text x="{cx}" y="{cy+5}" text-anchor="middle" font-size="10" font-weight="bold" fill="#102030">{name}</text>'])
    svg.extend(['<text x="40" y="110" font-size="14">LEFT</text>',
                '<text x="40" y="478" font-size="14">RIGHT</text>',
                '<text x="40" y="530" font-size="15" fill="#75dfcb">JST SM   ·   signal</text>',
                '<text x="245" y="530" font-size="15" fill="#ffbd63">Micro-Fit   ·   power</text>',
                '<text x="1158" y="530" font-size="15" text-anchor="end">Lift covers before unplugging.   * Q01 extends below Z02.</text>',
                '</g></svg>'])
    put(HERE/"ports.svg","\n".join(svg)+"\n")

def procurement():
    remove="AU03 B35 AV03 B01 B04 B56 B66 B68 B69 BE01 BE02 AV05 AW01 AFH0 AFP0 AFT AFW1 AT01 AGB6 B36".split()
    buy=[r for r in read(original/"buy.csv") if r['id'] not in remove]
    lookup={r["id"]:r for r in buy}
    lookup["B65"]["verification"]="Confirm M2 engagement in D009 and two horn screws before final lengths"
    lookup["AU02"].update(quantity=2,item="Converter heat sink",verification="Fit one on each AG01. Gauge against twin tray skirts.")
    lookup["B26"].update(quantity=3,verification="Two C1 and harness buffer. Axle decoupling separate",model_groups="Bypass and permit")
    lookup["B34"]["verification"]="One per 2130 on carrier side SLP to SG. No leg crosses a service boundary. Leave X36 and X41 empty."
    lookup["B09"]["verification"]="Socket module with VMM and both sense contacts omitted on the male side. Verify SLEEP bias and current sense links."
    for r in buy:r["verification"]=r["verification"].replace("Use AFW1 for motors.","Use W24 for motors.")
    def add(name,pn,qty,desc,supplier="DigiKey",url=None):
        buy.append(dict(id=name,item=desc,quantity=qty,part_no=pn,supplier=supplier,
            url=url or "https://www.digikey.ca/en/products/result?keywords="+quote(pn,safe=""),
            evidence="4195 prototype",verification="Confirm drawing and fit on first article",model_groups=name))
    lookup["B06"].update(quantity=int(lookup["B06"]["quantity"])+4,verification="Includes four bank standoff screws from below AF01")
    add("POST18","HFF-M3-18-S5.5-BZP",4,"Through threaded M3 bank spacer","Vital Parts",
        "https://www.vital-parts.co.uk/threaded-hex-standoffs-female-female/7816-hff-m3-18-s55-bzp")
    add("CAP35","SSC-M3-35-A2",4,"Bank cover screw M3 x 35","Accu",
        "https://www.accu.co.uk/metric-cap-head-screws/2806-SSC-M3-35-A2")
    add("B01","4195",4,"Metal shaft TT with quadrature","Lee's Electronic",
        "https://leeselectronic.com/en/product/4195-tt-motor-3-6vdc-metal-gearbox-w-quadrature-encoder.html")
    add("B56","D24V25F5 / 2850",1,"5 V motor supply","Pololu","https://www.pololu.com/product/2850")
    add("AGL-R2","MCS04020D1002BE100",1,"Logic only 10k")
    add("AGS-R2","ERA-2AEB9761X",1,"Servo only 9.76k")
    add("AU03","8329TCS-6ML",1,"Thermal epoxy. Module-side permanent bond","MG Chemicals",
        "https://mgchemicals.com/products/adhesives/thermally-conductive-adhesives/high-thermal-conductivity-adhesive/")
    add("AV03","SFE-M2-12-N",1,"IMU 12 mm screw","Accu","https://www.accu.co.uk/")
    add("AX-U","ATTINY1616-SSNR",2,"Axle U1")
    add("HA-U","TMAG5110B2AQDBVR",4,"Hub U1")
    add("AX-C1","GRM155R71C104KA88D",6,"C1 axle and hub 100n")
    add("AX-C2","GRM155R61A105KE15D",2,"Axle C2 1u")
    add("AX-R","RC0402FR-074K7L",8,"Hub pullups R1 to R4")
    for n,qty in [(2,5),(3,1),(4,4)]:
        add(f"XH{n}",f"B{n}B-XH-A(LF)(SN)",qty,"Deck JST XH")
        add(f"XHP{n}",f"XHP-{n}",qty,"Deck JST XH housing")
    add("XHT","SXH-001T-P0.6",29,"Deck XH crimp")
    add("PH","PHR-6",4,"4195 six-way")
    add("PHT","SPH-002T-P0.5L",24,"4195 2 mm crimp")
    add("ZH","B4B-ZR(LF)(SN)",8,"Axle straight JST ZH")
    add("ZHP","ZHR-4",8,"Axle JST ZH housing")
    add("ZHT","SZH-002T-P0.5",32,"ZH crimp")
    for q,n in [(4,5),(5,1),(6,1),(7,1)]:
        add(f"SMR{q}",f"SMR-0{q}V-B",n,"JST SM")
        add(f"SMP{q}",f"SMP-0{q}V-BC",n,"JST SM")
    add("SMT1","SYM-001T-P0.6",35,"JST SM pin")
    add("SMT2","SHF-001T-0.8BS",35,"JST SM socket")
    for n in (2,4):
        for base in ["43020","43025"]:add(base+str(n),base+f"-0{n}00",1,"Molex Micro-Fit VS 2 or MON 4")
    for base in ["43030","43031"]:add(base,base+"-0001",4,"Molex 20 AWG")
    for n,q in ((4,4),(8,4),(6,1),(5,1)):
        add("SLW"+str(n),f"SLW-1{n:02}-01-G-S",q,"Deck sockets")
        if n in (4,8):add("TSW"+str(n),f"TSW-1{n:02}-05-G-S",q,"Mating module header")
    add("LONG","TSW-106-19-G-S",2,"Z02 cut rows 6 and 5. Fixture mating projection before soldering")
    add("SV","M20-1060300",3,"J4-J6 three-circuit housing")
    add("SVT","M20-1180046",9,"Servo female crimp")
    add("W24","3050 BK005","by cut","24 AWG stranded motor pair. Fit insulation to PH")
    add("W28","5852 BL005","by cut","28 AWG encoder")
    add("W26","3049 BK005","by cut","26 AWG SM tails")
    add("W30","5851 RD005","by cut","30 AWG Q01 tails")
    assert len({r['id'] for r in buy})==len(buy)
    write("buy.csv",buy)
    old=read(original/"make.csv")
    make=[r for r in old if r["id"] not in
        "D010 D052 D053 D054 D058 D060 D061 AU01 Z02 AV01 AF07 AF08 AG01 AF01 Encoder TB-N01".split() and not r["id"].startswith("AH01-")]
    def new(name,part,q,material,route,file,source="PCBWay RFQ"):
        make.append(dict(id=name,item=part,quantity=q,material=material,route=route,solid=file,supplier=source))
    new("AF08","Monitor support with side outlets",1,"PEEK","Mill and gauge wire outlets","cad/MonitorSupport.step")
    new("H4195","Blind socket spindle",4,"17-4 PH H1150","Check double flat and gauge M1.6 x 0.35","cad/DriveStud.step")
    new("R4195","Hub multipole ring",4,"Bonded magnetic composite","ID 13 OD 20.5 depth 1.6 including bond. 16 axial pole pairs","cad/FL-Station.step","Mainrich Magnets RFQ")
    for k in ["FL","FR","RL","RR"]:
        new("AH-"+k,k+" mount",1,"Tough resin","Print and gauge",f"cad/{k}-Cradle.step","In house")
    for k,n in [("CoolingTray",1),("SocketCarrier",1),("BankL",1),("BankR",1),("CoverL",1),("CoverR",1),("BridgeShim",2),("ImuSpacer",1)]:
        new(k,k,n,"Tough resin","Print and gauge",f"cad/{k}.step","In house")
    for name,k,n,layers in [("AG01","AG01",2,4),("AF01","Deck",1,4),("N01","Monitor",1,2),("Z02","Return",1,2),("AX","Axle",2,2),("HA","Hub",4,2)]:
        new(name,k,n,"FR4",f"{layers} layers 35 um each"+(". Fill and cap thermal vias. Mark L or S" if k=="AG01" else ""),
            f"boards/{k}/{k}.kicad_pcb")
    for r in make:
        if r["id"]=="Z02":r.update(x_mm=19.5,y_mm=58,z_mm=1.6)
    write("make.csv",make)
if __name__=="__main__":
    schedule()
    drawing()
    procurement()
