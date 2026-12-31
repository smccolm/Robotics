"""As-installed display meshes. Compact rim halves, turbine inserts and roller cores replace the corresponding source solids."""
from compact_source import CACHE, ROOT, FAB, OUT, WHEELS, np, json, re, cache, sha256
from deck import layout, PADS, save
from collections import Counter
from compact_rims import fitted_rim, REPLACED, ROLLER

PARTS=ROOT/".cache/af-parts"
ZERO=(0,0,0)


def placement(path):
    g,n=path.split("/")
    if g=="Servo" and n.startswith("AA01_J3") and "_post_" not in n:return
    if g in WHEELS:
        if n.startswith(("AD01","AD02","AD03")):return
        return "drive",ZERO
    if g=="Thermal" and re.fullmatch(r"(Bead|Bond)-[0-9]",n):return
    if g=="Harness" or (g=="PackLeads" and n.startswith(("W003","W014"))):return
    if g=="Thermal" and re.match(r"[PQ]\d[AB]$",n):return
    if g=="Permit" and n.startswith(("Permit_loom","Return_","Permit_lead_")):
        # The AHCT IC leads still belong to the board. Discard cable tails only.
        if n.startswith("Permit_lead_") and (7<=int(n.split("_")[-1])<=20 or int(n.split("_")[-1])>=25):return "electronics",ZERO
        return
    if g=="Base":
        if n.startswith(("DRV8833_","Bridge_QFN_","Bridge_input_","Bridge_bypass_","Bridge_ceramic_")):return
        if n.startswith(("ACM_plate_","BLE_rail_")):return  # fused in AU01
        if n.startswith(("MG90D_pigtail_","USB_")):return  # Fitted jackets and open Micro-B receptacles below.
        if n.startswith("WROOM_shield_"):return  # Replaced by the notched 1U in Deck.step.
        if n.startswith(("R2851_","Saddle_pillar24_","Pan_hub_","Camera_mount_","Camera_ESP32_","Lens_")):return
        if n.startswith("M3x8_") and int(n[5:]) in range(18,49,2):return
        if re.fullmatch(r"M1\.6x5_[1256]",n):return "electronics",(0,0,-.014)
        if n.startswith(("Bridge_1","Controller_carrier","Logic_pillar14","Cable_","Power_tails",
                         "Power_collar","Converter_carrier","Monitor_PEEK","Monitor_Bond","Fuse_cradle")):return
        if re.fullmatch(r"(M3x8_(49|50|51|52)|M3x6_[1-4]|22_way_[12]|Socket_tails_[12])",n):return
        if n.startswith(("22_way","Socket_tails","DevKit_","ESP32_S3","USB","WROOM","Axial_R","Lead_R","Bypass_")):
            return "electronics",(17.93 if "_R9_" in n else 0,0,-15.6)
        if n in {"MPU6500_1","QMC5883_1","Compass_riser_1"}:return
        if n=="Fused_input_1":return "electronics",(.5,1,0)
        if n in {f"M3x8_{i}" for i in (55,57,58,60,61,62,64,66,68,70)} or n.startswith(("M2x12","M2_nut","M3_nut")):return "roof",ZERO
        if n.startswith(("ACM_plate","Blower","UFL","RF_","2G4","Impeller","Outlet","BLE","HM10","Tool_bridge",
                         "MG90D_shell_3","MG90D_boss_3","MG90D_pigtail_3","MG90D_spline_3","Pan_","Camera","Lens","M4","M2x4")):
            return "roof",ZERO
        if n.startswith(("DRV","Bridge_","Local_","Monitor","Permit","R2851","R2849","M1.6")):return "electronics",ZERO
    if g in ("Servo","Permit","Thermal"):return "electronics",ZERO
    return "frame",ZERO


def objects():
    import devkit, servo_exits
    if not (CACHE/"index.json").exists():cache()
    for n,r in json.loads((CACHE/"index.json").read_bytes()).items():
        move=placement(n)
        if not move:continue
        group,offset=move
        if group=="drive" and n.split("/")[1].startswith(REPLACED):
            shape=fitted_rim(n)
            points,faces=shape.tessellate(.018,.36) if n.split("/")[1].startswith(ROLLER) else shape.tessellate(.008,.13)
            assert len(points)<65536 or not n.split("/")[1].startswith(ROLLER)
            v=np.asarray([p.toTuple() for p in points],dtype="<f4")
            t=np.asarray(faces,dtype="<u4")
            path=PARTS/(n.replace("/","-")+".npz")
            np.savez(path,v=v,t=t)
            yield n,group,r["color"],path,np.zeros(3),{}
            continue
        color = devkit.MASK if n=="Base/ESP32_S3_1U_1" else r["color"]
        yield n,group,color,CACHE/(str(r['i'])+".npz"),np.array(offset),r
    from pan_cad import CACHE as am
    for n,r in json.loads((OUT/"am-parts.json").read_bytes()).items():
        yield n,"roof",r["color"],am/(n+".npz"),np.zeros(3),r
    from ak_cad import CACHE as ak
    for n,r in json.loads((OUT/"ak-parts.json").read_bytes()).items():
        group="roof" if n.startswith("AK_PAN") else "frame"
        yield n,group,r["color"],ak/(n+".npz"),np.zeros(3),r
    for n,r in json.loads((PARTS/"index.json").read_bytes()).items():
        group="switch" if n.startswith(("MAIN","CUT","AF02","AF03","AF04")) else (
              "deck" if n=="AF01" else "frame" if n.startswith(("Post","AF05","AF06")) else "electronics")
        if n in ("ServoPlug_0","AU01"):group="roof"
        if n.startswith("AH"):group="frame"
        if n in ("AQ_ferrule","AQ_plug","AQ_crimp"):group="roof"
        yield n,group,r["color"],PARTS/(n+".npz"),np.zeros(3),r

    from compact_ends import joints
    from compact_source import mesh
    from power_entry import replacements
    from compact_probes import bodies
    for n,body,color in bodies():
        v,t=mesh(body)
        path=PARTS/(n.split("/")[1]+".npz")
        np.savez(path,v=v,t=t)
        yield n,"electronics",color,path,np.zeros(3),{}
    for n,(body,color) in replacements().items():
        v,t=mesh(body)
        path=PARTS/(n.split("/")[1]+".npz")
        np.savez(path,v=v,t=t)
        yield n,"electronics",color,path,np.zeros(3),{}
    runs=json.loads((OUT/"af-wires.json").read_bytes())
    for n,body,color in (*devkit.parts(),*servo_exits.parts(runs)):
        group = ("roof" if n.startswith(servo_exits.PREFIX+"3_") else "frame") if n.startswith(servo_exits.PREFIX) else "electronics"
        v,t=mesh(body)
        path=PARTS/(n.split("/")[1]+".npz")
        np.savez(path,v=v,t=t)
        yield n,group,color,path,np.zeros(3),{}
    for w in runs:
        for n,body,color in joints(w):
            v,t=mesh(body)
            path=PARTS/(n+".npz")
            np.savez(path,v=v,t=t)
            group="roof" if w["group"] in ("PAN","BLE","FAN") else "electronics"
            yield n,group,color,path,np.zeros(3),{}

def generate():
    layout()
    parts=[]
    counts=Counter()
    payload=bytearray()
    for n,group,color,path,delta,meta in objects():
        with np.load(path) as d:
            v=d["v"]+delta
            t=d["t"]
        lo=v.min(axis=0)
        size=np.ptp(v,axis=0)
        step=np.maximum(size,1e-4)/65535
        q=np.rint((v-lo)/step).astype("<u2")
        assert np.abs(q*step+lo-v).max()<.003
        payload.extend(bytes((-len(payload))%4))
        off=len(payload)
        payload.extend(q.tobytes())
        payload.extend(bytes((-len(payload))%4))
        idx=len(payload)
        payload.extend(t.astype("<u2" if len(v)<65536 else "<u4").tobytes())
        parts.append([n,group,color,len(v),t.size,lo.tolist(),step.tolist(),off,idx])
        if group=="drive":
            assert np.all(delta==0)
            counts[n.split("/")[0]]+=1
    assert counts==Counter(dict.fromkeys(WHEELS,67))
    data=FAB/"compact.bin"
    data.write_bytes(payload)
    print(len(parts),len(payload),counts)
    annotate(dict(sha256=sha256(payload).hexdigest(),mm_error_max=.003,
                  drives=dict(counts),parts=parts,pads=PADS))


def annotate(model):
    import devkit
    model.update(legends=list(devkit.legends()),screen=list(devkit.screen()))
    save("af-model.json",model)

if __name__=="__main__":
    generate()
