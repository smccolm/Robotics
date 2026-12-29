import { plots, resetHistory } from './plot.js';

const $ = (id) => document.getElementById(id);
const all = (q) => document.querySelectorAll(q);
const icons = {
  download: 'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
  chevron: 'm6 9 6 6 6-6',
  cube: 'm12 2 9 5v10l-9 5-9-5V7zm0 20V12L3 7m9 5 9-5M7.5 4.5l9 5',
  map: 'M3 5l6-2 6 3 6-2v15l-6 2-6-3-6 2zm6-2v15m6-12v15',
  expand: 'M9 3H3v6m12-6h6v6M3 15v6h6m6 0h6v-6',
  target: 'M12 4a8 8 0 1 0 .001 0M12 2v4m0 12v4M2 12h4m12 0h4M12 10a2 2 0 1 0 .01 0',
  sonar: 'M3 9a13 13 0 0 1 18 0M6 12a9 9 0 0 1 12 0M9 15a4 4 0 0 1 6 0M12 18v.5',
  layers: 'M2 7l10-5 10 5-10 5zm0 5 10 5 10-5M2 17l10 5 10-5',
  clock: 'M12 3a9 9 0 1 0 .01 0M12 7v5l3 2',
  reset: 'M3 4v6h6M4 10a8.5 8.5 0 1 1 1.2 7',
  pause: 'M6 4h4v16H6zm8 0h4v16h-4z',
  resume: 'M6 4v16l13-8z',
  ccw: 'M4 4v6h6M4 10a8.5 8.5 0 1 1 3 9',
  cw: 'M20 4v6h-6m6 0a8.5 8.5 0 1 0-3 9',
  grip: 'M6 6h.2M12 6h.2M18 6h.2M6 12h.2M12 12h.2M18 12h.2M6 18h.2M12 18h.2M18 18h.2',
};
function icon(el, name) {
  el.setAttribute('viewBox', '0 0 24 24');
  el.innerHTML = '<path d="' + icons[name] + '"/>';
}
for (const el of all('[data-i]')) icon(el, el.dataset.i);
const wheels = ['FL', 'FR', 'RL', 'RR'];
for (const name of wheels) {
  document
    .querySelector('#motors tbody')
    .insertAdjacentHTML(
      'beforeend',
      '<tr><td>' +
        name +
        '</td><td id="' +
        name +
        'rpm">—</td><td><div class="meter"><div id="' +
        name +
        'bar"></div></div><span id="' +
        name +
        'pwm">—</span></td><td id="' +
        name +
        'ticks">—</td></tr>',
    );
}

let ws,
  config,
  view,
  packet,
  latest = 0,
  connected = false,
  rendering = false,
  pending = null,
  failures = 0;
let keys = new Set(),
  stick = [0, 0],
  pointer = null,
  held = false,
  lastDrive = -Infinity;
let camera = 'follow',
  loading = false,
  noticeUntil = 0;
let updates = [];
const now = () => performance.now();
const isFresh = () => connected && now() - latest < 225;
const label = (id, value) => {
  if ($(id).textContent !== String(value)) $(id).textContent = value;
};
function warning(text) {
  $('warning').hidden = !text;
  label('warning', text);
}
function notify(text) {
  noticeUntil = now() + 1900;
  $('sceneMessage').hidden = false;
  label('sceneMessage', text);
}
function send(action, axes) {
  if (ws?.readyState !== WebSocket.OPEN || (action !== 'stop' && !isFresh())) return;
  ws.send(JSON.stringify({ action, axes, frame: packet?.frame }));
}
function clearInput() {
  keys.clear();
  pointer = null;
  stick = [0, 0];
  held = false;
  lastDrive = -Infinity;
  $('knob').style.transform = '';
  $('stick').classList.remove('held');
  all('[data-key]').forEach((el) => el.classList.remove('held'));
}
function stop() {
  clearInput();
  send('stop');
}
function release() {
  if (held) stop();
}
function lost(message) {
  const hadLink = connected;
  connected = false;
  if (hadLink) release();
  document.body.classList.remove('online');
  label('live', 'Offline');
  label('latency', '— ms');
  warning(message + ' · Controls disabled. Waiting to reconnect.');
  controls();
}
function connect() {
  const secure = location.protocol === 'https:';
  $('transport').textContent = secure ? 'Secure WebSocket' : 'Local WebSocket';
  ws = new WebSocket((secure ? 'wss://' : 'ws://') + location.host + '/live');
  ws.onopen = () => {
    failures = 0;
    ping();
  };
  ws.onclose = () => {
    lost('Dashboard disconnected');
    setTimeout(connect, Math.min(6000, 500 * 2 ** Math.min(failures++, 4)));
  };
  ws.onmessage = (event) => {
    const msg = JSON.parse(event.data);
    if (msg.type === 'config') {
      config = msg.config;
      loadModel();
      return;
    }
    if (msg.type === 'offline') {
      lost('Simulator unavailable');
      return;
    }
    if (msg.type === 'error') {
      clearInput();
      notify(msg.message);
      return;
    }
    if (msg.type === 'pong') {
      const ms = Math.max(1, Math.round(now() - msg.ping)) + ' ms';
      label('latency', ms);
      label('rtt', ms);
      return;
    }
    if (msg.type !== 'state') return;
    if (packet && (packet.epoch !== msg.epoch || msg.control === 'observer' || msg.state.paused))
      clearInput();
    if (!connected) {
      resetHistory();
      updates = [];
      connected = true;
      document.body.classList.add('online');
      label('live', 'Live');
      warning('');
    }
    latest = now();
    packet = msg;
    updates.push(latest);
    while (updates.length && latest - updates[0] > 1000) updates.shift();
    if (!rendering) {
      rendering = true;
      requestAnimationFrame(() => {
        rendering = false;
        display();
      });
    }
  };
}
function ping() {
  if (ws?.readyState === WebSocket.OPEN) ws.send(JSON.stringify({ ping: Math.round(now()) }));
}
setInterval(ping, 1500);
setInterval(() => {
  if (connected && !isFresh()) {
    release();
    if (now() - latest > 500) lost('Telemetry stalled');
  } else if (held) drive();
  if (!connected && latest && now() - latest > 2500 && ws?.readyState === WebSocket.OPEN) {
    latest = 0;
    ws.close();
  }
}, 40);

function controls() {
  const locked = !connected || packet?.control === 'observer';
  all('#pad button, #pause, #reset, .modes button, #limit').forEach((b) => (b.disabled = locked));
  $('stop').disabled = ws?.readyState !== WebSocket.OPEN;
  $('csv').classList.toggle('disabled', !connected);
  $('csv').setAttribute('aria-disabled', String(!connected));
  if (connected) warning(locked ? 'Another console is driving. You can monitor or press Stop.' : '');
}
function display() {
  const s = packet.state;
  controls();
  label('speed', s.speed_m_s.toFixed(2));
  label('range', s.range_m == null ? '—' : s.range_m < 0.02 ? '<2' : (s.range_m * 100).toFixed(1));
  label('heading', Math.round(s.compass_deg) % 360);
  label('battery', s.charge_pct.toFixed(1));
  label('voltage', s.voltage_V.toFixed(2) + ' V');
  document.querySelector('.cell div').style.width = s.charge_pct + '%';
  label('x', s.x_m.toFixed(2));
  label('y', s.y_m.toFixed(2));
  label(
    'phase',
    s.demo
      ? 'Auto demo  ·  Lap ' + (s.lap + 1) + '  ·  Target ' + (s.stage + 1) + '/' + config.route.length
      : 'Manual drive',
  );
  document.querySelector('time').textContent = [s.t_s / 3600, (s.t_s / 60) % 60, s.t_s % 60]
    .map((v) => String(Math.floor(v)).padStart(2, '0'))
    .join(':');
  const alert = s.paused
    ? 'Paused'
    : s.contact
      ? 'Obstacle contact'
      : s.charge_pct <= 0
        ? 'Battery depleted'
        : '';
  if (now() > noticeUntil) {
    $('sceneMessage').hidden = !alert;
    label('sceneMessage', alert);
  }
  label('upstream', packet.upstream_ms + ' ms');
  label('hz', updates.length + ' Hz');
  label('clients', packet.clients);
  label('access', { free: 'Available', driving: 'Driving', observer: 'Observer' }[packet.control]);
  $('manual').classList.toggle('active', !s.demo);
  $('demo').classList.toggle('active', !!s.demo);
  const action = s.paused ? 'Resume' : 'Pause';
  if ($('pause').getAttribute('aria-label') !== action) {
    $('pause').setAttribute('aria-label', action);
    $('pause').title = action;
    icon($('pause').querySelector('svg'), action.toLowerCase());
  }
  for (const n of wheels) {
    label(n + 'rpm', Math.round(s[n + '_rpm']));
    const duty = s[n + '_pwm'],
      bar = $(n + 'bar').style;
    label(n + 'pwm', Math.round(duty * 100) + '%');
    bar.width = Math.abs(duty) * 50 + '%';
    bar.left = 50 + Math.min(0, duty) * 50 + '%';
    bar.background = duty < 0 ? '#00a487' : '#5a4df0';
    label(n + 'ticks', s[n + '_ticks']);
  }
  label('gyro', ((s.gz_rad_s * 180) / Math.PI).toFixed(1) + ' °/s');
  label('accel', s.ax_m_s2.toFixed(2) + ' / ' + s.ay_m_s2.toFixed(2) + ' m/s²');
  label('drift', Math.round(1000 * Math.hypot(s.odo_x_m - s.x_m, s.odo_y_m - s.y_m)) + ' mm');
  label('current', s.current_A.toFixed(2) + ' A');
  label('watts', (s.current_A * s.voltage_V).toFixed(2) + ' W');
  label('contact', s.contact ? 'Yes' : 'No');
  plots(config, s, camera === 'map');
  view?.update(s);
}

const down = (k) => Number(keys.has(k));
function canDrive() {
  return isFresh() && !packet.state.paused && packet.control !== 'observer' && !$('confirm').open;
}
function drive() {
  if (!canDrive()) {
    release();
    return;
  }
  const power = Number($('limit').value) / 100;
  const x = down('w') - down('s') + stick[0],
    y = down('a') - down('d') + stick[1],
    z = down('q') - down('e');
  const norm = Math.max(1, Math.hypot(x, y));
  const radius = $('stick').clientWidth * 0.31;
  $('knob').style.transform = 'translate(' + (-y * radius) / norm + 'px,' + (-x * radius) / norm + 'px)';
  all('[data-key]').forEach((el) => el.classList.toggle('held', keys.has(el.dataset.key)));
  if (!x && !y && !z) {
    if (held) send('stop');
    held = false;
    lastDrive = -Infinity;
    return;
  }
  // Pointer move events can arrive much faster than the command link.
  if (now() - lastDrive < 48) return;
  lastDrive = now();
  held = true;
  send('drive', [(power * x) / norm, (power * y) / norm, power * z]);
}
function key(k, on) {
  if (on && !canDrive()) {
    if (packet?.state.paused) notify('Resume to drive');
    return;
  }
  if (on === keys.has(k)) return;
  if (on) keys.add(k);
  else keys.delete(k);
  drive();
}
for (const el of all('[data-key]')) {
  el.onpointerdown = (e) => {
    e.stopPropagation();
    el.setPointerCapture(e.pointerId);
    key(el.dataset.key, true);
  };
  el.onlostpointercapture = () => key(el.dataset.key, false);
}
$('pad').oncontextmenu = (e) => e.preventDefault();
function steer(e) {
  if (pointer !== e.pointerId) return;
  const b = $('stick').getBoundingClientRect();
  const x = (b.top + b.height / 2 - e.clientY) / (b.height * 0.32);
  const y = (b.left + b.width / 2 - e.clientX) / (b.width * 0.32);
  stick = Math.hypot(x, y) < 0.1 ? [0, 0] : [x, y];
  drive();
}
$('stick').onpointerdown = (e) => {
  if (!canDrive() || pointer !== null) return;
  pointer = e.pointerId;
  $('stick').setPointerCapture(pointer);
  $('stick').classList.add('held');
  steer(e);
};
$('stick').onpointermove = steer;
$('stick').onlostpointercapture = (e) => {
  if (e.pointerId !== pointer) return;
  pointer = null;
  stick = [0, 0];
  $('stick').classList.remove('held');
  drive();
};
window.onblur = release;
document.addEventListener('visibilitychange', () => {
  if (document.hidden) release();
});
window.onkeydown = (e) => {
  if (e.ctrlKey || e.altKey || e.metaKey || $('confirm').open) return;
  if (e.key === 'Escape') document.querySelector('.viewport').classList.remove('expanded');
  if (e.code === 'Space') {
    e.preventDefault();
    if (!e.repeat) stop();
  }
  if (/^[wasdqe]$/i.test(e.key) && !e.repeat) key(e.key.toLowerCase(), true);
};
window.onkeyup = (e) => {
  if (/^[wasdqe]$/i.test(e.key)) key(e.key.toLowerCase(), false);
};
$('stop').onclick = stop;
$('manual').onclick = stop;
$('pause').onclick = () => {
  clearInput();
  send(packet.state.paused ? 'resume' : 'pause');
};
$('limit').oninput = () => label('pct', $('limit').value + '%');
for (const id of ['reset', 'demo'])
  $(id).onclick = () => {
    if (id === 'demo' && packet.state.demo) return;
    release();
    pending = id;
    label('question', id === 'reset' ? 'Reset simulation?' : 'Start a new demo?');
    label('go', id === 'reset' ? 'Reset' : 'Start demo');
    $('confirm').returnValue = '';
    $('confirm').showModal();
  };
$('confirm').onclose = () => {
  if ($('confirm').returnValue === 'go') send(pending);
  pending = null;
};
for (const id of ['motorTab', 'sensorTab'])
  $(id).onclick = () => {
    const m = id === 'motorTab';
    $('sensors').hidden = m;
    $('motors').hidden = !m;
    $('motorTab').classList.toggle('active', m);
    $('sensorTab').classList.toggle('active', !m);
    label('detailTitle', m ? 'Drivetrain' : 'Sensors');
  };

function mode(name) {
  camera = name;
  document.querySelector('.viewport').classList.toggle('map', name === 'map');
  for (const b of all('[data-mode]')) b.classList.toggle('active', b.dataset.mode === name);
  if (name === 'follow') view?.setCamera('follow');
  if (packet) display();
}
async function loadModel() {
  if (view || loading) return;
  loading = true;
  try {
    const { createView } = await import('/view.js');
    const res = await fetch('/assembly.bin');
    if (!res.ok) throw Error('Assembly unavailable');
    view = createView($('robot'), config, await res.arrayBuffer());
    if (packet) view.update(packet.state);
  } catch {
    mode('map');
    notify('3D unavailable · Showing map');
    document.querySelector('[data-mode="follow"]').disabled = true;
  } finally {
    loading = false;
  }
}
for (const b of all('[data-mode]')) b.onclick = () => mode(b.dataset.mode);
$('recenter').onclick = () => view?.setCamera('follow');
$('expand').onclick = () => document.querySelector('.viewport').classList.toggle('expanded');
for (const [id, fn] of [
  ['beam', 'sonar'],
  ['cutaway', 'cutaway'],
]) {
  $(id).onclick = () => {
    if (!view) return;
    const on = $(id).getAttribute('aria-pressed') !== 'true';
    $(id).setAttribute('aria-pressed', on);
    view[fn](on);
  };
}
controls();
connect();
