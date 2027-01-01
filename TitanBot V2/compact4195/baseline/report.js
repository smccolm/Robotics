"use strict";

const $ = id => document.getElementById(id);
const fixed = n => n.toFixed(2);
const money = n => 'C$' + n.toLocaleString('en-CA', {minimumFractionDigits:2, maximumFractionDigits:2});
const sum = rows => rows.reduce((a,b) => a+b, 0);
const {groups, prices, cadPerUSD, simulation, revision} = baseline;
const keys = Object.keys(groups);
const probe = 'Q-4 / Semitec 223F micro probes';
const repo = file => new URL(file, 'https://github.com/smccolm/Robotics/' +
  (file.endsWith('/') ? 'tree/' : 'blob/') + revision + '/TitanBot%20V2/compact4195/').href;
const link = (label, url) => url ? '<a href="'+url+'">'+label+'</a>' : label;
const refs = files => Object.entries(files).map(([name,file])=>link(name,repo(file))).join(' ');
const rows = keys.flatMap(k=>groups[k].cost);
const baseMotor = groups.drive.weight.find(r=>r[2]==='Proxy')[1]/4;
const toCAD = currency => currency==='USD' ? cadPerUSD : 1;
const defaultQuote = Object.fromEntries(Object.entries(prices).map(([key,[,,currency,unit]])=>
  [key,key===probe ? +(unit*toCAD(currency)).toFixed(2) : unit]));
let quote;
let motor;

$('hero').src = 'compactAF.png';
$('sha').textContent = revision;
document.querySelectorAll('[data-file]').forEach(a=>a.href=repo(a.dataset.file));
$('boards').innerHTML = baseline.boards.map(b=>{
  const path='boards/'+b.name+'/'+b.name;
  const files={Schematic:path+'.kicad_sch',PCB:path+'.kicad_pcb',CAM:'cam/'+b.name+'/',
    Job:'cam/'+b.name+'/'+b.name+'-job.gbrjob',DRC:'checks/'+b.name+'-drc.txt'};
  return '<tr><td><b>'+b.id+'</b> · '+b.role+'</td><td>'+b.count+'</td><td>'+b.layers+
    '</td><td>'+b.size.replace('x',' × ')+'</td><td class="refs">'+refs(files)+'</td></tr>';
}).join('');

for (const [i,k] of keys.entries()) {
  const g=groups[k];
  const article=document.createElement('article');
  article.id=k;
  article.innerHTML='<div class="label"><h3>'+g.name+'</h3><strong id="amount-'+k+'"></strong></div>'+
    '<p>'+g.description+'</p><div class="links">'+refs(g.sources)+'</div>'+
    '<details class="screen"><summary>Line items and mass assumptions</summary>'+
    '<div class="line" id="line-'+k+'"></div><a href="#overview">Return to totals ↑</a></details>';
  $(i<6?'mechanical':'electrical').append(article);
}

const inputs={};
for (const [item,[basis,quantity,cur]] of Object.entries(prices)) {
  const row=$('inputs').insertRow();
  const url=rows.find(r=>r[5]===item)?.[3] || (basis==='Charger'?repo('Battery.md'):'');
  row.insertCell().innerHTML=link(item,url);
  row.insertCell().textContent=basis;
  row.insertCell().textContent=quantity;
  const unit=row.insertCell();
  unit.textContent=(item===probe?'CAD':cur)+' ';
  const input=document.createElement('input');
  input.type='number';
  input.step='any';
  input.min=0;
  input.setAttribute('aria-label',item+' unit price');
  input.oninput=()=>{
    quote[item]=Math.max(0,input.valueAsNumber||0);
    if (item===probe) $('probe').value=quote[item];
    render();
  };
  unit.append(input);
  inputs[item]={input,total:row.insertCell()};
}

function table(items,kind) {
  return '<table><thead><tr><th>Item</th><th>Basis</th><th>'+kind+'</th></tr></thead><tbody>'+
    items.slice().sort((a,b)=>b[1]-a[1]).map(([name,value,basis,url])=>
      '<tr><td>'+link(name,url)+'</td><td>'+basis+'</td><td>'+fixed(value)+'</td></tr>'
    ).join('')+'</tbody></table>';
}

function render(){
  const totals={};
  for (const [key,[basis,n,cur]] of Object.entries(prices)) {
    const cost=n*quote[key]*(key===probe?1:toCAD(cur));
    inputs[key].total.textContent=fixed(cost);
    totals[basis]=(totals[basis]||0)+cost;
  }
  const data=keys.map(k=>{
    const g=groups[k];
    // Apportion a revised group price across the original subassemblies.
    const costs=g.cost.map(([name,value,basis,url,extra,item])=>{
      const cost=value*quote[item]/defaultQuote[item];
      const premium=k==='wheel'?value+extra-cost:extra*quote[item]/defaultQuote[item];
      return [name,cost,basis,url,premium];
    });
    const weights=g.weight.map(row=>row[2]==='Proxy' ? ['Four 4195 motors at '+motor+' g each',4*motor,...row.slice(2)] : row);
    const cost=sum(costs.map(r=>r[1])),weight=sum(weights.map(r=>r[1])),extra=sum(costs.map(r=>r[4]));
    $('amount-'+k).textContent=money(cost)+'  ·  '+fixed(weight)+' g';
    $('line-'+k).innerHTML=table(costs,'CAD')+table(weights,'Grams');
    return {k,name:g.name,cost,weight,extra};
  });
  const total=key=>sum(data.map(d=>d[key]));
  const mass=total('weight'),cost=total('cost'),premium=total('extra'),sim=sum(Object.values(simulation));
  const kit=cost+totals.Charger,first=kit+premium;
  const wheelExtra=data.find(d=>d.k==='wheel').extra;
  $('robot').textContent=money(cost);
  $('est').textContent=mass.toFixed(1)+' g';
  $('sim').textContent=sim.toFixed(1)+' g';
  $('first').textContent=money(first);
  const changed=motor!==baseMotor || Object.keys(quote).some(k=>quote[k]!==defaultQuote[k]);
  $('mode').textContent=changed?'Scenario only. The saved baseline is unchanged.':'Showing saved baseline assumptions.';
  $('scenario').textContent=(changed?'Scenario':'Baseline')+' · Robot '+money(cost)+' · First purchase '+money(first);
  const bar=(d,key)=>{
    const max=Math.max(0,...data.map(r=>r[key]));
    const percent=max?Math.max(0,100*d[key]/max):0;
    return '<td><span class="track"><i style="width:'+percent+'%"></i></span>'+
      '<span class="num">'+fixed(d[key])+'</span></td>';
  };
  $('summary').innerHTML=data.sort((a,b)=>b[$('order').value]-a[$('order').value]).map(d=>
    '<tr data-key="'+d.k+'"><td>'+link(d.name,'#'+d.k)+'</td>'+bar(d,'cost')+bar(d,'weight')+
    '<td>'+(d.extra?fixed(d.extra):'–')+'</td></tr>').join('');
  $('total').innerHTML='<tr><th>Robot</th><th>'+fixed(cost)+'</th><th>'+fixed(mass)+'</th><th>'+fixed(premium)+'</th></tr>';
  $('buy').textContent='The off-board charger and cables add '+money(totals.Charger)+', bringing the kit to '+money(kit)+
    '. Buying full lots adds '+money(premium-wheelExtra)+' for four spare PCB sets and '+money(wheelExtra)+
    ' for wheel stock. These extras stay off the robot.';
  $('basis').textContent='The robot includes '+money(totals.Catalogue)+' in catalogue references, '+money(totals.Project)+
    ' in project estimates, '+money(totals.Allowance)+' in grouped allowances and '+money(totals.Unquoted)+' for unquoted probes.';
  $('difference').textContent=Object.entries(simulation).map(([label,value])=>label+' '+fixed(value)+' g').join(' · ')+
    '. The 60 g pack adjustment is an increment over an earlier pack. The chassis combines multiple assemblies. The simulator is '+
    fixed(Math.abs(sim-mass))+' g '+(sim>=mass?'heavier':'lighter')+' than the parts estimate. Weigh the completed robot before revising the drive and impact models.';
}

function reset(){
  quote={...defaultQuote};
  motor=baseMotor;
  $('motor').value=motor;
  $('probe').value=quote[probe];
  $('order').value='cost';
  for(const key in inputs)inputs[key].input.value=quote[key];
  render();
}
$('summary').onclick=e=>{
  const tr=e.target.closest('tr');
  if(!tr || e.ctrlKey || e.metaKey || e.shiftKey)return;
  const target=$(tr.dataset.key);
  target.querySelector('details').open=true;
  location.hash=target.id;
};
$('probe').oninput=()=>{
  quote[probe]=Math.max(0,$('probe').valueAsNumber||0);
  inputs[probe].input.value=quote[probe];
  render();
};
$('motor').oninput=()=>{motor=Math.max(0,$('motor').valueAsNumber||0);render();};
$('reset').onclick=$('restore').onclick=reset;
$('order').onchange=render;
reset();
