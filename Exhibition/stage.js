import * as T from 'three';
import { OrbitControls } from '/OrbitControls.js';
import { RoomEnvironment } from '/RoomEnvironment.js';
import { assembly, wheels } from '/view.js';

const V = (...p) => new T.Vector3(...p),
  Z = V(0, 0, 1),
  tau = Math.PI * 2;
const flat = (color) => new T.MeshBasicMaterial({ color, side: T.DoubleSide });
const finish = (color, metalness = 0.2, roughness = 0.53) =>
  new T.MeshStandardMaterial({ color, metalness, roughness });
function add(parent, geometry, material, z = 0) {
  const object = new T.Mesh(geometry, material);
  object.position.z = z;
  object.castShadow = object.receiveShadow = true;
  parent.add(object);
  return object;
}
function mapTexture(paint, size = 1024) {
  const c = document.createElement('canvas');
  c.width = c.height = size;
  paint(c.getContext('2d'), size);
  const map = new T.CanvasTexture(c);
  map.colorSpace = T.SRGBColorSpace;
  map.anisotropy = 8;
  return map;
}

function dais(group) {
  const edge = finish(0x242932, 0.73, 0.33),
    base = finish(0x11151c, 0.61, 0.48);
  // The turntable has a machined lip, two recessed bands and a ring of heading marks.
  function disk(radius, depth, z, mat) {
    const item = add(group, new T.CylinderGeometry(radius, radius, depth, 192), mat, z);
    item.rotation.x = Math.PI / 2;
    return item;
  }
  disk(169, 10, -14, base);
  disk(172, 3, -10, edge);
  disk(173, 3, -7.5, flat(0xffad17));
  disk(175, 6, -3.5, edge);
  const surface = mapTexture((c, n) => {
    const r = n / 2;
    c.translate(r, r);
    const g = c.createRadialGradient(-120, -140, 15, 0, 0, 720);
    g.addColorStop(0, '#454e5a');
    g.addColorStop(0.65, '#303946');
    g.addColorStop(1, '#1d2430');
    c.fillStyle = g;
    c.fillRect(-r, -r, n, n);
    c.lineWidth = 2;
    for (const radius of [r - 4, r - 12, r - 59, r - 65]) {
      c.strokeStyle = radius === r - 4 ? '#848d97' : '#56616e';
      c.beginPath();
      c.arc(0, 0, radius, 0, tau);
      c.stroke();
    }
    for (let i = 0; i < 180; i++) {
      c.fillStyle = i % 15 === 0 ? '#ffbe36' : i % 5 === 0 ? '#ced7df' : '#7b8793';
      c.fillRect(-1, r - 45, i % 15 === 0 ? 5 : 2, i % 15 === 0 ? 26 : i % 5 === 0 ? 17 : 8);
      c.rotate(tau / 180);
    }
    for (let i = 0; i < 3; i++) {
      c.strokeStyle = '#ffba32';
      c.lineWidth = 4;
      c.beginPath();
      c.arc(0, 0, r - 8, 0, 0.36);
      c.stroke();
      c.rotate(tau / 3);
    }
    c.strokeStyle = '#becce011';
    c.lineWidth = 1;
    for (let i = -400; i <= 400; i += 50) {
      c.beginPath();
      c.moveTo(i, -430);
      c.lineTo(i, 430);
      c.moveTo(-430, i);
      c.lineTo(430, i);
      c.stroke();
    }
  }, 1536);
  const top = add(
    group,
    new T.CircleGeometry(175, 192),
    new T.MeshStandardMaterial({ map: surface, metalness: 0.36, roughness: 0.6 }),
    -0.35,
  );
  top.castShadow = false;
  const shadow = mapTexture((c, n) => {
    const g = c.createRadialGradient(n / 2, n / 2, 0, n / 2, n / 2, n / 2);
    g.addColorStop(0, '#000f');
    g.addColorStop(0.52, '#000c');
    g.addColorStop(0.78, '#0006');
    g.addColorStop(1, '#0000');
    c.fillStyle = g;
    c.fillRect(0, 0, n, n);
  }, 256);
  function darken(x, y, z, w, d) {
    const obj = add(
      group,
      new T.PlaneGeometry(w, d),
      new T.MeshBasicMaterial({ map: shadow, transparent: true, depthWrite: false }),
      z,
    );
    obj.position.set(x, y, z);
    obj.castShadow = false;
  }
  darken(0, 0, -20, 506, 490);
  darken(0, 0, -0.22, 337, 230);
  for (const a of [-1, 1]) for (const b of [-1, 1]) darken(60.4 * a, 62 * b, -0.15, 84, 51);
  const ring = new T.Group();
  group.add(ring);
  const mark = add(ring, new T.ConeGeometry(4.7, 10, 3), flat(0xffc35d), 0.5);
  mark.rotation.z = -Math.PI / 2;
  mark.position.x = 156;
  mark.castShadow = false;
  return ring;
}

function course(group, cfg) {
  const board = mapTexture((c, n) => {
    c.fillStyle = '#26313d';
    c.fillRect(0, 0, n, n);
    for (let i = 0; i <= 30; i++) {
      c.fillStyle = i % 5 ? '#364350' : '#435362';
      c.fillRect((n * i) / 30, 0, 1.6, n);
      c.fillRect(0, (n * i) / 30, n, 1.6);
    }
  }, 1536);
  const mat = finish(0x333f52),
    stripe = finish(0x9aabba),
    gold = finish(0xf5a531);
  const floor = add(
    group,
    new T.BoxGeometry(3000, 3000, 4),
    new T.MeshStandardMaterial({ map: board }),
    -2.5,
  );
  floor.castShadow = false;
  floor.scale.set(0.87, 0.7, 1);
  cfg.blocks.forEach(([x, y, w, d, h], i) => {
    const box = add(group, new T.BoxGeometry(w * 1000, d * 1000, h * 1000 - 10), mat);
    box.position.set(x * 1000, y * 1000, h * 500 - 5);
    const cap = add(group, new T.BoxGeometry(w * 1000 + 1, d * 1000 + 1, 10), i < 4 ? stripe : gold);
    cap.position.set(x * 1000, y * 1000, h * 1000 - 5);
  });
  const route = new T.Line(
    new T.BufferGeometry().setFromPoints([
      V(0, 0, 1),
      ...cfg.route.map(([x, y]) => V(x * 1000, y * 1000, 1)),
    ]),
    new T.LineDashedMaterial({ color: 0xb2c7dc, dashSize: 30, gapSize: 19 }),
  );
  route.computeLineDistances();
  group.add(route);
  const trail = new T.Group();
  group.add(trail);
  const buffer = new T.InstancedMesh(new T.BoxGeometry(1, 12, 2), flat(0xffbb31), 450);
  buffer.frustumCulled = false;
  buffer.count = 0;
  trail.add(buffer);
  const points = [],
    temp = new T.Object3D();
  let time = 0;
  return (s) => {
    route.visible = !!s.demo;
    if (s.t_s < time || s.t_s - time > 0.6) points.length = 0;
    time = s.t_s;
    const here = V(s.x_m * 1000, s.y_m * 1000, 4);
    if (points.length && here.distanceTo(points.at(-1).p) < 8 && time - points[0].t < 15) return;
    points.push({ p: here, t: time });
    while (points.length > 450 || time - points[0].t > 15) points.shift();
    buffer.count = points.length - 1;
    for (let i = 1; i < points.length; i++) {
      const a = points[i - 1].p,
        b = points[i].p;
      temp.position.lerpVectors(a, b, 0.5);
      temp.rotation.z = Math.atan2(b.y - a.y, b.x - a.x);
      temp.scale.x = a.distanceTo(b) + 2;
      temp.updateMatrix();
      buffer.setMatrixAt(i - 1, temp.matrix);
    }
    buffer.instanceMatrix.needsUpdate = true;
  };
}

function lighting(scene, renderer) {
  const env = new RoomEnvironment(),
    gen = new T.PMREMGenerator(renderer);
  scene.environment = gen.fromScene(env, 0.035).texture;
  scene.environmentIntensity = 0.18;
  env.dispose();
  gen.dispose();
  scene.add(new T.HemisphereLight(0xf6fbff, 0x92a2bf, 0.63));
  function lamp(color, intensity, x, y, z) {
    const light = new T.DirectionalLight(color, intensity);
    light.position.set(x, y, z);
    scene.add(light);
    return light;
  }
  const key = lamp(0xfff0dc, 2.18, 260, -520, 820);
  lamp(0xd8eaff, 1.8, -510, 100, 240);
  lamp(0xf7fbff, 1.15, 540, 330, 350);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  key.shadow.normalBias = 0.22;
  key.shadow.bias = -0.00013;
  key.shadow.radius = 3;
  return (arena) => {
    const r = arena ? 1750 : 310;
    key.position.set(260, -520, 820).multiplyScalar(arena ? 4 : 1);
    Object.assign(key.shadow.camera, {
      left: -r,
      right: r,
      top: r,
      bottom: -r,
      near: 10,
      far: arena ? 6300 : 1800,
    });
    key.shadow.camera.updateProjectionMatrix();
  };
}

export function createStage(canvas, cfg, data, pins, onInteract) {
  const scene = new T.Scene();
  const renderer = new T.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.8));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  const lights = lighting(scene, renderer);
  const studio = new T.Group(),
    arena = new T.Group(),
    bot = new T.Group(),
    cad = new T.Group();
  scene.add(studio, arena, bot);
  bot.add(cad);
  const ring = dais(studio),
    path = course(arena, cfg);
  cad.position.z = -15.15;
  const covers = assembly(cad, data),
    drive = wheels(bot, cfg);
  const shell = [];
  // Keep all 31 native CAD parts at their installed offsets until the visitor separates them.
  for (const obj of covers.children) {
    const name = obj.name;
    const p = obj.position;
    let delta = V(0, 0, 54);
    if (
      name.includes('left') ||
      name.includes('right') ||
      name.includes('door') ||
      (!name && Math.abs(p.y) > 47)
    )
      delta = V(0, name.includes('left') || name === 'Left door' || p.y > 0 ? 58 : -58, 32);
    if (name === 'Hood' || name === 'Windshield' || name === 'Grille') delta = V(50, 0, 52);
    if (name === 'Trunk') delta = V(-49, 0, 55);
    if (name === 'Compass cap') delta = V(0, 0, 85);
    shell.push({ obj, start: p.clone(), delta });
  }
  const beamGeo = new T.BufferGeometry();
  beamGeo.setAttribute(
    'position',
    new T.Float32BufferAttribute([0, 0, 0, 1, 0.132, 0, 1, -0.132, 0], 3),
  );
  const fan = add(
    bot,
    beamGeo,
    new T.MeshBasicMaterial({
      color: 0x47ffd3,
      transparent: true,
      opacity: 0.48,
      depthWrite: false,
      side: T.DoubleSide,
    }),
  );
  fan.position.set(122, 0, 7.35);
  fan.castShadow = false;
  const camera = new T.PerspectiveCamera(20, 1, 25, 46000);
  camera.up.copy(Z);
  const orbit = new OrbitControls(camera, canvas);
  orbit.enablePan = false;
  orbit.enableDamping = true;
  orbit.dampingFactor = 0.12;
  orbit.maxPolarAngle = Math.PI * 0.487;
  orbit.autoRotateSpeed = 0.66;
  const offset = V(),
    look = V(),
    goal = V(),
    direction = V();
  let width,
    height,
    compact,
    view = 'showcase',
    layer = 'exterior',
    focus = -1,
    shot = 'wide',
    sonar = true,
    spin = false;
  let tween = 0,
    separation = 0,
    last = performance.now(),
    sample = null,
    previous = null,
    received = 0;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const anchors = [V(60.4, -74, 0), V(0, -42, 54), V(122, -12, 7.35), V(0, 0, 84)];
  const position = V(),
    rot = new T.Quaternion(),
    stabilize = new T.Quaternion();
  const anchor = V();
  function frame(animate = true) {
    if (!width || !height) return;
    const field = view === 'arena',
      follow = field && shot === 'follow',
      apart = layer === 'exploded';
    const cx = compact ? 0.5 : field ? (follow ? 0.625 : 0.65) : 0.662;
    const cy = compact
      ? field
        ? 0.56
        : focus >= 0
          ? 0.655
          : 0.618
      : field || apart
        ? 0.445
        : focus === 1
          ? 0.382
          : 0.405;
    camera.aspect = width / height;
    camera.setViewOffset(width, height, width * (0.5 - cx), height * (0.5 - cy), width, height);
    camera.updateProjectionMatrix();
    // Use a longer lens to keep the model's proportions readable at close range.
    const scale = Math.min(
      ((compact ? 0.9 : 0.606) * width) / 350,
      (compact ? (focus >= 0 ? 0.00162 : 0.00185) : 0.00313) * height,
    );
    let distance = height / (2 * Math.tan((camera.fov * Math.PI) / 360) * scale);
    look.set(0, 0, 54);
    direction.set(0.69, -1, 0.51);
    if (field) {
      distance = follow ? distance * 1.65 : Math.max(8000, ((compact ? 9350 : 12600) * height) / width);
      direction.set(0, -0.69, 1);
      look.set(0, 0, 0);
      if (shot === 'over') direction.set(0, -0.0001, 1);
      if (follow) {
        direction.set(-0.95, -0.65, 0.89);
        look.copy(bot.position).z += 20;
      }
    } else if (apart) {
      distance *= 1.38;
      look.z = 91;
      direction.set(0.71, -1, 0.57);
    } else if (focus >= 0) {
      direction.copy(
        [V(0.28, -1, 0.23), V(0.66, -0.9, 0.88), V(1, -0.48, 0.32), V(-0.34, -0.48, 1)][focus],
      );
      distance *= [0.93, 1.1, 0.98, 0.99][focus];
      if (focus === 0) look.set(13, -18, 42);
      if (focus === 2) look.set(35, 0, 46);
    }
    offset.copy(direction).normalize().multiplyScalar(distance);
    orbit.minDistance = field && !follow ? 1100 : 280;
    orbit.maxDistance = Math.max(distance * 2, 2300);
    tween = animate && !reduced ? 1 : 0;
    if (!tween) {
      orbit.target.copy(look);
      camera.position.copy(look).add(offset);
      orbit.update();
    }
  }
  function resize() {
    width = canvas.clientWidth;
    height = canvas.clientHeight;
    if (width < 1 || height < 1) return;
    compact = width <= 780;
    renderer.setSize(width, height, false);
    frame(false);
  }
  const observer = new ResizeObserver(resize);
  observer.observe(canvas);
  function choose(opts) {
    const prior = view,
      priorShot = shot;
    if (opts.view) view = opts.view;
    if (opts.layer) layer = opts.layer;
    if (opts.focus !== undefined) focus = opts.focus;
    if (opts.shot) shot = opts.shot;
    if (opts.spin !== undefined) spin = opts.spin;
    if (opts.sonar !== undefined) sonar = opts.sonar;
    arena.visible = view === 'arena';
    studio.visible = !arena.visible;
    covers.visible = layer !== 'cutaway' || arena.visible;
    lights(arena.visible);
    if ((opts.spin === undefined && opts.sonar === undefined) || opts.home || prior !== view)
      frame(prior === view && priorShot === shot);
  }
  orbit.addEventListener('start', () => {
    tween = 0;
    spin = false;
    onInteract();
  });
  function update(s) {
    previous = sample && s.t_s >= sample.t_s && s.t_s - sample.t_s < 0.2 ? sample : s;
    sample = s;
    received = performance.now();
    path(s);
  }
  function pose(now) {
    const s = sample,
      a = previous,
      f = Math.min(1, (now - received) / 40);
    position
      .fromArray(s.pose)
      .lerp(V().fromArray(a.pose), 1 - f)
      .multiplyScalar(1000);
    rot.set(s.pose[4], s.pose[5], s.pose[6], s.pose[3]);
    const q = a.pose;
    rot.slerp(new T.Quaternion(q[4], q[5], q[6], q[3]), 1 - f);
    const yaw = Math.atan2(2 * (rot.w * rot.z + rot.x * rot.y), 1 - 2 * (rot.y * rot.y + rot.z * rot.z));
    if (arena.visible) {
      bot.position.copy(position);
      bot.quaternion.copy(rot);
      if (shot === 'follow') {
        const diff = position
          .clone()
          .add(V(0, 0, 20))
          .sub(orbit.target);
        orbit.target.add(diff);
        camera.position.add(diff);
      }
    } else {
      // Isolate roll and pitch on the plinth. The gold index rotates with world heading.
      bot.position.set(0, 0, position.z);
      stabilize.setFromAxisAngle(Z, -yaw);
      bot.quaternion.copy(stabilize).multiply(rot);
      ring.rotation.z = yaw;
    }
    fan.visible = (arena.visible ? sonar : focus === 2) && s.range_m != null;
    fan.scale.setScalar(1000 * (s.range_m ?? 0));
    drive.forEach(({ hub, rollers, sign }, i) => {
      hub.rotation.y = T.MathUtils.lerp(a.hubs[i], s.hubs[i], f);
      rollers.forEach(
        (r, j) => (r.rotation.y = sign * T.MathUtils.lerp(a.rollers[i][j], s.rollers[i][j], f)),
      );
    });
  }
  function tick(now) {
    requestAnimationFrame(tick);
    const dt = Math.min(0.07, (now - last) * 0.001);
    last = now;
    if (!sample || !canvas.clientWidth || document.hidden) return;
    pose(now);
    const amt = 1 - Math.exp(-8 * dt);
    const dest = !arena.visible && layer === 'exploded' ? 1 : 0;
    separation =
      reduced || Math.abs(dest - separation) < 0.001 ? dest : T.MathUtils.lerp(separation, dest, amt);
    for (const { obj, start, delta } of shell)
      obj.position.copy(start).addScaledVector(delta, separation);
    drive.forEach(
      ({ hub }, i) => (hub.position.y = (i % 2 ? -1 : 1) * (cfg.ly * 1000 + separation * 55)),
    );
    if (tween > 0) {
      orbit.target.lerp(look, amt);
      camera.position.lerp(goal.copy(look).add(offset), amt);
      tween -= dt * 1.3;
    }
    orbit.autoRotate = spin && !arena.visible && tween <= 0;
    orbit.update();
    renderer.render(scene, camera);
    pins.forEach((pin, i) => {
      const show = !arena.visible && focus === -1 && layer === 'exterior' && separation < 0.01;
      if (!show) {
        pin.hidden = true;
        return;
      }
      anchor.copy(anchors[i]).applyMatrix4(bot.matrixWorld);
      if (i < 2 && camera.position.y > 0) anchor.y *= -1;
      anchor.project(camera);
      const x = ((anchor.x + 1) * width) / 2,
        y = ((1 - anchor.y) * height) / 2;
      pin.hidden =
        x < width * (compact ? 0.06 : 0.36) ||
        x > width - 18 ||
        y < height * (compact ? 0.37 : 0.06) ||
        y > height - 80 ||
        (i === 2 && camera.position.x < 25) ||
        (i === 1 && camera.position.z > camera.position.distanceTo(orbit.target) * 0.77);
      if (!pin.hidden) {
        pin.style.left = x + 'px';
        pin.style.top = y + 'px';
      }
    });
  }
  choose({ view: 'showcase' });
  resize();
  requestAnimationFrame(tick);
  return { choose, update };
}
