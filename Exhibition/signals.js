const $ = (id) => document.getElementById(id);
export const channels = [
  ['Ground speed', 'm/s', 'speed', 'speed_m_s', 2, 0.4],
  ['Heading', '°', 'compass', 'compass_deg', 0, 360],
  ['Front range', 'cm', 'sonar', 'range_m', 1, 120],
  ['Battery', '%', 'battery', 'charge_pct', 1, 100],
];
const golden = '#ffbd36',
  mint = '#50e6bb',
  tau = 2 * Math.PI;
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const read = (s, i) => (i === 2 && s.range_m != null ? s.range_m * 100 : s[channels[i][3]]);
const fmt = (v, i) =>
  v == null ? '—' : i === 1 ? String(Math.round(v) % 360) : v.toFixed(channels[i][4]);
const txt = (id, value) => {
  if ($(id).textContent !== String(value)) $(id).textContent = value;
};

function canvas(id, draw) {
  const el = $(id),
    w = el.clientWidth,
    h = el.clientHeight,
    dpr = Math.min(devicePixelRatio, 2);
  if (w < 1 || h < 1) return;
  if (el.width !== Math.round(w * dpr) || el.height !== Math.round(h * dpr)) {
    el.width = Math.round(w * dpr);
    el.height = Math.round(h * dpr);
  }
  const c = el.getContext('2d');
  c.setTransform(dpr, 0, 0, dpr, 0, 0);
  c.clearRect(0, 0, w, h);
  draw(c, w, h);
}
function line(c, points, color, width = 1.5) {
  c.beginPath();
  for (const [x, y] of points) c.lineTo(x, y);
  c.strokeStyle = color;
  c.lineWidth = width;
  c.lineJoin = 'round';
  c.lineCap = 'round';
  c.stroke();
}
function glow(c, points, bottom, color) {
  if (!points.length) return;
  line(c, points, color, 2);
  const g = c.createLinearGradient(0, 0, 0, bottom);
  g.addColorStop(0, color + '52');
  g.addColorStop(1, color + '00');
  c.lineTo(points.at(-1)[0], bottom);
  c.lineTo(points[0][0], bottom);
  c.closePath();
  c.fillStyle = g;
  c.fill();
}
function dot(c, x, y, r, color) {
  c.beginPath();
  c.arc(x, y, r, 0, tau);
  c.fillStyle = color;
  c.fill();
}
function gauges(s, series) {
  for (let i = 0; i < 4; i++) txt('value' + i, fmt(read(s, i), i));
  canvas('gauge0', (c, w, h) => {
    const recent = series.filter((p) => p.t_s <= s.t_s && p.t_s > s.t_s - 9);
    const pts = recent.map((p) => [
      w - 4 - ((s.t_s - p.t_s) * (w - 7)) / 9,
      h * (0.82 - 0.66 * Math.min(1, p.speed_m_s / 0.42)),
    ]);
    glow(c, pts, h, golden);
    if (pts.length) dot(c, ...pts.at(-1), 2.6, golden);
  });
  canvas('gauge1', (c, w, h) => {
    const r = Math.min(w, h) * 0.46;
    c.translate(w / 2, h / 2);
    for (let i = 0; i < 40; i++) {
      line(
        c,
        [
          [0, r],
          [0, r * (i % 10 ? 0.9 : 0.77)],
        ],
        i % 10 ? '#67717d' : '#b5c3d4',
        i % 10 ? 1 : 2,
      );
      c.rotate(tau / 40);
    }
    c.rotate((-s.compass_deg * tau) / 360);
    for (const color of [golden, '#646c78']) {
      c.beginPath();
      c.moveTo(0.76 * r, 0);
      c.lineTo(0, 0.19 * r);
      c.lineTo(0, -0.19 * r);
      c.fillStyle = color;
      c.fill();
      c.rotate(Math.PI);
    }
    dot(c, 0, 0, 2.4, '#181e22');
  });
  canvas('gauge2', (c, w, h) => {
    const r = Math.min(w * 0.6, h * 0.88),
      angle = 0.81;
    c.translate(w / 2, h * 0.91);
    for (let i = 1; i <= 5; i++) {
      c.beginPath();
      c.arc(0, 0, (r * i) / 5, -Math.PI / 2 - angle, angle - Math.PI / 2);
      c.lineWidth = Math.max(2, r * 0.061);
      c.lineCap = 'round';
      c.strokeStyle = s.range_m != null && s.range_m > (i - 1) * 0.25 ? golden : '#333d48';
      c.stroke();
    }
    dot(c, 0, 0, r * 0.05, golden);
  });
  canvas('gauge3', (c, w, h) => {
    const count = 12,
      dx = w / count;
    for (let i = 0; i < count; i++) {
      c.fillStyle = '#29333c';
      c.fillRect(i * dx, h * 0.24, dx * 0.63, h * 0.52);
      c.fillStyle = s.charge_pct < 20 ? '#f66464' : mint;
      c.fillRect(i * dx, h * 0.24, dx * 0.63, h * 0.52 * clamp((s.charge_pct * count) / 100 - i, 0, 1));
    }
  });
}

function wheels(s) {
  const speeds = ['FL', 'FR', 'RL', 'RR'].map((n) => s[n + '_rpm']);
  speeds.forEach((v, i) => {
    const width = Math.min(0.5, Math.abs(v) / 400) * 100;
    const style = $('bar' + i).style;
    style.width = width + '%';
    style.left = (v < 0 ? 50 - width : 50) + '%';
    style.background = v < 0 ? mint : golden;
    txt('rpm' + i, Math.round(v));
  });
  const [a, b, c, d] = speeds;
  const x = (a + b + c + d) / 4,
    y = (-a + b + c - d) / 4,
    z = (-a + b - c + d) / 4;
  const dominant = Math.max(...[x, y, z].map(Math.abs));
  let title, explain;
  if (dominant < 4) {
    title = 'Wheels at rest';
    explain = 'Watch the bars grow to the right for forward rotation and to the left for reverse.';
  } else if (Math.abs(z) === dominant) {
    title = z > 0 ? 'Turning left' : 'Turning right';
    explain = 'The wheels on opposite sides turn against each other, rotating the chassis.';
  } else if (Math.abs(y) === dominant) {
    title = y > 0 ? 'Strafing left' : 'Strafing right';
    explain = 'Diagonal pairs turn together. The angled rollers turn that pattern into sideways motion.';
  } else {
    title = x > 0 ? 'Driving forward' : 'Reversing';
    explain = 'The wheels turn mostly in the same direction. Sideways forces from the rollers cancel.';
  }
  if (s.contact) {
    title = 'Obstacle contact';
    explain =
      'Wheel motion can continue even while a barrier blocks the chassis. Compare RPM with ground speed.';
  }
  txt('motion', title);
  txt('explain', explain);
}

export function makeInstruments(select, icons) {
  const meters = channels.map(([title, unit, icon], i) => {
    const b = document.createElement('button');
    b.className = 'meter';
    b.innerHTML =
      '<div><span><svg data-icon="' +
      icon +
      '"></svg>' +
      title +
      '</span><strong id="value' +
      i +
      '">—</strong> ' +
      unit +
      '</div><canvas id="gauge' +
      i +
      '" aria-hidden="true"></canvas>';
    b.title = 'Inspect ' + title.toLowerCase();
    b.onclick = () => select(i);
    $('meters').append(b);
    return b;
  });
  for (const [i, label] of ['Front left', 'Front right', 'Rear left', 'Rear right'].entries()) {
    $('bars').insertAdjacentHTML(
      'beforeend',
      '<div class="row">' +
        label +
        '<div><i id="bar' +
        i +
        '"></i></div><b id="rpm' +
        i +
        '">—</b></div>',
    );
  }
  let frames = [],
    snapshot = null,
    chosen = 0,
    duration = 30,
    active = false,
    fraction = 1,
    points = [];
  const current = () => snapshot ?? frames;
  function hold(value) {
    snapshot = value && frames.length ? frames.slice() : null;
    fraction = 1;
    $('freeze').querySelector('span').textContent = snapshot ? 'Return live' : 'Hold readings';
    icons($('freeze').querySelector('svg'), snapshot ? 'play' : 'pause');
  }
  function draw() {
    const data = current();
    if (!data.length) return;
    const end = data.at(-1).t_s,
      begin = end - duration;
    if (!active) {
      gauges(data.at(-1), data);
      return;
    }
    const oldest = Math.max(data[0].t_s, begin);
    const stamp = oldest + fraction * (end - oldest);
    const s =
      fraction === 1
        ? data.at(-1)
        : data.reduce((a, p) => (Math.abs(stamp - a.t_s) < Math.abs(stamp - p.t_s) ? a : p));
    gauges(s, data);
    wheels(s);
    const [name, unit, , , , limit] = channels[chosen];
    txt('signalTitle', name);
    txt('units', unit);
    txt('magnitude', fmt(read(s, chosen), chosen));
    txt(
      'timestamp',
      (snapshot ? 'Held' : 'Live') +
        '  ·  ' +
        s.t_s.toFixed(2) +
        ' s  ·  ' +
        (end - s.t_s).toFixed(2) +
        ' s before latest sample',
    );
    $('scrub').value = Math.round(fraction * 1000);
    const items = data.filter((v) => v.t_s >= begin && read(v, chosen) != null);
    canvas('history', (c, w, h) => {
      const l = 38,
        r = w - 9,
        b = h - 24,
        t = 12;
      const peak = Math.max(limit, ...items.map((p) => read(p, chosen)));
      let high = (Math.ceil(peak / (limit / 4)) * limit) / 4,
        low = 0;
      if (chosen === 3) {
        high = Math.min(100, Math.ceil(read(data.at(-1), 3) + 0.05));
        low = high - 1;
      }
      const x = (v) => l + ((r - l) * (v - begin)) / duration,
        y = (v) => b - (b - t) * clamp((v - low) / (high - low), 0, 1);
      c.textBaseline = 'middle';
      c.font = '11px Inter, sans-serif';
      c.fillStyle = '#9ba8ba';
      c.textAlign = 'right';
      for (let i = 0; i <= 4; i++) {
        const v = low + (i * (high - low)) / 4;
        line(
          c,
          [
            [l, y(v)],
            [r, y(v)],
          ],
          '#ffffff19',
          1,
        );
        c.fillText(Number(v.toFixed(2)), l - 7, y(v));
      }
      for (let i = 0; i <= 5; i++) {
        c.textAlign = i === 5 ? 'right' : i === 0 ? 'left' : 'center';
        c.fillText(
          i === 5 ? '0 s' : '−' + (duration * (5 - i)) / 5 + 's',
          l + ((r - l) * i) / 5,
          b + 17,
        );
      }
      points = [x(oldest), r];
      let segment = [],
        last = null;
      for (const p of items) {
        const v = read(p, chosen);
        if (last && ((chosen === 1 && Math.abs(v - read(last, 1)) > 180) || p.t_s - last.t_s > 0.35)) {
          glow(c, segment, b, golden);
          segment = [];
        }
        segment.push([x(p.t_s), y(v)]);
        last = p;
      }
      glow(c, segment, b, golden);
      if (read(s, chosen) == null) return;
      line(
        c,
        [
          [x(s.t_s), t],
          [x(s.t_s), b],
        ],
        '#ffbd3677',
        1,
      );
      dot(c, x(s.t_s), y(read(s, chosen)), 5, golden);
      dot(c, x(s.t_s), y(read(s, chosen)), 2, '#111720');
    });
  }
  function inspect(f) {
    if (!snapshot) hold(true);
    fraction = clamp(f, 0, 1);
    draw();
  }
  const plot = $('history');
  plot.onpointerdown = (e) => {
    plot.setPointerCapture(e.pointerId);
    if (points.length) inspect((e.offsetX - points[0]) / Math.max(1, points[1] - points[0]));
  };
  plot.onpointermove = (e) => {
    if (plot.hasPointerCapture(e.pointerId))
      inspect((e.offsetX - points[0]) / Math.max(1, points[1] - points[0]));
  };
  $('scrub').oninput = (e) => inspect(Number(e.target.value) / 1000);
  $('freeze').onclick = () => {
    hold(!snapshot);
    draw();
  };
  for (const b of document.querySelectorAll('[data-seconds]'))
    b.onclick = () => {
      duration = Number(b.dataset.seconds);
      fraction = 1;
      document
        .querySelectorAll('[data-seconds]')
        .forEach((el) => el.setAttribute('aria-pressed', el === b));
      draw();
    };
  return {
    tab: (show, i = chosen) => {
      active = show;
      chosen = i;
      if (!show) hold(false);
      meters.forEach((b, j) => b.setAttribute('aria-pressed', active && chosen === j));
      draw();
    },
    update: (s) => {
      if (frames.length && (s.t_s < frames.at(-1).t_s || s.t_s - frames.at(-1).t_s > 1)) frames = [];
      if (!frames.length || s.t_s > frames.at(-1).t_s) frames.push(s);
      while (frames.length > 1650 || frames[0].t_s < s.t_s - 61) frames.shift();
      if (!snapshot) draw();
    },
    redraw: draw,
    reset: () => {
      frames = [];
    },
  };
}

export function mapFallback(canvasEl, config, s) {
  canvas(canvasEl.id, (c, w, h) => {
    const phone = w <= 780,
      k = Math.min(w * (phone ? 0.32 : 0.21), h * (phone ? 0.15 : 0.31));
    c.translate(w * (phone ? 0.5 : 0.66), h * (phone ? 0.63 : 0.45));
    c.scale(k, -k);
    c.fillStyle = '#111720';
    c.fillRect(-1.3, -1.05, 2.6, 2.1);
    for (const [x, y, d, b] of config.blocks) {
      c.fillStyle = '#6f8090';
      c.fillRect(x - d / 2, y - b / 2, d, b);
    }
    if (s.demo) line(c, config.route, '#4e6180', 0.015);
    c.translate(s.x_m, s.y_m);
    c.rotate((s.yaw_deg * tau) / 360);
    c.fillStyle = golden;
    c.fillRect(-0.12, -0.07, 0.24, 0.14);
    line(
      c,
      [
        [0, 0.04],
        [0.07, 0],
        [0, -0.04],
      ],
      '#282828',
      0.018,
    );
  });
}
