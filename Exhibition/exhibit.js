import { makeInstruments, mapFallback } from './signals.js';

const $ = (id) => document.getElementById(id);
const all = (q) => document.querySelectorAll(q);
const shapes = {
  expand: 'M9 3H3v6m12-6h6v6M3 15v6h6m6 0h6v-6',
  shrink: 'M3 9h6V3m6 0v6h6M3 15h6v6m6 0v-6h6',
  play: 'M6 3v18l15-9z',
  pause: 'M5 4h4v16H5zm10 0h4v16h-4z',
  next: 'm9 5 7 7-7 7',
  back: 'm15 5-7 7 7 7',
  cube: 'm12 2 9 5v10l-9 5-9-5V7zm0 20V12L3 7m9 5 9-5',
  cut: 'M3 5h6v14H3zM15 5h6v14h-6zm-3-3v20',
  layers: 'M2 7l10-5 10 5-10 5zm0 5 10 5 10-5M2 17l10 5 10-5',
  mouse: 'M5 9a7 7 0 0 1 14 0v6a7 7 0 0 1-14 0zm7-3v4',
  reset: 'M3 4v6h6M4 10a8.5 8.5 0 1 1 1.2 7',
  orbit: 'M6 8C0 10 0 15 6 17c8 3 16 0 16-4 0-2-2-4-5-5m0 5-4 5 5 3M9 8a3 3 0 1 0 6 0 3 3 0 1 0-6 0',
  speed: 'M3 18a10 10 0 1 1 18 0H3zm9-5 5-5M3 13h2m14 0h2M12 3v2M6 7l1 1m4 6a1 1 0 1 0 .01 0',
  compass: 'M12 2a10 10 0 1 0 .001 0M17 7l-3 7-7 3 3-7z',
  sonar: 'M2 9a15 15 0 0 1 20 0M5 12a10 10 0 0 1 14 0M8 15a6 6 0 0 1 8 0M12 18v.5',
  battery: 'M2 6h17v12H2zm20 4v4M5 9v6m4-6v6m4-6v6',
};
function icon(el, name) {
  el.setAttribute('viewBox', '0 0 24 24');
  el.setAttribute('aria-hidden', 'true');
  el.innerHTML = '<path d="' + shapes[name] + '"/>';
}
const stops = [
  {
    title: 'Mecanum drive',
    id: 'Drive',
    layer: 'exterior',
    text: 'Each wheel carries ten free rollers set at 45°. When the diagonal pairs turn in opposite directions, the chassis slides sideways.',
    read: (s) => Math.round(s.FR_rpm) + ' rpm',
    label: 'Front right wheel',
  },
  {
    title: 'Control deck',
    id: 'Electronics',
    layer: 'cutaway',
    text: 'Lift away the shell to find the control boards above the battery tray. Four motor channels draw from the same simulated pack.',
    read: (s) => (s.voltage_V * s.current_A).toFixed(2) + ' W',
    label: 'Power draw',
  },
  {
    title: 'Front sonar',
    id: 'Sonar',
    layer: 'exterior',
    text: 'Seven simulated rays fan out from the front bumper. The closest obstacle sets the range reading. Follow the green beam in the arena.',
    read: (s) => (s.range_m == null ? 'No echo' : (s.range_m * 100).toFixed(1) + ' cm'),
    label: 'Nearest return',
  },
  {
    title: 'Navigation',
    id: 'Compass',
    layer: 'exploded',
    text: 'The roof carries the compass above the motors. Wheel counts estimate distance, but slipping rollers can shift that estimate away from the true position.',
    read: (s) => Math.round(Math.hypot(s.x_m - s.odo_x_m, s.y_m - s.odo_y_m) * 1000) + ' mm',
    label: 'Odometry error',
  },
];
const initial = {
  title: $('title').innerHTML,
  text: $('story').textContent,
  category: $('category').textContent,
};
const kiosk = new URLSearchParams(location.search).get('kiosk') === '1';
let page = 'showcase',
  step = -1,
  playing = false,
  layer = 'exterior',
  shot = 'wide',
  spin = false,
  sonar = true;
let cfg,
  stage,
  state,
  socket,
  loading = false,
  failed = false,
  online = false,
  lastPacket = 0,
  delay = 500,
  raf = 0;
let elapsed = 0,
  lastTime = performance.now(),
  lastActivity = performance.now();
const holdTime = 12500;
const instruments = makeInstruments((i) => navigate('telemetry', i), icon);
for (const el of all('[data-icon]')) icon(el, el.dataset.icon);
const pins = stops.map((stop, i) => {
  const el = document.createElement('button');
  el.className = 'point';
  el.hidden = true;
  el.setAttribute('aria-label', 'Explore ' + stop.id);
  el.innerHTML = '<span>' + stop.title + '</span>';
  el.onclick = () => tour(i, false);
  $('points').append(el);
  document
    .querySelector('.progress')
    .appendChild(document.createElement('div'))
    .append(document.createElement('i'));
  return el;
});
const progress = all('.progress i');
function toggleSpin(value) {
  spin = value;
  $('spin').setAttribute('aria-pressed', value);
  stage?.choose({ spin });
}
function togglePlay(value) {
  playing = value;
  const text = value ? 'Pause tour' : 'Play tour';
  $('play').setAttribute('aria-label', text);
  $('play').title = text;
  icon($('play').querySelector('svg'), value ? 'pause' : 'play');
}
function manualCamera() {
  if (playing) togglePlay(false);
  if (spin) toggleSpin(false);
}
function setLayer(value) {
  layer = value;
  all('[data-layer]').forEach((el) => el.setAttribute('aria-pressed', el.dataset.layer === layer));
  stage?.choose({ layer, focus: step });
}
function tour(i, play = false) {
  if (i >= stops.length) i = kiosk ? 0 : -1;
  step = i;
  elapsed = 0;
  const active = step >= 0,
    stop = stops[step];
  $('intro').classList.toggle('tour', active);
  $('guide').hidden = $('reading').hidden = !active;
  $('start').hidden = active;
  $('category').textContent = active
    ? 'Inside TitanBot  /  0' + (step + 1) + ' of 04'
    : initial.category;
  $('title').innerHTML = active ? stop.title : initial.title;
  $('story').textContent = active ? stop.text : initial.text;
  togglePlay(play && active);
  toggleSpin(false);
  setLayer(active ? stop.layer : 'exterior');
  if (active) {
    $('featureLabel').textContent = stop.label;
    $('featureValue').textContent = state ? stop.read(state) : '—';
  }
}
function navigate(name, index) {
  if (name !== page) {
    if (step >= 0) tour(-1);
    toggleSpin(false);
    page = name;
    $('display').classList.toggle('follow', name === 'arena' && shot === 'follow');
    document.body.dataset.page = name;
    for (const item of all('nav button')) {
      if (item.dataset.page === name) item.setAttribute('aria-current', 'page');
      else item.removeAttribute('aria-current');
    }
    $('display').hidden = name === 'telemetry';
    $('telemetry').hidden = name !== 'telemetry';
    $('intro').hidden = name !== 'showcase';
    $('layers').hidden = name !== 'showcase' || failed;
    $('arenaTools').hidden = name !== 'arena';
    $('arenaControls').hidden = name !== 'arena' || failed;
    if (name !== 'telemetry') stage?.choose({ view: name, shot, layer, focus: step });
  }
  instruments.tab(page === 'telemetry', index);
  if (state) draw();
}
for (const button of all('nav button')) button.onclick = () => navigate(button.dataset.page);
$('tour').onclick = () => tour(0, true);
$('spin').onclick = () => toggleSpin(!spin);
$('back').onclick = () => tour((step + stops.length - 1) % stops.length, playing);
$('next').onclick = () => tour((step + 1) % stops.length, playing);
$('play').onclick = () => togglePlay(!playing);
$('exit').onclick = () => tour(-1);
$('home').onclick = () => {
  manualCamera();
  stage?.choose({ home: true });
};
for (const b of all('[data-layer]'))
  b.onclick = () => {
    manualCamera();
    if (step >= 0) tour(-1);
    setLayer(b.dataset.layer);
  };
for (const b of all('[data-shot]'))
  b.onclick = () => {
    shot = b.dataset.shot;
    $('display').classList.toggle('follow', shot === 'follow');
    all('[data-shot]').forEach((el) => el.setAttribute('aria-pressed', el === b));
    stage?.choose({ shot, home: true });
  };
$('beam').onclick = () => {
  sonar = !sonar;
  $('beam').setAttribute('aria-pressed', sonar);
  stage?.choose({ sonar });
};
$('fullscreen').hidden = !document.fullscreenEnabled;
$('fullscreen').onclick = async () => {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await document.documentElement.requestFullscreen();
  } catch {
    $('fullscreen').hidden = true;
  }
};
document.onfullscreenchange = () => {
  const full = !!document.fullscreenElement;
  icon($('fullscreen').querySelector('svg'), full ? 'shrink' : 'expand');
  $('fullscreen').title = full ? 'Exit full screen' : 'Full screen';
  $('fullscreen').setAttribute('aria-label', $('fullscreen').title);
};
for (const event of ['pointerdown', 'keydown', 'wheel'])
  document.addEventListener(event, () => (lastActivity = performance.now()), { passive: true });
document.addEventListener('keydown', (e) => {
  if (e.altKey || e.ctrlKey || e.metaKey || e.target.matches('input')) return;
  if (e.key === 'Escape' && step >= 0) tour(-1);
  if (step >= 0 && e.key === 'ArrowRight') $('next').click();
  if (step >= 0 && e.key === 'ArrowLeft') $('back').click();
  if (/^[123]$/.test(e.key)) navigate(['showcase', 'arena', 'telemetry'][Number(e.key) - 1]);
});

function count(now) {
  const dt = Math.min(100, now - lastTime);
  lastTime = now;
  if (kiosk && online && now - lastActivity > 45000 && (!playing || page !== 'showcase')) {
    navigate('showcase');
    tour(0, true);
    lastActivity = now;
  }
  if (step >= 0) {
    if (playing && online && !document.hidden) elapsed += dt;
    if (elapsed >= holdTime) tour(step + 1, true);
    progress.forEach(
      (el, i) =>
        (el.style.transform =
          'scaleX(' + (i < step ? 1 : i > step ? 0 : Math.max(0.04, elapsed / holdTime)) + ')'),
    );
  }
  requestAnimationFrame(count);
}
requestAnimationFrame(count);
function draw() {
  raf = 0;
  if (!state) return;
  const s = state;
  if (step >= 0) $('featureValue').textContent = stops[step].read(s);
  if (page === 'arena') {
    $('lap').textContent = s.demo ? 'Lap ' + (s.lap + 1) : 'Manual';
    $('target').textContent = s.contact
      ? 'Barrier contact'
      : s.demo
        ? 'Target ' + (s.stage + 1) + ' of ' + cfg.route.length
        : 'Operator control';
    $('posX').textContent = 'X  ' + s.x_m.toFixed(2) + ' m';
    $('posY').textContent = 'Y  ' + s.y_m.toFixed(2) + ' m';
  }
  if (failed) mapFallback($('fallback'), cfg, s);
  stage?.update(s);
  instruments.update(s);
}
async function prepare() {
  if (stage || loading || failed) return;
  loading = true;
  try {
    const [{ createStage }, res] = await Promise.all([import('/stage.js'), fetch('/assembly.bin')]);
    if (!res.ok) throw Error('Mesh unavailable');
    stage = createStage($('world'), cfg, await res.arrayBuffer(), pins, manualCamera);
    stage.choose({
      view: page === 'telemetry' ? 'showcase' : page,
      layer,
      focus: step,
      shot,
      home: true,
    });
    stage.choose({ spin, sonar });
  } catch (error) {
    console.warn('Using the map view.', error);
    failed = true;
    $('world').hidden =
      $('layers').hidden =
      $('arenaControls').hidden =
      $('spin').hidden =
      $('how').hidden =
        true;
    $('fallback').hidden = $('fallbackText').hidden = false;
  }
  if (state) draw();
  loading = false;
}
function offline() {
  online = false;
  document.body.classList.remove('live');
  $('status').textContent = 'Offline';
  $('banner').hidden = false;
  $('banner').textContent = state ? 'Signal lost · Last sample held' : 'Waiting for TitanBot';
}
function connect() {
  const ws = (socket = new WebSocket('ws://' + location.host + '/live'));
  lastPacket = performance.now();
  ws.onmessage = (e) => {
    const packet = JSON.parse(e.data);
    lastPacket = performance.now();
    if (packet.type === 'config') {
      cfg = packet.config;
      prepare();
      return;
    }
    if (packet.type === 'offline') {
      offline();
      return;
    }
    if (packet.type !== 'state' || !cfg) return;
    if (!online) {
      delay = 500;
      instruments.reset();
      online = true;
      $('banner').hidden = true;
    }
    state = packet.state;
    const label = state.paused ? 'Paused' : 'Live simulation';
    document.body.classList.toggle('live', !state.paused);
    if ($('status').textContent !== label) $('status').textContent = label;
    if (!raf) raf = requestAnimationFrame(draw);
  };
  ws.onclose = () => {
    offline();
    setTimeout(connect, delay);
    delay = Math.min(5000, delay * 1.7);
  };
}
setInterval(() => {
  if (performance.now() - lastPacket > 2200 && socket.readyState === WebSocket.OPEN) socket.close();
}, 700);
window.addEventListener('resize', () => {
  instruments.redraw();
  if (failed && state) mapFallback($('fallback'), cfg, state);
});
if (kiosk) tour(0, true);
connect();
