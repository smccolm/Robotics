"""Compare the inboard-bank design after the J1 socket change with this installed loom."""
from collections import Counter,defaultdict
import csv,json
from .viewer_release import HERE,read,check_links

def table(name):
    with (HERE/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def save(name,rows):
    with (HERE/'checks'/name).open('w',encoding='utf-8',newline='') as f:
        out=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        out.writeheader()
        out.writerows(rows)

def evaluate():
    check_links()
    leads=read('af-wires')
    circuits=read('connections')
    parts=table('buy.csv')
    boards=[p for p in table('make.csv') if p['material']=='FR4']
    group=defaultdict(list)
    for a in leads:group[a['group']].append(a)
    counts=Counter()
    for p in parts:
        if p['quantity'].isdigit():counts[p['part_no']]+=int(p['quantity'])
    # Equal parts are one stock item regardless of circuit or assembly.
    consolidated=[]
    for pn in sorted(counts):
        if pn.startswith(('ZHR-','B4B-ZR','SZH-','SLW-','SSQ-','TSW-','XHP-','SXH-','PHR-','SPH-','M20-')):
            consolidated.append(dict(part=pn,per_robot=counts[pn],five_robots=5*counts[pn],
                    positions=' '.join(p['id'] for p in parts if p['part_no']==pn)))
    save('socket-order.csv',consolidated)
    assert counts['ZHR-4']==counts['B4B-ZR(LF)(SN)']==13 and counts['SZH-002T-P0.5']==52
    assert counts['SLW-104-01-G-S']==counts['TSW-104-05-G-S']==6
    # Dimensions for a forming board. Connector trims remain individual to each cable.
    rows=[]
    for g in sorted(group):
        for l in group[g]:
            i=l['circuit']
            spec=circuits[i-1]
            fine=0 if not g.startswith('NT') else 4.7 if int(g[-1])<2 else 3.95
            rows.append(dict(branch=g,pin=spec['pin'],name=l['name'],net=l['net'],source=l['start'],destination=l['end'],
                            awg=l['awg'],path_mm=l['mm'],bead_tail_mm=fine,allowance_mm=spec['allowance_mm']))
            assert float(spec['allowance_mm'])>=l['mm']+fine-.01
    save('loom.csv',rows)
    total=sum(r['path_mm']+r['bead_tail_mm'] for r in rows)
    previous=11892.705
    previous_lot=373.89
    lot=sum(float(r['USD']) for r in table('lots.csv'))
    current=dict(boards=sum(int(p['quantity']) for p in boards),artworks=len(boards),
        four_layer=sum(int(p['quantity']) for p in boards if p['route'].startswith('4 layers')),
        leads=len(rows),posts=sum(c['awg']=='post' for c in circuits),crimp_delta=20-64,
        lead_mm=round(total,3),fine_mm=round(sum(r['bead_tail_mm'] for r in rows),3),
        reduction_pct=round(100*(1-total/previous),2),bare_five_usd=round(lot,2))
    assert (current['boards'],current['artworks'],current['four_layer'])==(13,8,4)
    assert len(rows)==93 and current['posts']==82 and len(rows)+current['posts']==len(circuits)
    assert all(len(group['NT'+str(i)])==4 for i in range(5))
    # Incremental installed costs. Editable sensitivity inputs, NOT distributor prices.
    # Old parts: seven SM pairs, two Micro-Fit pairs, 64 crimps, one J3,
    # two banks, two covers and 12 fasteners. New: 5 ZH and 8 socket pairs.
    # Count the capacitor change as a delta for all three finished local bypasses.
    costs=[]
    for rate in (0,20,40):
        for stack in (.75,1.5,3.,5.):
            recovered=(previous_lot-lot)/5 + .22*(previous-total)/1000 + 7*.85+2*1.20+64*.10+1.20+4*.45+12*.12
            expense=5*.85+20*.10+8*stack+3*.40
            # Only changed operations. Conservative time credit for 44 fewer crimps,
            # charge all 64 new through-hole joints even though some replace terminations.
            minutes=(44*20+9*20+12*12-64*8-3*45)/60
            labour=minutes*rate/60
            costs.append(dict(labor_USD_per_h=rate,socket_pair_USD=stack,
                  avoided_USD=round(recovered,3),added_USD=round(expense,3),
                  labor_credit_USD=round(labour,3),saving_per_robot_USD=round(recovered-expense+labour,3),
                  break_even_socket_pair_USD=round((recovered-expense+labour)/8+stack,3)))
    save('cost-sensitivity.csv',costs)
    res=dict(baseline=dict(boards=16,artworks=9,leads=137,posts=60,lead_mm=previous,bare_five_usd=previous_lot),
             current=current,branches={k:round(sum(l['mm'] for l in v),3) for k,v in sorted(group.items())})
    (HERE/'checks/consolidation.json').write_text(json.dumps(res,indent=2)+'\n',encoding='utf-8',newline='\n')
    # Keep detailed radius and access limits alongside the cut schedule.
    motion=read("service")
    rep=motion["report"]
    assert set(rep["bends"])=={r["name"] for r in rows}
    detail=[]
    for row in rows:
        n=row["name"]
        r,target=rep["bends"][n]
        flags=[(i,t,a) for i,t,k,x,y,a,stat in rep["findings"] if k=="bend" and x==n]
        worst=min(flags,key=lambda item:item[-1]) if flags else None
        detail.append(dict(branch=row["branch"],name=n,screen_mm=target,min_mm=r,
            installed="check" if any(i==0 for i,t,a in flags) else "clear",
            motion="check" if r<target else "clear",
            stage=rep["stages"][worst[0]]["label"] if worst else "",
            travel_fraction=worst[1] if worst else ""))
    save("bend-review.csv",detail)
    return current

if __name__=='__main__':print(evaluate())
