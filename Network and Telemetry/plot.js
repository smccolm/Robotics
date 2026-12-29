const $ = (id) => document.getElementById(id);
const tau = Math.PI * 2;
const blue = '#564cea',
  green = '#08a587';
const history = [];
const signals = {
  speed_m_s: ['m/s', 1, 0.4],
  current_A: ['A', 1, 0.5],
  range_m: ['cm', 100, 100],
  gz_rad_s: ['°/s', 180 / Math.PI, 60],
};
let signal = 'speed_m_s',
  cursor = null;
const scale = () => Number($('window').value);

function draw(id, func) {
  const el = $(id),
    w = el.clientWidth,
    h = el.clientHeight,
    d = Math.min(devicePixelRatio, 2);
  if (!w || !h) return;
  if (el.width !== Math.round(w * d) || el.height !== Math.round(h * d)) {
    el.width = Math.round(w * d);
    el.height = Math.round(h * d);
  }
  const ctx = el.getContext('2d');
  ctx.setTransform(d, 0, 0, d, 0, 0);
  ctx.clearRect(0, 0, w, h);
  func(ctx, w, h);
}

function line(ctx, pts, color, width = 2) {
  ctx.beginPath();
  pts.forEach(([x, y]) => ctx.lineTo(x, y));
  ctx.lineWidth = width;
  ctx.strokeStyle = color;
  ctx.lineJoin = 'round';
  ctx.lineCap = 'round';
  ctx.stroke();
}

function fill(ctx, points, bottom) {
  if (points.length < 2) return;
  line(ctx, points, blue);
  const g = ctx.createLinearGradient(0, 0, 0, bottom);
  g.addColorStop(0, '#817aff55');
  g.addColorStop(1, '#817aff05');
  ctx.lineTo(points.at(-1)[0], bottom);
  ctx.lineTo(points[0][0], bottom);
  ctx.closePath();
  ctx.fillStyle = g;
  ctx.fill();
}

function iconGauges(s) {
  draw('spark', (ctx, w, h) => {
    fill(
      ctx,
      history
        .filter((v) => s.t_s - v.t_s < 8)
        .map((v) => [
          w * (1 - (s.t_s - v.t_s) / 8),
          h * (0.84 - 0.68 * Math.min(v.speed_m_s / 0.48, 1)),
        ]),
      h,
    );
  });
  draw('compass', (c, w, h) => {
    c.translate(w / 2, h / 2);
    const r = Math.min(w, h) * 0.46;
    for (let i = 0; i < 36; i++) {
      line(
        c,
        [
          [0, -r],
          [0, -r * (i % 9 ? 0.92 : 0.82)],
        ],
        i % 9 ? '#c9cfe2' : '#7c86a1',
        i % 9 ? 1.2 : 2,
      );
      c.rotate(tau / 36);
    }
    c.rotate((-s.compass_deg * tau) / 360);
    for (const color of [blue, '#c5c7f9']) {
      c.fillStyle = color;
      c.beginPath();
      c.moveTo(r * 0.76, 0);
      c.lineTo(0, -r * 0.22);
      c.lineTo(0, r * 0.22);
      c.fill();
      c.rotate(Math.PI);
    }
  });
  draw('sonar', (c, w, h) => {
    const r = Math.min(h * 0.82, w * 0.52);
    c.translate(w / 2, h / 2 + r * 0.45);
    const value = Math.min(1, (s.range_m ?? 0) / 1.15);
    for (let i = 0; i < 4; i++) {
      c.beginPath();
      c.arc(0, 0, r * (0.35 + i * 0.215), -2.43, -0.71);
      c.lineCap = 'round';
      c.strokeStyle = i / 4 < value ? (value < 0.12 ? '#e5384e' : '#4778f4') : '#dce5fc';
      c.lineWidth = Math.max(2, r * 0.098);
      c.stroke();
    }
    c.beginPath();
    c.arc(0, 0, 3, 0, tau);
    c.fillStyle = '#4778f4';
    c.fill();
  });
}

function graph() {
  const s = history.at(-1);
  if (!s) return;
  draw('trace', (c, w, h) => {
    const [unit, factor, min] = signals[signal],
      duration = scale();
    const start = s.t_s - duration;
    const pts = history
      .filter((v) => v.t_s >= start && v[signal] != null)
      .map((v) => [v.t_s, v[signal] * factor]);
    const m = Math.max(min, ...pts.map((p) => Math.abs(p[1])));
    const high = Math.ceil(m / (min / 2)) * (min / 2),
      low = signal === 'gz_rad_s' ? -high : 0;
    const l = 55,
      r = w - 9,
      t = 10,
      b = h - 22;
    const x = (u) => l + ((r - l) * (u - start)) / duration,
      y = (v) => t + (b - t) * (1 - (v - low) / (high - low));
    c.font = '11px "Segoe UI",sans-serif';
    c.fillStyle = '#747e94';
    c.textBaseline = 'middle';
    c.textAlign = 'right';
    for (let i = 0; i <= 4; i++) {
      const v = low + ((high - low) * i) / 4;
      line(
        c,
        [
          [l, y(v)],
          [r, y(v)],
        ],
        '#e9ecf3',
        1,
      );
      c.fillText(Number(v.toFixed(2)) + (i === 4 ? ' ' + unit : ''), l - 8, y(v));
    }
    const n = w < 420 ? 3 : 5;
    for (let i = 0; i <= n; i++) {
      c.textAlign = i === n ? 'right' : i === 0 ? 'left' : 'center';
      c.fillText(
        i === n ? 'Now' : '−' + Math.round(duration * (1 - i / n)) + 's',
        l + ((r - l) * i) / n,
        b + 15,
      );
    }
    fill(
      c,
      pts.map(([u, v]) => [x(u), y(v)]),
      b,
    );
    if (!pts.length) return;
    let p = pts.at(-1);
    if (cursor !== null) {
      p = pts.reduce((a, z) => (Math.abs(x(z[0]) - cursor) < Math.abs(x(a[0]) - cursor) ? z : a));
      line(
        c,
        [
          [x(p[0]), t],
          [x(p[0]), b],
        ],
        '#b1afed',
        1,
      );
      $('tooltip').hidden = false;
      $('tooltip').textContent =
        p[1].toFixed(2) + ' ' + unit + '  ·  ' + (p[0] - s.t_s).toFixed(1) + ' s';
      $('tooltip').style.left = Math.max(0, Math.min(w - 150, x(p[0]) - 60)) + 'px';
    }
    c.beginPath();
    c.arc(x(p[0]), y(p[1]), 4, 0, tau);
    c.fillStyle = blue;
    c.fill();
    c.strokeStyle = 'white';
    c.lineWidth = 1.4;
    c.stroke();
  });
}

function arena(config, s) {
  draw('arena', (c, w, h) => {
    c.fillStyle = '#1d263a';
    c.fillRect(0, 0, w, h);
    const k = Math.min((w - 40) / 2.6, (h - 46) / 2.1);
    c.translate(w / 2, h / 2);
    c.scale(k, -k);
    c.fillStyle = '#2f394f';
    for (let i = -20; i <= 20; i++) {
      c.fillRect(i * 0.2, -2, 1 / k, 4);
      c.fillRect(-5, i * 0.2, 10, 1 / k);
    }
    config.blocks.forEach(([x, y, w, d], i) => {
      c.fillStyle = i < 4 ? '#8492af' : '#687792';
      c.fillRect(x - w / 2, y - d / 2, w, d);
      if (i >= 4) {
        c.fillStyle = '#ffbe40';
        c.fillRect(x - w / 2, y + d / 2 - 0.025, w, 0.025);
      }
    });
    if (s.demo) {
      c.setLineDash([0.04, 0.04]);
      line(c, [[0, 0], ...config.route], '#adb9e2', 0.009);
      c.setLineDash([]);
    }
    line(
      c,
      history.filter((v) => s.t_s - v.t_s < scale()).map((v) => [v.x_m, v.y_m]),
      '#5ee0c5',
      0.014,
    );
    c.translate(s.x_m, s.y_m);
    c.rotate((s.yaw_deg * tau) / 360);
    if (s.range_m != null) {
      const d = s.range_m;
      c.beginPath();
      c.moveTo(0.122, 0);
      c.lineTo(d + 0.122, d * 0.131);
      c.lineTo(d + 0.122, -d * 0.131);
      c.fillStyle = '#80fbe160';
      c.fill();
    }
    c.fillStyle = '#11182b';
    for (const x of [-0.061, 0.061])
      for (const y of [-0.062, 0.062]) c.fillRect(x - 0.032, y - 0.022, 0.064, 0.044);
    c.fillStyle = '#ffbf3d';
    c.fillRect(-0.12, -0.052, 0.24, 0.104);
    line(
      c,
      [
        [0.018, 0.028],
        [0.072, 0],
        [0.018, -0.028],
      ],
      '#17213b',
      0.016,
    );
  });
}

export function resetHistory() {
  history.length = 0;
  $('tooltip').hidden = true;
}

export function plots(config, s, map) {
  if (history.length && s.t_s < history.at(-1).t_s) resetHistory();
  if (!history.length || s.t_s - history.at(-1).t_s >= 0.045) {
    history.push(s);
    while (history.length > 1500 || s.t_s - history[0].t_s > 61) history.shift();
  }
  if (map) arena(config, s);
  graph();
  iconGauges(s);
}

$('window').onchange = graph;
for (const b of document.querySelectorAll('[data-signal]'))
  b.onclick = () => {
    signal = b.dataset.signal;
    document.querySelectorAll('[data-signal]').forEach((el) => el.classList.toggle('active', el === b));
    graph();
  };
$('trace').onpointermove = (e) => {
  cursor = e.offsetX;
  graph();
};
$('trace').onpointerleave = () => {
  cursor = null;
  $('tooltip').hidden = true;
  graph();
};
