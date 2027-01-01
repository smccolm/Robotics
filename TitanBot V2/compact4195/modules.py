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

# The four contacts per probe are already adjacent on 1.5 mm centres.
stations={"NT"+str(i):(52 if i<2 else -81.5,y,4)
          for i,y in enumerate((-14,14,-21,23,0))}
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
            # AX faces opposite directions front and rear. Keep each bundle
            # on its own side. Firmware restores L,R order in the frame.
            j=2 if name in ("FR","RL") else 4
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
            slot="NT"+n
            k=int(n)+5*(group=="Q")
            dest=f"NT{k}.{1+(leg=='B')}"
            add(a,dest,net,"38/30",slot,i,30)
            if leg=="A":
                add(f"QT{k}.1",f"Q01.J{k+2}.1",net,"post","ADC"+str(k//5),k%5+1,0)
        elif g=="Edge":
            if ident.startswith("AA2"):
                add(a,"AA01.J3."+ident[-1],net,"post","AA2",int(ident[-1]),0)
            else:
                port,pin=ident.split(".")
                mate={"AA1":"J1","AA3":"J7","AA4":"J2"}[port]
                add(a,f"AA01.{mate}.{pin}",net,"post",port,int(pin),0)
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
            add(p['ref']+"."+str(pin),f"{t}.{pin}",p["net"],"post",g,pin,0)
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
    assert all(count[k]==4 for k in stations)
    write("connections.csv",wires)
    write("docks.csv",[dict(port=k,family="ZH",ways=q,loaded=count[k],x=x,y=y,z=46,release_axis="+Z")
            for k,(x,y,q) in stations.items()])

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
            (-35,20,13,20,"IMU"),(56.95,-3.4425,33.5,69.115,"AA01"),(99.25,.5,33.5,17,"Q01"),
            (84.75,0,19.5,58,"Z02"),(0,0,61,24,"Controller")]:
        cx,cy=635+x*3.6,289-y*3.6
        svg.extend([f'<rect x="{cx-w*1.8:.1f}" y="{cy-h*1.8:.1f}" width="{w*3.6}" height="{h*3.6}" rx="4" fill="#102b39" stroke="#7297aa"/>',
                    f'<text x="{cx+(20 if title=='Q01' else 0)}" y="{cy+5}" font-size="15" text-anchor="middle">{title}</text>'])
    for name,(x,y,n) in stations.items():
        cx,cy=635+x*3.6,289-y*3.6
        svg.append(f'<rect x="{cx-18}" y="{cy-15}" width="36" height="30" rx="5" fill="#75dfcb"/><text x="{cx}" y="{cy+4}" fill="#112432" font-weight="bold" font-size="13" text-anchor="middle">{name}</text>')
    svg.extend(['<text x="84" y="100" font-size="18">Five local JST ZH plugs   /   Pin 1 at +Y   /   Pull vertically by the housing</text>',
                '<text x="84" y="486" font-size="18">NT0 right driver     NT1 left driver     NT2 logic     NT3 servo     NT4 motor</text>',
                '<text x="84" y="526" font-size="17">Q01 below Z02. All sensor pairs run to Q01 in deck copper. N01 and AA01 plug straight into AF01.</text>',
                '</g></svg>'])
    put(HERE/'ports.svg','\n'.join(svg)+'\n')

def impact_parts(make):
    """Finish dimensions and volume of the imported 4195 matched set."""
    for r in make:
        code=r["id"]
        if code.startswith(("O01-","O02-")):
            blind=code.startswith("O01")
            r.update(material="Ti-6Al-4V Grade 5",solid="cad/wheel/"+r["solid"],
                     x_mm=56.8554 if blind else 56.9793,y_mm=56.6285 if blind else 56.8079,
                     z_mm=18.2176 if blind else 15.8747,volume_mm3=9357.5281 if blind else 8693.7405,
                     route="LPBF, stress relieve and finish machine from oversize stock. Gauge R0.60 roots, registers and all seats. "+
                     ("Finish blind bore to 16.08 mm station." if blind else
                      "Cut RH M2.5 x 0.25. Finish pocket diameter 3.02. Gauge full lip."),
                     supplier="Metal AM and precision finishing RFQ")
        if code=="O03":
            r.update(solid="cad/wheel/O03.step",x_mm=2.82,y_mm=2.82,z_mm=31.79,volume_mm3=100.3581,
                     route="Matched 4195 axle. Turn, age, grind. RH M2.5 x 0.25, five turns. 1.36 AF socket. Inspect 0.22 recess. Qualify bending and torque before use.")
        if code=="O05":
            r.update(material="Cast polyurethane 95A candidate",route="Fill all six keys. Gauge full tread envelope. Measure compression and shear adhesion before use.")


def procurement():
    remove="AA-J3 AK02 BD01 BD03 BD04 BD05 BD06 AU03 B35 AV03 B01 B04 B56 B66 B68 B69 BE01 BE02 AV05 AW01 AFH0 AFP0 AFT AFW1 AT01 AGB6 B36".split()
    buy=[r for r in read(original/"buy.csv") if r['id'] not in remove]
    lookup={r["id"]:r for r in buy}
    lookup["B31"].update(quantity=7,verification="Four carrier and three permit. AA01 now uses R99.")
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
    add("AK-R","RCER71E226MWK1H03B",3,"22 uF 25 V radial local servo bypass",url="https://www.digikey.com/en/products/detail/murata-electronics/RCER71E226MWK1H03B/4277777")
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
    add("ZH","B4B-ZR(LF)(SN)",13,"Probe and axle straight JST ZH")
    add("ZHP","ZHR-4",13,"8 axle and 5 local JST ZH housings")
    add("ZHT","SZH-002T-P0.5",52,"ZH crimp")
    for n,q in [(1,2),(4,2),(5,2)]:
        for code,style in [("SLW","01"),("TSW","05")]:
            pn=f"{code}-10{n}-{style}-G-S"
            add("LOCAL-"+code+str(n),pn,q,"N01 and Q01 socket stack","Samtec","https://www.samtec.com/products/"+pn.lower())
    for n,q in ((4,4),(8,4),(6,1),(5,1)):
        add("SLW"+str(n),f"SLW-1{n:02}-01-G-S",q,"Deck sockets")
        if n in (4,8):add("TSW"+str(n),f"TSW-1{n:02}-05-G-S",q,"Mating module header")
    for n,q in [(5,1),(1,4)]:
        for code,style,desc in [("SSQ","01","AF01 socket"),("TSW","07","AA01 underside header")]:
            pn=f"{code}-10{n}-{style}-G-S"
            add(code+str(n),pn,q,desc,"Samtec","https://www.samtec.com/products/"+pn.lower())
    add("AA-R99","RC0603FR-0710KL",1,"AA01 OE bias 10k 0603",url=lookup["AA-R9"]["url"])
    add("LONG","TSW-106-19-G-S",2,"Z02 cut rows 6 and 5. Fixture mating projection before soldering")
    add("SV","M20-1060300",3,"J4-J6 three-circuit housing")
    add("SVT","M20-1180046",9,"Servo female crimp")
    add("W24","3050 BK005","by cut","24 AWG stranded motor pair. Fit insulation to PH")
    add("W28","5852 BL005","by cut","28 AWG encoder")
    add("W26","3049 BK005","by cut","26 AWG accessory leads")
    add("W30","5851 RD005","by cut","30 AWG ZH probe tails")
    assert len({r['id'] for r in buy})==len(buy)
    write("buy.csv",buy)
    old=read(original/"make.csv")
    make=[r for r in old if r["id"] not in
        "BD02 Q01 AK01 AF09 AA01 D010 D052 D053 D054 D058 D060 D061 AU01 Z02 AV01 AF07 AF08 AG01 AF01 Encoder TB-N01".split() and not r["id"].startswith("AH01-")]
    def new(name,part,q,material,route,file,source="PCBWay RFQ"):
        make.append(dict(id=name,item=part,quantity=q,material=material,route=route,solid=file,supplier=source))
    new("AF08","Monitor mount",1,"Tough resin","Print, gauge and tap M2","cad/MonitorSupport.step","In house")
    new("AF09","Monitor foot film",1,"9472LE","Cut 5.8 x 12.2 mm and verify support retention","","In house")
    new("H4195","Blind socket spindle",4,"17-4 PH H1150","Check double flat and gauge M1.6 x 0.35","cad/DriveStud.step")
    new("R4195","Hub multipole ring",4,"Bonded magnetic composite","ID 13 OD 20.5 depth 1.6 including bond. 16 axial pole pairs","cad/FL-Station.step","Mainrich Magnets RFQ")
    for k in ["FL","FR","RL","RR"]:
        new("AH-"+k,k+" mount",1,"Tough resin","Print and gauge",f"cad/{k}-Cradle.step","In house")
    for k,n in [("CoolingTray",1),("SocketCarrier",1),("BridgeShim",2),("ImuSpacer",1)]:
        new(k,k,n,"Tough resin","Print and gauge",f"cad/{k}.step","In house")
    for name,k,n,layers in [("Q01","Paired",1,2),("AA01","Edge",1,4),("AG01","AG01",2,4),("AF01","Deck",1,4),("N01","Monitor",1,2),("Z02","Return",1,2),("AX","Axle",2,2),("HA","Hub",4,2)]:
        new(name,k,n,"FR4",f"{layers} layers 35 um each"+(". Fill and cap thermal vias. Mark L or S" if k=="AG01" else ""),
            f"boards/{k}/{k}.kicad_pcb")
    for r in make:
        if r["id"]=="Y01":r.update(solid="cad/Y01.step",route="Route 3 mm G10 with four 1.1 mm deep motor pockets. Check 1.9 mm webs.")
        if r["id"]=="AA01":r.update(x_mm=33.5,y_mm=69.115,z_mm=1.57)
        if r["id"]=="Q01":r.update(x_mm=33.5,y_mm=17,z_mm=1.6)
        if r["id"]=="Z02":r.update(x_mm=19.5,y_mm=58,z_mm=1.6)
    impact_parts(make)
    write("make.csv",make)
if __name__=="__main__":
    schedule()
    drawing()
    procurement()
