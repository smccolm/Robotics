"""Exactly one build. All unit tiers are quantity one. Freight provisions in CAD."""
from design import *
import csv
from collections import defaultdict

def budget():
    prices=json.loads((ROOT/'sourcing.json').read_text(encoding='utf8'))
    rows=prices['items']
    prints=json.loads((CAD/'prints.json').read_bytes())
    for code,part in prints.items():
        grams=part['cm3']*CONFIG['density']
        rate=CONFIG['resinLitreCAD']/(1000*CONFIG['liquidDensity'])
        rows.append(dict(id=code,name=part['name'],group=part['group'],qty=part['qty'],
                         unit=grams*(1+CONFIG['waste'])*rate,mass=grams*part['qty'],shop='CAD Micro',
                         stock='listed',used_g=grams*(1+CONFIG['waste'])*part['qty']))
    vendors=prices['shops']
    groups={g:dict(label=l,cad=0,grams=0) for g,l in [('frame','Cradle'),('drive','Four drive stations'),
        ('power','Energy & charger'),('control','Controller'),('vision','Video and radio'),('loom','Wiring & protection'),('bench','Build tools')]}
    totals=defaultdict(float)
    for r in rows:
        sku=r['id']
        r['url']=prices['sources']['ALPHA' if sku in prints else 'MS' if sku.startswith('MS') else sku]
        r['currency']=vendors[r['shop']][1]
        r['cad']=r['unit']*r['qty']*(prices['fx'] if r['currency']=='USD' else 1)
        totals[r['shop']]+=r['cad']
        g=groups[r['group']]
        g['cad']+=r['cad']
        g['grams']+=r['mass']
        r['mass_basis']='CAD density' if sku in prints else 'published' if sku in ['MOT','WH','HUB','CAM','BAT'] else 'estimate'
    goods=sum(totals.values())
    shipping=sum(v[0] for v in vendors.values())
    other=sum(prices['reserves'].values())
    fx=sum(totals[k]+v[0] for k,v in vendors.items() if v[1]=='USD')*prices['fxFee']
    projected=goods+shipping+other+fx
    tax=prices['gst']+prices['pst']
    # Allocate common charges by purchase value, vendor freight within that order.
    for g in groups.values():g['landed']=0
    for r in rows:
        vendor=r['shop']
        fr=vendors[vendor][0]*r['cad']/totals[vendor]
        r['landed']=((r['cad']+fr)*(1+(prices['fxFee'] if r['currency']=='USD' else 0))
                     +other*r['cad']/goods)*(1+tax)
        groups[r['group']]['landed']+=r['landed']
    with (OUT/'orders.csv').open('w',encoding='utf-8',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=[*prices['items'][0],'used_g'])
        writer.writeheader()
        writer.writerows(rows)
    return {**prices,'goods':goods,'grams':sum(g['grams'] for g in groups.values()),'groups':groups,
            'shipping':shipping,'fees':other,'conversion':fx,'gstCAD':projected*prices['gst'],
            'pstCAD':projected*prices['pst'],'landed':projected*(1+tax),'orders':totals,
            'bottle':(projected+CONFIG['resinLitreCAD']-totals['CAD Micro'])*(1+tax)}
if __name__=='__main__':
    b=budget()
    print({k:round(v,3) for k,v in b.items() if isinstance(v,float)})
    print(b['groups'])
