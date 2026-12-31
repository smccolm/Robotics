const $ = (id) => document.getElementById(id),
  all = (selector) => [...document.querySelectorAll(selector)];
const read = async (url) => {
  const r = await fetch('/' + url + '.json');
  if (!r.ok) throw new Error(url);
  return r.json();
};
const fixed = (v, n = 2) => Number(v).toFixed(n),
  pct = (v) => fixed(v * 100, 1) + '%';
let sim,
  ws,
  render = () => {},
  tab = 'compact',
  option = 0,
  cursor = [0.53, 0.38],
  data = {};
const keys = new Set(),
  inputs = all('[data-key]'),
  down = (k) => Number(keys.has(k));
function send(op, params = {}) {
  if (ws?.readyState === 1) ws.send(JSON.stringify({ op, ...params }));
}
function hold(k, press) {
  if (press && manual()) keys.add(k);
  else keys.delete(k);
  inputs.find((el) => el.dataset.key === k)?.classList.toggle('pressed', keys.has(k));
}
function clear() {
  for (const k of [...keys]) hold(k, false);
  $('pan').value = $('grip').value = 0;
}
const manual = () => sim?.owner && !sim.demo && !(sim.jaw_phase>=4) && tab === 'twin';
function neutral(op) {
  if ((op === 'test' || op === 'arm') && !$('photographs').hidden)
    document.querySelector('[data-view="arena"]').click();
  clear();
  send(op);
}
function refresh() {
  if (sim?.owner)
    send('axes', {
      axes: [
        down('w') - down('s'),
        down('a') - down('d'),
        down('q') - down('e'),
        $('pan').value / 100,
        $('grip').value / 100,
      ],
    });
}
for (const b of inputs) {
  const key = b.dataset.key;
  b.onpointerdown = (e) => {
    b.setPointerCapture(e.pointerId);
    hold(key, true);
    refresh();
  };
  b.onlostpointercapture =
    b.onpointercancel =
    b.onpointerup =
      () => {
        hold(key, false);
        refresh();
      };
  b.oncontextmenu = (e) => e.preventDefault();
}
window.addEventListener('keydown', (e) => {
  if (e.ctrlKey || e.altKey || e.metaKey || e.repeat) return;
  if (e.key === 'Escape') {
    neutral('stop');
    return;
  }
  if (!manual()) return;
  if ('qweasd'.includes(e.key.toLowerCase())) hold(e.key.toLowerCase(), true);
});
window.addEventListener('keyup', (e) => hold(e.key.toLowerCase(), false));
window.addEventListener('blur', () => {
  if (sim?.owner && !sim.demo) neutral('stop');
  clear();
});
document.addEventListener('visibilitychange', () => {
  if (document.hidden && sim?.owner) neutral('stop');
});
for (const id of ['stop', 'reset', 'test', 'arm']) $(id).onclick = () => neutral(id);
for (const op of ['payload', 'narrow', 'wide']) $(op).onclick = () => {
  document.querySelector('[data-view="gripper"]').click();
  neutral(op);
};
$('jawAction').onclick = () => {
  if (sim?.jaw_phase===3) {
    neutral('arm');
  } else if (sim?.jaw_phase===1 || sim?.jaw_phase===5) {
    clear();
    send(sim.jaw_phase===1?'inspect':'release',{session:sim.session});
  }
};
$('rail').onchange = (e) => send('supply', { mode: e.target.value });
$('fault').onchange = (e) => send('fault', { name: e.target.value });
setInterval(refresh, 60);
const metrics = [
  ['Speed', 'm/s'],
  ['Heading', '°'],
  ['Pack', 'V'],
  ['Draw', 'A'],
  ['Board', '°C'],
  ['Radio', 'dBm'],
  ['Blower', 'rpm'],
  ['Outlet', 'CFM'],
];
$('meters').innerHTML = metrics
  .map(
    ([name, unit]) =>
      '<div class="metric"><small>' + name + '</small><b><span>—</span> <i>' + unit + '</i></b></div>',
  )
  .join('');
const values = all('.metric span');
const isBearing = s => ['rolling','thick','thermal','paired','response','recovery','verified','bleed','drain','series','loop','edge'].includes(s?.rail);
function update(s) {
  if (sim?.owner && !s.owner) clear();
  const swapped = sim?.rail !== s.rail || sim?.mobile !== s.mobile || !!sim?.level !== !!s.level;
  sim = s;
  if (swapped) {
    const paired=['paired','response','recovery','verified','bleed','drain','series','loop','edge'].includes(s.rail);
    $('kitSheet').href=paired?'/Paired.pdf':'/Thermal.pdf';
    $('kitSheet').textContent=paired?'Q01 schematic ↗':'P01 schematic ↗';
    $('kitStep').href=paired?'/Q01-sensors.step':'/P01-sensors.step';
    $('kitBom').href=paired?'/paired-bom.csv':'/thermal-bom.csv';
    $('kitLeads').href=paired?'/paired-leads.csv':'/thermal-leads.csv';
    $('kitTile').hidden=!paired;
    for(const k of ['pair_split','pair_alias','both_lift']) $('fault').querySelector('option[value="'+k+'"]').disabled=!paired;
    const keyed = s.rail === 'keyed', seated = s.rail === 'seated';
    const drain=['drain','series','loop','edge'].includes(s.rail), bleed=s.rail==='bleed', loop=['loop','edge'].includes(s.rail), edge=s.rail==='edge', pcb=edge?'/Edge':loop?'/Loop':drain?'/Drain':bleed?'/Bleed':'/Window';
    $('returnPdf').hidden=$('returnStep').hidden=!loop;
    $('gatePdf').textContent=edge?'AA01 PDF ↗':loop?'Z01 PDF ↗':'Schematic ↗';
    $('gateStep').textContent=edge?'AA01 STEP ↓':loop?'Z01 STEP ↓':'STEP ↓';
    $('gateKit').href=s.level?'/ad/kit.csv':s.mobile?'/ac-kit.csv':edge?'/aa-kit.csv':loop?'/z-kit.csv':drain?'/x-kit.csv':bleed ? '/w-kit.csv' : '/v-kit.csv';
    $('gatePcb').href=pcb+'.kicad_pcb';
    $('gateStep').href=pcb+'.step';
    $('gatePdf').href=pcb+'.pdf';
    $('gateLoad').href=edge?'/aa-loads.csv':loop?'/z-loads.csv':s.rail==='series'?'/y-loads.csv':drain?'/x-loads.csv':bleed?'/w-loads.csv':'/u-screen.csv';
    $('gateGaps').href=edge?'/aa-jackets.csv':loop?'/z-jackets.csv':drain?'/x-jackets.csv':bleed?'/w-jackets.csv':'/u-jackets.csv';
    // Header files always refer to the named AE installation. Keep earlier
    // profile drawings separately available in Parts & fabrication.
    updateChecks();
    if (tab === 'catalog') showCatalog();
  }
  render(s);
  $('trip').textContent = s.brake ? 'Braking' : s.demo ? 'Testing' : s.trip;
  const cool=s.cooling;
  const entry=s.local_C?60:58.5;
  $('localKit').hidden=!s.local_C;
  for(const k of ['open_ntc','hot_ntc']) $('fault').querySelector('option[value="'+k+'"]').disabled=!s.local_C;
  const inhibited=s.guard?.cause || cool && (!cool.tach_ok || !cool.probe_ok || cool.rise_C>entry);
  $('test').disabled = $('arm').disabled = s.busy || s.brake || !s.signal || !!s.payload || !!inhibited;
  for(const k of ['tach','probe']) $('fault').querySelector('option[value="'+k+'"]').disabled=!cool;
  $('payload').disabled = s.busy || !!s.payload || s.brake || s.fault !== 'clear';
  $('reset').disabled = $('fault').disabled = s.busy && !s.owner;
  $('fault').value = s.fault;
  $('rail').disabled = $('payload').disabled;
  $('opening').hidden = s.rail !== 'installed';
  const j=s.jaw_phase || 0, held=j>=3;
  $('recovery').hidden=!j;
  $('pan').disabled=$('grip').disabled=held;
  for(const k of inputs)k.disabled=held;
  if(j) {
    const action=$('jawAction');
    const loaded=!!s.payload;
    $('test').disabled ||= j!==2;
    $('payload').disabled ||= j!==2;
    $('arm').disabled ||= j!==2;
    $('jawStage').textContent=['','Inspect jaws','Jaws checked','Grip pending','Neutral check','Release ready','Opening jaws'][j];
    action.hidden=j===2 || j===4 || j===6 || (j===1 && loaded);
    action.textContent=j===1?'Jaws checked':j===3?'Arm at neutral':'Release token';
    action.disabled=!!inhibited || s.fault!=='clear' || s.brake || (j===5?!s.owner:s.busy);
    const z=loaded?' · ΔZ '+fixed(s.payload.z,1)+' mm':'';
    $('jawHint').textContent=[
      '',
      loaded?(s.payload.z < -25?'Token clear. Reset for a new run.':'Inspect the jaws. Token clearance unconfirmed.'):
        'Check the catch tray and support the load before enabling motion.',
      'Run the 50 g trial to test holding the token after radio loss.',
      s.fault!=='clear'?'Clear the fault below. The jaw signal is off.':'Verify the load is supported. Neutral arm keeps the outputs off.',
      'Checking 300 ms of neutral commands. Outputs are off.',
      'Release only over the catch surface. Drive commands are locked.',
      'Wheel commands zero. Pan signal off.'
    ][j]+z;
  }
  const gate=s.gate;
  $('fault').querySelector('option[value="contact"]').disabled=!['drain','series','loop','edge'].includes(s.rail);
  $('fault').querySelector('option[value="wire"]').disabled=!['loop','edge'].includes(s.rail);
  $('gateStats').hidden=!gate;
  for(const k of ['pwm_stop','pwm_flip'])
    $('fault').querySelector('option[value="'+k+'"]').disabled=!gate || !s.owner || j===4 || j===5;
  if(gate) {
    const pulses=gate.counts ? gate.counts.map(n=>fixed(n*20000/4096,1)).join(' / ')+' µs' : 'off';
    const state=gate.drain_trip?'Contact trip latched':gate.latched?'Bus fault latched':gate.run?'Passing frames':gate.power?'Power on':gate.voltage>.5?'Discharging':'Power off';
    $('gateState').textContent=(s.level?'AD · ':s.mobile?'AC · ':s.rail==='edge'?'AA · ':s.rail==='loop'?'Z · ':s.rail==='series'?'Y · X01 · ':s.rail==='drain'?'X · ':s.rail==='bleed'?'W · ':'V · ')+state;
    $('gateReading').textContent='Gate '+Number(gate.run)+'  ·  RC '+fixed(gate.rc,2)+' V  ·  '+gate.delivered+' pairs'+
      '\nLeft / right   '+pulses+'\nVOUT '+fixed(gate.voltage,2)+' V · '+(['series','drain','loop','edge'].includes(s.rail)?(gate.dark?'Closed ':'Open ')+fixed(gate.bleed_mA,1)+' mA\nOptical drive '+fixed(gate.led_mA,1)+' mA':s.rail==='bleed'?'Bleed '+fixed(gate.bleed_mA,1)+' mA':'Bus '+fixed(gate.read_us/1000,2)+' ms');
    if(['loop','edge'].includes(s.rail)){
      $('gateReading').textContent+='\nGPIO39 '+(gate.gpio39?'high':'low')+(gate.locked?' · Drive locked':'');
      if(gate.edge)$('gateReading').textContent+='\nJaw transfers '+gate.handoffs+' · Mixed '+gate.split;
      if(gate.locked || !gate.gpio39){
        $('test').disabled=$('arm').disabled=$('payload').disabled=true;
        $('jawAction').hidden=true;
        $('jawHint').textContent='Drive inhibited. Support the load and clear the fault. Reset the simulation before inspecting the jaws again.';
      }
    } else if(gate.drain_trip){
      $('jawHint').textContent='X01 cut power and cleared PWM. Controller feedback is unavailable on the real harness. Support the load before resetting.';
    }
    if(gate.latched){
      $('test').disabled=$('arm').disabled=$('payload').disabled=true;
      $('jawAction').hidden=true;
      $('jawHint').textContent='PWM transfer failed. Support the load, reset the simulation and check the jaws again.';
    }
  }
  $('wide').disabled = $('narrow').disabled = $('payload').disabled;
  if (document.activeElement !== $('rail') || $('rail').disabled) $('rail').value = s.level?'levelled':s.mobile?'mobile':s.rail;
  $('adStats').hidden=!s.level;
  if(s.level){
    const parent=$('adForces');
    if(!parent.children.length)for(const name of ['FL','FR','RL','RR']){
      const row=document.createElement('div');
      const gauge=document.createElement('meter');
      gauge.max=12;
      gauge.setAttribute('aria-label',name+' wheel load, N');
      row.append(name,gauge,document.createElement('span'));
      parent.append(row);
    }
    s.level.loads.forEach((n,i)=>{
      const row=parent.children[i];
      row.firstElementChild.value=n;
      row.lastElementChild.textContent=n.toFixed(2);
    });
  }
  $('ticks').textContent = s.ticks.map((n,i) => ['FL','FR','RL','RR'][i]+' '+n).join('  ·  ');
  $('counter').title = 'Relative wheel to shaft angle · ' +
    (s.play_deg || []).map((v,i) => ['FL','FR','RL','RR'][i]+' '+fixed(v,2)+'°').join(' · ') +
    '\nPeak pull · ' + (s.pull_N || []).map(v => fixed(v,2)+' N').join(' · ');
  $('vm').textContent = fixed(s.VM) + ' V';
  $('powerSample').hidden = !s.power;
  if (s.power) {
    const p = s.power;
    $('powerSample').textContent = (gate?'Terminal '+fixed(Math.min(p.servo_V,gate.voltage),3):'Servo '+fixed(p.servo_V,3)) + ' V · ' + fixed(p.servo_A) +
      ' A\nInput margin ' + fixed(p.servo_margin_V,3) + ' V · Logic ' + fixed(p.logic_V,3) + ' V';
    if (s.bearing) $('powerSample').textContent += '\nRoller peak ' + fixed(s.bearing.peak_N,1) + ' N · ' + fixed(s.bearing.drag_Nmm,3) + ' N mm';
    if(s.local_C){
      const row=values=>values.map(v=>fixed(v,1)).join(' / ');
      const readings=s.local_C.length===10?'A  '+row(s.local_C.slice(0,5))+'\nB  '+row(s.local_C.slice(5)):row(s.local_C);
      const delta=s.local_C.length===10?Math.max(...s.local_C.slice(0,5).map((v,i)=>Math.abs(v-s.local_C[i+5]))):0;
      $('powerSample').textContent+='\nTach '+(cool.tach_ok?cool.rpm+' rpm':'unverified')+
        ' · '+(cool.probe_ok?'Peak '+fixed(cool.reading_C,1)+' °C':'Invalid sample')+
        (cool.probe_ok?'\nR / L / Logic / Servo / Motor · °C\n'+readings:
          delta>=8?'\nLast pair difference '+fixed(delta,1)+' °C':'');
    }
    else if(cool) $('powerSample').textContent+='\nTach '+(cool.tach_ok?cool.rpm+' rpm':'unverified')+
      ' · TMP102 '+(cool.probe_ok?fixed(cool.reading_C,1)+' °C · Guard '+fixed(cool.rise_C,1)+' °C':'stale');
    if (s.guard) {
      const g=s.guard;
      $('powerSample').textContent+='\n60 s · '+fixed(g.energy_J,1)+' J / 660 J · '+fixed(g.busy_s,1)+' s / 55 s'+
        '\n20 s · '+fixed(g.load_J,1)+' J · Driver rise '+fixed(g.rise_C,1)+' °C'+
        '\nLogic rise '+fixed(g.logic_C,1)+' °C · Pair fall '+fixed(g.fall_C,1)+' °C';
    }
    $('powerSample').title = 'Simulated INA260 · ' + (p.contact_solver ? 'Payload contact model' : 'Manual motion current estimate');
    $('powerSample').classList.toggle('low',p.margin_V < 0);
  }
  for (const el of [...inputs, $('grip'), $('pan')]) el.disabled = !manual();
  $('guide').textContent =
    s.busy && !s.owner
      ? 'Another window is driving. Stop is always available.'
      : s.demo
        ? 'Forward, strafe, turn, then lose radio contact.'
        : !s.signal
          ? 'Link lost. Reset to repeat or clear the radio fault.'
          : s.collision
            ? 'Contact recorded. Reset to return to the start.'
            : s.trip === 'range'
              ? 'Forward guard tripped. Check the path and rearm to back out.'
              : s.owner
                ? s.cm <= 21
                  ? 'Range guard active · Forward inhibited'
                  : 'Hold QWE / ASD · Esc stops · ' + fixed(s.cm, 0) + ' cm ahead'
                : s.trip === 'idle'
                  ? 'Arm for manual motion, or run the verification sequence.'
                  : 'Check the fault, then arm again or reset.';
  if (s.payload && (!s.busy || s.owner)) {
    const p = s.payload;
    const phase = p.opening
      ? (s.t < .8 ? 'Gripping' : s.t < 1.55 ? 'Opening' : p.z < -25 ? 'Released' : 'Caught on ledges')
      : p.support
      ? 'Closing'
      : s.t < 1.6
        ? 'Forward'
        : s.t < 2.6
          ? 'Strafing'
          : s.t < 3.6
            ? 'Turning'
            : s.trip === 'timeout'
              ? 'Radio timeout'
              : 'Link loss';
    $('guide').textContent =
      (s.demo || s.trip === 'timeout' || (p.opening && s.t >= 1.55) ? phase : 'Stopped') +
      ' · 50 g · ΔZ ' +
      fixed(p.z) +
      ' mm' +
      (s.demo ? '' : ' · Reset for new trial.');
  }
  if(j && (held || j===1)) $('guide').textContent=$('jawHint').textContent;
  if(s.guard?.cause){
    const reasons=['','60 s energy limit','Insufficient driver heating','Both probes cooled abruptly','Sampling interrupted','Insufficient logic heating','Cooler driver reached 49 °C','Insufficient low-power time','Driver temperature sum fell under load'];
    $('guide').textContent=reasons[s.guard.cause]+'. Stop latched. Reset the simulator to repeat.';
  }else if(s.fault==='both_lift' && s.trip==='armed'){
    $('guide').textContent='56 °C fixture · Both right probes lose contact together after 4 seconds.';
  }else if(cool && !s.payload && !s.busy && inhibited)
    $('guide').textContent=!cool.tach_ok?'Check tach feedback. Clear the fault and wait for two good windows.':
      s.fault==='pair_split'?'Right driver probes disagree on the 56 °C fixture. Reset to clear.':
      s.fault==='pair_alias'?'CH5 address check failed. Reset to clear.':
      !cool.probe_ok?'No fresh temperature. Clear the fault before arming.':'Waiting for cooling below '+entry+' °C.';
  else if(cool && s.fault==='inlet')
    $('guide').textContent='Blower turning · Restricted flow. Tach alone cannot detect a blocked inlet.';
  [
    fixed(s.speed),
    fixed((s.xyh[2] * 180) / Math.PI, 1),
    fixed(s.V),
    fixed(s.A),
    fixed(s.degC, 1),
    s.signal ? fixed(s.rssi, 0) : '—',
    s.blower_rpm,
    fixed(s.cfm),
  ].forEach((v, i) => (values[i].textContent = v));
}
function connect() {
  ws = new WebSocket('ws://' + location.host + '/sim');
  ws.onmessage = (e) => {
    update(JSON.parse(e.data));
    $('status').textContent = 'Live sim';
    $('status').className = 'on';
  };
  ws.onclose = () => {
    sim = null;
    clear();
    $('status').textContent = 'Reconnecting';
    $('status').className = '';
    setTimeout(connect, 1500);
  };
}
connect();
import('/scene.js')
  .then((m) => m.setup())
  .then((fn) => (render = fn))
  .catch((e) => {
    console.error(e);
    $('description').textContent = '3D unavailable · Check WebGL 2 and reload';
    $('views').hidden = true;
  });
const pages = {
  fea: ['Structure', 'Deck under a 4 g load', 'fea.json', ['Stress', 'Deflection', 'Jaw convergence', 'Power carrier', 'Axle stress', 'Screw axle', 'Roller drag']],
  scope: [
    'Oscilloscope',
    'Power and signal integrity',
    'scope.csv',
    ['Switching', 'Shutdown', 'Logic levels', 'Interlock', 'Run open', 'Enable open', 'Sleep open', 'Motor voltage', 'Fan tach', 'Tach rise', 'Encoder', 'Stray light', 'O · Loaded rails'],
  ],
  logic: ['Logic', 'Reversal and radio timeout', 'logic.csv', ['Watchdog', 'Actuators', 'S · Recovery', 'S · Jaw signals', 'S · Last pulse', 'T · Early cutoff', 'U · Frame gate', 'U · Power off', 'V · Interrupted write', 'V · Payload timing', 'W · Inrush', 'W · Decay', 'W · Load', 'W · Heat', 'X · Cutoff', 'X · Decay', 'X · Load', 'X · Hot start', 'X · Heat','Y · Pack','Y · Trip time','Z · Drive cutoff','Z · Return voltage','AA · Jaw pulses','AA · Power loss','AB · Grip test','AD · Wheel loads']],
  power: [
    'Power & cooling',
    'Pack discharge and rail limits',
    'power.csv',
    ['Airflow', 'Fitted 3.3 V', 'Inlet blocked', 'Blower off', 'Poor heat transfer', '2S reference', 'Cell mismatch', '2S fan off', '2S overload test', 'L · Wired load sweep', 'N · Peak demand', 'O · Fan cutoff', 'O · Sensor lag', 'O · Driver heat', 'P · Local probes', 'P · ADC scope', 'Q · Paired probes', 'R · Dual loss', 'R · Heat pulse', 'R · Load trials', 'R · Deck finish'],
  ],
  rf: ['Radio', 'Indoor link budget', 'al-stop.csv', ['Stopping', 'Servo shutdown', 'Return link', 'Pilot timing', 'Timeout', 'Packet loss', 'RSSI', 'Camera traffic']],
  pcb: [
    'Carrier PCB',
    'Breakout and test points',
    'Carrier.pdf',
    ['Copper', 'Isolation preview', 'Permit board', 'Permit isolation', 'Axle encoder'],
  ],
  validation: [
    'Test results',
    'Build and payload screening',
    'mission.csv',
    [
      'O · Integrated', 'O · Higher drag', 'N · Keyed wheel','M · new builds','M · L replay','M · K replay','L · matched','L · validation','K · spring fit',
      'Impact',
      'Resolution',
      'H axial fit',
      'H stop force',
      'Wheel play',
      'Roller contact',
      'Optical margin',
      '3.3 V holdout',
      'Fitted builds',
      'Payload holdout',
      'Washer trace',
      'Free hinge',
      'Flat pads',
      'Drilling tolerance',
      'Earlier estimate',
      'Cooling fit',
      'Revision E',
      'Revision F',
      'Unsorted forks',
      'Revision G',
    ],
  ],
};
const colors = ['#78eacb', '#ffb257', '#94bbff', '#f294b5', '#d0a5ff', '#fbe08b', '#56cbee'];
function sidebar(name, stats, text, limit) {
  $('case').textContent = name;
  $('stats').replaceChildren(
    ...stats.map(([label, value]) => {
      const el = document.createElement('div'),
        b = document.createElement('b');
      el.textContent = label;
      b.textContent = value;
      el.append(b);
      return el;
    }),
  );
  $('theory').textContent = text;
  $('limits').textContent = limit;
}
const plot = $('plot'),
  ctx = plot.getContext('2d');
const clamp = (v) => Math.max(0, Math.min(1, v));
let w, h;
function line(x, y, x1, y1, color = '#33404f') {
  ctx.strokeStyle = color;
  ctx.beginPath();
  ctx.moveTo(x, y);
  ctx.lineTo(x1, y1);
  ctx.stroke();
}
function label(text, x, y, color = '#a9bacb', align = 'left') {
  ctx.fillStyle = color;
  ctx.textAlign = align;
  ctx.fillText(text, x, y);
}
function traces(rows, series, unit, digital = false, minimum = null) {
  // Each channel has an explicit scale. The probe snaps to a real sample.
  const step = (h - 26) / series.length;
  const compact = step < 65 && w > 435;
  const left = compact ? 148 : 10;
  const lo = rows[0][0],
    hi = rows.at(-1)[0],
    x = (v) => left + ((v - lo) / (hi - lo)) * (w - left - 13);
  const near = rows.reduce((a, b) =>
    Math.abs(x(a[0]) - cursor[0] * w) < Math.abs(x(b[0]) - cursor[0] * w) ? a : b,
  );
  const timeLabel = (value) => (unit === 'µs' && value >= 1000 ? +value.toFixed(2) : value) + ' ' + unit;
  const probe = [timeLabel(near[0])];
  for (let k = 0; k <= 10; k++)
    line(x(lo + ((hi - lo) * k) / 10), 0, x(lo + ((hi - lo) * k) / 10), h - 22);
  series.forEach(([col, name, bottom, top, scale = '', digits = 2], i) => {
    const y = (v) => i*step + (compact?6:step<50?16:22) +
      ((top-v)/(top-bottom))*Math.max(6,step-(compact?12:step<50?21:33));
    const color = colors[i%colors.length];
    if (minimum !== null) {
      ctx.save();
      ctx.setLineDash([4, 3]);
      line(left, y(minimum), w - 13, y(minimum), '#ffb178aa');
      ctx.restore();
    }
    label(name, 12, i * step + 13, color);
    if(compact) label(bottom+' … '+top+' '+scale,12,i*step+27,'#98adbf');
    else label(bottom + ' … ' + top + ' ' + scale, w - 13, i * step + 13, '#adbccb', 'right');
    const v = near[col];
    probe.push(name + ' ' + fixed(v, digits) + ' ' + scale);
    line(left, y(bottom), w - 13, y(bottom));
    if (bottom < 0 && top > 0) line(left, y(0), w - 13, y(0));
    ctx.lineWidth = 1.7;
    ctx.strokeStyle = color;
    ctx.beginPath();
    rows.forEach((r, j) => {
      if (j && digital) ctx.lineTo(x(r[0]), y(rows[j - 1][col]));
      ctx.lineTo(x(r[0]), y(r[col]));
    });
    ctx.stroke();
    if (minimum !== null) {
      ctx.fillStyle = '#ff976e';
      rows.forEach(r=>{
        if (r[col]<minimum) ctx.fillRect(x(r[0])-1.6, y(r[col])-1.6, 3.2, 3.2);
      });
    }
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.arc(x(near[0]), y(v), 3.8, 0, 2 * Math.PI);
    ctx.fillStyle = color;
    ctx.fill();
  });
  line(x(near[0]), 0, x(near[0]), h - 22, '#ffffffaa');
  label(timeLabel(lo), left, h - 4);
  label(timeLabel(hi), w - 13, h - 4, '#a9bacb', 'right');
  label('↔  ' + timeLabel(near[0]), (w+left) / 2, h - 4, '#fff', 'center');
  $('probe').textContent = probe.join('   ·   ');
}
function airflow() {
  const { pressure, cases: { normal, restricted }, fit } = data.cooling;
  $('title').textContent = 'Blower operating points';
  $('export').href = '/airflow.csv';
  sidebar('CBM-5015BF · 5 V', [
    ['Fan speed', normal.rpm + ' rpm'],
    ['Static pressure', fixed(normal.pa, 1) + ' Pa'],
    ['Through blower', fixed(normal.cfm) + ' CFM'],
    ['Through duct', fixed(normal.delivered) + ' CFM'],
    ['88% obstructed', fixed(restricted.delivered) + ' CFM'],
    ['Sampled 5–95%', fixed(fit.flow_p05_50_95[0]) + '–' + fixed(fit.flow_p05_50_95[2]) + ' CFM'],
  ], 'Each dot marks the intersection of the supplier curve and a modeled flow resistance. The fan sees total flow. Some air escapes the 0.8 mm gap before the duct.',
  'The speed signal stays at 150 Hz in both cases. Pressure data are read from the Same Sky graph. Air losses, leakage, heat transfer and sampled tolerances need bench measurements.');
  const x = q => 42 + (w-61)*q/3, y = p => h-32 - p/120*(h-82);
  const series = ['Blower', 'Clear', 'Blocked'];
  for (let i=0;i<=6;i++) {
    line(x(i*.5),y(0),x(i*.5),y(120));
    line(x(0),y(i*20),x(3),y(i*20));
    label(String(i*20), 33, y(i*20)+4, '#a9bacb','right');
    label(String(i*.5),x(i*.5),h-12,'#a9bacb','center');
  }
  label('Pa',7,32);
  label('CFM',x(2.75),h-12,'#a9bacb','center');
  series.forEach((name,i) => {
    label(name,42+i*(w-57)/3,21,colors[i]);
    ctx.save();
    ctx.beginPath(); ctx.rect(x(0),y(120),x(3)-x(0),y(0)-y(120)); ctx.clip();
    ctx.strokeStyle = colors[i]; ctx.lineWidth = 2;
    ctx.beginPath();
    pressure.forEach(r => ctx.lineTo(x(r[0]),y(r[i+1])));
    ctx.stroke(); ctx.restore();
  });
  const near=pressure.reduce((a,b)=>Math.abs(x(a[0])-cursor[0]*w)<Math.abs(x(b[0])-cursor[0]*w)?a:b);
  line(x(near[0]),y(0),x(near[0]),y(120),'#ffffffaa');
  [normal,restricted].forEach((pt,i) => {
    ctx.beginPath(); ctx.arc(x(pt.cfm),y(pt.pa),5,0,Math.PI*2);
    ctx.fillStyle=colors[i+1]; ctx.fill(); ctx.strokeStyle='#fff'; ctx.stroke();
  });
  $('probe').textContent=fixed(near[0])+' CFM   ·   '+series.map((s,i)=>s+' '+fixed(near[i+1],1)+' Pa').join('   ·   ');
}
function structure() {
  if (option === 5) {
    const m=data['journal-report'];
    $('export').href='/journal-screen.csv';
    $('title').textContent='N03 · Smooth shaft under roller loads';
    sidebar('Plain journal · 36 positions',[
      ['Replays',m.replays],['Peak radial',fixed(m.load.radial_N,2)+' N'],
      ['Stress bound',fixed(m.envelope_MPa,1)+' MPa'],['Proof / stress',fixed(m.ratio,2)],
      ['Bow allowance left',fixed(m.remaining_mm*1000,1)+' µm'],['Peak split load',fixed(m.load.split_N,2)+' N']
    ],'One sample per simulated build at 1 ms. The summary also includes 24 finer runs. H900 strength requires a material certificate.',
      'Synthetic loads on an ideal journal. Test creep at the seat, thread fatigue and roller drag. No lifetime or tightening torque has been established.');
    return traces(m.chart,[[3,'Stress bound',0,550,'MPa'],[4,'Bow bound',0,120,'µm'],[5,'Split load',0,16,'N'],[6,'Seat pressure',0,25,'MPa']],'seed');
  }
  if (option === 6) {
    const m=data['journal-motion'], s=m.series;
    const count=id=>s[id+'-broad'].passed+' / '+s[id+'-broad'].n;
    $('export').href='/journal-strafe.csv';
    $('title').textContent='Sideways travel · 75 mm minimum';
    sidebar('Loaded missions · broad beam',[
      ['N · sliding',count('journal-sliding')],['O · original control',count('journal-bearing')],
      ['O · revised',count('rolling-drive')],['O · higher drag',count('rolling-stress')],
      ['Fine replay misses',m.fine_failures.length],['Bearing load index',fixed(m.screen.end_N,2)+' N']
    ],'Orange marks travel below 75 mm. The chart compares the plain journal with the bearing prototype at 78% and 84% maximum lateral duty.',
      'Drag and loaded radii are estimates. The live twin offers both O settings. The N option reproduces the original viscous model.');
    return traces(m.chart,[[2,'N · sliding',-10,190,'mm'],[3,'O · original',-10,190,'mm'],[5,'O · revised',-10,190,'mm'],[6,'O · higher drag',-10,190,'mm']],'seed',false,75);
  }
  $('export').href = option === 4 ? '/rotor-stress.csv' : '/fea.json';
  if (option === 4) {
    const {runs, chart} = data.rotor;
    const fine = runs[2], stress = v => fixed(v,2)+' MPa';
    $('title').textContent = 'Double-D shaft · bending through one turn';
    sidebar('Reworked rotor · 2.00 mm bore', [
      ['Hex elements', fine.cells],
      ['Static peak', stress(fine.static.peak_MPa)],
      ['Original · bump', stress(runs[3].bump.peak_MPa)],
      ['Reworked · bump', stress(fine.bump.peak_MPa)],
      ['Interior p99', stress(fine.bump.interior_p99_MPa)],
      ['Hub motion', fixed(fine.bump.hub_mm,3)+' mm'],
    ], 'The bump applies 10 N vertical and 2 N in each horizontal direction. Shaft angle changes how the flats resist bending. The interior excludes 1 mm at each end.',
    'Assumed acetal and fixed root. Refining the mesh raised peak stress from '+fixed(runs[0].bump.peak_MPa,1)+' to '+fixed(fine.bump.peak_MPa,1)+' MPa. Bearing stiffness, impact and fatigue remain open.');
    return traces(chart, [[1,'Static · peak',0,20,'MPa'],[5,'Turn · peak',0,25,'MPa'],
      [9,'Bump · peak',0,50,'MPa'],[10,'Bump · interior p99',0,35,'MPa'],
      [11,'Bump · hub deflection',0,1,'mm',3]],'°');
  }
  const carrier=option===3;
  if (!carrier) $('title').textContent = 'Deck under a 4 g load';
  const f = carrier ? data.fea.carrier : data.fea;
  if (option === 2) {
    const j = f.jaw.at(-1);
    sidebar(
      '6 N lateral load',
      [
        ['Section', '7 × 6 mm'],
        ['Free span', '48 mm'],
        ['Brick elements', j.bricks],
        ['Tip motion', fixed(j.tip_mm, 3) + ' mm'],
        ['Beam estimate', fixed(j.beam_mm, 3) + ' mm'],
      ],
      'A separate solid model checks finger compliance. Each refinement doubles the mesh density along all three axes.',
      'Isotropic polymer assumption. Print direction, creep, pad slip and servo backlash need measurements.',
    );
    traces(
      f.jaw.map((a) => [a.bricks, a.tip_mm, a.beam_mm]),
      [
        [1, 'Hex solve', 0.55, 0.7, 'mm', 4],
        [2, 'Beam reference', 0.55, 0.7, 'mm', 4],
      ],
      'cells',
    );
    return;
  }
  if (carrier) {
    $('title').textContent = 'D048 under a 4 g load';
    sidebar('3 mm PEEK converter carrier', [
      ['Q4 elements', f.elements.toLocaleString()],
      ['Bare carrier', fixed(f.mass_kg*1000,2)+' g'],
      ['Load', fixed(f.applied_N,3)+' N'],
      ['Peak stress', fixed(f.peak_MPa,3)+' MPa'],
      ['Peak deflection', fixed(f.deflection_mm*1000,2)+' µm'],
    ], 'Two rear post patches restrain the carrier. Board weights act at six screw locations. The aluminium deck provides no support in this lift case.',
    'Linear static model at room temperature. Inspect hot creep, cable pull and local threads on coupons.');
  } else sidebar(
    '3 mm aluminium bridge',
    [
      ['Elements', f.elements.toLocaleString()],
      ['Peak stress', fixed(f.peak_MPa) + ' MPa'],
      ['99th percentile', fixed(f.p99_MPa) + ' MPa'],
      ['Peak deflection', fixed(f.deflection_mm * 1000, 2) + ' µm'],
      ['Peak reaction', fixed(f.reaction_N) + ' N'],
    ],
    'Eight support patches carry the deck, distributed mass and a 350 g equivalent load at the nose. The two slots are open. Move the probe to inspect a cell.',
    'Linear static plate model. The 350 g load is a structural test case. Grip trials start at 50 g. Local screw contact and impact remain unverified.',
  );
  const grid = option ? f.displacement : f.field,
    ny = grid.length,
    nx = grid[0].length,
    unit = option ? 'µm' : 'MPa',
    m = option ? 1000 : 1;
  const width = carrier ? 36 : 264, height = carrier ? 81 : 86;
  const size = Math.min((w - 18) / width, (h - 88) / height),
    dx = (size * width) / nx,
    dy = (size * height) / ny;
  const x = (w - size * width) / 2,
    y = (h - size * height) / 2;
  const peak = option ? f.deflection_mm : f.peak_MPa;
  const color = (t) => 'hsl(' + (222 - clamp(t) * 219) + ',79%,' + (23 + clamp(t) * 37) + '%)';
  label(option ? '|Vertical displacement|' : 'von Mises stress', x, y - 16);
  grid.forEach((row, j) =>
    row.forEach((v, i) => {
      ctx.fillStyle = v === 0 ? '#101822' : color(Math.abs(v) / peak);
      ctx.fillRect(x + dx * i, y + dy * (ny - 1 - j), dx + 0.5, dy + 0.5);
    }),
  );
  for (let i = 0; i < 180; i++) {
    ctx.fillStyle = color(i / 179);
    ctx.fillRect(x + (size * width * i) / 180, y + size * height + 16, (size * width) / 180 + 1, 7);
  }
  label('0', x, y + size * height + 39);
  label(fixed(m * peak) + ' ' + unit, x + size * width, y + size * height + 39, '#fff', 'right');
  const i = Math.round(clamp((cursor[0] * w - x) / (size * width)) * (nx - 1)),
    j = Math.round(clamp(1 - (cursor[1] * h - y) / (size * height)) * (ny - 1));
  ctx.strokeStyle = 'white';
  ctx.strokeRect(x + (i + 0.5) * dx - 5, y + (ny - j - 0.5) * dy - 5, 10, 10);
  $('probe').textContent =
    'X ' +
    fixed(((i + 0.5) * width) / nx - width/2, 1) +
    ' mm   ·   Y ' +
    fixed(((j + 0.5) * height) / ny - height/2, 1) +
    ' mm   ·   ' +
    (grid[j][i] === 0 ? 'Opening / zero' : fixed(Math.abs(grid[j][i]) * m, 3) + ' ' + unit);
}
// Rotate the component face counterclockwise, preserving the board aspect.
// The pointer reads a solved surface cell even when the canvas is scaled.
let heatCanvas;
function servoHeat(xBoard=false){
  const d=data[xBoard?'x-field':'w-field'], a=data[xBoard?'x-art':'w-art'];
  const scale=Math.min((w-40)/62.23,(h-94)/25.4);
  if(scale<=0) return;
  const left=(w-62.23*scale)/2, top=(h-25.4*scale)/2;
  const bx=(u)=>left+u*scale, by=(v)=>top+(25.4-v)*scale;
  const map=['#253a70','#196d99','#169695','#7db774','#ebc445','#ef783c','#c63837'];
  const col=t=>{
    const z=clamp((t-10)/22)*(map.length-1);
    const i=Math.min(map.length-2,Math.floor(z));
    return [1,3,5].map(j=>{
      const rgb=k=>parseInt(map[k].slice(j,j+2),16);
      return Math.round(rgb(i)+(rgb(i+1)-rgb(i))*(z-i));
    });
  };
  if(!heatCanvas || heatCanvas.field!==d){
    heatCanvas=document.createElement('canvas');
    heatCanvas.field=d;
    heatCanvas.width=d.ny; heatCanvas.height=d.nx;
    const c=heatCanvas.getContext('2d'), pixels=c.createImageData(d.ny,d.nx);
    d.rise_K.forEach((row,y)=>row.forEach((t,x)=>{
      pixels.data.set([...col(t),255],4*((d.nx-1-x)*d.ny+y));
    }));
    c.putImageData(pixels,0,0);
  }
  ctx.drawImage(heatCanvas,left,top,62.23*scale,25.4*scale);
  ctx.lineWidth=1.1;
  ctx.strokeStyle='#c8f9ffb0';
  ctx.strokeRect(left,top,62.23*scale,25.4*scale);
  for(const [ref,x,y,sx,sy] of a.packages){
    const key=(xBoard?['R3','R4','R5','U9','U10','U11','U15','U7','U1']:['R3','R4','R5','R6','U7','U1','Y1']).includes(ref);
    ctx.strokeStyle=key?'#13262d':'#1223286e';
    ctx.strokeRect(bx(y-sy/2),by(x+sx/2),sy*scale,sx*scale);
    if(key && scale>6){
      ctx.font='bold '+Math.min(13,scale*1.18)+'px Consolas,monospace';
      label(ref,bx(y),by(x)+4,'#101f26','center');
    }
  }
  ctx.font='12px Consolas,monospace';
  label((xBoard?'X01':'W01')+'  /  COMPONENT SIDE',left,top-18,'#e3eef7');
  label('+ΔT  ·  K',w-left,top-18,'#b8cad5','right');
  const bar=ctx.createLinearGradient(left,0,w-left,0);
  map.forEach((c,i)=>bar.addColorStop(i/(map.length-1),c));
  ctx.fillStyle=bar; ctx.fillRect(left,by(0)+14,w-2*left,7);
  for(const t of [10,15,20,25,30,32]) {
    if(scale<8 && t===30) continue;
    label(t+'',left+(w-2*left)*(t-10)/22,by(0)+37,'#bdd1e0','center');
  }
  const x=clamp((by(0)-cursor[1]*h)/(scale*25.4));
  const y=clamp((cursor[0]*w-left)/(scale*62.23));
  const ix=Math.min(d.nx-1,Math.floor(x*d.nx)),iy=Math.min(d.ny-1,Math.floor(y*d.ny));
  const value=d.rise_K[iy][ix], px=bx((iy+.5)/d.ny*62.23),py=by((ix+.5)/d.nx*25.4);
  ctx.beginPath(); ctx.arc(px,py,5,0,Math.PI*2);
  ctx.strokeStyle='#fff';ctx.lineWidth=2;ctx.stroke();ctx.lineWidth=1;
  $('title').textContent=xBoard?'X · Weak cooling at 31 °C':'W · Servo board temperature rise';
  $('export').href=xBoard?'/x-heat.csv':'/w-heat.csv';
  $('probe').textContent='Probe  ·  x '+fixed((ix+.5)*25.4/d.nx,2)+' mm   y↓ '+fixed((iy+.5)*62.23/d.ny,2)+' mm   ·   +'+fixed(value,2)+' K   ·   '+fixed(31+value,2)+' °C at 31 °C ambient';
  sidebar('Continuous power · model',[
    ['Board power',fixed(d.W,3)+' W'],['Both faces',d.h+' W/m²K'],
    ['Thermal cells',(4*d.nx*d.ny).toLocaleString()],xBoard?['Contacts','Open in operation']:['First layout',fixed(d.original_K,1)+' K rise'],
    ['Wider copper',fixed(d.pad_K,1)+' K rise'],['Hottest pad at 31 °C',fixed(31+d.pad_K,1)+' °C'],
    ['70 °C pad screen',fixed(70-d.pad_K,1)+' °C ambient'],
  ],xBoard?'Steady model with the optical inputs powered. Move across the top layer to sample the field. X · Hot start shows a contact failure.':'Move the probe across the board. The four discharge resistors sit between the wide supply and ground traces. The field shows steady temperature rise at the top surface.',
  'Cooling is assumed. Measure pad, resistor and local air temperatures under the bridge. Film temperature needs a separate measurement.');
}

function jawScope(cut) {
  const a=data['aa-study'];
  if(cut){
    $('title').textContent='AA · What if drive permission drops mid-pulse?';
    $('export').href='/aa-loss.csv';
    const {Z_residual:z, AA_residual:aa}=data['aa-payload'];
    sidebar('AA · Abrupt cutoff',[
      ['Cut times per offset','3,200'],['Jaw offsets','219'],
      ['Z · one complete',a.cuts.Z.single.toLocaleString()],
      ['AA · one complete',a.cuts.AA.single.toLocaleString()],
      ['Z · worst error',fixed(a.cuts.Z.worst,1)+' µs'],
      ['AA · worst error',fixed(a.cuts.AA.worst,1)+' µs'],
      ['Z · 50 g drops',z.fine_loss+' / '+z.n],
      ['AA · 50 g drops',aa.fine_loss+' / '+aa.n],
    ],'Move the cursor to cut the signal at a different time after the left pulse begins. The assumed receiver ignores pulses shorter than 1 ms and holds its last command.',
    'AA leaves more time with just one pulse complete. The separate drop test assumes '+fixed(aa.max_tail_ms,2)+' ms of residual torque. Counts apply only to the simulated cases. ');
    const payload=document.createElement('a');
    payload.href='/aa-payload.csv';
    payload.textContent='50 g trials ↓';
    $('limits').append(payload);
    return traces(a.loss,[[1,'Z left',950,1650,'µs',1],[2,'Z right',950,1650,'µs',1],
      [3,'Z sum error',-1020,45,'µs',1],[4,'AA left',950,1650,'µs',1],
      [5,'AA right',950,1650,'µs',1],[6,'AA sum error',-1020,45,'µs',1]],'µs');
  }
  $('title').textContent='AA · Interrupted jaw command after byte 7';
  $('export').href='/aa-scope.csv';
  sidebar('AA · Paired jaws',[
    ['Clock cases',a.phases.toLocaleString()],
    ['Z · mixed',a.mixed_old.toLocaleString()],['AA · mixed',a.mixed_new.toLocaleString()],
    ['Left pulse',fixed(a.spice.us[0],2)+' µs'],['Right pulse',fixed(a.spice.us[1],2)+' µs'],
    ['Modeled gap',fixed(a.spice.gap_ns,1)+' ns'],['Release faults',a.release_mixed+' mixed / 32'],
  ],'The command moves from +96 to +100 µs. Z keeps the old right width. On AA the left falling edge starts the right pulse. Both circuits then drop permission.',
  'SPICE shows one admitted frame with assumed line loads. Compare AA · Power loss for the cost of staggered pulses.');
  return traces(a.scope,[[4,'Left · both',0,3.6,'V'],[6,'Z right',0,3.6,'V'],
    [2,'AA window',0,3.6,'V'],[3,'AA U18',0,3.6,'V'],[5,'AA right',0,3.6,'V']],'µs');
}

function loopScope(voltage) {
  const z=data['z-loop'];
  if(voltage){
    const p=z.spice;
    $('title').textContent='Z · Stuck contact with controller enable held high';
    $('export').href='/z-scope.csv';
    sidebar('Z · Return voltage',[
      ['U9 closes','70 ms'],['Sleep < 0.5 V',fixed(p.sleep_us,2)+' µs'],
      ['VOUT < 0.5 V',fixed(p.rail_us/1000,2)+' ms'],
      ['High margin',fixed(z.high_V,3)+' V'],['Low margin',fixed(z.low_V,3)+' V'],
      ['Open wire estimate',fixed(z.max_open_us,2)+' µs'],
    ],'The hardware cuts drive permission even with ENABLE stuck high. The latch stays set after the power request falls.',
    'Behavioral SPICE model with ideal logic. The small delays reflect the assumed circuit. Measure propagation and motor current before relying on timing.');
    return traces(data.returnVoltage,[[11,'Enable',0,3.5,'V'],[3,'U15 latch',0,3.5,'V'],
      [7,'GPIO39',0,3.5,'V'],[8,'Motor sleep pin',0,5.2,'V'],[9,'Servo VOUT',0,5.2,'V'],[10,'Request',0,3.5,'V']],'ms');
  }
  $('title').textContent='Z · Drive response to a servo fault';
  $('export').href='/z-loop-motion.csv';
  sidebar('Z · Drive cutoff',[
    ['U9 closes','230 ms'],['Power-up hold','70 ms'],
    ['Moving trip','≤ '+z.late_ms+' ms'],['Lockouts',z.locked+' / '+z.cutoff],
    ['Restarts',String(z.rearmed)],['Max travel',fixed(z.max_displacement_mm,1)+' mm'],
    ['Max rotation',fixed(z.max_yaw_deg,1)+'°']
  ],'The same forward request reaches both designs. At 230 ms a servo discharge contact closes. Y keeps driving. Z drops drive permission and coasts.',
  '10 ms controller samples. Maximum travel covers moving contact faults across three maneuvers. A loss of power can release the jaws. Support the load.');
  return traces(z.loop.map((r,i)=>[r[0],r[1],z.series[i][5],r[5],r[4],r[6],r[7]]),
    [[1,'Servo power',0,1,'',0],[2,'Y duty',0,.5],[3,'Z duty',0,.5],[4,'Z lockout',0,1,'',0],
     [5,'Z speed',0,.16,'m/s'],[6,'Z travel',0,40,'mm']],'ms');
}

function seriesScope(timing) {
  const y=data['y-study'], d=y.demand, m=y.missions, load=d.modes.stress;
  $('title').textContent=timing?'Y · Sustained load cutoff':'Y · 3 A servos with full drive';
  $('export').href=timing?'/y-duration.csv':'/y-source.csv';
  if(timing){
    sidebar('Y · Energy limit',[
      ['Load begins','100 ms'],['Loaded for',fixed(y.induced_ms/1000,2)+' s'],
      ['Trip',y.cut_ms+' ms'],['Current ceiling','4.50 A'],['PWM at trip','Zero'],
    ],'The controller sees the specified 3 A servo and 2.30 A traction load on a dummy fixture. Meter errors are positive. The time limit comes from the existing energy monitor.',
    'Fixed 31 °C probe inputs and simulated encoder ticks. The cooldown policy and the supply monitor still apply. Scope samples every 10 ms.');
    return traces(y.trace,[[2,'Loaded bus',10.3,11.1,'V'],[3,'Pack current',0,4.5,'A'],[6,'Total energy',0,180,'J'],[8,'Motor duty',0,.65,''],[7,'Trip code',0,15,'',0]],'ms');
  }
  sidebar('Y · Full load',[
    ['2S permits',load.old.armed+' / 432'],['3S permits',load.new.armed+' / 432'],
    ['Peak · 2S',fixed(load.baseline_A,2)+' A'],['Peak · 3S',fixed(load.pack_A,2)+' A'],
    ['Servo minimum',fixed(load.terminal_V,3)+' V'],['Motion trials',m.passed+' / '+m.total],
    ['Faults inhibited',m.off+' / '+m.fault_count],
  ],'Rows show the lowest simulated bus reading and highest simulated current as open-circuit voltage rises. The three traces use a 105 mΩ pack, a 150 mΩ pack, then the latter with doubled switch losses.',
  'The 432-case comparison uses equal per-cell charge. The plot adds a high motor setpoint and degraded parts. Permits cover 300 ms. Aged hardware can trip at nominal charge.');
  const rows=d.source, count=rows.length/3;
  const points=rows.slice(0,count).map((r,i)=>[r[0],r[7],rows[i+count][7],rows[i+2*count][7],r[8],r[9]]);
  return traces(points,[[1,'As specified',9,12.4,'V'],[2,'Aged pack',9,12.4,'V'],[3,'Aged + contacts',9,12.4,'V'],[4,'Pack current',2.7,4.5,'A'],[5,'Permits',0,12,'/12',0]],'V');
}

function drainScope(index) {
  const x=data['x-study'], s=x.spice, modes=x.electric.modes, m=x.missions;
  const n=index-14;
  $('title').textContent=['X · U9 stuck closed','X · Two open contacts','X · Charging and load limits','X · Stuck contact at startup'][n];
  $('export').href=['/x-scope.csv','/x-discharge.csv','/x-loads.csv','/x-pulse.csv'][n];
  if(n===0){
    sidebar('X01 · Contact trip',[
      ['Maximum D1',fixed(s.closed_V,3)+' V'],['Trip after request',fixed(s.fault_ms,2)+' ms'],
      ['Power after trip','Off'],['PWM after trip','Cleared'],['Release latch','REQ low'],
    ],'The first contact stays closed. DELAY qualifies the low D1 signal. U15 latches the fault until REQ drops. Select the X motor rail to inject this fault in the twin.',
    'Behavioral simulation. The current harness gives the processor no confirmation of the trip. The load may drop.');
    return traces(x.fault,[[1,'Request',0,3.5,'V'],[2,'DELAY',0,3.5,'V'],[4,'D1 · closed',0,5.2,'V'],
      [5,'D2 · normal',0,5.2,'V'],[6,'Trip latch',0,3.5,'V'],[7,'U7 enable',0,3.5,'V'],[3,'Servo rail',0,5.2,'V']],'ms',true);
  }
  if(n===1){
    sidebar('X01 · 564 µF',[
      ['Three working paths',fixed(s.crossings[2],2)+' ms'],['Two working paths',fixed(s.crossings[1],2)+' ms'],
      ['One working path',fixed(s.crossings[0],2)+' ms'],['At 180 ms',fixed(x.electric.challenge[2],3)+' V'],
      ['10 mA · one path','Fails 0.5 V'],
    ],'Time starts at falling permission. The first three cases inject 7 mA. The fourth raises it to 10 mA. Each remaining path has 52 Ω. No internal discharge credit.',
    'An open contact leaves its resistor in place. A broken resistor can instead trip the monitor. Test each failure and any backfeed on hardware.');
    return traces(x.decay,[[3,'Three paths',0,5.2,'V'],[2,'Two paths',0,5.2,'V'],[1,'One path',0,5.2,'V'],[4,'One · 10 mA',0,5.2,'V']],'ms',true);
  }
  if(n===2){
    sidebar('X01 · Monitor permits',[
      ['33 nF startup',modes.initial33.states.armed+' / 432'],['47 nF startup',modes.startup.states.armed+' / 432'],
      ['1.8 A · full drive',modes.steady.states.armed+' / 432'],['3 A · full drive',modes.stress.states.armed+' / 432'],
      ['3 A · parked',modes.parked.states.armed+' / 432'],['Payload trials',m.passed+' / '+m.total],
      ['Injected faults off',m.off+' / '+m.faults],
    ],'The plot includes charge and contact overlap. The pack sweep adds an idle allowance and optical input current. Parked assumes 0.10 A traction.',
    'Full traction and 3 A servos can inhibit the controller. There is no hardware traction governor. Bench qualification is open.');
    return traces(x.startup,[[1,'Switched rail',0,5.2,'V'],[2,'U7 output',0,1.6,'A']],'ms',true);
  }
  sidebar('X01 · Hot restart',[
    ['First layout',fixed(x.prior_C,2)+' °C'],['Wider copper',fixed(x.peak_C,2)+' °C'],
    ['Air', '31 °C'],['Face coefficient','6 W/m²K'],['Cut allowance','45.65 ms'],
  ],'Start from warm operation with all contacts stuck. The fault model applies full resistor power to cutoff, then a conservative single-path decay.',
  'Pad temperature only. A failed latch or repeated retries can overheat the bank. Do not energize this design.');
  // Compare both layouts on the same scale, with the thermal limit crossing
  // and assumed shutdown instant visible at the same cursor position.
  const rows=x.pulse, tMax=rows.at(-1)[0];
  const px=t=>46+(w-66)*t/tMax, py=c=>h-28-(h-72)*(c-60)/20;
  const nearest=rows.reduce((a,b)=>Math.abs(px(a[0])-cursor[0]*w)<Math.abs(px(b[0])-cursor[0]*w)?a:b);
  const cut=x.spice.fault_ms+1;
  ctx.fillStyle='#eaa14c12';
  ctx.fillRect(46,py(80),px(cut)-46,py(60)-py(80));
  ctx.font='12px Consolas,monospace';
  for(const c of [60,65,70,75,80]){
    label(c+'°',35,py(c)+4,'#9eb6c5','right');
    line(46,py(c),w-20,py(c),c===70?'#ff8379':'#354351');
  }
  for(const ms of [0,30,60,90,120,150]){
    if(w<440 && ms%60 && ms!==150) continue;
    label(ms+(ms===150?' ms':''),px(ms),h-7,'#a6bacb',ms===150?'right':'center');
  }
  line(px(cut),py(80),px(cut),py(60),'#b49aba');
  label('Cut '+fixed(cut,2)+' ms',px(cut)+7,py(80)+15,'#dfbcdf');
  label('70 °C limit',w-20,py(70)-6,'#ff9789','right');
  line(px(nearest[0]),py(80),px(nearest[0]),py(60),'#ffffff77');
  for(const [k,color,text] of [[1,colors[1],'First'],[2,colors[0],'Revised']]){
    label(text+'  '+fixed(nearest[k],2)+' °C',k===1?46:w-20,19,color,k===1?'left':'right');
    ctx.lineWidth=2;
    ctx.strokeStyle=color;
    ctx.beginPath();
    rows.forEach((r,i)=>i?ctx.lineTo(px(r[0]),py(r[k])):ctx.moveTo(px(r[0]),py(r[k])));
    ctx.stroke();
    ctx.lineWidth=1;ctx.fillStyle=color;ctx.beginPath();ctx.arc(px(nearest[0]),py(nearest[k]),4,0,2*Math.PI);ctx.fill();
  }
  $('probe').textContent=nearest[0]+' ms · First layout '+fixed(nearest[1],2)+' °C · Revised '+fixed(nearest[2],2)+' °C · Pad screen 70 °C';
}

$('alMove').onchange=$('alLag').onchange=()=>draw();
const linkNames={off:'Video off',fast:'12 Mbps',near:'6 Mbps',slow:'2 Mbps',weak:'1 Mbps',
  dense:'6 Mbps · Full',blocking:'2 Mbps · +30 dB'};
const apCases=$('apCases'),apRow=$('apRow');
apCases.onchange=apRow.onchange=()=>draw();
function radioComparison(){
  const mode=apCases.value,compare=mode==='compare',stress=mode==='stress';
  const samples=compare?data['ap-compare']:data['ap-holdout'].filter(r=>
    stress?r.jitter_ms>0:r.jitter_ms===0 && r.m===Number(mode));
  const rows=compare?samples.slice(1).map(r=>[samples[0],r]):
    samples.filter(r=>r.timing==='AL').map((r,i)=>[r,samples[2*i+1]]);
  const name=r=>compare?r.timing+' ms':stress?r.m+' m · '+linkNames[r.link]+(r.busy?' *':''):linkNames[r.link];
  if(apRow.dataset.mode!==mode){
    apRow.replaceChildren(...rows.map(([,r],i)=>new Option(name(r),String(i))));
    apRow.selectedIndex=compare?3:stress?2:4;
    apRow.dataset.mode=mode;
  }
  const selected=apRow.selectedIndex,[base,current]=rows[selected];
  const held=r=>r.outcomes.held||0,score=r=>held(r)+' / '+r.n;
  const format=r=>(held(r)*100/r.n).toFixed(1)+'%';
  const reason=r=>['status','clock','ack','timeout'].map(k=>r.outcomes[k]||0);
  const a=reason(base),b=reason(current);
  $('title').textContent=compare?'Choosing the return interval':'Drive control with a second radio';
  $('export').href=compare?'/ap-compare.csv':'/ap-holdout.csv';
  sidebar(name(current)+' · 10 s drive',[
    ['Earlier schedule',score(base)],[compare?'Candidate':'Compact',score(current)],
    ['Status expired',a[0]+' → '+b[0]],['Clock expired',a[1]+' → '+b[1]],
    ['Arm unconfirmed',a[2]+' → '+b[2]],['Drive timeout',a[3]+' → '+b[3]],
    ['95% Wilson lower end',(current.lower*100).toFixed(1)+'%']],
    compare?'First number is the interval between clock samples. Second is the interval between full reports. Each report carries a clock. The comparison uses the original weak video cases.':
      'The compact controller alternates a 156-byte report with a 12-byte clock. Losing a report loses that clock too. Both schedules keep the 160 ms onboard deadline.',
    'Simulation only. '+(stress?'Ticks vary from 10 to 12 ms. * marks 5% busy intervals. The 15 m case has video off.':
     compare?'Selection runs use a 1 Mbps camera and 18 dB overlap. See the other views for fresh trials.':
     'Each pair uses the same 400 new radio scenarios. Full uses maximum-size frames. The final row increases overlap loss to 30 dB.'));
  const left=w<460?103:157,right=57,top=34,step=(h-top-25)/rows.length;
  const width=w-left-right,x=n=>left+width*n;
  const old=colors[1],fresh=colors[0];
  ctx.font=(w<460?'10':'12')+'px Consolas,monospace';
  label('10 s held',6,15);
  label('Earlier',left,15,old);
  label(compare?'Candidate':'Compact',left+68,15,fresh);
  for(const pc of [0,.5,.9,1]){
    line(x(pc),top-6,x(pc),h-21,pc===.9?'#92a9bd':'#314254');
    if(w>460||pc!==1)label(Math.round(100*pc)+'%',x(pc),h-5,'#acc1d4','center');
  }
  rows.forEach(([before,after],i)=>{
    const y=top+(i+.5)*step;
    if(i===selected){
      ctx.fillStyle='#91d9ff14';ctx.fillRect(0,y-step/2,w,step);
      ctx.fillStyle=fresh;ctx.fillRect(0,y-step/2+1,3,step-2);
    }
    label(name(after),8,y+4,i===selected?'#e7f5ff':'#afc2d6');
    const bar=Math.min(11,step*.26);
    for(const [r,dy,color] of [[before,-bar-1,old],[after,1,fresh]]){
      ctx.fillStyle=color;ctx.fillRect(left,y+dy,width*held(r)/r.n,bar);
      label(format(r),w-3,y+dy+bar/2+3,color,'right');
    }
  });
  $('probe').textContent='Paired trials · '+current.recovered+' recovered · '+current.lost+
    ' previously successful runs lost · '+(stress?'* 5% busy':'90% reference line');
}

function feedbackStudy(){
  if(option===3){
    const rows=data['al-holdout'].filter(r=>r.distance===5);
    const time=r=>r.timer+' → '+r.outcomes.held+' / '+r.n;
    const q=rows.at(-1);
    $('title').textContent='Pilot timing at 5 m';
    $('export').href='/al-holdout.csv';
    sidebar('From idle through 10 s of drive',[
      ['Clear',time(rows[0])],['5% busy',time(rows[1])],['10% busy',time(q)],
      ['Arm not confirmed · 10%',String(q.outcomes['no arm ack']||0)],
      ['Pilot stop · 10%',String(q.outcomes.pilot||0)],['Drive timeout · 10%',String(q.outcomes.timeout||0)]],
      'The pilot reads feedback more often and can send a command up to 8 ms earlier. Both schedules use the same simulated channel, arm sequence and controller timeout.',
      'Each point uses 500 new seeds. A busy interval adds interference and 22–38 ms of delay per direction. Field conditions and host scheduling remain unmeasured.');
    return traces(rows.map(r=>[r.busy*100,100*r.timer/r.n,100*r.outcomes.held/r.n,100*r.lower]),
      [[1,'20 ms poll',75,100,'%',1],[2,'Adaptive send',75,100,'%',1],[3,'Wilson lower bound',75,100,'%',1]],'% busy');
  }
  if(option===2){
    const rows=data['al-radio'],outer=rows.filter(v=>v.profile==='external');
    const at=(name,d=5)=>rows.find(r=>r.profile===name&&r.distance===d);
    const score=r=>r[20].held+' / '+r.n;
    $('title').textContent='Two-way command delivery';
    $('export').href='/al-radio.csv';
    sidebar('Ten seconds without stopping',[
      ['External · 5 m',score(at('external'))],['External · 10 m',score(at('external',10))],
      ['External · 15 m',score(at('external',15))],['Enclosed · 5 m',score(at('inside'))],
      ['Busy 5% · 5 m',score(at('busy'))],['Busy 10% · 5 m',score(at('busy10'))]],
      'Counts use the 20 ms return signal. The plots compare the same external antenna and packet schedules. A stop by either endpoint ends the run.',
      'Simulated after neutral arm. Busy periods add 30 ms each way and 6 dB of loss. Range, interference and delay still need field measurements.');
    return traces(outer.map(r=>[r.distance,...[20,50,0].map(k=>100*r[k].held/r.n)]),[
      [1,'20 ms echo',0,100,'%',1],[2,'50 ms echo',0,100,'%',1],[3,'Earlier protocol',0,100,'%',1]
    ],'m');
  }
  const move=$('alMove').value,delay=parseInt($('alLag').value,10);
  const [a,b]=data['al-replay'].cases.filter(c=>c.move===move&&c.delay===delay);
  const turn=move==='turn',path=c=>turn?Math.abs(c.turn_deg).toFixed(1)+'°':c.path_mm.toFixed(1)+' mm';
  const off=c=>c.points.find(p=>p[0]>=c.trip&&!p[6])[0]+10;
  const low=c=>c.points.find(p=>p[0]>=c.trip&&p[7]<=.5)[0]+10;
  $('export').href='/al-stop.csv';
  $('title').textContent=option?'Servo voltage after radio loss':'Travel after radio loss';
  const metric=turn?'rotation':'travel';
  sidebar('Transmission ends · 0 ms',[
    ['Previous brake starts',a.trip+' ms'],['Revised brake starts',b.trip+' ms'],
    ...(option?[
      ['Previous gate off',off(a)+' ms'],['Revised gate off',off(b)+' ms'],
      ['Previous ≤ 0.5 V',low(a)+' ms'],['Revised ≤ 0.5 V',low(b)+' ms']
    ]:[
      ['Previous '+metric,path(a)],['Revised '+metric,path(b)],
      ['Previous accepts after loss',a.points.at(-1)[2]-a.points.find(p=>p[0]===-10)[2]],
      ['Revised accepts after loss',b.points.at(-1)[2]-b.points.find(p=>p[0]===-10)[2]]
    ])],
    'The last 120 ms of commands enter the selected delay. The previous timer counts from receipt. The revised timer counts from the timestamp the pilot echoed.',
    'Paired simulation on one chassis. No packet drops. Motion and voltage are sampled at each 10 ms step end. Brake timing is at the controller tick. Verify with a restrained robot.');
  const distance=[0,0];
  const samples=a.points.map((p,i)=>{
    const pair=[p,b.points[i]],t=p[0]+10;
    if(t>0)pair.forEach((v,j)=>{
      const prev=[a,b][j].points[i-1];
      distance[j]+=turn?v[11]-prev[11]:Math.hypot(v[9]-prev[9],v[10]-prev[10]);
    });
    return [t,...distance.map(Math.abs),...pair.map(q=>q[7]),...pair.map(q=>q[5]),...pair.map(q=>q[6])];
  }).filter(p=>p[0]<=750);
  const top=Math.max(10,Math.ceil(Math.max(...samples.flatMap(s=>s.slice(1,3)))/10)*10);
  const unit=turn?'°':'mm';
  return traces(samples,option?[
    [3,'Previous rail',0,5.5,'V'],[4,'Revised rail',0,5.5,'V'],
    [7,'Previous gate',0,1,'',0],[8,'Revised gate',0,1,'',0]
  ]:[
    [1,'Previous '+metric,0,top,unit,1],[2,'Revised '+metric,0,top,unit,1],
    [5,'Previous brake',0,1,'',0],[6,'Revised brake',0,1,'',0]
  ],'ms',true);
}

function draw() {
  if (tab === 'compact' || tab === 'twin' || tab === 'catalog' || tab === 'wheel' || !data.holdout) return;
  const {
    spice: { buffered: b, unbuffered: a },
    evidence,
    logic,
    scope,
    rf,
  } = data;
  $('pcb').hidden = tab !== 'pcb';
  plot.hidden = tab === 'pcb';
  if (tab === 'pcb') {
    if (option === 4) {
      const item = data.encoder;
      $('title').textContent = 'Axle encoder · front and rear';
      $('export').href = '/Encoder.pdf';
      if ($('pcb').getAttribute('src') !== '/encoder-copper.svg') $('pcb').src = '/encoder-copper.svg';
      sidebar('SN74LVC2G17 · 3.3 V', [
        ['Two identical boards','27.8 × 30 mm'],
        ['Connected pads',item.board.pads],
        ['Signal and power nets',item.board.nets],
        ['ERC / DRC',item.board.erc + ' / ' + item.board.drc],
        ['Optical axis','R' + item.radius + ' mm'],
        ['Mask centre','R' + item.read_radius + ' mm']
      ], 'J1 carries A, ground, 3.3 V and B. Looking at the front board, A reads the right wheel. The rear board rotates 180° and A reads the left wheel.',
      'Verify diode polarity, contrast and 20 rising edges per turn before connecting the controller.');
      $('probe').textContent = 'Both copper layers · Download the schematic or view the signal under Oscilloscope → Encoder.';
      return;
    }
    const secondary = option >= 2;
    const svg = (secondary ? '/permit-' : '/') + (option % 2 ? 'isolation.svg' : 'copper.svg');
    $('title').textContent = secondary ? 'Actuator permit board' : 'Breakout and test points';
    $('export').href = secondary ? '/Permit.pdf' : '/Carrier.pdf';
    if ($('pcb').getAttribute('src') !== svg) $('pcb').src = svg;
    if (option % 2) {
      const iso = secondary ? data['permit-isolation'] : data.isolation;
      const screen = data.build_mc.metrics.find(
        ([id]) => id === (secondary ? 'permit_isolation_mm' : 'isolation_mm'),
      );
      sidebar(
        'Isolation milling',
        [
          ['Holes', iso.holes],
          ['Narrowest gap', iso.min_copper_gap_mm + ' mm'],
          ['Copper to edge', iso.min_edge_mm + ' mm'],
          ['Cut width', iso.effective_width_mm + ' mm'],
          ['Remaining gap', iso.residual_mm + ' mm'],
          ['Path length', fixed(iso.path_length_mm / 1000) + ' m'],
        ],
        'A geometric sweep of the cutter checks the reconstructed copper, including unconnected pads. The closest pair is ' +
          iso.adjacent.join(' and ') +
          '. ' +
          (data.build_mc.n - screen.at(-1)).toLocaleString() +
          ' of ' +
          data.build_mc.n.toLocaleString() +
          ' simulated cuts kept the 0.08 mm reserve.',
        'This is a top-view preview. Verify tool runout, depth, underside registration and a coupon before fabrication.',
      );
      $('probe').textContent = 'Amber  ·  Copper      Mint  ·  Swept cutter      Black  ·  Drills';
      return;
    }
    if (secondary) {
      const permit = evidence.permit;
      sidebar(
        'SN74AHCT00N',
        [
          ['Board', '23 × 58 mm'],
          ['Pin assignment', permit.connected_pads + ' / 32'],
          ['Signal nets', permit.nets],
          ['ERC / DRC', permit.erc + ' / ' + permit.drc],
          ['Sleep line open', fixed(data.permit.opencircuit_max_V, 3) + ' V'],
        ],
        'A separate board gates the drivers and the PCA9685 using the hardware run contact. Each sleep input requires its own 1.8 kΩ pull-down on the driver end.',
        'This is combinational logic. Keep the independent, manually reset power disconnect. Isolate power before reconnecting any wire.',
      );
      $('probe').textContent = 'B.Cu  ·  Open Oscilloscope → Interlock for simulated line faults.';
      return;
    }
    sidebar(
      'Single copper layer',
      [
        ['Board', '94 × 72 mm'],
        ['Pitch', '2.54 mm'],
        ['Mapped pads', evidence.board.connected_pads],
        ['Nets', evidence.board.nets],
        ['ERC / DRC', evidence.board.erc + ' / ' + evidence.board.drc],
      ],
      'KiCad schematic and routed board use the same pin map as the controller firmware. Download the schematic with Data.',
      'Logic breakout only. Power, interlocks, level conversion and sensors require the external harness. Confirm header pitch and mill a coupon before assembly.',
    );
    $('probe').textContent =
      'B.Cu  ·  KiCad plot in board coordinates  ·  Use the fabrication files for tooling.';
    return;
  }
  w = plot.clientWidth;
  h = plot.clientHeight;
  if (!w || !h) return;
  const dpr = devicePixelRatio;
  plot.width = w * dpr;
  plot.height = h * dpr;
  ctx.scale(dpr, dpr);
  ctx.font = '12px Consolas, monospace';
  if (tab === 'fea') structure();
  if (tab === 'validation') {
    const m = data.mission,
      mc = data.build_mc,
      p = data.evidence.physical;
    const config = data.grasp;
    if (option === -18 || option === -17) {
      const key=option===-18?'o-trial':'o-drag', o=data['o-summary'].series[key], c=data[key+'-check'];
      $('title').textContent=option===-18?'O · Integrated bearing drive':'O · Higher bearing losses';
      $('export').href='/'+key+'-system.csv';
      sidebar('Paired builds · two beams',[
        ['Original checks',c.passed+' / '+c.n],['Original frames',o.first_frames+' / '+c.n],
        ['Min. strafe',fixed(o.strafe_mm,2)+' mm'],['Peak axle seat',fixed(c.max_seat_N,2)+' N'],
        ['Stop reserve',fixed(c.min_stop_mm,3)+' mm'],['Min. servo rail',fixed(o.servo_V,3)+' V'],
        ['Thermal peak',fixed(o.peak_C,2)+' °C'],['Longest pause total',fixed(o.wait_s/60,1)+' min'],
        ['Physical trials',p.n]
      ],'Each simulated build includes frame selection, hinge fitting, both encoder beam profiles, payload release and the spring stop sweep. These thermal results use the original 20 minute schedule with cooling pauses. See Power & cooling → Sensor lag for the new cutoff and its limits.',
      'The two loss settings share the same 320 builds. Results assume the bearing fits pass inspection. Check the short plastic axle support for creep and wear before power.');
      return traces(c.rows,[[1,'Shoulder',0,22,'N'],[2,'Cup',0,22,'N'],[3,'Bearing',0,22,'N'],[4,'Pass',0,1,'',0]],'seed');
    }
    if (option === -16) {
      const d=data['keyed-check'], r=data['meter-report'];
      $('title').textContent='N · Keyed rim and removable screw axles';
      $('export').href='/keyed-system.csv';
      sidebar('Integrated simulation',[
        ['Nominal passes',d.passed+' / '+d.n],['Second frames',data['keyed-registration'].second],
        ['Minimum strafe',fixed(r.strafe_mm,2)+' mm'],['Minimum servo',fixed(r.servo_V,3)+' V'],
        ['Local bus minimum',fixed(r.monitor_V,3)+' V'],['Peak pack',fixed(r.peak_A,2)+' A'],
        ['Peak shoulder',fixed(d.max_seat_N,2)+' N'],['Stop clearance',fixed(d.min_stop_mm,3)+' mm'],
        ['Peak temperature',fixed(d.peak_C,1)+' °C'],['Physical trials',p.n]
      ],'The chart uses 15% damping. At 5%, '+r.low_damping_fail+' build showed lift with a stiff pad. All passed at 44, 45 and 46 N/mm.',
        'These runs omit load-dependent roller drag. With assumed sliding friction, '+data['journal-motion'].series['journal-sliding-broad'].passed+' of 320 loaded missions pass. See Structure → Roller drag.');
      return traces(d.rows,[[1,'Shoulder',0,20,'N'],[2,'Cup',0,20,'N'],[3,'Bearing',0,20,'N'],[4,'Nominal pass',0,1,'',0]],'seed');
    }
    if (option >= -15 && option <= -13) {
      const [name,heading] = [
        ['prospective','Independent builds'],['screened','Replaying L validation'],['matched','Replaying K builds']
      ][option+15];
      const d = data[name+'-check'], lot = data['lot-comparison'][name];
      const missed = Object.entries(d.failures).map(([why,n])=>n+' '+why).join(', ');
      $('title').textContent = 'M · '+heading;
      $('export').href = '/'+name+'-system.csv';
      sidebar('Integrated simulation',[
        ['Passes',d.passed+' / '+d.n],['95% lower bound',pct(d.lower)],
        ['Forks tested per build',fixed(lot.used/d.n,2)],['Minimum gap',fixed(lot.min_clearance_mm,3)+' mm'],
        ['Max open',fixed(lot.max_open_V,3)+' V'],['Min blocked',fixed(lot.min_blocked_V,3)+' V'],
        ['Peak shoulder',fixed(d.max_seat_N,2)+' N'],['Peak temperature',fixed(d.peak_C,1)+' °C'],
        ['Mean cooling delay',fixed(d.mean_pause_s,1)+' s'],['Physical trials',p.n]
      ], (missed ? 'Failures by gate · '+missed+'. ' : 'All simulated builds passed. ')+
        'Four forks selected by measured depth and current. Turn braking lasts 100 ms. The stall limit stays at 300 ms.',
        'The lower bound applies to this model. The unloaded inspection and powered qualification still require real hardware.');
      return traces(d.rows,[[1,'Shoulder',0,20,'N'],[2,'Cup',0,20,'N'],[3,'Bearing',0,20,'N'],[4,'Combined pass',0,1,'',0]],'seed');
    }
    if (option === -12 || option === -11) {
      const fresh = option === -11;
      const name = fresh ? 'validation' : 'buffered';
      const d = data[name+'-check'];
      $('title').textContent = fresh ? 'L · independent builds' : 'L · same builds as K';
      $('export').href = '/'+name+'-system.csv';
      sidebar('Integrated simulation',[
        ['Passes',d.passed+' / '+d.n],['95% lower bound',pct(d.lower)],
        ['Peak shoulder',fixed(d.max_seat_N,2)+' N'],['Smallest stop gap',fixed(d.min_stop_mm,3)+' mm'],
        ['Peak temperature',fixed(d.peak_C,1)+' °C'],['Mean cooling delay',fixed(d.mean_pause_s,1)+' s'],
        ['Longest delay',d.max_pause_s+' s'],['Physical trials',p.n]
      ],fresh ? 'Four misses in a separate cohort. Two contrast, one clearance and one motion failure.' :
        'All 11 K failures recovered. Gauge the cup, check the cushion and fit up to three gripper pairs before motion.',
        'Each build includes both optical profiles and 20 complete minutes of workload. Cooling pauses add elapsed time. Electrical and assembly checks are separate.');
      return traces(d.rows,[[1,'Shoulder',0,20,'N'],[2,'Cup',0,20,'N'],[3,'Bearing',0,20,'N'],[4,'Combined pass',0,1,'',0]],'seed');
    }
    if (option === -10) {
      const {initial, final: r} = data.preload;
      const total = n => n+' / '+r.n;
      $('title').textContent = 'Revision K · seated wheels';
      $('export').href = '/pulse-system.csv';
      sidebar('Integrated simulation', [
        ['Fixed length · load',total(r.fixed)], ['Measured fit',total(r.fit)],
        ['Before tuning',total(initial.passed)], ['Fresh builds',total(r.passed)],
        ['95% lower bound',pct(r.lower)], ['Physical trials',p.n],
      ], 'Measure the spring before assembly. A 9.8 N preload holds the wheel against its shoulder. The new braking sequence passed 33 of 36 selected cases. This chart shows an independent run.',
      'Two builds failed fitting before motion and show zero force. Eight missed earlier gates in total. Three more exceeded the seat limit. The bound applies only to this simulation.');
      return traces(r.chart, [[1,'Fixed setting · preload',0,1,'',0],[8,'Shoulder peak',0,24,'N'],[10,'Bearing peak',0,14,'N'],
        [3,'All four stiffnesses',0,1,'',0],[5,'Combined pass',0,1,'',0]],'seed');
    }
    if (option === -9) {
      const {trace, case: c, final: r} = data.preload;
      $('title').textContent = 'Rear right · same excitation, two joints';
      $('export').href = '/spring-impact-trace.csv';
      sidebar('Seed '+c.seed+' · '+c.station, [
        ['Stiffness',fixed(+c.k_N_mm,0)+' N/mm'], ['Step','10 µs'],
        ['Gap · absolute peak',fixed(Math.max(...trace.map(row=>Math.abs(row[3]))),1)+' N'],
        ['Spring · absolute peak',fixed(Math.max(...trace.map(row=>Math.abs(row[7]))),1)+' N'],
        ['Seat over 20 N',r.seat_excess+' builds'],['Lost contact',r.lost_seat+' build'],
      ], 'The graph covers the largest predicted impact with free play. Positive bearing reaction points outboard. The spring pushes against the shoulder throughout this event.',
      'Forces are interpolated from 1 ms simulation samples. A shorter integration step cannot recover unmeasured shock frequencies. Measure stiffness and damping.');
      return traces(trace, [[1,'Outward drive',-12,12,'N'],[2,'Free play · position',-.1,.32,'mm',3],
        [3,'Gap · net reaction',-110,110,'N'],[7,'Spring · net reaction',-14,14,'N'],[5,'Shoulder',0,24,'N']],'ms');
    }
    if (option === -8) {
      const r=data.preload.refinement;
      $('title').textContent = 'Time step and damping sensitivity';
      $('export').href='/spring-refined.csv';
      sidebar('21 selected builds', [
        ['1 ms · rejected',r[3][5]],['½ ms · rejected',r[4][5]],['¼ ms · rejected',r[5][5]],
        ['Light damping · ¼ ms',r[2][5]],['Firm damping · ¼ ms',r[8][5]],
        ['Highest seat load',fixed(Math.max(...r.map(v=>v[6])),2)+' N'],
      ], 'Each line shows peak force over four possible support stiffnesses. The x axis is the MuJoCo step duration. The independent impact model uses 10 µs steps throughout.',
      'The selected builds include high loads and borderline cases. Changes in pass decisions indicate incomplete convergence. These are sensitivity checks, outside the 320-build result.');
      const samples=[2,1,0].map(i=>[r[i][1],r[i][6],r[i+3][6],r[i+6][6],20]);
      return traces(samples,[[1,'Seat · ζ 0.05',15,25,'N'],[2,'Seat · ζ 0.15',15,25,'N'],
        [3,'Seat · ζ 0.30',15,25,'N'],[4,'Screen',15,25,'N']],'ms');
    }
    if (option === -7) {
      const r = data.retention;
      const total = v => v+' / '+r.n;
      $('title').textContent = 'Revision H · four retained wheels';
      $('export').href = '/retained-system.csv';
      sidebar('Simulated builds', [
        ['One fixed length',total(r.fixed)], ['Adjusted separately',total(r.set)],
        ['Combined pass',total(r.passed)], ['95% lower bound',pct(r.lower)],
        ['Peak push',fixed(r.push_N,2)+' N'], ['Peak pull',fixed(r.pull_N,2)+' N'],
      ], 'A fixed setting often binds a wheel or leaves too much play. Indicate each end to 0.20 mm. The combined result includes motion, cooling, two beam profiles and a provisional 20 N screen.',
        'Model only. Two builds failed before motion and show zero load. The impact sensitivity in Stop force needs a physical measurement.');
      return traces(r.chart, [[1,'Fixed length · fit',0,1,'',0],[2,'Measured setting · fit',0,1,'',0],
        [6,'Push',0,20,'N'],[7,'Pull',0,20,'N'],[5,'Combined pass',0,1,'',0]],'seed',true);
    }
    if (option === -6) {
      const r = data.retention, a = r.mechanics;
      $('title').textContent = 'Rear left · axial stop at 1,955 ms';
      $('export').href = '/retainer-trace.csv';
      sidebar('Seed 520275 · broad beam', [
        ['Peak pull · 1 ms',fixed(r.step[0][3],2)+' N'],
        ['Peak pull · ¼ ms',fixed(r.step[2][3],2)+' N'],
        ['Worst overtravel',fixed(r.stop_penetration_mm,3)+' mm'],
        ['Approach speed',fixed(a.speed_m_s*1000,1)+' mm/s'],
        ['Stiff limit',fixed(a.impact.at(-1)[1],1)+' N'],
        ['Proposed proof',a.proposed_proof_N+' N'],
      ], 'Positive force is pull. The traces use 1 ms steps. Peak values compare nine replays. Solver compliance allows motion beyond the stops.',
      'A separate undamped impact model exceeds the proposed proof load above '+fixed(a.limit_stiffness_N_mm,0)+' N/mm. Measure the real joint response before release.');
      return traces(r.trace, [[3,'Rear left · travel',-.1,.35,'mm',3],[7,'Rear left · stop',-16,12,'N'],
        [8,'Rear right · stop',-16,12,'N'],[5,'Front left · stop',-16,12,'N'],[6,'Front right · stop',-16,12,'N']],'ms');
    }
    if (option === -5) {
      const {profiles, charts, n, disagreements} = data.traction;
      const mount = data.wheel.mount;
      $('title').textContent = 'Loaded lateral travel · matched builds';
      $('export').href = '/wheel-paired.csv';
      const cases = [['rigid','Rigid coupling'], ['lash','With play'], ['trim','+8 points'],
        ['high','+16 points'], ['fine','+16 points · fine mesh']];
      sidebar('Passing the loaded mission', [
        ...cases.map(([key, label])=>[label,profiles[key].outcomes.ok + ' / ' + n]),
        ['Modeled reversal',fixed(mount.lash_deg,1)+'° · '+fixed(mount.rim_motion_mm,1)+' mm'],
      ], 'Each row shows sideways travel in mm. The target is 75 mm. The extra PWM duty applies only on the fitted 3.3 V rail and tapers as forward or turn demand rises.',
        'The same 64 simulated builds were used to select the controller. Finer contacts changed ' + disagreements.length + ' pass decisions. Axial retention remains unmeasured.');
      return traces(charts, cases.map(([,name], i) => [i+1,name,0,220,'mm',1]), 'seed');
    }
    if (option === -4) {
      const { mass, mount, contact } = data.wheel;
      $('title').textContent = 'Radial error through one roller pitch';
      $('export').href = '/wheel-contact.csv';
      const cases = [['0','Earlier · 7'],['11','Installed · 11'],['21','Refined · 21']];
      sidebar('Maximum contact dip', [
        ...cases.map(([key,label])=>[label,fixed(contact.stations[key].max_dip_um,2)+' µm']),
        ['Estimated wheel', fixed(mass.assembly_g,2)+' g'],
        ['Shaft engagement', fixed(mount.flat_engaged_mm)+' mm'],
        ['Hex engagement', fixed(mount.hex_engaged_mm)+' mm'],
      ], 'The horizontal axis covers 40° of travel between rollers. Each trace measures how far the discrete model falls below a continuous 30 mm radius.',
        'This measures numerical contact error. Actual eccentricity, silicone compression, clearance and mass need measurements on each delivered wheel.');
      return traces(data.traction.contact,cases.map(([,label],i)=>[i+1,label,0,45,'µm',2]),'°');
    }
    if ([-3,8,9,10].includes(option)) {
      const d = option === 8 ? data.pickup : option === 9 ? data.drive : option === 10 ? data.sorted : data.pulse;
      const comparison = option === -3 ? data.preload.final.forks : data['fork-selection'].cohorts.at(-1);
      const frame = option === -3 || option === 10
        ? 'Before soldering, ' + comparison.changed + ' builds used the spare fork. On these 320 sets, optical checks alone improved from ' + comparison.original + ' to ' + comparison.selected + '. '
        : '';
      $('title').textContent = option === 8 ? 'Revision F · archived trials' : option === 9 ? 'Four unsorted forks · revision G' : option === 10 ? 'Revision G · one spare fork' : 'Revision K · one spare fork';
      $('export').href = option === 8 ? '/pickup-joint.csv' : option === 9 ? '/drive-joint.csv' : option === 10 ? '/sorted-joint.csv' : '/pulse-joint.csv';
      const total = (value) => value + ' / ' + d.n;
      sidebar('Paired simulations at 30 µA', [
        ['Motion and cooling', total(d.pre)],
        ['47 kΩ · original', total(d.cases.E_bright.passed)],
        ['20 kΩ · original masks', total(d.cases.pull_only_bright.passed)],
        ['20 kΩ · new masks', total(d.passed)],
        ['Model lower bound', pct(d.lower)],
        ['50 µA stress', total(d.cases.F_excess.passed)],
      ], frame + `Two missions and five light conditions. ${d.gaps.floor.builds_below_limit} missed floor clearance, ${d.failures.motion || 0} failed the mission, ${d.failures.heat || 0} missed thermal reserve and ${d.failures.contrast || 0} missed contrast. A 1 means pass.`,
        'The bound applies to this simulated population. No physical qualification. At 50 µA the voltage margin fails even when pulses still appear.');
      return traces(d.charts, [
        [1, 'Motion and cooling', 0, 1, '', 0], [2, 'Original', 0, 1, '', 0],
        [3, 'Resistor only', 0, 1, '', 0], [5, 'All gates', 0, 1, '', 0],
        [4, '50 µA stress', 0, 1, '', 0],
      ], 'seed', true);
    }
    if (option === 7) {
      const { holdout:f }=data.encoder;
      $('title').textContent='Revision E · archived trials';
      $('export').href='/axle-fit.csv';
      sidebar('Simulated builds passing all checks', [
        ['Loose fit · narrow',f.loose.combined+' / 320'],
        ['Broad · no shields',f.broad.combined+' / 320'],
        ['First shield',f.first.combined+' / 320'],
        ['Revised · broad',f.masked.combined+' / 320'],
        ['Revised · narrow',f.narrow.combined+' / 320'],
        ['30 µA stray light',f.sunlight.combined+' / 320'],
      ],'The same builds face two assumed beam profiles. Each must pass fitting, motion, thermal and four optical checks.',
      'The supplier does not give a beam profile. Measure all four collectors in the intended light. The bright stress case fails.');
      return traces(data.encoder.trials,[
        [1,'Motion and cooling',0,1,'',0],[2,'First shield',0,1,'',0],
        [3,'Revised · broad',0,1,'',0],[4,'Revised · narrow',0,1,'',0],[5,'High stray current',0,1,'',0],
      ],'seed',true);
    }
    if (option === 6) {
      const { routes: { printed, bored, finished }, rows } = data['acm-fit'];
      $('title').textContent = 'Assembly fit and thermal reserve';
      $('export').href = '/acm-fit.csv';
      sidebar('Same 320 motion trials', [
        ['As printed', printed.passed + ' / ' + printed.n],
        ['Bores finished', bored.passed + ' / ' + bored.n],
        ['All fits finished', finished.passed + ' / ' + finished.n],
        ['Model lower bound', pct(finished.lower)],
        ['Over 67 °C', finished.rejections.heat],
        ['Motion or fitting', finished.rejections.motion],
      ], 'Each prior motion result is paired with a new cooling module. The same deviations drive three processes, including a 20 minute duty cycle and 5 °C thermal reserve.',
      'One-sided 95% lower bound under assumed tolerances and heat transfer. The ±0.08 mm finishing target requires machining or inspection. No physical units tested.');
      return traces(rows, [
        [1,'Motion only',0,1,'',0],[2,'As printed',0,1,'',0],
        [3,'Bores finished',0,1,'',0],[4,'All fits finished',0,1,'',0],
      ], 'seed',true);
    }
    if (option === -2) {
      const t = data['motor-wide'], pair = data.opening;
      $('title').textContent = '3.3 V drive and wide release';
      $('export').href = '/motor-wide.csv';
      sidebar(t.n + ' new simulated builds', [
        ['First pair', t.first_pair.passed + ' / ' + t.n],
        ['With one spare', t.one_spare.passed + ' / ' + t.n],
        ['95% lower bound', pct(t.one_spare.lower)],
        ['Paired releases', pair.standard + ' → ' + pair.wide],
        ['Lowest motor rail', fixed(t.min_vm_V, 3) + ' V'],
        ['Physical units', p.n],
      ], 'Two chassis fit failures and one rejected washer set. A separate paired trial compares the two openings on the same 320 tokens.',
      'Simulated estimates only. Zero on the release trace means failed or untested. The converter sits on D048. Inspect Motor voltage in Oscilloscope.');
      traces(data.motorTrials, [
        [1, 'Chassis fit', 0, 1, '', 0],
        [2, 'Washer fit', 0, 1, '', 0],
        [3, 'Release', 0, 1, '', 0],
        [4, 'All gates', 0, 1, '', 0],
      ], 'seed', true);
      return;
    }
    if (option === -1) {
      const test = data.acceptance;
      $('title').textContent='Fit, travel, radio loss and release';
      $('export').href='/acceptance.csv';
      sidebar('240 simulated builds', [
        ['First pair',test.first_pair.passed+' / '+test.n],
        ['First pair lower bound',pct(test.first_pair.lower)],
        ['Spare pairs used',test.second_pairs],
        ['With one spare',test.one_spare.passed+' / '+test.n],
        ['With spare lower bound',pct(test.one_spare.lower)],
        ['Physical units', p.n],
      ],'Each trial applies the fitted washer torque to both motion and release. A rejected washer pair may be replaced once before motion. No failed drive or release is retried.',
      'Three tokens dropped on radio loss and two jammed on release. Bounds are one-sided 95% estimates within this model only. Use a catch fixture.');
      traces(data.fitted,[
        [3,'Left drag',20,30,'mNm'],
        [4,'Right drag',20,30,'mNm'],
        [9,'Loss ΔZ',-100,5,'mm'],
        [10,'Release ΔZ',-100,5,'mm']
      ],'seed');
      return;
    }
    if (option < 4) {
      const fit=data['insert-fit'];
      const kind = ['final', 'washer', 'trim', 'flat'][option],
        study = config[kind];
      $('title').textContent = option === 0 ? 'Contact and radio loss' : '50 g token · Seed 42004';
      $('export').href = option === 0 ? '/grip-final.csv' : '/grip-' + kind + '-trace.csv';
      if (option === 0) {
        sidebar(
          'Free-body simulation',
          [
            ['Motion and hold', study.passed + ' / ' + study.n],
            ['All checks',fit.joint_passed+' / '+fit.joint_n],
            ['Model lower bound', pct(fit.lower)],
            ['Commanded release', config.release.passed + ' / ' + config.release.n],
            ['Physical units', p.n],
          ],
          'The plot tracks displacement through travel and 2.65 s of radio loss. All checks include washer fit and a separate release test.',
          'The 20–30 mN·m hinge drag and slip response are assumptions. The softer hinge model passed ' +
            config.relaxed.passed +
            ' of ' +
            config.relaxed.n +
            '. Use a catch surface.',
        );
        const series = data.gripRuns;
        traces(
          series,
          [
            [7, 'Forward shift', 0, Math.ceil(Math.max(5, ...series.map((r) => r[7]))), 'mm'],
            [8, 'Lateral shift', 0, Math.ceil(Math.max(3, ...series.map((r) => r[8]))), 'mm'],
            [19, 'Stop |ΔZ|', 0, Math.ceil(Math.max(5, ...series.map((r) => r[19]))), 'mm'],
            [13, 'Pack', 6.3, 8.5, 'V'],
          ],
          'seed',
        );
      } else {
        const full = option === 1;
        const row = study.example;
        sidebar(
          ['', 'Recessed washers', 'Unresisted hinges', 'Original flat pads'][option],
          [
            ['Grip command', full ? '96%' : option === 2 ? '86%' : '100%'],
            ['Max travel |ΔX|', fixed(row[7]) + ' mm'],
            ['Max travel |ΔY|', fixed(row[8]) + ' mm'],
            ['Max travel |ΔZ|', fixed(row[9]) + ' mm'],
            ['Last ΔZ', fixed(row[16]) + ' mm'],
          ],
          'The support withdraws at 600 ms. Radio loss begins at 3,600 ms. The contact count includes each compliant side pad carrying over 5 mN.',
          full
            ? 'Washer drag can resist opening after the servo is disabled. Actual torque, wear and slip need bench measurements.'
            : 'No passive holding torque. The token can fall after the servos lose power.',
        );
        traces(
          study.trace,
          [
            [1, 'Left jaw', -16, 16, '°'],
            [2, 'Right jaw', -16, 16, '°'],
            [7, 'Token ΔZ', full ? -6 : -95, 2, 'mm'],
            [8, 'Pads in contact', 0, 2, '', 0],
          ],
          'ms',
        );
      }
      return;
    }
    $('title').textContent = option === 4 ? 'Drilling tolerance' : 'Revision C · analytical grip';
    $('export').href = option === 4 ? '/drilling.csv' : '/mission.csv';
    if (option === 5) {
      sidebar(
        '50 g token · 1–5 m radio',
        [
          ['Loaded runs', m.passed + ' / ' + m.n],
          ['Model lower bound', pct(m.lower)],
          ['Lowest servo rail', fixed(m.min_servo_V, 3) + ' V'],
          ['Worst retention', fixed(m.worst_retention_ratio) + ' ×'],
          ['Physical units', p.n],
        ],
        'Earlier centered-token estimate using a friction margin. It omits contact motion and release. Compare with Payload holdout.',
        'The 95% lower confidence bound applies only to these simulation assumptions. Physical reliability requires independent prototype trials.',
      );
      traces(
        data.trials,
        [
          [1, 'Fit', 0, 1, '', 0],
          [6, 'Retention', 0, 6, '×'],
          [8, 'Pack', 6.3, 8.5, 'V'],
          [10, 'Peak draw', 0, 4, 'A'],
        ],
        'seed',
      );
    } else {
      const old = mc.drilling.filter((r) => r[1] === 3.6),
        now = mc.drilling.filter((r) => r[1] === 3.8);
      sidebar(
        data.clearance.screws + ' structural fasteners',
        [
          ['Sample size', mc.n.toLocaleString()],
          ['Initial at 80 µm', pct(old[2][2] / old[2][3])],
          ['Revised at 80 µm', pct(now[2][2] / now[2][3])],
          ['Combined screens', mc.passed.toLocaleString()],
          ['Engagement', data.clearance.min_engagement_mm + ' mm'],
        ],
        'The horizontal axis is the assumed standard deviation of position error per axis. Both designs use the same random offsets and require radial clearance and support under the head.',
        'Runout, systematic shifts, thread fit and material creep still need inspection. A loose fit can also reduce clamping performance.',
      );
      traces(
        old.map((a, i) => [Math.round(a[0] * 1000), (100 * a[2]) / a[3], (100 * now[i][2]) / now[i][3]]),
        [
          [1, 'Ø 3.6 mm', 0, 100, '%'],
          [2, 'Ø 3.8 mm', 0, 100, '%'],
        ],
        'µm',
      );
    }
  }
  if (tab === 'scope') {
    if (option === 12) {
      const o=data['o-summary'];
      $('title').textContent='O · Simulated local rails at 10 ms';
      $('export').href='/o-scope.csv';
      sidebar('Higher drag · build '+o.seed,[
        ['Motion', '0–6.25 s'], ['Opening control','6.25–7.80 s'],
        ['Servo minimum',fixed(o.scope_servo_V,3)+' V'],['Bus minimum',fixed(o.scope_bus_V,3)+' V']
      ],'The motion test and stationary opening test start independently. The plot joins both recordings for comparison. The selected specimen is the hottest higher-drag replay at zero sensor bias.',
      'The meter model samples mean converter current. Inrush, switching ripple and ADC timing still require physical measurements.');
      return traces(o.scope,[[1,'Traction',0,1.7,'A',3],[2,'Servo load',0,2,'A',3],[3,'Local bus',6.5,8.5,'V',3],[4,'Servo rail',4.75,5.05,'V',3],[5,'Pack current',0,2.5,'A',3]],'ms');
    }
    if (option === 11) {
      const e = data.encoder, a = e.ambient;
      $('title').textContent = 'Collector voltage under stray light';
      $('export').href = '/encoder-light.csv';
      const report = (probe) => fixed(probe.high, 3) + ' V · ' + probe.edges + ' rises';
      sidebar('ngspice · 180 rpm · 50 ms', [
        ['E · 30 µA', report(a.E_30)], ['F · 30 µA', report(a.F_30)],
        ['F · 50 µA', report(a.F_50)], ['F · 80 µA', report(a.F_80)],
        ['Required high', '> 2.40 V'], ['Model threshold', '1.90 V'],
      ], 'At 50 µA the output still switches with too little reserve. At 80 µA the collector cannot reset the input. Try both light faults in the live rig.',
        'Assumed detector current. The same light level can produce different currents depending on enclosure, angle and spectrum.');
      return traces(e.light, [[1, 'E · 30 µA', 0, 3.5, 'V'], [3, 'F · 30 µA', 0, 3.5, 'V'],
        [5, 'F · 50 µA', 0, 3.5, 'V'], [7, 'F · 80 µA', 0, 3.5, 'V']], 'ms');
    }
    if (option === 10) {
      const e=data.encoder;
      $('title').textContent='Optical pickup · 180 rpm';
      $('export').href='/encoder-scope.csv';
      sidebar('ITR9608-F · ngspice', [
        ['Shaft speed','3 turns/s'],
        ['Output','60 pulses/s'],
        ['Emitter',fixed(e.IF_mA,2)+' mA'],
        ['Collector swing',fixed(e.low_V,2)+' – '+fixed(e.high_V,2)+' V'],
        ['Edge timing difference',e.error_us+' µs'],
        ['Open lead · stop trip',e.motion.lead_open.ms+' ms'],
      ],'The phototransistor pulls low in a slot. A solid tooth interrupts the beam, raising the collector voltage and advancing the pulse count.',
      'Behavioural circuit with assumed response and thresholds. Compare against the live model by opening the FL encoder under Fault injection.');
      return traces(e.rows,[[1,'Transmission',0,1,''],[2,'Collector',0,3.5,'V'],[3,'GPIO',0,3.5,'V']],'ms');
    }
    if (option >= 8) {
      const tach = data.cooling.tach, edge = option === 9;
      $('title').textContent = edge ? 'Open-collector release at J4.18' : 'Tachometer and missing pulses';
      $('export').href = edge ? '/tach-edge.csv' : '/tach.csv';
      sidebar('GPIO21 · R8 to 3.3 V', [
        ['Falling edges', '2 per turn'],
        ['Rated frequency', tach.hz + ' Hz'],
        ['Max. pull-up current', fixed(tach.max_mA) + ' mA'],
        ['Rise · 150 pF', fixed(tach.rise_us[0]) + ' µs'],
        ['Rise · 2 nF', fixed(tach.rise_us[1]) + ' µs'],
      ], edge ? 'Compare a 150 pF harness with a 2 nF stress case. The 10–90% rise time scales with total input capacitance.' :
        'After three cycles the lower traces stop switching. Either logic state is possible with a stationary rotor. Watch the falling-edge count.',
      'Synthetic RC traces with 50% duty, 0.5 V saturation and a 10 kΩ pull-up. A rotating blower can still have a blocked inlet.');
      return traces(edge ? tach.edge : tach.rows, edge ?
        [[1,'150 pF',0,3.5,'V'],[2,'2 nF',0,3.5,'V']] :
        [[1,'Running',0,3.5,'V'],[3,'Stops high',0,3.5,'V'],[4,'Stops low',0,3.5,'V']], edge ? 'µs' : 'ms');
    }
    if (option === 7) {
      const { fast, slow, low } = data.regulated;
      const { metrics, rows } = data['vm-scope'];
      $('title').textContent = 'Motor terminals at hard shutdown';
      $('export').href = '/vm-scope.csv';
      sidebar('Same 240 simulated builds', [
        ['2S · original', data.acceptance.one_spare.passed + ' passed'],
        ['5 V · fast decay', fast.passed + ' passed'],
        ['5 V · slow decay', slow.passed + ' passed'],
        ['3.3 V · slow decay', low.passed + ' passed'],
        ['3.3 V · cutoff', fixed(metrics.low.cutoff_min_V) + ' V'],
      ], 'Motion, fit and release use one spare pair. The separate ngspice traces show a stopped rotor, high input corner and bridge disable at 1,325 µs.',
      'Comparison models exclude the installed harness. The 3.3 V option uses a separate motor supply. Never draw motor current from a controller pin.');
      traces(rows, [
        [2, '2S · fast', -10, 10, 'V'],
        [5, '5 V · fast', -10, 10, 'V'],
        [8, '5 V · slow', -10, 10, 'V'],
        [11, '3.3 V · slow', -10, 10, 'V'],
      ], 'µs');
      return;
    }
    $('export').href = option >= 3 ? '/permit-scope.csv' : '/scope.csv';
    $('title').textContent = option >= 3 ? 'Interlock line faults' : 'Power and signal integrity';
    if (option >= 3) {
      const p = data.permit;
      sidebar(
        'Logic-level transient',
        [
          ['Truth table', p.truth.length + ' states'],
          ['Open sleep bias', fixed(p.opencircuit_max_V, 3) + ' V'],
          ['Contact to inhibit', fixed(p.contact_sleep_us, 2) + ' µs'],
          ['Broken enable', fixed(p.enable_open_us, 2) + ' µs'],
          ['Sleep disconnect', fixed(p.remote_open_us, 2) + ' µs'],
        ],
        'Run opens at 2 ms, ENABLE opens at 4 ms and the sleep wire opens at 5 ms. The last case disables the motors while the servo request stays active. High OE inhibits servo pulses.',
        'Simulated electrical propagation only. No physical contact delay or stopping distance is included. A reconnected command lead can re-enable an active request.',
      );
      traces(
        option === 3 ? p.overview : p.edges[option - 4],
        [
          [1, 'Enable', 0, 3.5, 'V'],
          [2, 'Run feedback', 0, 3.5, 'V'],
          [5, 'Driver nSLEEP', 0, 5, 'V'],
          [6, 'Servo OE', 0, 5, 'V'],
        ],
        'µs',
      );
      return;
    }
    sidebar(
      'ngspice transient',
      [
        ['Baseline minimum', fixed(a.min_bus, 3) + ' V'],
        ['Revised minimum', fixed(b.min_bus, 3) + ' V'],
        ['Source peak', fixed(b.peak_source) + ' A'],
        ['Winding peak', fixed(b.peak_coil) + ' A'],
        ['SDA rise', fixed(b.rise_ns, 0) + ' ns'],
      ],
      'Four motor branches share a 2S supply. Local capacitance and shorter leads reduce bus ripple. Probe the captured switching cycles or bridge shutdown.',
      'Ideal switches and assumed parasitics. Verify flyback, logic thresholds and 100 kHz bus timing on the assembled harness.',
    );
    traces(
      option === 1 ? scope.stop : scope.rows,
      option === 2
        ? [
            [2, 'PWM', 0, 3.5, 'V'],
            [5, 'Echo', 0, 3.5, 'V'],
            [6, 'SDA', 0, 3.5, 'V'],
            [7, 'Enable', 0, 3.5, 'V'],
          ]
        : [
            [1, 'Supply', 6.9, 7.5, 'V', 3],
            [option ? 7 : 2, option ? 'Enable' : 'PWM', 0, 3.5, 'V'],
            [3, 'FL coil', -0.1, 0.9, 'A', 3],
            [4, 'Source', -0.5, 2.7, 'A'],
          ],
      'µs',
    );
  }
  if (tab === 'logic') {
    if(option===26){
      const d=data['ad-view'];
      $('title').textContent='AD · Sideways travel and wheel loading';
      $('export').href='/ad-view.csv';
      sidebar('One second strafe',[
        ['AC travel',fixed(d.before,1)+' mm'],['AD travel',fixed(d.after,1)+' mm'],
        ['All four loaded · AC',fixed(d.ac,1)+' ms'],['All four loaded · AD',fixed(d.ad,1)+' ms'],
        ['FL / RR',d.left],['FR / RL',d.right],
      ],'Build 1250165 at 0.25 ms. Each trace shows the travel or average force over successive 10 ms windows. All four loaded counts substeps with more than 0.25 N on every wheel.',
        'Only the motor mount and modeled mass change. Roller stiffness, floor errors and settling need physical checks.');
      return traces(d.trace,[[1,'AC travel',-5,175,'mm',1],[2,'AD travel',-5,175,'mm',1],
        [3,'AC · FL',0,15,'N',2],[4,'AD · FL',0,15,'N',2],[5,'AC · FR',0,15,'N',2],[6,'AD · FR',0,15,'N',2],
        [7,'AC · RL',0,15,'N',2],[8,'AD · RL',0,15,'N',2],[9,'AC · RR',0,15,'N',2],[10,'AD · RR',0,15,'N',2]],'ms');
    }
    if(option===25){
      const d=data['ab-grip'];
      $('title').textContent='AB · Support after an interrupted pulse';
      $('export').href='/ab-grip.csv';
      sidebar('50 g token',[
        ['Cut after','1,001 µs'],['Torque tail','6.64 ms'],
        ['AA · Original drops',d.original+' / 640'],
        ['AB · Tapered drops',d.tapered+' / 640'],
        ['Stand clearance',fixed(d.clearance,2)+' mm'],
        ['Commanded releases',d.releases+' / 704'],
      ],'The left jaw retreats after power loss. Trace the token height as the original ledge loses support. The taper reaches farther under the token at the base of the jaw.',
      'One simulated build at 0.25 ms resolution. The comparison counts use two cut times per assembly. Actual holding torque and release timing require a bench test. ');
      const link=document.createElement('a');
      link.href='/Jaws.step';
      link.textContent='Jaws STEP ↓';
      $('limits').append(link);
      for(const [path,label] of [['ab-kit','Jaw kit'],['ac-study','Mounted trials']]){
        const more=document.createElement('a');
        more.href='/'+path+'.csv';
        more.textContent=label+' ↓';
        $('limits').append(' · ',more);
      }
      return traces(d.trace,[[1,'AA left',0,10,'°',2],[2,'AB left',0,10,'°',2],
        [3,'AA drop',-1,26,'mm',2],[4,'AB drop',-1,26,'mm',2],
        [5,'AA torque',-110,10,'N mm',1],[6,'AB torque',-110,10,'N mm',1]],'ms');
    }
    if(option===23 || option===24) return jawScope(option===24);
    if(option===21 || option===22) return loopScope(option===22);
    if(option===19 || option===20) return seriesScope(option===20);
    if(option===13 || option===18) return servoHeat(option===18);
    if(option>=14 && option<=17) return drainScope(option);
    if(option>=10 && option<=12) {
      const w=data['w-study'], m=w.missions, e=w.electric, s=w.spice;
      const rise=option===10, decay=option===11;
      $('title').textContent=rise?'W · Startup current':decay?'W · Time to discharge':'W · Loaded release';
      $('export').href=rise?'/w-rise.csv':decay?'/w-decay.csv':'/w-missions.csv';
      if(!rise && !decay){
        sidebar('W01 · 50 g token',[
          ['Completed trials',m.passes+' / '+m.intended],
          ['Distinct modeled units',m.unique],
          ['Latched on injected fault',m.tripped+' / '+m.injected],
          ['Peak pack draw',fixed(m.peak,3)+' A'],
          ['Lowest active terminal',fixed(m.min_servo,3)+' V'],
          ['Drop after release',m.release_ms.join('–')+' ms'],
          ['Median added energy',fixed(m.median_extra_j,2)+' J'],
          ['Full-load resistor bank',fixed(e.power_W,3)+' W'],
        ],'Same modeled builds as V. The paired trials include radio loss, neutral rearm and explicit release. Power use includes all four discharge paths.',
          'The 3 A servo stress case exceeds continuous pack control limits at some settings. No physical trials.');
        return traces(w.carry,[[1,'Token height change',-100,5,'mm'],[2,'Servo demand',0,1.8,'A'],
          [3,'Pack current',0,3,'A'],[4,'Bus voltage',6,8.6,'V']],'ms',true);
      }
      sidebar(rise?'Startup · ngspice':'After inhibit · ngspice',rise?[
        ['Original · 470 µF',fixed(s.peak_A[0],2)+' A'],
        ['W · 564 µF',fixed(s.peak_A[1],2)+' A'],
        ['C4 · timing capacitor','33 nF'],
        ['10–90% rise screen','1.5–2.4 ms'],
        ['Earliest clear margin',fixed(e.startup_clear_ms,2)+' ms'],
        ['Startup pack screen',fixed(e.startup.max_pack_A,2)+' A'],
      ]:[
        ['Target','0.5 V in 180 ms'],
        ['U · 470 µF',fixed(s.u.half_ms,2)+' ms'],
        ['270 Ω · one open',fixed(s.first.half_ms,2)+' ms'],
        ['240 Ω · one open',fixed(s.open1.half_ms,2)+' ms'],
        ['240 Ω · two open',fixed(s.open2.half_ms,2)+' ms'],
        ['One open at 180 ms',fixed(s.open1.at180_V,3)+' V'],
        ['From stalled update',fixed(e.stall_ms,2)+' ms'],
      ],rise?'The switch turns on at 1 ms. The model uses linear slopes and excludes servo motion. Measure the actual slope under load.':
          'Zero marks the falling permit. Open-path tests assume 564 µF, 1 mA backfeed and no internal pull-down. Two open resistors miss the target.',
          'Unbuilt board. The 0.5 V threshold is a test reference. Measure torque removal separately.');
      return rise?traces(w.rise,[[3,'U · rail',0,5.2,'V'],[4,'W · rail',0,5.2,'V'],
             [8,'U · current',0,3.4,'A'],[9,'W · current',0,3.4,'A']],'ms',true):
          traces(w.decay,[[3,'U · 470 µF',0,5.2,'V'],[5,'270 Ω · one open',0,5.2,'V'],
             [6,'240 Ω · one open',0,5.2,'V'],[7,'240 Ω · two open',0,5.2,'V']],'ms',true);
    }
    if (option===8 || option===9) {
      const v=data['v-control'], c=v.groups, edges=option===8;
      $('title').textContent=edges?'V · Interrupted right jaw command':'V · From I²C write to jaw motion';
      $('export').href=edges?'/v-prefix.csv':'/v-missions.csv';
      const faults=[c.fault,c.release_bus,c.read_error];
      const total=key=>faults.reduce((sum,r)=>sum+r[key],0);
      sidebar(edges?'STOP after byte 11':'V · Simulated chassis',edges?[
        ['Requested right pulse',fixed(v.widths[0][1],1)+' µs'],
        ['U · interrupted',fixed(v.widths[0][2],1)+' µs'],
        ['V · interrupted',fixed(v.widths[1][2],1)+' µs'],
        ['U · torn jaw commands',v.U.jaw.toLocaleString()],
        ['V · torn jaw commands',v.V.jaw.toLocaleString()],
        ['Mixed pairs · phase test',v.phases.split+' / 4,096'],
        ['Worst pair sum error',fixed(v.V.max_sum_error_ticks*20000/4096,1)+' µs'],
      ]:[
        ['Broad and narrow',v.both+' / '+c.broad.n],
        ['Slow / fast RC passed',c.slow.passed+' / '+c.fast.passed],
        ['Minimum terminal',fixed(Math.min(c.broad.lowest,c.narrow.lowest),3)+' V'],
        ['Write and readback¹',fixed(v.wire_us/1000,2)+' ms'],
        ['Bus faults latched',total('latched')+' / '+total('n')],
        ['Still powered at end',total('still_on')],
        ['Mixed pairs at release',c.release_bus.mixed+' / '+c.release_bus.n],
      ],edges?'Right jaw command from 96 to 100 µs of offset. A STOP just before the last register can combine bytes from two commands. Align rising edges to compare the widths.':
        'The 50 g trial uses the previous completed servo pulses. Link loss at 3.6 s, neutral rearm at 6.4 s and deliberate release at 7.1 s. ¹Ideal bus time includes five sensor reads.',
        edges?'Both jaw commands can still be one update apart. The V writer limits the step and requires a reset after a failed transfer.':
        'Injected failures are interrupted missions. A latched stop cannot guarantee that a suspended load will stay in the jaws.');
      return edges?traces(v.scope,[[1,'Previous right',0,1,'',0],[2,'Requested right',0,1,'',0],
        [3,'U · Partial STOP',0,1,'',0],[4,'V · Partial STOP',0,1,'',0]],'µs',true):
        traces(v.motion,[[1,'Sampled jaw gate',0,1,'',0],[2,'Left jaw',-12,16,'°'],[3,'Right jaw',-16,12,'°'],
          [4,'Token height change',-100,5,'mm'],[5,'Servo demand',0,1.6,'A'],[6,'Pack current',0,3,'A']],'ms',true);
    }
    if (option===6 || option===7) {
      const d=data['u-window'], m=d.limits, s=data['u-spice'], rail=option===7;
      $('title').textContent=rail?'U · Stored charge after inhibit':'U · One stop, two pulse widths';
      $('export').href=rail?'/u-decay.csv':'/u-edge.csv';
      sidebar(rail?'Switched rail · model only':'Frame gate · model only',rail?[
        ['Assumed output load','220 µF'],
        ['SPICE · switch off',fixed(s.power_ms,1)+' ms'],
        ['SPICE · below 0.5 V',fixed(s.half_volt_ms,1)+' ms'],
        ['Slow case · below 0.5 V',fixed(m.off_ms,1)+' ms'],
        ['L bin · below 4.80 V',m.legacy_misses+' / '+m.corners],
        ['U bin · below 4.80 V',m.screened_low+' / '+m.corners],
        ['Screened board at 3 A',fixed(m.screened,3)+' V'],
        ['Extra shared R to limit',fixed(m.screened_extra,2)+' mΩ'],
      ]:[
        ['SPICE · direct',fixed(s.direct_us,1)+' µs'],
        ['SPICE · gated',fixed(s.sampled_us,1)+' µs'],
        ['Direct · clipped cases',m.direct+' / '+m.phases],
        ['U · clipped cases',m.clipped+' / '+m.phases],
        ['Paired build passes',d.both+' / '+d.groups.broad.count],
        ['Forced cut · early drops',d.groups.forced.early+' / '+d.groups.forced.count],
      ],rail?'U requires a B21 measuring 5.04–5.08 V under load. A 470 µF load can remain above 0.5 V beyond the 250 ms restart guard. Verify stored charge and backfeed on the actual harness.':
        'At the falling permit edge, direct gating shortens the left jaw pulse. U samples permission before the first channel and lets the whole group finish.',
        'Proposed U board only. The upstream disconnect remains independent. Hardware timing and mechanical response are unverified.');
      return rail?traces(d.decay,[[1,'Power switch',0,1,'',0],[2,'47 µF',0,5.1,'V'],
        [3,'220 µF',0,5.1,'V'],[4,'470 µF',0,5.1,'V']],'ms',true):
        traces(d.edge,[[1,'Permit',0,1,'',0],[2,'Direct · clipped',0,1,'',0],
          [3,'U · complete',0,1,'',0]],'µs',true);
    }
    if (option===4 || option===5) {
      const d=data['s-shutdown'], c=d.cases, early=option===5;
      $('title').textContent=early?'T · Requesting a clean final pulse':'S · When the last pulse is cut short';
      $('export').href=early?'/s-quiet.csv':'/s-decoder.csv';
      const drops=k=>c[k].early+' / '+c[k].count;
      sidebar(early?'Proposed timing · bench only':'One jaw · 1.412 ms last pulse',early?[
        ['Request after silence','100 ms'],['Radio cutoff','160 ms'],
        ['Frame boundary · early drops',drops('late')],
        ['Asynchronous · early drops',drops('async')],
        ['Asynchronous · retained',c.async.retained+' / '+c.async.count],
        ['Clean off · clipped phases',d.counts.frame[0]+' / 4096'],
        ['Immediate off · clipped phases',d.counts.async[0]+' / 4096'],
      ]:[
        ['20 ms response · early drops',drops('cut20')],
        ['100 ms response · early drops',drops('cut100')],
        ['500 ms response · early drops',drops('cut500')],
        ['100 ms · within travel limits',c.cut100.retained+' / '+c.cut100.count],
        ['Last command held · torque',fixed(c.hold.torque_Nmm,1)+' mN·m'],
        ['OE · clipped phases',d.counts.oe[0]+' / 4096'],
      ],early?'On this specimen the cut pulse shifts the token outside its 5 mm vertical limit. Other specimens fall. The controller always keeps the 160 ms deadline.':
        'The first two traces show token height with a clean stop and with a shortened last command. A digital servo can also hold its last command after pulses stop.',
        'Sensitivity study only. Phase counts use a 25 MHz clock and 1 ms write delay. Measure the real outputs and the servo response before powered trials.');
      return traces(d.chart,early?[[8,'S · Pulses permitted',0,1,'',0],[9,'T · Pulses after 30 ms delay',0,1,'',0],
        [3,'T · Clean stop',-7,1,'mm'],[4,'T · Cut pulse',-7,1,'mm']]:
        [[1,'Clean stop',-95,5,'mm'],[2,'Cut pulse · 100 ms response',-95,5,'mm'],
         [8,'S · Pulses permitted',0,1,'',0],[7,'Last command held · torque',0,110,'mN·m']],'ms',true);
    }
    if (option===2 || option===3) {
      const d=data['s-recovery'], c=d.cases, detail=option===3;
      $('title').textContent=detail?'S · Release over the catch tray':'S · Holding the token through rearm';
      $('export').href=detail?'/s-broad.csv':'/s-missions.csv';
      sidebar(detail?'Jaw commands · '+d.seed:'50 g payload · continuous trial',detail?[
        ['Neutral arm',d.arm_ms+' ms'],['Release requested',d.release_ms+' ms'],
        ['Token fell 25 mm',d.chart.find(r=>r[2]< -25)[0]+' ms'],
        ['Lowest servo rail',fixed(d.limits.min_servo_V,3)+' V'],
        ['Peak servo load',fixed(d.limits.peak_servo_A,2)+' A'],
        ['Peak opening torque',fixed(d.limits.peak_open_Nmm,1)+' mN·m'],
        ['Drive during recovery',fixed(d.limits.peak_pwm*100,0)+'%'],
      ]:[
        ['R · early drops',c.previous.early+' / '+c.previous.count],
        ['S · both beam tests',d.combined+' / '+c.broad.count],
        ['S · PWM shifted 10 ms',c.phase.passed+' / '+c.phase.count],
        ['S · 0.5 ms timestep',c.fine.passed+' / '+c.fine.count],
        ['S · early drops',c.broad.early+' / '+c.broad.count],
        ['S · time to fall 25 mm',c.broad.first_ms.join('–')+' ms'],
      ],detail?'The first trace shows when jaw pulses are enabled. Zero offset before enable means there is no pulse. The controller turns the outputs off again after one second.':
         'Radio loss at 3.6 s. Both controllers rearm at 6.4 s. R opens immediately. S waits for the release command at 7.1 s. Drag across the traces to compare token height and torque.',
         'These runs assume torque stops when pulses end. Open Last pulse to see early drops with other servo responses.');
      return traces(d.chart,detail?[[5,'Pulses enabled',0,1,'',0],[8,'Jaw offset',-100,150,'µs',0],
          [6,'Servo current',0,1.5,'A'],[7,'Servo rail',4.9,5.01,'V',3]]:
          [[1,'R · Token height change',-95,5,'mm'],[2,'S · Token height change',-95,5,'mm'],
           [3,'R · Jaw torque',0,100,'mN·m'],[4,'S · Jaw torque',0,100,'mN·m']],'ms',true);
    }
    sidebar(
      'Native controller replay',
      [
        ['Controller period', '10 ms'],
        ['Last command', '780 ms'],
        ['Timeout', logic.samples.find((r) => r[3] && !r[2])[0] + ' ms'],
        ['Braking window', '250 ms'],
        ['Fault tests', logic.faults.length + ' passed'],
      ],
      'Replay of the compiled control loop. At 400 ms a reversal starts a 140 ms brake. After radio silence the controller briefly shorts the motor windings, then releases the bridge.',
      'Sampled state transitions. Interrupt latency, real bridge decay and hardware cutout timing need bench traces.',
    );
    traces(
      logic.samples,
      option
        ? [
            [4, 'FL duty', -0.59, 0.59],
            [8, 'Pan', -1, 1],
            [9, 'Grip', 0, 1],
          ]
        : [
            [1, 'RX', 0, 1, '', 0],
            [2, 'Armed', 0, 1, '', 0],
            [3, 'Brake', 0, 1, '', 0],
            [4, 'FL duty', -0.59, 0.59],
          ],
      'ms',
      true,
    );
  }
  if (tab === 'power') {
    if (option === 0) return airflow();
    if (option === 20) {
      const d=data['r-validation'], base=d.fresh_normal, fitted=d.finish_installed;
      const groups=[base,d.finish_box,fitted,d.finish_subset];
      const rows=base.running.map((_,i)=>[10*i,...groups.map(g=>g.running[i])]);
      const completed=g=>g.r_finish+' / '+g.count;
      $('title').textContent='R · Uninterrupted runs by deck finish';
      $('export').href='/r-validation.csv';
      sidebar('D002 · Black anodizing',[
        ['Current deck · finished',completed(base)],
        ['Box model · finished',completed(d.finish_box)],
        ['Installed geometry · finished',completed(fitted)],
        ['Partial geometry · finished',completed(d.finish_subset)],
        ['Installed · added cooling',fixed(fitted.finish_W_K,4)+' W/K'],
        ['Adverse · finished',completed(d.finish_installed_adverse)],
        ['Adverse · above 67 °C',d.finish_installed_adverse.r_over],
      ],'Each trace counts the same 160 normal schedules every 10 seconds. The box model blocks more radiation. The partial model leaves out the harness and much of the chassis.',
      'The installed model includes cable envelopes. The finish is a proposed change. Measure its cooling effect and verify the sensor bonds on a physical deck.');
      return traces(rows,[[1,'Current deck',135,160,'runs',0],[2,'Box model',135,160,'runs',0],
        [3,'Installed geometry',135,160,'runs',0],[4,'Partial geometry',135,160,'runs',0]],'s',true);
    }
    if (option === 19) {
      const d=data['r-validation'], rows=data['r-challenge'].chart.poor_path_gradual;
      const n=d.fresh_normal, a=d.fresh_adverse;
      $('title').textContent='R · Gradual loss of thermal contact';
      $('export').href='/r-validation.csv';
      sidebar('Variable loads',[
        ['Normal · Q finished',n.q_finish+' / '+n.count],
        ['Normal · R finished',n.r_finish+' / '+n.count],
        ['Better deck · sensitivity',d.deck.r_finish+' / '+n.count],
        ['Better joint · sensitivity',d.joint.r_finish+' / '+n.count],
        ['Adverse · Q above 67 °C',a.q_over+' / '+a.count],
        ['Adverse · R above 67 °C',a.r_over+' / '+a.count],
        ['Adverse · R finished',a.r_finish+' / '+a.count],
        ['R after stop · above 67 °C',a.soak_over],
      ],'The trace shows a separate driver fault. Both sensors gradually lose contact while the actual package heats up. The controller detects a falling sum across both drivers.',
      'The two cooling comparisons change model parameters only. The adverse cases include warm air and reduced cooling. Five minutes of simulated idle follow each R stop.');
      return traces(rows,[[1,'Hot spot',30,70,'°C'],[2,'Probe A',30,70,'°C'],[3,'Probe B',30,70,'°C'],[4,'Hottest reading',30,70,'°C']],'s');
    }
    if (option === 18) {
      const p=data['r-pulse'];
      $('title').textContent='R · Why a heat pulse can miss a loose probe';
      $('export').href='/r-pulse.csv';
      sidebar('SPICE · Bench concept',[
        ['Pulse length','2.0 s'],['Peak excitation',fixed(p.peak_mW,3)+' mW'],
        ['Bonded · pulse rise',fixed(p.pulse_C[0])+' °C'],
        ['Wrong surface · rise',fixed(p.pulse_C[1])+' °C'],
        ['Air · pulse rise',fixed(p.pulse_C[2])+' °C'],
        ['Bonded at end',fixed(p.final_C[0])+' °C'],
        ['Wrong surface at end',fixed(p.final_C[1])+' °C']
      ],'The first two probes shed the same heat during the pulse. Once the target heats, the one touching adjacent metal reads low.',
      'A constructed counterexample. The robot uses the Q board without this pulse circuit.');
      return traces(p.chart,[[1,'Target',28,52,'°C'],[2,'Bonded',28,52,'°C'],[3,'Wrong surface',28,52,'°C'],[4,'In air',28,52,'°C']],'s');
    }
    if (option === 17) {
      const d=data['r-challenge'], r=data['r-matched'].cases, q=data['q-paired'].cases;
      const cases=Object.values(d.cases);
      const sum=fn=>cases.reduce((a,v)=>a+fn(v),0);
      const rows=d.chart.poor_path_abrupt.filter(row=>row[0]>=237);
      $('title').textContent='R · Both right probes lose contact';
      $('export').href='/r-challenge.csv';
      sidebar('Controller comparison',[
        ['Q · poor deck above 67 °C',q.tile_poor_both.exceeded+' / '+r.tile_poor_both.count],
        ['R · poor deck above 67 °C',r.tile_poor_both.exceeded+' / '+r.tile_poor_both.count],
        ['R · stress finished',r.tile_stress.continuous+' / '+r.tile_stress.count],
        ['Development trials',sum(x=>x.count)],
        ['Q above 67 °C',sum(x=>x.q_over)],
        ['R above 67 °C',sum(x=>x.exceeded)],
        ['R finished',sum(x=>x.continuous)]
      ],'Coupling falls from 95% to 25% over 239–240 s. The drop stops motion at '+fixed(rows.at(-1)[0],2)+' s, even though the two temperatures still agree.',
      'The first two rows use the same poor deck heat path and loose probes. Open Load trials for other duty cycles. Real heat transfer still needs measurement.');
      return traces(rows,[[1,'Hot spot',54,58,'°C'],[2,'Probe A',47,56,'°C'],[3,'Probe B',47,56,'°C'],[8,'Common drop',0,7,'°C']],'s');
    }
    if (option === 16) {
      const q=data['q-paired'], s=q.cases, total=' / '+q.n;
      const lift=q.inlet.right.a_lifts;
      $('title').textContent='Q · Right driver probe loses contact';
      $('export').href='/q-schedules.csv';
      sidebar('Paired probes · 20 min',[
        ['Nominal · finished',s.tile_local.continuous+total],
        ['Stress · epoxy only',s.stress.continuous+total],['Stress · ceramic',s.tile_stress.continuous+total],
        ['A loose · stopped',s.tile_a.stopped+total],['B loose · stopped',s.tile_b.stopped+total],
        ['Both loose · above 67 °C',s.tile_both.exceeded+total],
        ['Poor cooling · both loose',s.tile_poor_both.exceeded+total],
        ['ADC fault trials',q.faults.n]
      ],'Separate blocked inlet test. Probe A lifts at 100 s. A difference of 8 °C stops the drive at '+fixed(lift.stop_s,2)+' s. The hot spot reaches '+fixed(lift.hot_C,1)+' °C.',
      'With both probes loose, poor cooling pushed '+s.tile_poor_both.exceeded+' runs above 67 °C. In the separate blocked inlet test, both probes missed a hot spot of '+fixed(q.inlet.right.both_off.hot_C,1)+' °C.');
      return traces(q.inlet.chart.filter(r=>r[0]>=98),[[1,'Hot spot',56,59,'°C'],[2,'Probe A',45,57,'°C'],[3,'Probe B',53,56,'°C'],[4,'Difference',0,10,'°C']],'s');
    }
    if (option === 15) {
      const d=data['p-analog'];
      $('title').textContent='P · Sampling error and open lead';
      $('export').href='/p-analog.csv';
      sidebar('ngspice · TB-P01',[
        ['Peak error',fixed(d.kick_counts,2)+' counts'],['Added margin','2 counts'],
        ['Open threshold',d.first_high_code+' counts'],['Open to threshold',fixed(d.open_ms,2)+' ms'],
        ['Full scan',d.scan_ms+' ms'],['Open plus scan',fixed(d.open_and_scan_ms,2)+' ms']
      ],'The first two traces show charge sharing at the cold and hot limits. The third shows a hot sensor disconnecting at 0.01 ms.',
      'The switch and capacitor values are model assumptions. Check acquisition and timing with a scope on the built board.');
      return traces(d.chart,[[1,'Cold input',-1.6,.2,'counts'],[2,'Hot input',-.2,1.6,'counts'],[3,'Open lead',0,4096,'counts',0]],'ms');
    }
    if (option === 14) {
      const d=data['p-local'],c=d.cases,total=' / '+d.n;
      $('title').textContent='P · Five local probes, blocked inlet';
      $('export').href='/p-schedules.csv';
      sidebar('20 min simulation',[
        ['O · Full response',data['o-bond'].cases.epoxy.full+total],['P · Same heat model',c.shared.continuous+total],
        ['P · Package rise',c.local.continuous+total],['Early stops',c.local.stopped],
        ['Stress · stops',c.stress.stopped+total],['Stress · above 67 °C',c.stress.exceeded+total],
        ['Right loose · above 67 °C',c.loose_right.exceeded+total],['Open code · sampled',d.delays.open+' ms max'],
        ['Frozen ADC',d.delays.frozen+' ms max']
      ],'The chart shows a separate inlet test with 95% thermal coupling, 1.5 s lag and low readings. Peak '+fixed(d.inlet.bond_low.hot_C,1)+' °C at shutdown.',
      'A loose probe can give a valid but cold reading. At 25% coupling the hot spot reached '+fixed(d.inlet.lifted_low.hot_C,1)+' °C. Verify every bond on a fixture.');
      return traces(d.chart,[[1,'Hot spot',30,70,'°C'],[2,'Probe',30,70,'°C'],[3,'ADC',500,2100,'counts',0]],'s');
    }
    if (option === 11) {
      const d=data['cooling-watch'], limit=d.max_ms;
      $('title').textContent='O · Blower power lost at 1,200 ms';
      $('export').href='/cooling-events.csv';
      sidebar('Longest simulated delay',[
        ['Open tach wire',limit['open FG']+' ms'],['Power loss',limit['fan power']+' ms'],
        ['Low speed',limit['slow fan']+' ms'],['Extra pulses',limit['extra edges']+' ms'],
        ['Stuck conversion',limit['stale OS']+' ms'],['Probe offline',limit['probe I/O']+' ms'],
        ['Hot reading',limit.overheat+' ms'],['Latest initial arm',d.max_arm_ms+' ms']
      ],'Delays start at the first affected sample. The rotor coasts after power loss. The controller checks pulse timing and counts over 200 ms windows.',
      'A blocked inlet can leave the rotor spinning at full speed. Check Sensor lag for the thermal cutoff.');
      return traces(d.coast,[[1,'Rotor',0,5400,'rpm',0],[2,'Indicated',0,5400,'rpm',0],
        [6,'Drive duty',0,.45,'',3],[3,'Tach valid',0,1,'',0]],'ms');
    }
    if (option === 12) {
      const d=data['cooling-watch'], end=d.last;
      const peak=r=>fixed(r[1],1)+' °C at '+fixed(r[0],0)+' s';
      $('title').textContent='O · Blocked inlet, 50% sensor response';
      $('export').href='/cooling-obstruction.csv';
      sidebar('Hot spot at shutdown',[
        ['Earlier rule · 50%',peak(end.previous)],['Rise cutoff · 50%',peak(end.remote)],
        ['Rise cutoff · 25%',peak(end.weak)],['Rise cutoff · 100%',peak(end.blocked)],
        ['Clear inlet · 100%',peak(end.clear)],['Hot spot limit','67 °C'],
        ['Probe lag','8 s'],['Bias','−1 °C']
      ],'The probe follows a fraction of the simulated temperature rise above 36 °C. The controller doubles the observed rise and checks admission every 60 s.',
      'At 25% response the hot spot exceeds the limit. At full response the cutoff also interrupts a clear inlet run. Measure coupling before powered use.');
      return traces(d.remote,[[1,'Hot spot',30,70,'°C'],[2,'Probe',30,70,'°C'],
        [4,'Estimate',30,70,'°C'],[3,'Trip code',0,13,'',0]],'s');
    }
    if (option === 13) {
      const d=data['o-bond'], c=d.cases, e=c.epoxy, total=' / '+d.n;
      $('title').textContent='O · Heat transfer to the deck';
      $('export').href='/o-bond.csv';
      sidebar('20 min simulated load',[
        ['Reference driver',fixed(c.reference.board_C,1)+' °C'],['Bonded driver',fixed(e.board_C,1)+' °C'],
        ['Deck',fixed(e.deck_C,1)+' °C'],['All nodes ≤ 67 °C',e.cool+total],
        ['Poor heat path',c.poor_path.cool+total],['Combined stresses',c.corner.cool+total],
        ['No stop · 50%',e.half+total],['No stop · 100%',e.full+total]
      ],'Build '+d.seed+' at the highest ambient. Both boards share an aluminum deck. The two bonds use the same area and thickness.',
      'The last two rows screen uninterrupted operation with +1 °C bias at one second intervals. Verify the board contact, electrical isolation and probe response on hardware.');
      return traces(d.chart,[[1,'Reference',30,82,'°C'],[2,'Bonded',30,82,'°C'],
        [3,'Deck',30,82,'°C'],[4,'Converters',30,82,'°C']],'s');
    }
    if (option === 10) {
      const d=data['meter-report'];
      $('title').textContent='N · Local voltage and servo headroom';
      $('export').href='/meter-corners.csv';
      sidebar('Simulated peak demand',[
        ['Monitor','INA260 · 0x44'],['Pack path','50 mΩ'],['Monitor path','6.5 mΩ'],
        ['Servo demand','3.00 A'],['7.4 V inhibited',d.blocked+' / 144'],
        ['7.6 V pulse',d.pulse+' / 144'],['Pulse cutoff','200 ms'],
        ['Min headroom at 7.6 V',fixed(d.margin,3)+' V'],['Min servo at 7.6 V',fixed(d.terminal,3)+' V']
      ],'Open-circuit pack voltage on the horizontal axis. Lines assume 90% buck efficiency and a 5 V servo setpoint.',
      'The monitor reads RAW relative to its own return. This DC calculation excludes switching transients and does not authorize operation.');
      return traces(d.sweep,[[1,'Pack current',3.5,6,'A'],[2,'Local bus',6,8.5,'V'],[3,'Servo input',6,8.5,'V'],[4,'Headroom',0,2,'V']],'V');
    }
    if (option === 9) {
      const d = data['harness-check'];
      $('title').textContent = 'L · protected 2S · 7.4 V load sweep';
      $('export').href = '/load-flow.csv';
      sidebar('Simulated DC demand', [
        ['Conductors', d.pin_pairs+' + coax'],
        ['Path length', fixed(d.conductor_m,2)+' m'],
        ['Working load',fixed(d.working.pack_A,2)+' A'],
        ['Heavy load',fixed(d.heavy.pack_A,2)+' A'],
        ['Servo headroom',fixed(d.heavy.servo_margin,3)+' V'],
        ['K headroom',fixed(d.revision_k.servo_margin,3)+' V'],
        ['Pack design limit',d.pack_rating_A+' A'],
        ['Wire clearance',fixed(d.min_segment_gap_mm,3)+' mm'],
        ['Continuous trip',fixed(d.continuous_trip_A,2)+' A'],
        ['Pulse trip',fixed(d.peak_trip_A,2)+' A'],
        ['Monitor voltage',fixed(d.heavy.shunt_V,3)+' V'],
        ['Heavy cutoff',d.heavy.disable_ms+' ms'],
        ['First pulse-only step',(d.sweep.find(row=>!row[5] && row[6])?.[0] ?? '—')+'%'],
      ], 'At peak demand, the L monitor reads below 6.85 V. The controller inhibits immediately.',
      'The custom protected P30B pack needs supplier confirmation. Demand past cutoff is hypothetical.');
      traces(d.sweep,[[1,'Pack current',0,6,'A'],[2,'After shunt',6.2,7.5,'V'],[3,'Motor buck input',6.2,7.5,'V'],[4,'Servo buck input',6.2,7.5,'V']],'%');
      return;
    }
    const fitted = option < 5;
    const run = fitted ? data.cooling.cases[['normal','restricted','off','bypass'][option-1]] :
      data.power[['nominal', 'imbalance', 'blocked', 'overload'][option-5]];
    $('title').textContent = fitted ? 'Fitted 3.3 V drive · thermal study' : 'Direct 2S comparison · discharge';
    $('export').href = fitted ? '/cooling.csv' : '/power.csv';
    sidebar(
      '2S pack · 31 °C ambient',
      [
        ...(fitted ? [['Duct flow', fixed(run.delivered)+' CFM'],['Tach',run.fg_Hz+' Hz']] : []),
        ['First limit', run.reason],
        ['Elapsed', fixed(run.seconds / 60, 1) + ' min'],
        ['Peak input', fixed(run.high_A ?? run.peak_A) + ' A'],
        ...(fitted ? [] : [['Minimum servo', fixed(run.min_servo_V) + ' V']]),
        ['Peak hotspot', fixed(run.hot_C, 1) + ' °C'],
      ],
      fitted ? 'The 60 s load cycle uses assumed 3.3 V motor currents, 90% converter efficiency and ' + pct(run.effectiveness) + ' heat transfer effectiveness. The probe follows simulated seconds at 31 °C ambient.' :
      'The model repeats a one-minute drive, strafe, turn and grip cycle. Cell state of charge and temperature evolve separately. The trace ends at the first modeled limit.',
      'Assumed pack curves, regulator dropout and cooling. A one-second model misses inrush. The sample firmware cannot detect every simulated cutoff.',
    );
    traces(
      run.rows,
      [
        [1, 'Cell 1', 3, 4.3, 'V'],
        [2, 'Cell 2', 3, 4.3, 'V'],
        [6, 'Servo rail', 3, 5.2, 'V'],
        [7, 'Hotspot', 28, 75, '°C', 1],
      ],
      's',
    );
  }
  if (tab === 'rf') {
    $('alControls').hidden=option>1;
    $('apControls').hidden=option!==7;
    if(option===7)return radioComparison();
    if(option<4)return feedbackStudy();
    $('title').textContent='Indoor link budget · One way';
    $('export').href='/rf.csv';
    const outside = rf.filter((r) => r[0] === 'outside'),
      inside = rf.filter((r) => r[0] === 'inside'),
      col = [4, 3, 2][option-4];
    sidebar(
      '2.437 GHz · Indoor',
      [
        ['External at 15 m', pct(outside[5][4])],
        ['Internal at 15 m', pct(inside[5][4])],
        ['External at 20 m', pct(outside[6][4])],
        ['Trial radius', '≤ 5 m'],
        ['Burst missions', data.burst.passed + ' / ' + data.burst.n],
      ],
      'Each distance has 700 ten-second links. A 160 ms refresh gap trips the watchdog. Antenna placement changes the assumed obstruction loss by 14 dB.',
      'No field calibration. The independent burst campaign also drives the robot over a 1–15 m link with 200 ms shadowing intervals.',
    );
    const range = option === 6 ? [-105, -30, 'dBm'] : [0, 100, '%'];
    traces(
      outside.map((r, i) => [
        r[1],
        r[col] * (option === 6 ? 1 : 100),
        inside[i][col] * (option === 6 ? 1 : 100),
      ]),
      [
        [1, 'External', ...range],
        [2, 'Enclosed', ...range],
      ],
      'm',
    );
  }
}
const video = $('assemblyFilm');
let chapters, currentStep=0, filmId='rolling', filmRequest=0;
function scrub(time) {
  video.pause();
  video.currentTime = Math.max(0, Math.min(time,video.duration || 99));
}
all('[data-film]').forEach(b=>b.onclick=()=>assemblyStudy(b.dataset.film));
async function assemblyStudy(id=filmId) {
  if (chapters && id===filmId) return;
  const request=++filmRequest, rolling=id==='rolling';
  video.pause();
  const data=await (await fetch('/'+id+'-chapters.json')).json();
  if(request!==filmRequest)return;
  filmId=id;
  chapters=data;
  all('[data-film]').forEach(b=>b.setAttribute('aria-pressed',String(id===b.dataset.film)));
  $('plainLinks').hidden=rolling;
  $('rollingLinks').hidden=$('wheelDescription').hidden=!rolling;
  $('filmSave').href='/'+id+'-assembly.mp4';
  video.poster=rolling?'/bearingO.png':'/wheelN.png';
  video.preload='metadata';
  video.src=$('filmSave').href;
  video.load();
  video.playbackRate=1;
  $('slowFilm').setAttribute('aria-pressed','false');
  $('slowFilm').textContent='¼ speed';
  const cushion=chapters.find(([,name])=>name==='Key the drive sleeve');
  $('showCushion').hidden=!cushion;
  $('showCushion').onclick=()=>scrub(cushion[0]+2.55);
  const buttons=chapters.map(([time,name],i)=>{
    const b=document.createElement('button');
    b.textContent=String(i+1).padStart(2,'0')+'   '+name;
    b.onclick=()=>scrub(time+.04);
    return b;
  });
  $('chapters').replaceChildren(...buttons);
  function update(){
    currentStep=Math.max(0,chapters.findLastIndex(([time])=>time<=video.currentTime));
    buttons.forEach((b,i)=>b.setAttribute('aria-current',String(i===currentStep)));
    const chapter=chapters[currentStep];
    $('stepNote').textContent=chapter===cushion
      ? 'Slide the gold silicone ring D062 over the hex. The spring squeezes it from 2.00 to about 1.80 mm between the sleeve and hub to cushion sideways loads. The hex carries torque.'
      : chapter.slice(2).join('   ·   ');
    $('backStep').disabled=currentStep===0;
    $('nextStep').disabled=currentStep===chapters.length-1;
  }
  $('backStep').onclick=()=>scrub(chapters[currentStep-1][0]+.04);
  $('nextStep').onclick=()=>scrub(chapters[currentStep+1][0]+.04);
  $('backFrame').onclick=()=>scrub(video.currentTime-1/30);
  $('nextFrame').onclick=()=>scrub(video.currentTime+1/30);
  $('slowFilm').onclick=()=>{
    video.playbackRate=video.playbackRate===1 ? .25 : 1;
    $('slowFilm').setAttribute('aria-pressed',String(video.playbackRate===.25));
    $('slowFilm').textContent=video.playbackRate===.25 ? 'Normal speed' : '¼ speed';
  };
  video.ontimeupdate=update;
  video.onseeked=update;
  update();
}
function select(id) {
  if (id !== 'compact') window.dispatchEvent(new Event('leave-compact'));
  if (id !== 'twin' && sim?.owner) neutral('stop');
  tab = id;
  $('alControls').hidden=$('apControls').hidden=true;
  option = id === 'validation' ? -18 : 0;
  $('twin').hidden = id !== 'twin';
  $('study').hidden = id === 'compact' || id === 'twin' || id === 'catalog' || id === 'wheel';
  $('wheel').hidden = id !== 'wheel';
  if (id !== 'wheel') video.pause();
  $('catalog').hidden = id !== 'catalog';
  all('[data-tab]').forEach((b) => b.classList.toggle('active', b.dataset.tab === id));
  $('compact').hidden = id !== 'compact';
  $('afFiles').hidden = id !== 'compact' && id !== 'rf';
  $('meters').hidden = $('checks').hidden = $('status').hidden = id==='compact'||id==='rf';
  for(const key of ['purchases','customs','stepModel']) $(key).hidden=id==='compact'||id==='rf';
  if (id === 'compact') {
    import('/compact.js').then(m=>m.start()).catch(err=>{
      $('afHint').textContent='Unable to load the model. '+err.message;
      console.error(err);
    });
    return;
  }
  if (id === 'twin') return;
  if (id === 'wheel') return assemblyStudy();
  if (id === 'catalog') return showCatalog();
  const [domain, title, file, options] = pages[id];
  $('domain').textContent = domain;
  $('title').textContent = title;
  $('export').href = '/' + file;
  $('options').hidden = !options.length;
  $('options').replaceChildren(
    ...options.map((name, i) => {
      const b = document.createElement('button');
      b.textContent = name;
      b.classList.toggle('active', i === 0);
      b.onclick = () => {
        option = id === 'validation' ? i - 18 : i;
        all('#options button').forEach((a) => a.classList.toggle('active', a === b));
        draw();
      };
      return b;
    }),
  );
  draw();
}
plot.onpointermove = plot.onpointerdown = (e) => {
  if(tab==='rf'&&option===7&&apRow.length){
    const i=Math.floor((e.offsetY-34)*apRow.length/(h-59));
    if(i>=0&&i<apRow.length)apRow.selectedIndex=i;
  }
  cursor = [e.offsetX / w, e.offsetY / h];
  draw();
};
plot.tabIndex = 0;
plot.onkeydown = (e) => {
  if (e.key.startsWith('Arrow')) {
    e.preventDefault();
    if(tab==='rf'&&option===7){
      const dir=e.key==='ArrowUp'||e.key==='ArrowLeft'?-1:1;
      apRow.selectedIndex=Math.max(0,Math.min(apRow.length-1,apRow.selectedIndex+dir));
    }
    cursor = [
      clamp(cursor[0] + 0.01 * ((e.key === 'ArrowRight') - (e.key === 'ArrowLeft'))),
      clamp(cursor[1] + 0.02 * ((e.key === 'ArrowDown') - (e.key === 'ArrowUp'))),
    ];
    draw();
  }
};
new ResizeObserver(draw).observe($('surface'));
all('[data-tab]').forEach((b) => (b.onclick = () => select(b.dataset.tab)));
select('compact');
const names = [
  'acm-fit',
  'pickup',
  'drive',
  'sorted',
  'keyed-check','keyed-registration','meter-report','journal-report','journal-motion',
  'prospective-check','screened-check','matched-check','lot-comparison',
  'buffered-check','validation-check','preload',
  'pulse',
  'retention',
  'retained',
  'rotor',
  'fork-selection',
  'wheel',
  'traction',
  'encoder',
  'cooling',
  'regulated',
  'motor-holdout',
  'motor-hot',
  'motor-wide',
  'opening',
  'vm-scope',
  'grasp',
  'insert-fit',
  'acceptance',
  'permit',
  'permit-isolation',
  'mission',
  'isolation',
  'power',
  'harness-check',
  'burst',
  'scope',
  'logic',
  'spice',
  'fea',
  'rf', 'al-radio', 'al-replay', 'al-holdout', 'ap-holdout', 'ap-compare',
  'build_mc',
  'holdout',
  'evidence',
  'clearance',
  'spring-clearance','keyed-clearance','o-clearance','o-trial-check','o-drag-check','o-summary','cooling-watch','o-bond','p-local','p-analog','q-paired','r-matched','r-challenge','r-pulse','r-validation','s-recovery','s-shutdown','u-window','u-spice','v-control','w-study','w-field','w-art','x-study','x-field','x-art','y-study','z-loop','aa-study','aa-payload','ab-grip','ad-view',
];

function updateChecks() {
  if (!data.preload) return;
  const keyed = sim?.rail === 'keyed', seated = keyed || sim?.rail === 'seated';
  const c = isBearing(sim) ? data['o-clearance'] : keyed ? data['keyed-clearance'] : seated ? data['spring-clearance'] : data.clearance;
  const results = isBearing(sim) ? data[sim.rail==='thick'?'o-drag-check':'o-trial-check'] : keyed ? data['keyed-check'] : seated ? data['prospective-check'] : data.retention;
  if(sim?.level){
    $('checks').textContent='AE · Four-point guard · 704/704 planned missions · AD motor mounts · Unbuilt';
    return;
  }
  if(sim?.mobile){
    $('checks').textContent='AE guard · AB jaws · Fixed motor mounts · Select AD wheels for the matched simulation · Unbuilt';
    return;
  }
  if(sim?.rail==='edge'){
    $('checks').textContent='AA · Single timing edge · 3S · Simulated pulse decoding · Unbuilt';
    return;
  }
  if(sim?.rail==='loop'){
    $('checks').textContent='Z · 3S · GPIO39 monitors drive permission · Simulated contacts · Unbuilt';
    return;
  }
  if(sim?.rail==='series'){
    $('checks').textContent='Y · Protected 3S proposal · 4.5 A limit · X01 · Use 3S bay to inspect. Studio and catalog show O.';
    return;
  }
  if(sim?.rail==='drain'){
    $('checks').textContent='X · Three contact monitors · Unbuilt · Trip and contact readouts are simulation probes';
    return;
  }
  if(sim?.rail==='bleed'){
    $('checks').textContent='W · 470 µF · Four 240 Ω paths · Simulated readings · Studio shows the original O build';
    return;
  }
  if(sim?.rail==='verified'){
    $('checks').textContent='V · U01 and Q probes · Simulated pulse timing · Studio shows the original O build';
    return;
  }
  if(sim?.rail==='recovery'){
    $('checks').textContent='S · Simulated release after radio loss · See Logic → Last pulse for unexpected drops';
    return;
  }
  if(sim?.rail==='response'){
    $('checks').textContent='R · Q probe board and INA260 · Monitor energy, heating response and rest time · Unverified hardware';
    return;
  }
  if(sim?.rail==='paired'){
    $('checks').textContent='Q · O base with dual ADC board and ceramic inserts · 10 sensors · 20 leads · Verify both bonds and the deck heat path';
    return;
  }
  if(sim?.rail==='thermal'){
    $('checks').textContent='P · O bearing drive with five local probes · 10 added leads · Prototype only · Verify thermal contact before powered use';
    return;
  }
  const study = isBearing(sim) ? 'O · ' + results.passed + ' / ' + results.n + ' short runs · 72 bearings' : !sim || (sim.rail !== 'installed' && !seated)
    ? 'Comparison mode'
    : (keyed ? 'N · baseline without load-dependent drag' : seated ? 'M' : 'H') + ' · ' + results.passed + ' / ' + results.n + ' simulated · both beams';
  $('checks').textContent = 'Live twin · ' + study + ' · ' + c.parts + ' parts · ' +
    (c.screws + c.duct_screws) + ' M3 + ' + c.blower_screws + ' M4 + ' +
    (c.slide_screws + c.encoder_screws + (keyed || isBearing(sim) ? 2 : 0)) + ' M2 + ' + c.wheel_screws + ' wheel screws + ' + (keyed || isBearing(sim) ? '36 screw axles + ' : '') +
    c.provisional_horn_screws + ' provisional M2 + ' + (c.converter_screws + c.axle_drawbars) +
    ' M1.6 · ' + c.clashes.length + ' static clashes';
}
Promise.all([
  ...names.map(read),
  fetch('/z-scope.csv').then(r=>r.text()),
  fetch('/motor-wide.csv').then((r) => r.text()),
  fetch('/acceptance.csv').then((r) => r.text()),
  fetch('/grip-final.csv').then((r) => r.text()),
  fetch('/mission.csv').then((r) => r.text()),
])
  .then((results) => {
    data = Object.fromEntries(names.map((k, i) => [k, results[i]]));
    data.returnVoltage=results.at(-5).trim().split('\n').slice(1).map(line=>line.split(',').map(Number));
    data.motorTrials = results.at(-4).trim().split('\n').slice(1).map((line) => {
      const r = line.split(',');
      return [+r[0], +r[13], +(r[2] !== ''), +(r[12] !== 'release' && r[2] !== ''), +(r[12] === 'ok')];
    });
    data.fitted = results.at(-3).trim().split('\n').slice(1).map((line) =>
      line.split(',').slice(0,13).map(Number));
    data.gripRuns = results
      .at(-2)
      .trim()
      .split('\n')
      .slice(1)
      .map((line) => line.split(',').slice(0, 22).map(Number));
    data.trials = results
      .at(-1)
      .trim()
      .split('\n')
      .slice(1)
      .map((line) => line.split(',').slice(0, 11).map(Number));
    updateChecks();
    const p = data.evidence.physical;
    $('proof').textContent = p.n
      ? p.passed + ' / ' + p.n + ' physical builds passed'
      : 'No physical builds qualified';
    draw();
  })
  .catch((e) => ($('checks').textContent = 'Missing study data · ' + e.message));

let parts, list='buy';
function itemLink(text, url, file) {
  const a = document.createElement('a');
  a.href = url;
  a.textContent = text;
  if (file) a.download = file;
  else { a.target='_blank'; a.rel='noreferrer'; }
  return a;
}
function makeRow(tag, entries) {
  const tr = document.createElement('tr');
  for (const value of entries) {
    const cell = document.createElement(tag);
    cell.append(...(Array.isArray(value) ? value : [value]));
    tr.append(cell);
  }
  return tr;
}
const evidenceFiles = {
  B06: ['fasteners.csv', 'M3x8.step'],
  B07: ['fasteners.csv', 'M3x6.step'],
  B10: ['devkit-drill.csv'],
  B12: ['circuit.csv'],
  B20: ['acm-bores.csv','ACM-01.FCStd'],
  B60: ['acm-fasteners.csv','M4x25_PH2.step'],
  B61: ['acm-fasteners.csv','M4_nut.step'],
  B62: ['acm-fasteners.csv','M3_nut.step'],
  B65: ['axle-fasteners.csv','M2x8.step'],
  B63: ['acm-fasteners.csv','M2x12.step'],
  B64: ['acm-fasteners.csv','M2_nut.step'],
  B43: ['circuit.csv'],
  B44: ['circuit.csv'],
  B45: ['circuit.csv'],
  B54: ['horn-fasteners.csv', 'M2x4.step'],
  B55: ['horn-fasteners.csv', 'M2x5.step'],
};
function supplierEvidence(r) {
  return [r.evidence, ...(evidenceFiles[r.id] || []).map((f) =>
    itemLink(' ' + f.split('.').pop().toUpperCase() + ' ↓', '/' + f, f))];
}
function designLinks(r) {
  const links = [r.solid, ...r.additional.split(' ').filter(Boolean)].map(f =>
    itemLink(f.split('.').pop().replace('kicad_', '').toUpperCase() + ' ↓', '/parts/' + f, f));
  const keyed = isBearing(sim) || sim?.rail === 'keyed', seated = keyed || sim?.rail === 'seated';
  if (r.id === 'TB-N01') {
    links.push(itemLink('Assembly ↓','/parts/N01-monitor.step','N01-monitor.step'));
    links.push(itemLink('Copper ↓','/monitor-sheet.csv','monitor-sheet.csv'));
  }
  if (isBearing(sim) && r.id==='J03') links.push(itemLink('Cable gaps ↓','/o-jackets.csv','o-jackets.csv'));
  if (isBearing(sim) && ['D059','D063','O08','D062'].includes(r.id)) {
    links.push(itemLink('Fitted cups ↓','/o-trial-cups.csv','o-trial-cups.csv'));
    links.push(itemLink('Loads ↓','/o-trial-impacts.csv','o-trial-impacts.csv'));
  }
  if (r.id==='O03') links.push(itemLink('Mounts ↓','/o-installed.csv','o-installed.csv'));
  if (r.id==='O06') links.push(itemLink('Fit record ↓','/roller-template.csv','roller-template.csv'));
  if (keyed && r.id === 'J03') links.push(itemLink('Cable gaps ↓','/keyed-jackets.csv','keyed-jackets.csv'));
  if (r.id === 'N03-axle') links.push(itemLink('Mounts ↓','/keyed-installed.csv','keyed-installed.csv'));
  if (['D059','D061','D062','D063'].includes(r.id) && !keyed) {
    links.push(itemLink('Assembly ↓','/preload/Seated-wheel.step','Seated-wheel.step'));
    links.push(itemLink('Fit record ↓','/spring-template.csv','spring-template.csv'));
    links.push(itemLink('Load cases ↓','/prospective-impacts.csv','prospective-impacts.csv'));
    links.push(itemLink('Cup selection ↓','/prospective-cups.csv','prospective-cups.csv'));
  }
  if (r.id === 'D060') links.push(itemLink('Dimensions ↓','/pulse-dimensions.csv','pulse-dimensions.csv'));
  if (r.id === 'D055' && !seated) links.push(itemLink('Retainer fit ↓','/retainer-template.csv','retainer-template.csv'));
  if (r.id === 'D056') links.push(itemLink('Impact estimates ↓','/axle-impact.csv','axle-impact.csv'));
  if (r.id === 'D057') {
    const stop=seated?'spring-stops.csv':'axle-stops.csv';
    links.push(itemLink('Stop checks ↓','/'+stop,stop));
  }
  if (r.id === 'D058' && !seated) links.push(itemLink('Axle dimensions ↓','/retained-dimensions.csv','retained-dimensions.csv'));
  if (r.id === 'D054') {
    links.push(itemLink('Fork depths ↓', '/fork-template.csv', 'fork-template.csv'));
    links.push(itemLink('Fit sheet ↓', '/axle-template.csv', 'axle-template.csv'));
    const gaps=isBearing(sim)?'o-trial-gaps.csv':keyed?'keyed-gaps.csv':seated?'prospective-gaps.csv':'retained-gaps.csv';
    links.push(itemLink('Simulated gaps ↓', '/'+gaps, gaps));
  }
  return links;
}
async function showCatalog() {
  if (!parts) {
    try { parts=await read('catalog'); }
    catch { $('caution').textContent='Parts list unavailable. Reload the local lab.'; return; }
  }
  const buy=list==='buy', term=$('filter').value.toLowerCase().trim();
  const keyed=sim?.rail==='keyed', seated=sim?.rail==='seated';
  const catalog=sim?.level?parts.current:isBearing(sim)?parts.rolling:keyed?parts.keyed:seated?parts.seated:parts;
  const rows=catalog[list].filter(r=>Object.values(r).join(' ').toLowerCase().includes(term));
  for (const b of all('[data-list]')) b.classList.toggle('active', b.dataset.list===list);
  $('retainerPrint').hidden = $('gaugePrint').hidden = $('axlePrint').hidden = $('acmPrint').hidden = $('fcstd').hidden = $('deckprint').hidden = $('powerprint').hidden = buy;
  $('springPrint').hidden = buy || !seated;
  $('inspection').hidden = !buy;
  $('sheet').href=(sim?.level?'/current/':isBearing(sim)?'/integrated/':keyed?'/registered/':seated?'/preload/':'/')+list+'.csv';
  $('matches').textContent=(sim?.level?'AE · ':isBearing(sim)?'O · ':keyed?'N · ':seated?'M · ':'H · ')+rows.length+' of '+catalog[list].length;
  $('caution').textContent=buy
    ? 'Supplier references · 29–30 Dec 2026 · Fit, stock and substitutions need confirmation.'
    : sim?.level ? 'AE · G2/G6 example · Fit the posts to the measured deck gap. Confirm the selected saddle grades before machining.'
    : isBearing(sim) ? 'Revision O · mm · Prototype only. Match the rim halves and bearing fits. Select one cup per station from the installed spring length.'
    : keyed ? 'Revision N · mm · Prototype only. Use the K loom, both rim hands and one TB-N01. Inspect all fits before ordering.'
    : 'Millimetres · Review files for quoting. D030–31 are included in D027. DW1–7 are alternatives. Make a second D033 pair for screening. The CSV covers mechanical parts.';
  $('columns').replaceChildren(makeRow('th',buy
    ? ['ID','Part','Qty','Part number','Supplier ↗','Evidence','Verify before ordering']
    : ['ID','Part','Qty','Material','Size in mm','Process','Design files']));
  $('inventory').replaceChildren(...rows.map(r=>makeRow('td',[
    r.id,r.item,r.quantity,...(buy
      ? [r.part_no,itemLink(r.supplier,r.url),supplierEvidence(r),r.verification]
      : [r.material,[r.x_mm,r.y_mm,r.z_mm].join(' × '),sim?.level ? [r.supplier, r.route].join(' · ') : r.route,
        designLinks(r)])
  ])));
}
for (const b of all('[data-list]')) b.onclick=()=>{
  list=b.dataset.list;
  $('filter').value='';
  showCatalog();
};
$('filter').oninput=showCatalog;
