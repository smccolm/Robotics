import { createView } from '/view.js';

const $ = (id) => document.getElementById(id);
const wheels = ['FL', 'FR', 'RL', 'RR'];
const keys = new Set(),
  tracks = [];
let current,
  view,
  config,
  online = false,
  busy = false;
const axis = (k) => Number(keys.has(k));
const pressed = () =>
  [axis('w') - axis('s'), axis('a') - axis('d'), axis('q') - axis('e')].map(
    (v) => (v * Number($('throttle').value)) / 100,
  );

function offline() {
  online = false;
  clearKeys();
  $('status').textContent = 'Offline';
  $('status').classList.add('warn');
  $('message').textContent = 'Waiting for the local simulator…';
}

async function send(action, axes) {
  try {
    const res = await fetch('/command', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action, axes }),
      signal: AbortSignal.timeout(800),
    });
    if (!res.ok) throw Error(res.statusText);
  } catch {
    offline();
  }
}

function clearKeys() {
  keys.clear();
  document.querySelectorAll('.down').forEach((el) => el.classList.remove('down'));
}

function release() {
  if (!keys.size) return;
  clearKeys();
  send('drive', [0, 0, 0]);
}

function action(a) {
  clearKeys();
  if (['reset', 'demo'].includes(a)) tracks.length = 0;
  send(a);
}

function key(k, down) {
  if (!online || (down && current?.paused) || keys.has(k) === down) return;
  if (down) keys.add(k);
  else keys.delete(k);
  document.querySelector('[data-key="' + k + '"]').classList.toggle('down', down);
  send('drive', pressed());
}

function controls() {
  for (const el of document.querySelectorAll('[data-key]')) {
    const k = el.dataset.key;
    el.onpointerdown = (e) => {
      el.setPointerCapture(e.pointerId);
      key(k, true);
    };
    el.onlostpointercapture = () => key(k, false);
    el.oncontextmenu = (e) => e.preventDefault();
  }
  window.onkeydown = (e) => {
    if (e.metaKey || e.altKey || e.ctrlKey) return;
    if (e.code === 'Space') {
      e.preventDefault();
      if (!e.repeat) action('stop');
    } else if (!e.repeat && /^[qweasd]$/i.test(e.key)) key(e.key.toLowerCase(), true);
  };
  window.onkeyup = (e) => {
    if (/^[qweasd]$/i.test(e.key)) key(e.key.toLowerCase(), false);
  };
  window.onblur = release;
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) release();
  });
  setInterval(() => {
    if (keys.size && online) send('drive', pressed());
  }, 75);
  $('throttle').oninput = () => {
    $('power').textContent = $('throttle').value + '%';
  };
  for (const id of ['reset', 'stop', 'manual', 'demo'])
    $(id).onclick = () => action(id === 'manual' ? 'stop' : id);
  $('pause').onclick = () => action(current?.paused ? 'resume' : 'pause');
  const cameras = ['follow', 'arena', 'top'];
  for (const id of cameras)
    $(id).onclick = () => {
      view.setCamera(id);
      cameras.forEach((c) => $(c).classList.toggle('selected', c === id));
    };
  for (const [id, fn] of [
    ['shell', view.cutaway],
    ['beam', view.sonar],
  ])
    $(id).onclick = () => {
      const on = $(id).getAttribute('aria-pressed') !== 'true';
      $(id).setAttribute('aria-pressed', String(on));
      fn(on);
    };
  $('plus').onclick = () => view.zoom(0.18);
  $('minus').onclick = () => view.zoom(-0.22);
}

function map(s) {
  const canvas = $('map'),
    ctx = canvas.getContext('2d');
  const w = Math.round(canvas.clientWidth * 2),
    h = Math.round(canvas.clientHeight * 2);
  if (!w || !h) return;
  if (canvas.width !== w || canvas.height !== h) {
    canvas.width = w;
    canvas.height = h;
  }
  const scale = Math.min((h - 18) / 2.1, (w - 18) / 2.6);
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.clearRect(0, 0, w, h);
  ctx.translate(w / 2, h / 2);
  ctx.scale(scale, -scale);
  ctx.fillStyle = '#232930';
  for (let i = -10; i <= 10; i++) {
    ctx.fillRect(i * 0.25, -1.3, 0.008, 2.6);
    ctx.fillRect(-2.5, i * 0.25, 5, 0.008);
  }
  config.blocks.forEach(([x, y, w, d], i) => {
    ctx.fillStyle = i < 4 ? '#687581' : '#56616d';
    ctx.fillRect(x - w / 2, y - d / 2, w, d);
  });
  if (s.demo) {
    ctx.beginPath();
    ctx.moveTo(0, 0);
    for (const [x, y] of config.route) ctx.lineTo(x, y);
    ctx.strokeStyle = '#a1acbc';
    ctx.lineWidth = 0.012;
    ctx.setLineDash([0.042, 0.036]);
    ctx.stroke();
    ctx.setLineDash([]);
  }
  const last = tracks[tracks.length - 1];
  if (!last || Math.hypot(last[0] - s.x_m, last[1] - s.y_m) > 0.01) tracks.push([s.x_m, s.y_m]);
  if (tracks.length > 280) tracks.shift();
  ctx.beginPath();
  for (const p of tracks) ctx.lineTo(...p);
  ctx.strokeStyle = '#5de1b3';
  ctx.lineWidth = 0.019;
  ctx.stroke();
  ctx.translate(s.x_m, s.y_m);
  ctx.rotate((s.yaw_deg * Math.PI) / 180);
  ctx.beginPath();
  ctx.moveTo(0.16, 0);
  ctx.lineTo(-0.11, 0.1);
  ctx.lineTo(-0.06, 0);
  ctx.lineTo(-0.11, -0.1);
  ctx.closePath();
  ctx.fillStyle = '#ffbd32';
  ctx.fill();
  ctx.strokeStyle = '#13161c';
  ctx.stroke();
}

function display(s) {
  if (!current || current.paused !== s.paused || !online) {
    $('status').textContent = s.paused ? 'Paused' : 'Running';
    $('status').classList.toggle('warn', s.paused);
    $('pause').textContent = s.paused ? '▶  Resume' : 'Ⅱ  Pause';
    $('pause').setAttribute('aria-label', s.paused ? 'Resume simulation' : 'Pause simulation');
  }
  if (current && s.t_s < current.t_s) tracks.length = 0;
  online = true;
  current = s;
  const pad = (n) => String(n).padStart(2, '0');
  $('time').textContent =
    pad(Math.floor(s.t_s / 60)) +
    ':' +
    pad(Math.floor(s.t_s % 60)) +
    '.' +
    (Math.floor(s.t_s * 10) % 10);
  $('demo').classList.toggle('selected', !!s.demo);
  $('manual').classList.toggle('selected', !s.demo);
  $('mode').textContent = s.demo ? 'Demo' : 'Manual';
  $('lap').textContent = s.demo
    ? 'Lap ' + (s.lap + 1) + '   ·   Target ' + (s.stage + 1) + ' / ' + config.route.length
    : 'WASD move   ·   Q/E rotate';
  $('message').textContent = s.paused
    ? 'Simulation paused'
    : s.contact
      ? 'Barrier contact'
      : s.charge_pct === 0
        ? 'Battery depleted. Reset to recharge.'
        : '';
  $('speed').textContent = s.speed_m_s.toFixed(2);
  $('heading').textContent = Math.round(s.compass_deg) % 360;
  $('x').textContent = s.x_m.toFixed(2);
  $('y').textContent = s.y_m.toFixed(2);
  $('range').textContent =
    s.range_m === null ? 'No echo' : s.range_m < 0.02 ? '< 2 cm' : (100 * s.range_m).toFixed(1) + ' cm';
  $('yaw').textContent = ((s.gz_rad_s * 180) / Math.PI).toFixed(1) + ' °/s';
  $('drift').textContent = (1000 * Math.hypot(s.odo_x_m - s.x_m, s.odo_y_m - s.y_m)).toFixed(0) + ' mm';
  $('voltage').textContent = s.voltage_V.toFixed(2) + ' V  ·  ' + s.charge_pct.toFixed(1) + '%';
  $('current').textContent = s.current_A.toFixed(2) + ' A';
  for (const n of wheels) {
    const rpm = Math.round(s[n + '_rpm']),
      width = Math.min(50, Math.abs(rpm) / 4);
    $(n).textContent = rpm;
    const bar = $(n + 'bar').style;
    bar.width = width + '%';
    bar.left = (rpm < 0 ? 50 - width : 50) + '%';
    bar.background = rpm < 0 ? '#61c5e9' : '#ffbd32';
  }
  map(s);
  view.update(s);
}

async function poll() {
  if (busy) return;
  busy = true;
  try {
    const r = await fetch('/state', { signal: AbortSignal.timeout(1500) });
    if (!r.ok) throw Error(r.statusText);
    display(await r.json());
  } catch (err) {
    if (online) console.error(err);
    offline();
  } finally {
    busy = false;
  }
}

async function init() {
  for (const n of wheels)
    $('wheels').insertAdjacentHTML(
      'beforeend',
      '<div class="wheel">' +
        n +
        '<div class="track"><div id="' +
        n +
        'bar"></div></div><span id="' +
        n +
        '">0</span></div>',
    );
  config = await (await fetch('/config')).json();
  const buf = await (await fetch('/assembly.bin')).arrayBuffer();
  view = createView($('view'), config, buf);
  controls();
  await poll();
  setInterval(poll, 33);
}

init().catch((err) => {
  console.error(err);
  $('message').textContent = '3D view failed to start. ' + err.message;
});
