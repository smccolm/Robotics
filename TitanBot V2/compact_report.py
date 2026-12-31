"""AF engineering ledger and nominal trace-drop screen, dimensions in mm."""
import json, math
from collections import Counter
from deck import FAB,ROOT,OUT,read,save,table,layout,PADS,MECH
from compact_parts import XH


def buying():
    old=read("fabrication/current/buy.csv")
    items={r["id"]:r for r in old if r["id"] not in ("AC03","AC04","B37","B21","AD03-stock","B16","B17")}
    for k,qty,why in [
        ("B06",54,"Keep the sixteen keel screws. Delete the sixteen top tie screws and four controller screws."),
        ("B07",2,"Retain only the Z02 pair."),("B24",2,"S3 mating rows only."),
        ("B62",22,"Two outlet nuts, four AF02 nuts, sixteen M3 nuts in cradle feet. Gauge before use."),
        ("B36",4,"Cut header stock for short links where the tail spans both boards. Check reach.")]:
        items[k].update(quantity=str(qty),verification=why)
    from compact_probes import PN
    del items["Q-5"]
    items["Q-4"].update(item="NT0–NT9, Q01 J2–J11",part_no=PN,quantity="10",
        evidence="SEMITEC F micro fig. 1, Compact BE",
        verification="Specify AWG38 insulated pair per probes.csv. Confirm tip size, exit pitch, bend, OD and nickel termination process. Quote required.",
        model_groups="Thermal/Bead-0 to Bead-9")
    items["B75"]["model_groups"]="Q01 feet, Q02 tiles and ten probe bonds"
    def buy(k,name,q,p,maker,link,check):
        items[k]=dict(id=k,item=name,quantity=q,part_no=p,supplier=maker,url=link,
                      evidence="AF candidate",verification=check,model_groups="AF")
    for key,n,w,code,sku,ports in (
        ("BE01",20,30,"30TCW25","11614884","QT0 to QT9 / J2 to J11"),
        ("BE02",4,26,"26TCW25","11614778","TEMP / J1")):
        buy(key,"Q01 tinned links, "+ports,str(n)+" cuts",code,"Remington Industries via DigiKey",
            "https://www.digikey.com/en/products/detail/remington-industries/"+code+"/"+sku,
            f"Solid {w} AWG tinned copper. Trim to 5.60 mm installed. Verify plated holes on both boards. See Probes.md.")
    buy("AF03","Canopy fastener",4,"CB3-20","MISUMI",
        "https://us.misumi-ec.com/vona2/detail/110300239070/?HissuCode=CB3-20","M3 x 20. Retain B62 nuts.")
    buy("AF10","Switch",2,"7201SYCQE","DigiKey",
        "https://www.digikey.com/en/products/detail/c-k/SWITCH-7201SYCQE/13634",
        "Include mounting hardware. Check pin order, DC inrush and low-current wetting before selection.")
    def dk(k,name,q,p,check):
        buy(k,name,q,p,"DigiKey","https://www.digikey.com/en/products/result?keywords="+p,check)
    items["B10"].update(evidence="DevKitC-1 v1.1 DXF and schematic, WROOM-1U Fig 10-2",
        model_groups="ESP32 S3 1U|B10 populated board and Micro-B ports|DevKit strip|DevKit pins|AQ module and socket",
        verification="44 holes, 22.86 row spacing. Inspect installed header, USB reach, socket center and shield relief on the 1U revision.")
    items["B12"].update(evidence="Adafruit C933 drawing and AQ fit study",
        model_groups="UFL mast|RF washer|RF nut|AQ_plug|AQ_crimp|AQ_ferrule|RF",
        verification="RG178. Check 150 to far plug edge, OD, seated height, sleeve length, 1/4-36 UNS bulkhead flat and extraction access. See Antenna.md.")
    items["B14"].update(evidence="C277946 footprint and envelope",model_groups="AM02 except carrier",
        verification="TinyTronics 002132. Check batch, headerless board, guide clearance, OV2640 flex, 5V/GND legends and card access.")
    items["B15"].update(evidence="Adafruit 3942 and AR pulse study",
        verification="HC-SR04. Check 5 V rail, X50 order, trigger delay, echo amplitude, no-return response and beam. See bench/Sonar.md.")
    buy("AV02","MinIMU-9 v6",1,"2862","Pololu","https://www.pololu.com/product/2862",
        "Use X53 on AF01 AV. SCL SDA GND VIN. VDD and SA0 open. X55 test pads only. Check identities before use.")
    items["AV02"].update(evidence="Pololu 0J1976 / 0J1977 / 0J1978",model_groups="AV_board and packages")
    buy("AV03","Sensor screw",1,"SFE-M2-8-N","Accu",
        "https://www.accu.co.uk/slotted-cheese-head-screws/427411-SFE-M2-8-N",
        "M2 x 8 slotted nylon. Verify slot fit and avoid stressing the carrier.")
    buy("AV04","Sensor nut",1,"HPN-M2-N","Accu","https://www.accu.co.uk/hexagon-nuts/422468-HPN-M2-N",
        "M2 nylon, 4 mm AF. Fit beneath the deck before fitting the chassis.")
    buy("AV05","Sensor links","4 cuts","8021 000100","Belden via DigiKey",
        "https://www.digikey.com/en/products/detail/belden-inc/8021-000100/7006801",
        "22 AWG solid tinned copper. Trim to 6.60 mm after fitting both boards. Inspect both ends.")
    items["B09"].update(evidence="Pololu 0J1615 / 0J1616",model_groups="AWL and AWR carriers",
        verification="Install component side up, SLP toward +Y. Leave VMM, AISEN and BISEN unposted on each. Check stock sense links and 47k pull-up before use.")
    buy("AW01","Driver links","22 cuts","8021 000100","Belden via DigiKey",
        "https://www.digikey.com/en/products/detail/belden-inc/8021-000100/7006801",
        "Same tinned stock as AV05. 5.60 mm finished length. 11 per board. Skip SLP and SG. Solder both ends over Q02 thermal tiles.")
    items["AW01"].update(model_groups="AWL_post and AWR_post except SLP and SG")
    items["B34"].update(evidence="Yageo MFR-12 / AW",model_groups="AWL_bias AWR_bias and SLP SG legs",
        verification="Leave X36 and X41 empty. Form one per 2130 across SLP and SG. Solder each leg into both boards. Check isolation and low state. See Drivers.md.")
    items["B41"].update(evidence="AF01 U5 and TI SN74AHCT125N",model_groups="U5",
        verification="U5 on deck. Confirm TRIG5 on pin 3 and ECHO3 at R9/R5 before attaching B10. Count U5 once.")
    items["U03"].update(quantity=5,verification="Four 9 x 4 cuts plus one 10 x 7.2 under OV2640 on SD shell. Nominal 0.132 mm. Check adhesion.")
    pin_count=Counter(sum(k.split(".")[0]==ref for k in PADS) for ref in XH)
    for i,q in sorted(pin_count.items()):
        dk(f"AFH{i}","Straight header",q,f"B{i}B-XH-A(LF)(SN)","JST XH. Check keyed side and hole fit against coupon.")
        dk(f"AFP{i}","Cable housing",q,f"XHP-{i}","Pin 1 matches contacts.csv as mated.")
    dk("AFT","Crimp terminal",sum(i*q for i,q in pin_count.items()),"SXH-001T-P0.6",
       "Inspect bellmouth and pull force. Crimp barrel must match jacket diameter.")
    dk("AFW1","Motor pair wire","by schedule","30-02569","22 AWG. Confirm OD <=1.48 mm. Mark both ends.")
    buy("BD01","Servo board redundant ground","1 cut","39122 010100","DigiKey",
        "https://www.digikey.com/en/products/detail/belden-inc/39122-010100/8122390",
        "Belden 22 AWG stranded black. AA1.1 only. See host-leads.csv. Check OD <=1.44 and formed radius.")
    from host_leads import TAGS,spec
    for i,(tag,color,supplier,url) in enumerate(zip(TAGS[1:],("white","green","blue","yellow"),
            ("DigiKey","Newark","DigiKey","Newark"),(
            "https://www.digikey.com/en/products/detail/belden-inc/39126-009100/8122408",
            "https://www.newark.com/belden/39126-005100/hook-up-wire-100ft-26awg-copper/dp/52T2841",
            "https://www.digikey.com/en/products/detail/belden-inc/39126-013100/8122410",
            "https://canada.newark.com/belden/39126-004100/hook-up-wire-26awg-ylw-30-5m/dp/52T2839")),2):
        buy("BD0"+str(i+1),tag+" "+color+" wire","1 cut",spec(tag)[4],supplier,url,
            "26 AWG Belden. Colour option for AA01 J1."+str(i)+". Alternative AFW2 with both ends identified. See host-leads.csv.")
    dk("AFW2","Accessory wire","by schedule","39126 0101000","26 AWG. Confirm OD <=1.10 mm, sample flexibility and crimp.")
    items["AFW2"]["url"]="https://www.digikey.com/en/products/detail/belden-inc/39126-0101000/8122693"
    for ref,sign in (("J01","positive"),("J02","return")):
        items[ref].update(evidence="Belden 83008 and BA power routing",model_groups="AA2 and BAT",
            verification=f"20 AWG {sign}. Use power-entry.csv. Verify OD and 6.1 mm minimum inside radius. Use AFW1 for motors.")
    items["AA-J3"].update(evidence="Phoenix Contact 5442248",model_groups="BA and AA01 J3",
        verification="5 mm strip, no ferrule modeled. Support the block. 0.22 to 0.25 Nm. See Compact power entry.")
    buy("BA01","Torque driver (bench)",1,"RTD60CN","Tohnichi via Pemro",
        "https://www.pemro.com/product/tohnichi/rtd60cn/TON-2495/",
        "10 to 60 cNm. Verify calibration including the adapter at the point of use.")
    buy("BA02","1/4 inch to 4 mm adapter (bench)",1,"75803","Wiha",
        "https://www.wihatools.com/products/long-micro-bit-to-1-4-drive-insert-bit-adapter",
        "38 mm long. Verify seating in the torque driver and retention of BA03.")
    buy("BA03","Slotted bit (bench)",1,"05058101001","Wera via Farnell",
        "https://cpc.farnell.com/wera/05058101001/micro-bit-30mm-slot-2-5mm/dp/TL24853",
        "4 mm hex. Confirm 0.4 x 2.5 blade fits the actual screw and supports the specified torque.")
    buy("AU02","Logic heat sink",1,"ICK S 10 x 10 x 6,5","Fischer Elektronik via DigiKey",
        "https://www.digikey.com/en/products/detail/fischer-elektronik/ICK-S-10-x-10-x-6-5/26281711",
        "10 x 10 x 6.5 mm. Check pin geometry, mass, mold bond, thermal rise and AU01 clearance. Logic only.")
    buy("AU03","Logic heat sink interface","1 cut","8805-0.5-5","3M via DigiKey",
        "https://www.digikey.com/en/products/detail/3m-tc/8805-0-5-5/2649847",
        "4 x 4.5 mm patch. Measure top flatness, retention and application force on a supported sample.")
    buy("AT01","AG01 tinned copper links","8 cuts","8020 000100","DigiKey",
        "https://www.digikey.com/en/products/detail/belden-inc/8020-000100/7006800",
        "Belden 8020 20 AWG solid. Cut 11.60 mm finished for L/S pins 2 through 5 only. Verify finished bores and seating.")
    buy("AFR","Resin","by volume","Blu Lava Black","Siraya Tech",
        "https://siraya.tech/products/blu-lava-pclike-tough-resin","Guard, motor cradles, camera carrier and gauge. Measure cured coupons.")
    buy("AH03","Motor cross screw",8,"SSCF-M2.5-30-A2","Accu",
        "https://www.accu.co.uk/metric-cap-head-screws/642004-SSCF-M2-5-30-A2","2 mm key. Fit before wheels.")
    buy("AH04","Motor cross nut",8,"HPN-M2.5-A2","Accu",
        "https://www.accu.co.uk/hexagon-nuts/7886-HPN-M2-5-A2","5 mm AF x 2 mm thick. Test hex coupons.")
    buy("AJ01","C4 and C5 servo input reservoir",2,"6SEPC560MW","DigiKey",
        "https://www.digikey.com/en/products/detail/panasonic-industry/6SEPC560MW/4204202",
        "Panasonic OS-CON 560 uF 6.3 V. Underside of deck. Positive to VS. Check startup surge, leakage and stability.")
    from ak_board import LINK,PN
    buy("AK02","Local servo bypass C1",3,PN,"DigiKey",LINK,
        "22 uF 10 V. Bar is positive. One on each AK01. Verify leakage, pulse current and capacitance.")
    buy("AK03","Cable joint insulation and relief","1 tube","3145 90ML CLR MIL-A-46146","DigiKey",
        "https://www.digikey.com/en/products/detail/dow/3145-90ML-CLR-MIL-A-46146/11494999",
        "DOWSIL 3145 clear. Test adhesion, cure through section, pull and bend before use on servo and camera leads.")
    stations={}
    for var in "LS":
        for row in read(f"electronics/ag/{var}/parts.csv"):
            key=(row["part"],row["supplier"],row["url"])
            stations.setdefault(key,[]).append(var+"."+row["ref"])
    for j,((pn,supplier,link),refs) in enumerate(stations.items(),1):
        buy("AGB"+str(j),"AG01 "+", ".join(refs),len(refs),pn,supplier,link,
            "Assembly lot. Confirm value, orientation, bias derating and effective capacitance.")
    header=list(old[0])
    table(FAB/"buy.csv",header,[[r[s] for s in header] for r in items.values()])

def making():
    import cadquery as cq
    from monitor_board import ROUTE as monitor_route
    old=read("fabrication/current/make.csv")
    retired="D002 D020 D024 D026 D046 D047 D048 D027 N01-support Titan J03 J04 J05 J06 AE01".split()
    retired.extend(("D004","AD01-G2","AD01-G6","AD02-G2","AD02-G6","AD03"))
    table(FAB/"retired.csv",["id","item"],[[r["id"],r["item"]] for r in old if r["id"] in retired])
    result=[]
    for r in old:
        n=r["id"]
        if n in retired:continue
        if n=="TB-N01":r["route"]=monitor_route
        if n.startswith(("O01-","O02-")):
            key="Rim-"+("Inner-" if n.startswith("O01-") else "Outer-")+n[4:]
            rim=cq.importers.importStep(str(FAB/(key+".step"))).val()
            box=rim.BoundingBox()
            r.update(solid=key+".step",volume_mm3=round(rim.Volume(1e-7),4),
                     x_mm=round(box.xlen,4),y_mm=round(box.ylen,4),z_mm=round(box.zlen,4),
                     route="Spline posts with R0.60 root blends. MJF PA12 candidate. "+r["route"])
        if n=="K01-cap":
            cap=cq.importers.importStep(str(FAB/"Compact-cap.step")).val()
            r.update(solid="Compact-cap.step",volume_mm3=round(cap.Volume(),4),
                     route="Compact V2 spline pockets. Print white PA12 or fit-test in resin. Gauge the bore and thrust land.")
            r["additional"]="Compact-cap.stl"
        if n=="D003":r["quantity"]="8"
        if n in ("D030","D031"):r["route"]=r["route"].replace("D027","AU01")
        if r["material"].startswith(("6061","7075")):
            material="POM-C"
            method="Cut rod to length. Face, drill and tap M3. Test thread strip and creep under preload."
            if n in ("D034","Y01"):material,method="G10","Route 3 mm laminate from STEP. Confirm stiffness."
            if n.startswith("AD0") or n=="Y12":
                material,method="PA12","MJF then finish contact faces, taps and bores. Repeat leveling and hot creep checks."
            if n in ("AB03","AB04"):
                material,method="POM-C","Machine only after spline and bushing coupon. Test slip at peak jaw load."
            if n in ("D057","D059","D061","D063","O08"):
                material,method="PEEK candidate","Keep original wheel CAD. Finish-machine bearing and axle fits. Pending fit, overmould and load validation."
            r.update(material=material,route=method,supplier="PCBWay RFQ")
        if n=="O03":
            pin=cq.importers.importStep(str(FAB/"O03.step")).val()
            r.update(solid="O03.step",volume_mm3=round(pin.Volume(1e-7),4),
                     x_mm=3.06,y_mm=3.06,z_mm=33.60,
                     route="Matched Compact axle only. Turn, age, finish grind. M2.5 x 0.45, 5 turns, 1.36 AF socket. Seat head 0.22 below lip. Gauge drive torque.")
        if n=="O04":
            core=cq.importers.importStep(str(FAB/"O04.step")).val()
            r.update(solid="O04.step",additional="O04.stl",volume_mm3=round(core.Volume(1e-7),4),
                     x_mm=6.2,y_mm=6.2,material="Tough SLA resin candidate",supplier="In house",
                     route="Print six keyways. Clean and post-cure before finishing both seats from one bore datum. Gauge after casting. See O04.svg and Wheels.md.")
        if n=="O05":
            tread=cq.importers.importStep(str(FAB/"O05.step")).val()
            r.update(solid="O05.step",material="Cast silicone candidate",supplier="In house",
                     volume_mm3=round(tread.Volume(1e-7),4),
                     route="Test resin compatibility. Seal both seats. Fill all six closed-ended keys before bearing installation. See Wheels.md.")
        result.append(r)
    tray=cq.importers.importStep(str(FAB/"AU01.step")).val()
    bounds=tray.BoundingBox()
    r=dict.fromkeys(old[0],"")
    r.update(id="AU01",item="Cooling tray with retaining walls",quantity=1,material="PA12",
             route="MJF or SLS with both rails and the vented skirt integral. Finish D027 bores and guides to +/-0.08. Check AU wall and lift limits.",
             x_mm=round(bounds.xlen,3),y_mm=round(bounds.ylen,3),z_mm=round(bounds.zlen,3),
             volume_mm3=round(tray.Volume(),4),solid="AU01.step",additional="AU01.stl",supplier="PCBWay RFQ")
    result.append(r)
    for k,label,q,m,process in [
        ("AK01","Servo tap board",3,"FR4","Panelize 5.4 x 6.2 x 0.8 mm. Two 35 um layers. AK01.step shows three installed assemblies. See electronics/ak."),
        ("AG01","Power PCB",2,"FR4","One each L and S. Four layers, 35/70/70/35 um. Filled capped thermal vias. See electronics/ag."),
        ("AF01","Control deck",1,"FR4","AV layout with H23 sensor hole. 4 layer, 1.6 mm. DFM for 70 um outer copper. Use electronics/deck."),
        ("AF02","Control guard",1,"Blu Lava Black","Print AF02.stl. Post-cure per supplier and gauge bores."),
        ("AF05","Rear stiffener",1,"G10","Route from 1.4 mm sheet. Assemble dry."),
        ("AF06","Seat",16,"G10","Nest in same 1.4 mm sheet. Cut ID first."),
        ("AF07","Slotted regulator carrier",1,"PEEK","Mill, finish M1.6 threads. Resin STL for fit only."),
        ("AF08","Monitor support",1,"PEEK","Mill. STL for trial fit only."),
        ("AF09","Support bond",1,"Adhesive film","Die-cut to STEP. Keep solder and screw access clear.")]:
        r=dict.fromkeys(old[0],"")
        r.update(id=k,item=label,quantity=q,material=m,route=process,solid=k+".step",
                 supplier="In house" if k=="AF02" else "PCBWay RFQ")
        result.append(r)
    for k,info in json.loads((OUT/"ah-shapes.json").read_bytes()).items():
        printed=k.startswith("AH01")
        x,y,z=info["dimensions"]
        r=dict.fromkeys(old[0],"")
        r.update(id=k,item="Motor cradle" if printed else "Motor seat",quantity=1 if printed else 2,
                 material="Blu Lava Black" if printed else "G10",
                 route="Print, post-cure, finish flats and gauge both bores" if printed else "Route, lap to selected thickness",
                 solid=k+".step",additional=k+(".stl" if printed else ".dxf"),x_mm=x,y_mm=y,z_mm=z,
                 volume_mm3=round(info["volume"],4),supplier="In house" if printed else "PCBWay RFQ")
        result.append(r)
    for k,label,method in [
        *((f"AH05-G{g}","Bench nut holder",f"Print once per grade. Finish AH05-G{g}-blank.stl on both soles to drawing. Check {g} holes. Bench only.") for g in (2,6)),
        ("AH06","Optional gearbox centering fork","Print once for all four stations. Check the V and dry slide in each slot. Withdraw before fitting nuts. Bench only."),
        ("BD02","Five-wire forming gauge (bench)","Print one. Verify 10 mm span, 1.68 and 1.42 mm channels after cure. See Host.md."),
        ("BA04","Servo pair forming gauge (bench)","Print and post-cure. Check 10 mm span, 1.82 channel, two finished 1.10 bores at 3.50 pitch. See PowerEntry.md."),
        ("AV01","MinIMU spacer","Print and post-cure. Gauge 2.50 thickness and flatness. Align H23 and four X53 bores before soldering."),
        ("AM01","Camera carrier","Gauge the cured spline before printing. Confirm both catch releases. AM02.step shows B14 fitted."),
        ("AM03","Pan spline gauge","Print adjacent to carrier trial in matching orientation. Check the three fits and record the selected profile.")]:
        body=cq.importers.importStep(str(FAB/(k+".step"))).val()
        b=body.BoundingBox()
        r=dict.fromkeys(old[0],"")
        r.update(id=k,item=label,quantity=1,material="Blu Lava Black",route=method,
                 solid=k+".step",additional=k+".stl",x_mm=round(b.xlen,3),y_mm=round(b.ylen,3),
                 z_mm=round(b.zlen,3),volume_mm3=round(body.Volume(),4),supplier="In house")
        result.append(r)
    table(FAB/"make.csv",list(old[0]),[list(r.values()) for r in result])


def resistance():
    rows=[]
    # Treat routed segments in series. Ignore possible same-net shortcuts.
    for r in json.loads((OUT/"af-routes.json").read_bytes()):
        if r["width"]<.85:continue
        foil=.035 if r["path"][0][2]==2 else .070
        if foil<.07:assert "_OUT" in r["net"]
        assert len(set(p[2] for p in r["path"]))==1
        length=sum(math.dist(a,b) for a,b in zip(r["path"],r["path"][1:]))
        ohms=1.724e-5*(1+.00393*50)*length/(foil*r["width"])
        rows.append([r["net"],r["a"],r["b"],length,r["width"],foil,ohms*1000])
    table(OUT/"af-copper.csv","net a b mm width_mm foil_mm mOhm_at70".split(),rows)
    worst=sum(r[-1] for r in rows if r[0] in ("PACK","FUSED","SW","RAW","ACT"))
    table(OUT/"af-drop.csv","amps track_mV two_contacts_mV watts".split(),
        [[i,i*worst,20*i,(worst+20)*i*i*.001] for i in (1,1.52,3,4.5)])

def service():
    runs=json.loads((OUT/"af-wires.json").read_bytes())
    access=[]
    for w in runs:
        if w["group"] not in XH:continue
        a,b=w["points"][0],w["points"][-1]
        on_top=a[2]>46
        name=w["start"]
        label="upper" if on_top else "lower"
        margin=None
        if not on_top:
            # Necessary slack for an eight millimetre service opening.
            # This ignores obstacles so still requires physical routing trials.
            margin=min(w["mm"]-math.dist([a[0],a[1],a[2]+lift/4],b) for lift in range(33))
            assert margin>=7,w["name"]
        access.append([name,label,w["net"],w["end"],*a[:2],w["mm"],
                       "" if margin is None else round(margin,3)])
    table(FAB/"service.csv","deck_pin side net device x y wire_mm lift_reserve_mm".split(),access)
    assert len(access)==29


def compare():
    old=read("fabrication/current/wires.csv")
    wires=read(FAB/"harness.csv")
    orig=sum(float(w["routed_mm"]) for w in old)
    revised=sum(float(w["nominal_mm"]) for w in wires)+sum(float(w["routed_mm"]) for w in old if w["wire"] in ("W001","W002"))
    parts=json.loads((OUT/"af-parts.json").read_bytes())
    g10=1.85e-3
    estimate=(parts["AF01"]["volume_mm3"]+parts["AF05"]["volume_mm3"]+16*parts["AF06_0"]["volume_mm3"])*g10
    # Deliberately charge all four copper layers as solid foils over full area.
    copper=285*86*(2*.070+2*.035)*.00896
    previous=65382.7142*.00270
    mass=dict(old_upper_g=previous,new_laminate_g=estimate,unetched_foil_g=copper,
              new_upper_bound_model_g=estimate+copper,old_guard_g=126.64,
              new_guard_g=json.loads((OUT/"af-controls.json").read_bytes())["grams"])
    save("af-comparison.json",dict(legacy_mm=orig,compact_mm=revised,
        reduction_pct=100*(1-revised/orig),routes=Counter(w["type"] for w in read(FAB/"migration.csv")),
        parts_mass=mass))

def station_mass():
    """Compare mounting hardware only. The four keel screws stay in both sets."""
    import numpy as np
    from compact_source import CACHE
    old=json.loads((CACHE/"index.json").read_bytes())
    new=json.loads((ROOT/".cache/af-parts/index.json").read_bytes())
    def volume(name):
        with np.load(CACHE/(str(old[name]["i"])+".npz")) as mesh:
            v=mesh["v"].astype(float)
            a,b,c=(v-v.mean(axis=0))[mesh["t"]].transpose(1,0,2)
            return abs(float(np.einsum("ij,ij",a,np.cross(b,c))))/6
    rows=[]
    for hand,g in [("FL","G2"),("FR","G6"),("RL","G6"),("RR","G2")]:
        old_top=volume(hand+"/AD01-"+g)+volume(hand+"/AD02-"+g)
        old_pad=sum(volume(hand+"/AD03_"+str(j)) for j in (1,2))
        old_grams=(old_top*1.01+4*volume("Base/Saddle_pillar24_1")*1.41+
                   4*volume("Base/M3x8_18")*7.9+old_pad*.48/.75)/1000
        metal=sum(v["volume"] for n,v in new.items() if n.startswith("AH_"+hand+"_"))
        polymer=new["AH01-"+hand+"-"+g]["volume"]
        shoe=new["AH02-"+hand]["volume"]
        grams=(polymer*1.15+metal*7.9+shoe*1.85)/1000
        rows.append([hand,g,polymer,metal,shoe,old_grams,grams,grams-old_grams])
    table(OUT/"ah-mass.csv","corner grade resin_mm3 hardware_mm3 seat_mm3 earlier_g current_g increase_g".split(),rows)


def pinout():
    """Actual-size A3 template, origin in top left of drawing."""
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    from matplotlib.patches import Rectangle,Circle
    from collections import defaultdict
    ports=defaultdict(list)
    for p in read(FAB/"service.csv"):ports[p["deck_pin"].split(".")[0]].append(p)
    fig=plt.figure(figsize=(420/25.4,297/25.4))
    ax=fig.add_axes((0,0,1,1),xlim=(0,420),ylim=(297,0))
    ax.axis("off")
    navy="#122e3c"
    grey="#577083"
    copper="#be421a"
    teal="#00736b"
    def text(x,y,s,size=9,color=navy,bold=False,align="left"):
        ax.text(x,y,s,fontsize=size,color=color,va="center",ha=align,
                weight="bold" if bold else "normal")
    def line(x,y,u,v,c=grey,w=.65):
        ax.plot([x,u],[y,v],color=c,lw=w)
    text(13,14,"TitanBot  /  AF01 AV",18,navy,True)
    text(85,14,"Connector and service map",16,teal,True)
    text(407,14,"A3  ·  1:1 at 100%  ·  PROTOTYPE",10,grey,True,"right")
    line(13,23,407,23)
    for side,y0,s in [("upper",88,-1),("lower",212,1)]:
        text(13,y0-53,("01   TOP" if s<0 else "02   UNDERSIDE"),11,teal,True)
        text(298,y0-53,("Rear at left     /     Gripper at right" if s<0 else "Flip around the long axis     /     Gripper at right"),9,grey,False,"right")
        ax.add_patch(Rectangle((13,y0-43),285,86,facecolor="#f4f7f8",edgecolor=navy,lw=.75))
        for x,y,d,r in MECH:
            ax.add_patch(Circle((166+x,y0+s*y),d/2,fc="white",ec=grey,lw=.55))
        for k,(_,x,y,d,h,t) in PADS.items():
            u,v=166+x,y0+s*y
            ax.add_patch(Circle((u,v),h/2,fc="white",ec="#8b9ea8",lw=.4))
        for ref,pins in ports.items():
            if pins[0]["side"]!=side:continue
            for i,pin in enumerate(pins):
                u=166+float(pin["x"])
                v=y0+s*float(pin["y"])
                if i==0:
                    ax.add_patch(Rectangle((u-1.06,v-1.06),2.12,2.12,fc=copper))
                    outward=1 if v>=y0 else -1
                    if ref=="PING":outward=-1
                    tx=u+dict(PING=1,CAM=-9,RR=-8,RL=-8).get(ref,-14)
                    ty=y0+(31 if side=='lower' or ref=='CAM' else 35)*outward
                    line(tx,ty-outward*3,u,v,teal,.7)
                    text(tx,ty,ref,10,teal,True,"center")
                else:ax.add_patch(Circle((u,v),1,fc=teal))
                ax.add_patch(Circle((u,v),.46,fc="white"))
    text(311,35,"XH contact order",13,navy,True)
    text(311,43,"Orange square marks pin 1 on the deck.",10,copper)
    for i,ref in enumerate(("BLE","FAN","CAM","FL","FR","RL","RR","ENCF","ENCR","PING")):
        y=55+i*17
        line(311,y-5,407,y-5,"#aabcc1")
        text(311,y,ref,10,teal,True)
        text(407,y,ports[ref][0]["side"].upper(),8,grey,False,"right")
        text(311,y+6,"     ".join(f"{j+1}  "+pin["net"] for j,pin in enumerate(ports[ref])),8.8)
    text(311,227,"Check before assembly",11,navy,True)
    for j,msg in enumerate(["Label both ends before mating.",
                            "Match A and B to the named motor.",
                            "Verify the mirrored encoder rows.",
                            "Disconnect the pack before service."]):
        text(311,235+6*j,msg,9,grey)
    line(13,267,407,267)
    line(13,281,113,281,navy,1)
    for x in range(13,114,10):line(x,278,x,282,navy,1)
    text(122,281,"Check this line measures 100 mm before using the sheet for fit.",10,grey)
    text(407,281,"AF   /   SERVICE     01",10,teal,True,"right")
    fig.savefig(FAB/"Pinout.pdf",metadata={"CreationDate":None,"Title":"TitanBot AF01 service map"})
    plt.close(fig)


if __name__=="__main__":
    layout()
    buying()
    making()
    resistance()
    service()
    compare()
    station_mass()
    pinout()
