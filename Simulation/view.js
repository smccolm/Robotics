import * as T from 'three';
import { OrbitControls } from '/OrbitControls.js';

const { PI, sin, cos } = Math;
const vec = (...xyz) => new T.Vector3(...xyz);
const paint = (color, metalness = 0.12, roughness = 0.55) =>
  new T.MeshStandardMaterial({ color, metalness, roughness, side: T.DoubleSide });
const gold = paint(0xffb11a, 0.25, 0.37),
  frame = paint(0x353e4b),
  graphite = paint(0x222730),
  blue = paint(0x147795),
  silver = paint(0xc5cfd5, 0.6, 0.26),
  black = paint(0x10161d),
  rubber = paint(0x22252a, 0.03, 0.8),
  smoked = paint(0x314453, 0.55, 0.22),
  amber = paint(0xd88313),
  led = new T.MeshBasicMaterial({ color: 0x65ffe0 });

function mesh(parent, geom, mat, x = 0, y = 0, z = 0) {
  const obj = new T.Mesh(geom, mat);
  obj.position.set(x, y, z);
  obj.castShadow = obj.receiveShadow = true;
  parent.add(obj);
  return obj;
}

function box(parent, mat, x, y, z, w, d, h) {
  return mesh(parent, new T.BoxGeometry(w, d, h), mat, x, y, z);
}

function cylinder(parent, mat, x, y, z, r, h, axis = 'y', sides = 32) {
  const part = mesh(parent, new T.CylinderGeometry(r, r, h, sides), mat, x, y, z);
  if (axis === 'x') part.rotation.z = PI / 2;
  if (axis === 'z') part.rotation.x = PI / 2;
  return part;
}

export function assembly(parent, buffer) {
  const length = new DataView(buffer).getUint32(0, true);
  const parts = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 4, length)));
  let offset = 4 + length;
  const covers = new T.Group();
  parent.add(covers);
  for (const { name, episode, vertices } of parts) {
    const xyz = Float32Array.from(new Int16Array(buffer, offset, vertices * 3), (v) => v / 100);
    offset += vertices * 6;
    const geom = new T.BufferGeometry();
    geom.setAttribute('position', new T.BufferAttribute(xyz, 3));
    geom.computeVertexNormals();
    const outer = episode >= 10 || name === 'Trunk';
    const mat =
      {
        Base: frame,
        Pack: black,
        Grille: graphite,
        Windshield: smoked,
        Roof: gold,
        Trunk: graphite,
        'Compass cap': graphite,
        Connector: amber,
        'Logic tray': frame,
        'Battery tray': amber,
        Switch: black,
        Sonar: graphite,
      }[name] || (outer ? gold : frame);
    mesh(outer ? covers : parent, geom, mat).name = name;
  }
  // Illustrative inserts for off-the-shelf items absent from the print set.
  for (const s of [-1, 1]) {
    cylinder(parent, silver, 116, 13 * s, 22.5, 8, 12, 'x');
    cylinder(parent, black, 122.1, 13 * s, 22.5, 6.9, 0.5, 'x');
    cylinder(parent, frame, 122.45, 13 * s, 22.5, 5.4, 0.25, 'x');
    for (const x of [-19, 19]) {
      cylinder(covers, graphite, x, 42.5 * s, 91.45, 2.65, 0.95, 'z');
      cylinder(covers, silver, x, 42.5 * s, 91.95, 1, 0.16, 'z', 6);
    }
    for (const x of [-33.53, 33.53, -112.4, 109.98]) {
      for (const z of Math.abs(x) < 50 ? [51.6, 75] : [28]) {
        cylinder(covers, graphite, x, s * 50.25, z, 2.6, 0.8);
        cylinder(covers, silver, x, s * 50.7, z, 1, 0.2, 'y', 6);
      }
    }
    for (const end of [-1, 1]) {
      box(parent, amber, 76 * end, 36 * s, 13, 48, 17, 19);
      cylinder(parent, silver, 60.4 * end, 46 * s, 15.15, 3, 18);
      cylinder(parent, black, 60.4 * end, 21 * s, 15.15, 11, 1.6);
      cylinder(parent, silver, 101 * end, 36 * s, 13, 8, 19, 'x');
    }
  }
  box(parent, blue, 0, 8, 58, 53, 68, 1.6);
  box(parent, silver, 14, 39, 65, 12, 16, 11);
  box(parent, graphite, -6, -2, 61, 8, 31, 5);
  box(parent, blue, 0, -2, 71, 52, 55, 1.6);
  for (const x of [-21, 21]) {
    box(parent, graphite, x, 2, 65, 3, 45, 12);
    box(parent, blue, x, -2, 77, 9, 34, 10);
    for (let i = -2; i <= 2; i++) cylinder(parent, silver, x, -2 + i * 6, 82, 1.9, 0.5, 'z');
  }
  for (const x of [-9, 9]) box(parent, black, x, -2, 74, 7, 20, 4);
  box(parent, led, 4, 20, 72, 3, 3, 1.5);
  box(parent, blue, -79, 0, 36, 43, 77, 1.6);
  box(parent, graphite, -79, 0, 39, 18, 45, 5);
  box(parent, black, 115, 0, 41, 1, 95, 14);
  return covers;
}

export function wheels(parent, cfg) {
  const profile = cfg.profile.map(([s, r]) => new T.Vector2(r * 1000, s * 1000));
  const rollerGeom = new T.LatheGeometry([new T.Vector2(0, -11), ...profile, new T.Vector2(0, 11)], 14);
  return cfg.hands.map((sign, i) => {
    const hub = new T.Group(),
      side = i % 2 ? -1 : 1;
    hub.position.set((i < 2 ? 1 : -1) * cfg.lx * 1000, side * cfg.ly * 1000, 0);
    parent.add(hub);
    cylinder(hub, graphite, 0, 0, 0, 20, 20);
    cylinder(hub, amber, 0, 10 * side, 0, 18, 2);
    cylinder(hub, black, 0, 11 * side, 0, 14, 1.5);
    cylinder(hub, silver, 0, 12 * side, 0, 5, 2, 'y', 6);
    cylinder(hub, graphite, 0, 13 * side, 0, 2.4, 1, 'y', 6);
    for (let j = 0; j < 5; j++) {
      const a = (j * PI * 2) / 5;
      cylinder(hub, silver, 10 * sin(a), 11.8 * side, 10 * cos(a), 1.3, 1.2, 'y', 8);
    }
    const rollers = [];
    for (let j = 0; j < cfg.count; j++) {
      const mount = new T.Group(),
        a = (j * 2 * PI) / cfg.count;
      mount.rotation.y = a;
      hub.add(mount);
      const spindle = new T.Group();
      mount.add(spindle);
      spindle.position.z = -cfg.rho * 1000;
      spindle.rotation.z = (-sign * PI) / 4;
      const roller = mesh(spindle, rollerGeom, rubber);
      rollers.push(roller);
      cylinder(spindle, silver, 0, 0, 0, 1.25, 25);
      box(mount, graphite, 8.6 * sign, 8.6, -21, 3.8, 3, 8);
      box(mount, graphite, -8.6 * sign, -8.6, -21, 3.8, 3, 8);
    }
    return { hub, rollers, sign };
  });
}

function texture(size, draw) {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  draw(canvas.getContext('2d'), size);
  const map = new T.CanvasTexture(canvas);
  map.colorSpace = T.SRGBColorSpace;
  return map;
}

function environment(scene, cfg) {
  const grid = texture(1024, (ctx, n) => {
    ctx.fillStyle = '#6a747e';
    ctx.fillRect(0, 0, n, n);
    for (let i = 0; i <= 10; i++) {
      const p = (i * n) / 10;
      ctx.fillStyle = i % 5 ? '#747e88' : '#859099';
      ctx.fillRect(p - 1, 0, 2, n);
      ctx.fillRect(0, p - 1, n, 2);
      for (let j = 0; j <= 10; j++) {
        ctx.fillStyle = '#97a1a9';
        ctx.fillRect(p - 6, (j * n) / 10 - 1, 12, 2);
        ctx.fillRect(p - 1, (j * n) / 10 - 6, 2, 12);
      }
    }
  });
  grid.wrapS = grid.wrapT = T.RepeatWrapping;
  grid.repeat.set(16, 16);
  grid.anisotropy = 8;
  const floor = mesh(
    scene,
    new T.PlaneGeometry(8000, 8000),
    new T.MeshStandardMaterial({ map: grid, roughness: 1 }),
  );
  floor.castShadow = false;
  const white = paint(0xd8dcdb);
  const barriers = cfg.blocks.map((b, i) => {
    const [x, y, w, d, h] = b.map((v) => 1000 * v);
    const block = new T.Group();
    scene.add(block);
    box(block, graphite, x, y, h * 0.5, w, d, h);
    box(block, i < 4 ? frame : gold, x, y, h - 5, w + 1, d + 1, 10);
    if (i < 4) {
      for (let j = -4; j <= 4; j++)
        box(
          block,
          white,
          x + (w > d ? j * 260 : 0),
          y + (w > d ? 0 : j * 220),
          h + 1,
          w > d ? 80 : 16,
          w > d ? 16 : 80,
          2,
        );
    } else {
      box(block, amber, x, y, h * 0.68, w + 1, d + 1, 16);
      box(block, frame, x, y, h + 1, w - 24, d - 24, 2);
    }
    const bounds = new T.Box3().setFromObject(block).expandByScalar(28);
    for (const part of block.children) part.material = part.material.clone();
    return { block, bounds };
  });
  scene.background = new T.Color(0x78848d);
  scene.fog = new T.FogExp2(0x87939d, 0.00032);
  scene.add(new T.HemisphereLight(0xf6faff, 0xc8d0df, 1.68));
  const sun = new T.DirectionalLight(0xfff1d4, 2.3);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, {
    left: -1600,
    right: 1600,
    top: 1600,
    bottom: -1600,
    near: 10,
    far: 6000,
  });
  sun.shadow.normalBias = 0.35;
  sun.shadow.bias = -0.00008;
  sun.position.set(-950, -1300, 2700);
  scene.add(sun);
  const fill = new T.DirectionalLight(0xd1eaff, 1.25);
  fill.position.set(500, 800, 450);
  scene.add(fill);
  return barriers;
}

export function createView(canvas, cfg, buffer) {
  const scene = new T.Scene(),
    camera = new T.PerspectiveCamera(36, 1, 3, 12000);
  const renderer = new T.WebGLRenderer({ canvas, antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.75));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  const barriers = environment(scene, cfg);
  const bot = new T.Group(),
    cad = new T.Group();
  scene.add(bot);
  bot.add(cad);
  cad.position.z = -15.15;
  const covers = assembly(cad, buffer),
    drive = wheels(bot, cfg);
  const shade = texture(256, (c, n) => {
    const gradient = c.createRadialGradient(n / 2, n / 2, 20, n / 2, n / 2, n / 2);
    gradient.addColorStop(0, '#000c');
    gradient.addColorStop(0.6, '#0007');
    gradient.addColorStop(1, '#0000');
    c.fillStyle = gradient;
    c.fillRect(0, 0, n, n);
  });
  const shadow = mesh(
    scene,
    new T.PlaneGeometry(395, 265),
    new T.MeshBasicMaterial({ map: shade, transparent: true, depthWrite: false }),
  );
  shadow.castShadow = false;
  const cone = new T.BufferGeometry();
  cone.setAttribute('position', new T.Float32BufferAttribute([0, 0, 0, 1, 0.132, 0, 1, -0.132, 0], 3));
  const beam = mesh(
    bot,
    cone,
    new T.MeshBasicMaterial({ color: 0x56fff0, transparent: true, opacity: 0.38, side: T.DoubleSide }),
    122,
    0,
    7.35,
  );
  beam.visible = beam.castShadow = false;
  camera.up.set(0, 0, 1);
  const controls = new OrbitControls(camera, canvas);
  controls.minDistance = 200;
  controls.maxDistance = 6000;
  controls.maxPolarAngle = 1.53;
  controls.enablePan = false;
  controls.enableDamping = true;
  let mode = 'follow',
    azimuth = 0;
  function resize() {
    const { width, height } = canvas.getBoundingClientRect();
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    renderer.setSize(width, height, false);
  }
  new ResizeObserver(resize).observe(canvas);
  resize();
  function setCamera(name) {
    mode = name;
    const factor = Math.max(1, 1.32 / camera.aspect);
    controls.target.copy(name === 'arena' ? vec(0, 0, 0) : bot.position.clone().add(vec(0, 0, 24)));
    const offset =
      name === 'arena'
        ? vec(0, -1750, 3320).multiplyScalar(factor)
        : name === 'top'
          ? vec(0, -0.1, 670).multiplyScalar(factor)
          : vec(312, -360, 215)
              .multiplyScalar(Math.max(1, 1.17 / camera.aspect))
              .applyAxisAngle(vec(0, 0, 1), azimuth);
    camera.position.copy(controls.target).add(offset);
    controls.update();
  }
  setCamera('follow');
  function update(s) {
    const [x, y, z, w, qx, qy, qz] = s.pose;
    bot.position.set(x * 1000, y * 1000, z * 1000);
    bot.quaternion.set(qx, qy, qz, w);
    shadow.position.set(x * 1000, y * 1000, 0.4);
    shadow.rotation.z = (s.yaw_deg * PI) / 180;
    beam.scale.setScalar((s.range_m ?? 0) * 1000);
    drive.forEach(({ hub, rollers, sign }, i) => {
      hub.rotation.y = s.hubs[i];
      rollers.forEach((roller, j) => (roller.rotation.y = sign * s.rollers[i][j]));
    });
    if (mode !== 'arena') {
      const offset = camera.position.clone().sub(controls.target);
      if (mode === 'follow') offset.applyAxisAngle(vec(0, 0, 1), shadow.rotation.z - azimuth);
      controls.target.copy(bot.position).add(vec(0, 0, 24));
      camera.position.copy(controls.target).add(offset);
    }
    azimuth = shadow.rotation.z;
  }
  // Fade only obstacles between the lens and the vehicle. They remain solid in MuJoCo.
  const sight = new T.Ray(),
    hit = vec();
  function render() {
    controls.update();
    scene.fog.density = Math.min(0.00026, 0.16 / camera.position.distanceTo(controls.target));
    sight.origin.copy(camera.position);
    sight.direction.subVectors(bot.position, camera.position).normalize();
    const dist = camera.position.distanceTo(bot.position);
    for (const { block, bounds } of barriers) {
      const fade = !!sight.intersectBox(bounds, hit) && hit.distanceTo(camera.position) < dist;
      if (block.userData.faded === fade) continue;
      block.userData.faded = fade;
      for (const { material } of block.children) {
        material.transparent = fade;
        material.opacity = fade ? 0.11 : 1;
        material.depthWrite = !fade;
        material.needsUpdate = true;
      }
    }
    renderer.render(scene, camera);
    requestAnimationFrame(render);
  }
  render();
  return {
    update,
    setCamera,
    zoom: (k) => camera.position.lerp(controls.target, k),
    cutaway: (on) => (covers.visible = !on),
    sonar: (on) => (beam.visible = on),
  };
}
