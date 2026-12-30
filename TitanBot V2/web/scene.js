import { saddleView } from '/saddle.js';
import { servoView } from '/servo.js';
import * as T from 'three';
import { OrbitControls } from '/OrbitControls.js';
import { RoomEnvironment } from '/RoomEnvironment.js';
const vec = (...v) => new T.Vector3(...v),
  rad = Math.PI / 180;
const looks = {
  photo: ['TitanBot V2', 'CAD render · Open image for full resolution'],
  assembly: ['Rolling chassis', '264 mm frame · 60 mm Mecanum wheels'],
  board: [
    'Power and control',
    'Tool deck removed · ESP32-S3, drive and permit boards · Terminal routes',
  ],
  exploded: ['Stack and service access', 'Control carrier, cooling cassette and tool bridge'],
  arena: ['Motion test', '2.5 × 2.0 m · Position in the simulated arena'],
  camera: ['Pan camera', 'Synthetic view · 75° vertical field'],
  saddle: ['Motor mount · AD', 'Grade preview only · Use the AD rail for the simulated example · Drag to orbit'],
  rear: ['Rear switch carrier', 'Four M3×8 screws · Integrated rear posts · Drag to inspect both decks'],
  gripper: ['Gripper detail', 'Mirrored jaws · 2 mm support ledges'],
  wheel: ['Front right wheel', 'Orbit the wheel to inspect roller seats and the hubcap'],
  bay: ['Y · 3S battery bay', 'Factory pack envelope · 58 × 70 × 22.5 mm · Unbuilt'],
  gate: ['TB-U01 · Servo control', '25.4 × 62.23 mm · Four layers · Proposed B08 replacement · Unbuilt'],
  sensor: ['Temperature board', 'Orbit to inspect the populated face and ground plane'],
  meter: ['Power monitor', 'Selected supply · board and direct connections'],
  screw: ['M3 × 0.5', '8 mm shank · 60° flank profile · 2.5 mm socket'],
};
export async function setup() {
  const canvas = document.querySelector('#scene'),
    scene = new T.Scene();
  const [cfg, baseMesh, springMesh, registeredMesh, rollingMesh, seriesMesh, gaugesMesh, plugMesh, returnMesh, rearMesh, jawMesh, saddleMesh] = await Promise.all([
    fetch('/world').then((r) => r.json()),
    fetch('/assembly.bin').then((r) => r.arrayBuffer()),
    fetch('/preload/spring.bin').then((r) => r.arrayBuffer()),
    fetch('/registered/integration.bin').then((r) => r.arrayBuffer()),
    fetch('/integrated/integration.bin').then((r) => r.arrayBuffer()),
    fetch('/series/series.bin').then(r=>r.arrayBuffer()),
    fetch('/series/space.bin').then(r=>r.arrayBuffer()),
    fetch('/series/plug.bin').then(r=>r.arrayBuffer()),
    fetch('/return.bin').then(r=>r.arrayBuffer()),
    fetch('/guard.bin').then(r=>r.arrayBuffer()),
    fetch('/jaw.bin').then(r=>r.arrayBuffer()),
    fetch('/ad/saddle.bin').then(r=>r.arrayBuffer()),
  ]);
  const renderer = new T.WebGLRenderer({ canvas, alpha: true, antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.8));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  const room = new RoomEnvironment(),
    gen = new T.PMREMGenerator(renderer);
  scene.environment = gen.fromScene(room, 0.04).texture;
  scene.environmentIntensity = 0.27;
  gen.dispose();
  room.dispose();
  const camera = new T.PerspectiveCamera(28, 1, 0.25, 10000);
  camera.up.set(0, 0, 1);
  const controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.enablePan = false;
  const light = new T.DirectionalLight(0xfff0dd, 1.82);
  light.position.set(240, -420, 680);
  light.castShadow = true;
  light.shadow.mapSize.set(2048, 2048);
  light.shadow.normalBias = 0.16;
  light.shadow.bias = -0.00009;
  const fill = new T.DirectionalLight(0xabcfff, 1.3);
  fill.position.set(-350, 50, 290);
  const edge = new T.DirectionalLight(0xfff4dc, 1.27);
  edge.position.set(-130, 220, 50);
  scene.add(light, fill, edge, new T.HemisphereLight(0xffffff, 0xa1b6dd, 0.5));
  const group = (parent, p) => {
    const g = new T.Group();
    parent.add(g);
    if (p) g.position.copy(p);
    return g;
  };
  const bot = group(scene),
    floor = group(scene),
    arena = group(scene),
    macro = group(scene),
    layers = {};
  const material = (color, metalness = 0.12, roughness = 0.55) =>
    new T.MeshStandardMaterial({ color, metalness, roughness });
  function mesh(p, g, m, x = 0, y = 0, z = 0) {
    const o = new T.Mesh(g, m);
    o.position.set(x, y, z);
    o.castShadow = o.receiveShadow = true;
    p.add(o);
    return o;
  }
  const box = (p, w, d, h, m, x, y, z) => mesh(p, new T.BoxGeometry(w, d, h), m, x, y, z);
  const post = (p, r, h, m, x, y, z) => {
    const part = mesh(p, new T.CylinderGeometry(r, r, h, 32), m, x, y, z);
    part.rotation.x = Math.PI / 2;
    return part;
  };
  const servoBoard = group(scene);
  const [uBoard,wBoard,xBoard,zBoard,aaBoard] = await Promise.all([false,true,'drain','loop','edge'].map(bleed =>
    servoView(servoBoard, mesh, material, finish, bleed)));
  aaBoard.visible=zBoard.visible=xBoard.visible=wBoard.visible=false;
  const originalServo = [];
  const mount = document.querySelector('#gateMount');
  const gateWire = document.querySelector('#gateWire');
  let underside = false;
  function onDeck() {
    return mode==='gate' && mount.getAttribute('aria-pressed')==='true';
  }
  mount.onclick = () => {
    mount.setAttribute('aria-pressed',String(!onDeck()));
    home();
  };
  gateWire.onchange = home;
  const flip = document.querySelector('#gateFlip');
  flip.onclick = () => {
    underside = !underside;
    flip.textContent = underside ? 'Components' : 'Underside';
    home();
  };
  const bay=group(scene), baySlide=group(bay), bayLatch=group(bay);
  const bayControls=document.querySelector('#bayLinks'), bayButton=document.querySelector('[data-view="bay"]');
  const cells=document.querySelector('#showCells'), travel=document.querySelector('#bayPosition');
  const gauges=group(baySlide), sourceParts=[], returnParts=[];
  let closedCase;
  cells.onclick=()=>{
    cells.setAttribute('aria-pressed',String(cells.getAttribute('aria-pressed')!=='true'));
    home();
  };
  travel.oninput=()=>{
    const y=-Number(travel.value);
    const delta=y-baySlide.position.y;
    controls.target.y+=delta;
    camera.position.y+=delta;
    baySlide.position.y=y;
    bayLatch.visible=!Number(travel.value);
    document.querySelector('#bayTravel').value=travel.value+' mm';
    invalidate=true;
  };
  const swap = [];
  const originalPads=[],jawParts=[],rearLoose=[];
  const saddle=saddleView(scene,bot,()=>{invalidate=true;});
  const panelGroup=group(bot);
  const gravityTest=await fetch('/ae-gravity.json').then(r=>r.json());
  let remoteSensor, sample;
  const parts = [baseMesh, springMesh, registeredMesh, rollingMesh, seriesMesh, gaugesMesh, plugMesh, returnMesh, rearMesh, jawMesh, saddleMesh].flatMap((file, version) => {
    const length = new DataView(file).getUint32(0, true);
    return JSON.parse(new TextDecoder().decode(new Uint8Array(file, 4, length)))
      .map(row => ({...row, version, file, length}));
  });
  const geo = new Map(),
    mats = new Map(),
    pivots = {
      camera: [106, 0, 104.7],
      fan: [-84, 15.75, 72],
      left: [116, 22, 79],
      right: [116, -22, 79],
    };
  const wheels = ['FL', 'FR', 'RL', 'RR'];
  wheels.forEach((w, i) => (pivots[w] = [i < 2 ? 60.4 : -60.4, i % 2 ? -62 : 62, 15.15]));
  const fasteners = [],
    rollers = [],
    shafts = [],
    pins = [],
    pack = [];
  // Project fine machining marks in part coordinates to avoid UV seams on the STEP tessellation.
  function finish(m, brushed) {
    m.onBeforeCompile = (shader) => {
      shader.vertexShader =
        'varying vec3 partP;\n' +
        shader.vertexShader.replace(
          '#include <begin_vertex>',
          '#include <begin_vertex>\n partP = position;',
        );
      shader.fragmentShader =
        'varying vec3 partP;\n' +
        shader.fragmentShader.replace(
          '#include <roughnessmap_fragment>',
          '#include <roughnessmap_fragment>\n' +
            'float f = fract(sin(dot(floor(partP * vec3(' +
            (brushed ? '0.16,9.0,8.0' : '4.0,4.0,4.0') +
            ')),vec3(127.1,311.7,45.7)))*453.3);\n' +
            'roughnessFactor += (f-0.5)*0.13; diffuseColor.rgb *= 0.95 + f*0.08;',
        );
    };
    m.customProgramCacheKey = () => (brushed ? 'grain' : 'rubber');
    return m;
  }

  for (const {
    name,
    color,
    pos,
    rot,
    layer,
    span: [offset, n], version, file, length,
  } of parts) {
    // AE01 replaces both rear pillars and carries their four screws.
    if (!version && /^(M3x8 (3|4|7|8)|Pillar40 (2|4))$/.test(name)) continue;
    const pivot = vec(...(pivots[layer] || [0, 0, 0]));
    if (!layers[layer]) layers[layer] = group(bot, pivot);
    const address = version + '/' + offset;
    if (!geo.has(address)) {
      const g = new T.BufferGeometry();
      g.setAttribute(
        'position',
        new T.BufferAttribute(new Float32Array(file, length + 4 + offset, 3 * n), 3),
      );
      g.computeVertexNormals();
      geo.set(address, g);
    }
    if (!mats.has(color)) {
      const metal = ['#354654','#bac2cb', '#748493', '#d6a34a', '#475568', '#b2b8be', '#c18a33'].includes(color);
      mats.set(
        color,
        finish(
          material(color, metal ? 0.62 : 0.13, metal ? 0.42 : color === '#19232e' ? 0.84 : 0.46),
          metal,
        ),
      );
    }
    let finishMaterial = mats.get(color);
    if (wheels.includes(layer)) {
      const isRoller = name.startsWith('Roller ');
      const molded = /^(Hub |Rim |Inboard web |Outboard web |Wheel boss )/.test(name);
      if (name.startsWith('Spider ')) {
        const g = geo.get(address);
        if (!g.hasAttribute('color')) {
          const pos = g.getAttribute('position');
          const paint = new T.BufferAttribute(new Float32Array(pos.count * 3), 3);
          const white = new T.Color(0xf5f4ef), graphite = new T.Color(0x323843);
          for (let i = 0; i < pos.count; i += 3) {
            const floor = [i, i + 1, i + 2].every(j => Math.abs(pos.getZ(j) - 10.4) < 0.0001);
            const c = floor ? graphite : white;
            for (let j = i; j < i + 3; ++j) paint.setXYZ(j, c.r, c.g, c.b);
          }
          g.setAttribute('color', paint);
        }
        if (!mats.has('hubcap')) {
          const cap = finish(material(0xffffff, 0.08, 0.23), false);
          cap.vertexColors = true;
          mats.set('hubcap', cap);
        }
        finishMaterial = mats.get('hubcap');
      }
      if (isRoller || molded) {
        const kind = isRoller ? 'roller' : 'mold';
        if (!mats.has(kind))
          mats.set(kind, finish(material(isRoller ? 0x242427 : 0x1c1b20, 0.04, isRoller ? 0.59 : 0.24), false));
        finishMaterial = mats.get(kind);
      }
    }
    const part = mesh(version===8?panelGroup:layers[layer], geo.get(address), finishMaterial);
    if(version===8 && /^(AE06|AC04|AC05) /.test(name)) rearLoose.push(part);
    if (version===9 || !version && ['left','right'].includes(layer) &&
        /^(Finger |Support shoe |Horn |M2x5 )/.test(name)) jawParts.push([part,version===9]);
    if(version===7 || /^(Permit PCB |Permit loom |Permit lead |Permit R|Permit C1 |AHCT00 )/.test(name))
      returnParts.push([part,version===7]);
    const yPart=version===4 || version===6;
    const slider=/^Y(11|13|14|16|22) /.test(name) || name.startsWith('XF ');
    if(yPart || /^(Pack 2S |Slide guide |End cushion |Foam |Sled |Keel )/.test(name)) sourceParts.push([part,yPart]);
    if(version===5) {
      gauges.add(part);
      part.position.fromArray(pos);
      continue;
    }
    if(yPart || /^(Quick keeper |Detent pin |Retaining clip |End stop )/.test(name)){
      const copy=mesh(slider?baySlide:yPart||name.startsWith('End stop ')?bay:bayLatch,part.geometry,part.material);
      copy.position.fromArray(pos);
      copy.rotation.set(...rot.map(t=>t*rad),'ZYX');
      if(name.startsWith('Y22 '))closedCase=copy;
    }
    // Original (1), M (2), N (4), O (8). The base barrel is absent only on O.
    if (name.startsWith('PCA')) originalServo.push(part);
    if (name.startsWith('TMP102 ')) remoteSensor=part;
    if (name.startsWith('Driver bond ')) originalPads.push(part);
    if (version === 3) swap.push([part, 8]);
    else if (version === 2) swap.push([part, 4]);
    else if (version === 1) swap.push([part, name.startsWith('Axle cup ') ? 6 : 14]);
    else if (name.startsWith('Roller ')) swap.push([part, 7]);
    else if (/^(Axle drawbar |Axle lock|Axle sleeve )/.test(name)) swap.push([part, 1]);
    else if (/^(Hub |Rim |Wheel pin |Wheel screw |Inboard web |Outboard web |Wheel boss |INA226 )/.test(name)) swap.push([part, 3]);
    part.position.fromArray(pos).sub(pivot);
    part.rotation.set(...rot.map((t) => t * rad), 'ZYX');
    saddle.collect(part,name,version,layer,pos);
    if (name.startsWith('M3x8') && !macro.children.length) {
      const bolt = mesh(macro, part.geometry, part.material, 0, 0, -5.5);
      bolt.rotation.z = 0.3;
      macro.rotation.y = 1.02;
    }
    if (layer === 'fasteners') fasteners.push([part, pos[2]]);
    if (layer === 'latch') pins.push([part, pos]);
    if (slider || /^(Pack |Sled|Foam|End cushion)/.test(name)) pack.push([part, pos[1]]);
    if (wheels.includes(layer) && /^(TT shaft |Encoder \d|Axle (?:long )?drawbar |Axle spring |Axle cushion |Axle cup |Axle lock|Axle sleeve )/.test(name)) {
      shafts.push({ part, side: wheels.indexOf(layer), initial: part.quaternion.clone(),
        initialY: part.position.y, coupling: name.startsWith('Axle sleeve') });
    }
    if (/^(Roller |Core )/.test(name)) {
      const side = wheels.indexOf(layer),
        i = Number(name.split(' ')[2]) - 1;
      // Match the signed joint axis in MuJoCo, including the diagonal pair.
      const angle = (i * Math.PI * 2) / 9;
      const axis = vec(Math.cos(angle), [-1, 1, 1, -1][side], -Math.sin(angle)).normalize();
      rollers.push({ part, side, i, axis, initial: part.quaternion.clone() });
    }
  }
  // Pad and housing detail shares the V2 carrier's header pitch. Inspection
  // envelopes in the STEP file stay independent of the display artwork.
  const tin = material(0xcdd4d9, 0.85, 0.25),
    copper = material(0xf8b653, 0.69, 0.26),
    ink = material(0x121922),
    blue = material(0x255b94);
  for (const y of [-27, -11.43, 11.43, 27])
    for (let j = 0; j < 22; j++) {
      const x = 2.54 * (j - 10.5);
      if (Math.abs(y) < 20) post(layers.control, 0.86, 0.07, copper, x, y, 74.29);
      post(layers.control, 0.49, 0.28, tin, x, y, 75.32);
    }
  for (const y of [-14, 14])
    for (const sign of [-1, 1])
      for (let i = 0; i < 8; i++)
        post(layers.power, 0.78, 0.06, tin, 65 + (i - 3.5) * 2.54, y + sign * 5.08, 48.6);
  for (let i = 0; i < 4; i++) box(layers.control, 4, 4, 0.7, ink, -4 + i * 7, 0, 74.6);
  for (const y of [-13, 13]) {
    const face = mesh(layers.control, new T.CircleGeometry(6.85, 48), ink, 143.79, y, 25);
    face.rotation.y = Math.PI / 2;
  }
  // Keyed reference artwork follows the nominal board placement.
  const white = material(0xe0edee),
    red = material(0xe6493b),
    gold = material(0xd99834, 0.6, 0.42);
  function silk(parent, s, x, y, z, width, height, vertical = false) {
    const c = document.createElement('canvas');
    c.width = 512;
    c.height = 128;
    const cg = c.getContext('2d');
    cg.fillStyle = '#f2f9ff';
    cg.font = 'bold 92px monospace';
    cg.textAlign = 'center';
    cg.textBaseline = 'middle';
    cg.fillText(s, 256, 64, 500);
    const tex = new T.CanvasTexture(c);
    tex.anisotropy = 4;
    const part = mesh(
      parent,
      new T.PlaneGeometry(width, height),
      new T.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false }),
      x,
      y,
      z,
    );
    if (vertical) part.rotation.x = Math.PI / 2;
    part.castShadow = false;
    return part;
  }
  for (const s of [-1,1]) {
    const mark=silk(panelGroup,s>0?'CUT':'MAIN',-222.13,s*20,84.4,11,2.65);
    mark.quaternion.setFromRotationMatrix(new T.Matrix4().makeBasis(vec(0,-1,0),vec(0,0,1),vec(-1,0,0)));
  }
  // Inspection markings sit in pack-local coordinates on the closed case.
  silk(closedCase,'TITAN  /  Y22',-11,11,22.53,24,5);
  silk(closedCase,'3S1P  10.8 V',-11,2,22.53,21,4);
  silk(closedCase,'PROTOTYPE',-11,-10,22.53,19,4);
  silk(gauges,'BMS  SPACE',-11,5,26.29,21,4.6);
  // Signal board over the local reservoirs, exposed in Electronics.
  silk(layers.power, 'PERMIT', 86.5, -18.9, 62.69, 14, 3.3);
  for(const z of [false,true]){
    const mark=silk(layers.power,z?'74AHCT132':'74AHCT00',86.5,0,67.56,13,3);
    mark.rotation.z=Math.PI/2;
    returnParts.push([mark,z]);
  }
  post(layers.power, 0.52, 0.13, white, 84.55, 8, 67.52);
  for (let pin = -3; pin <= 3; pin++) {
    for (const side of [-1, 1]) {
      const y = pin * 2.54;
      box(layers.power, 0.68, 0.54, 1.8, tin, 86.5 + 3.81 * side, y, 63.51);
      box(layers.power, 0.84, 0.54, 0.26, tin, 86.5 + 3.56 * side, y, 64.38);
    }
  }
  for (const [count, y] of [
    [6, 17.78],
    [4, -5.08],
  ]) {
    for (let pin = 0; pin < count; pin++) {
      box(layers.power, 1.05, 1.05, 0.24, gold, 77.61, y - pin * 2.54, 67.41);
    }
  }
  silk(layers.control, 'ESP32-S3', -18, 1, 77.69, 15, 4);
  silk(layers.control, '1U   ·   N16R8', -18, -4, 77.69, 14, 2);
  silk(layers.control, 'TITAN   /   V2', -11, -32, 61.75, 29, 3.7);
  silk(layers.control, 'CONTROL', -8, 32, 61.75, 20, 3.3);
  silk(layers.cooling, 'HM-10', -86, -27, 76.24, 13, 4);
  silk(layers.tools, 'T  /  02', 91, -31, 76.05, 24, 4);
  for (let s of [-1, 1]) {
    for (let i = 0; i < 14; i++)
      box(layers.control, 1.1, 1, 0.25, -1 === s ? gold : tin, -25.5 + i * 1.13, s * 9, 74.39);
    for (let i = 0; i < 9; i++)
      box(layers.control, 1.5, 0.88, 0.6, i % 3 ? ink : tin, -7 + i * 3.5, s * 7.35, 74.59);
    box(layers.control, 6, 0.8, 1, ink, 35.52, 6.7 * s, 75.8).rotation.z = Math.PI / 2;
    const rim = post(layers.power, 4.01, 0.12, ink, 83, s * 14, 58.94);
    for (let i = 0; i < 2; i++)
      box(layers.power, 6, 0.3, 0.18, tin, 83, 14 * s, 58.99).rotation.z = (i * Math.PI) / 2;
    for (let i = 0; i < 3; i++) {
      const ring = mesh(
        layers.control,
        new T.TorusGeometry(6.7 - i * 1.55, 0.2, 5, 48),
        tin,
        143.85,
        13 * s,
        25,
      );
      ring.rotation.y = Math.PI / 2;
    }
  }
  const lens = mesh(layers.camera, new T.CylinderGeometry(6.5, 6.5, 7, 48), ink, 10, 0, 32);
  lens.rotation.z = Math.PI / 2;
  const glass = mesh(
    layers.camera,
    new T.SphereGeometry(4.8, 32, 16),
    material(0x123f62, 0.42, 0.13),
    13.6,
    0,
    32,
  );
  glass.scale.x = 0.22;
  for (const y of [-10, 10])
    for (const z of [11, 41]) {
      const screw = mesh(layers.camera, new T.CylinderGeometry(1.36, 1.36, 1, 6), tin, 2.3, y, z);
      screw.rotation.z = Math.PI / 2;
    }
  for (let i = 0; i < 11; i++) {
    box(layers.camera, 1, 1, 1, tin, 2.25, 10, 16 + 1.85 * i);
    box(layers.camera, 1, 1, 1, tin, 2.25, -10, 16 + 1.85 * i);
  }
  const loom = group(bot);
  const toolLeads = group(loom);
  const harness = await fetch('/harness.json').then((r) => r.json());
  const panPaths = await fetch('/pan-paths.json').then((r) => r.json());
  const flex = [];
  let panFrame = -1;
  const trace = document.querySelector('#trace');
  const branch = document.querySelector('#branch');
  const conductor = document.querySelector('#conductor');
  let oldPullup;
  for (const block of harness.parts) {
    if (/^(CUT|MASTER) (switch|rocker)$/.test(block.name)) continue;
    const piece=box(loom, ...block.size, material(block.color, .28, .42), ...block.at);
    if (block.name.startsWith('XT30 ')) sourceParts.push([piece,false]);
    if (block.name==='OE 10k') oldPullup=piece;
  }
  for (const pin of Object.values(harness.terminals)) {
    if (pin.origin === 'bus') post(loom, 1.17, .14, copper, ...pin.point);
  }
  const routes = [];
  const traceMaterial = new T.MeshBasicMaterial({color:0x52f4d3, depthTest:false, depthWrite:false});
  const ends = new T.SphereGeometry(1.45, 14, 10);
  const tube = (parent,points,r,finish) => {
    const path = new T.CatmullRomCurve3(points.map((v) => vec(...v)));
    return mesh(parent,new T.TubeGeometry(path,Math.max(2,points.length*2),r,9,false),finish);
  };
  // R_OE.2 is a formed B31 lead. The harness has no separate wire number.
  const biasLead = group(servoBoard);
  const legacyLead = group(biasLead);
  const formed = group(biasLead);
  const bias = await fetch('/w-bias.json').then(r=>r.json());
  const [cx,cy,cz] = bias.center;
  const half=bias.length/2, radius=bias.diameter/2;
  // Axial MFR-12 body, 0.18 mm rounded ends as in B31.step.
  const profile=[new T.Vector2(0,-half)];
  for (const side of [-1,1]) {
    for (let i=0;i<=8;i++) {
      const a=Math.PI/2*(side<0 ? 1-i/8 : i/8);
      profile.push(new T.Vector2(radius-.18+.18*Math.cos(a),side*(half-.18+.18*Math.sin(a))));
    }
  }
  profile.push(new T.Vector2(0,half));
  mesh(formed,new T.LatheGeometry(profile,48),material(0x347ba4,.05,.42),cx,cy,cz);
  // 1, 0, 0, ×100, 1%. Band spacing and lacquer color are illustrative.
  for (const [dy,color] of [[-1.21,0x663621],[-.68,0x121313],[-.15,0x121313],[.38,0xb62022],[1.21,0x663621]])
    mesh(formed,new T.CylinderGeometry(radius+.002,radius+.002,.215,48,1,true),
      material(color,.04,.45),cx,cy+dy,cz);
  for (const path of bias.paths) {
    const curve=new T.CurvePath();
    for (let i=1;i<path.length;i++)
      curve.add(new T.LineCurve3(vec(...path[i-1]),vec(...path[i])));
    mesh(formed,new T.TubeGeometry(curve,192,bias.lead_mm/2,16,false),tin);
    const cap=mesh(formed,new T.CircleGeometry(bias.lead_mm/2,16),tin,...path.at(-1));
    cap.quaternion.setFromUnitVectors(vec(0,0,1),curve.getTangentAt(1));
  }
  tube(legacyLead, [[55.9,29.55,62],[55.9,30.2,62],[56.3,30.42,61.86],
    [56.96,29.87,61.42],[57.065,29.21,60.43],harness.terminals['R_OE.2'].point], .225,tin);
  tube(legacyLead, [[55.9,25.45,62],[55.87,24.92,62],[55.37,24.9,62.2],
    [55,25.33,62.65],harness.terminals['R_OE.1'].point], .225,tin);
  gateWire.add(new Option('All deck leads',''));
  gateWire.add(new Option('B31 · PWM_OE · J2.1','B31'));
  for(const wire of harness.wires) {
    const key = [wire.start,wire.end].find(key => /^(PCA\.|CH[012]\.|R_OE\.)/.test(key));
    if(!key)continue;
    const net = /^CH[012]\.1$/.test(key) ? 'VOUT' : wire.net;
    gateWire.add(new Option(wire.name+' · '+net+' · '+key,wire.name));
  }
  const [kit,pairedKit,art,pairedArt]=await Promise.all(
    ['/p-kit.json','/q-kit.json','/p-art.json','/q-art.json'].map(url=>fetch(url).then(r=>r.json())));
  // Place the board in the same mm frame as the installed STEP. Use physical
  // holes through the core, with separate front and back KiCad layers.
  const detailPCB=group(scene);
  function pcbSurface(parent,layout,w,back) {
    const face=document.createElement('canvas');
    face.width=w*64;
    face.height=16*64;
    const ctx=face.getContext('2d');
    ctx.scale(64,64);
    ctx.fillStyle='#0c483d';
    ctx.fillRect(0,0,w,16);
    if(back){
      ctx.fillStyle='#226957';
      for(const path of layout.ground){
        ctx.beginPath();
        for(const [x,y] of path)ctx.lineTo(x,y);
        ctx.closePath();
        ctx.fill('evenodd');
      }
    }
    ctx.lineCap='round';
    ctx.strokeStyle='#37836a';
    for(const [x,y,u,v,width,layer] of layout.tracks)if((layer==='B.Cu')===back){
      ctx.lineWidth=width;
      ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(u,v);ctx.stroke();
    }
    if(!back){
      ctx.font='bold 1.01px Arial';
      ctx.textAlign='center';
      ctx.textBaseline='middle';
      ctx.fillStyle='#f7f4d8';
      for(const [x,y,label] of layout.labels)ctx.fillText(label,x,y);
    }
    const outline=new T.Shape();
    outline.moveTo(0,0);outline.lineTo(w,0);outline.lineTo(w,16);outline.lineTo(0,16);outline.closePath();
    for(const [x,y,drill,od,eyelet] of layout.holes){
      ctx.fillStyle=eyelet?'#d0a052':'#4f9a79';
      ctx.beginPath();ctx.arc(x,y,od/2,0,Math.PI*2);ctx.fill();
      ctx.globalCompositeOperation='destination-out';
      ctx.beginPath();ctx.arc(x,y,drill/2,0,Math.PI*2);ctx.fill();
      ctx.globalCompositeOperation='source-over';
      const hole=new T.Path();
      hole.absarc(x,16-y,drill/2,0,Math.PI*2,true);
      outline.holes.push(hole);
    }
    const map=new T.CanvasTexture(face);
    map.colorSpace=T.SRGBColorSpace;
    map.anisotropy=Math.min(renderer.capabilities.getMaxAnisotropy(),8);
    const mask=new T.MeshStandardMaterial({map,roughness:.34,metalness:.22,alphaTest:.5,side:T.DoubleSide,
      polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-1});
    mesh(parent,new T.PlaneGeometry(w,16),mask,84+w/2,0,back?47.397:49.003);
    if(!back)mesh(parent,new T.ExtrudeGeometry(outline,{depth:1.6,bevelEnabled:false,curveSegments:12}),
      material('#13392d',.06,.65),84,-8,47.4);
  }
  const marking=document.createElement('canvas');
  marking.width=512; marking.height=384;
  const markingContext=marking.getContext('2d');
  markingContext.font='bold 114px monospace';
  markingContext.textAlign='center';markingContext.fillStyle='#b7b7b1';
  markingContext.fillText('ADS',256,154);markingContext.fillText('7828E',256,282);
  const legend=new T.CanvasTexture(marking);
  legend.colorSpace=T.SRGBColorSpace;
  const packageLabel=new T.MeshStandardMaterial({map:legend,transparent:true,roughness:.7,depthWrite:false});
  function sensorBoard(assembly,layout) {
    const mounted=group(layers.power),board=group(mounted);
    for(const item of assembly.parts){
      const [w,d,h]=item.size;
      const [x,y,z]=item.at;
      const localBoard=/^(Bead-|Bond-|Q02-)/.test(item.name)?mounted:board;
      const paint=material(item.color,item.kind==='pad' ? .75 : .12,.38);
      if(item.name==='Q01'||item.name==='P01'){
        pcbSurface(board,layout,w,false);
        pcbSurface(board,layout,w,true);
      }else if(item.kind==='lead'){
        const section=new T.Shape(item.profile.map(p=>new T.Vector2(...p)));
        const leg=mesh(board,new T.ExtrudeGeometry(section,{depth:d,bevelEnabled:false}),tin,x,y+d/2,z);
        leg.rotation.x=Math.PI/2;
        const side=item.profile[0][0]>0?-1:1;
        box(board,1.5,.45,.024,tin,x+.175*side,y,49.012);
      }else if(item.hole){
        mesh(board,new T.RingGeometry(item.hole/2,w/2,48),paint,x,y,z+h/2);
        const bore=mesh(board,new T.CylinderGeometry(item.hole/2,item.hole/2,1.634,32,1,true),paint,x,y,48.217);
        bore.material.side=T.DoubleSide;
        bore.rotation.x=Math.PI/2;
      }else if(item.kind==='bead'){
        const bead=post(mounted,d/2,w,paint,x,y,z);
        bead.rotation.set(0,0,Math.PI/2);
      }else if(item.kind==='pad')post(board,w/2,h,paint,x,y,z);
      else {
        box(localBoard,w,d,h,paint,x,y,z);
        if(item.name==='U1'||item.name==='U2'){
          const code=mesh(board,new T.PlaneGeometry(3.38,2.54),packageLabel,x,y,z+h/2+.014);
          code.castShadow=false;
        }
        if(/^[CR]\d+$/.test(item.name)){
          for(const side of [-1,1]){
            const wide=w>d;
            box(board,wide ? .19:w+.01,wide?d+.01:.19,h+.01,tin,
              x+(wide?side*(w-.19)/2:0),y+(wide?0:side*(d-.19)/2),z);
          }
        }
      }
    }
    const isolated=board.clone();
    detailPCB.add(isolated);
    mounted.visible=isolated.visible=false;
    return {mounted,isolated};
  }
  const localBoard=sensorBoard(kit,art),pairedBoard=sensorBoard(pairedKit,pairedArt);
  const localGroup=new Option('P · Temperature leads','local');
  const backupGroup=new Option('Q · Backup probes','backup');
  const sourceKit=await fetch('/y-leads.json').then(r=>r.json());
  const returnKit=await fetch('/z-leads.json').then(r=>r.json());
  const changedLeads=new Set(returnKit.wires.map(w=>w.name));
  const returnOptions=returnKit.wires.map(w=>new Option(w.name+' · '+w.net+' · '+w.end,w.name));
  const substituted=new Set(sourceKit.wires.map(w=>w.name));
  function enabled(w) {
    if(changedLeads.has(w.name))return returnKit.wires.includes(w)===(['loop','edge'].includes(sample?.rail));
    if(substituted.has(w.name))return sourceKit.wires.includes(w)===(['series','loop','edge'].includes(sample?.rail));
    if(w.group==='backup')return ['paired','response','recovery','verified','bleed','drain','series','loop','edge'].includes(sample?.rail);
    if(w.group==='local')return ['thermal','paired','response','recovery','verified','bleed','drain','series','loop','edge'].includes(sample?.rail);
    return true;
  }
  let oldFeed, newFeed;
  for (const w of [...harness.wires,...sourceKit.wires,...returnKit.wires,...kit.wires,...pairedKit.wires.filter(w=>w.group==='backup')]) {
    const parent = group(['camera','tools'].includes(w.group) ? toolLeads : loom);
    const p = w.points;
    if(returnKit.wires.includes(w) && w.name==='W087'){
      // CUT.V33 is the old fixture ID. Z sends LOOP here, never supply V33.
      w.start='CUT.LOOP';
      w.group='inhibit';
    }
    if(sourceKit.wires.includes(w)){
      const move=w.start.startsWith('BAT.');
      const limit=move ? p : p.slice(0,65);
      // Section the stationary leads at the first bend.
      const owner=move?baySlide:bay;
      tube(owner,limit.slice(1,move?-1:undefined),w.width,material(w.color,.015,.52));
      tube(owner,limit.slice(0,2),w.core,tin);
      if(move)tube(owner,limit.slice(-2),w.core,tin);
    }
    if (w.individual) {
      tube(parent,p.slice(0,2),w.core,tin);
      tube(parent,p.slice(-2),w.core,tin);
    }
    tube(parent,w.individual?p.slice(1,-1):p,w.width,material(w.color,.02,.44));
    saddle.wire(parent,w);
    if(w.name==='W069') {
      oldFeed=group(parent);
      oldFeed.add(...parent.children.filter(item=>item!==oldFeed));
      newFeed=group(parent);
      const j=bias.strip_index;
      const exposed=new T.CurvePath();
      bias.strip_path.slice(1).forEach((pt,i)=>
        exposed.add(new T.LineCurve3(vec(...bias.strip_path[i]),vec(...pt))));
      mesh(newFeed,new T.TubeGeometry(exposed,96,w.core,12,false),tin);
      tube(newFeed,p.slice(-2),w.core,tin);
      const insulation=material(w.color,.02,.44);
      tube(newFeed,p.slice(j,-1),w.width,insulation);
      const end=mesh(newFeed,new T.RingGeometry(w.core,w.width,16),insulation,...p[j]);
      end.quaternion.setFromUnitVectors(vec(0,0,1),vec(...p[j]).sub(vec(...p[j+1])).normalize());
      newFeed.visible=false;
    }
    const overlay = group(loom);
    tube(overlay,p,Math.max(.73,w.width),traceMaterial).renderOrder = 11;
    for (const pt of [p[0],p.at(-1)]) mesh(overlay,ends,traceMaterial,...pt).renderOrder = 12;
    overlay.visible = false;
    overlay.children.forEach(o=>o.castShadow=o.receiveShadow=false);
    const mm = p.slice(1).reduce((sum,b,i)=>sum+vec(...b).distanceTo(vec(...p[i])),0);
    routes.push({w,parent,overlay,mm});
    if (w.panAnchor) flex.push({w,parent,overlay});
  }
  for(const [key,label] of Object.entries({'':'All circuits',pack:'Battery & cutoff',logic5:'5 V logic',
      traction:'3.3 V drive',servo5:'5 V servos',inhibit:'Interlock',drive:'Bridge inputs',
      motors:'Motor leads',tools:'Servo leads',encoder:'Encoders',logic:'Logic & sensors',range:'Sonar',
      cooling:'Blower',camera:'Camera',radio:'Radio'})) branch.add(new Option(label,key));
  branch.add(localGroup);
  branch.add(backupGroup);
  // Interpolate the same constant-length paths checked by cable_motion.py.
  // Replace only the two moving leads when the pan command changes.
  function panLeads(angle) {
    const frame = Math.min(48,Math.max(0,(angle+36)/1.5));
    if (frame === panFrame) return;
    panFrame = frame;
    const i = Math.min(47,Math.floor(frame)), f = frame-i;
    function update(obj,points,r) {
      const path = new T.CatmullRomCurve3(points.map(p => vec(...p)));
      obj.geometry.dispose();
      obj.geometry = new T.TubeGeometry(path,Math.max(2,points.length*2),r,9,false);
    }
    flex.forEach(({w,parent,overlay},k) => {
      const points = panPaths[i][k].map((p,j) => p.map((v,m) =>
        v+(panPaths[i+1][k][j][m]-v)*f)).concat(w.points.slice(w.panAnchor+1));
      update(parent.children[0],points.slice(0,2),w.core);
      update(parent.children[2],points.slice(1,-1),w.width);
      update(overlay.children[0],points,Math.max(.73,w.width));
      overlay.children[1].position.set(...points[0]);
    });
  }
  function listWires() {
    conductor.replaceChildren(new Option('All conductors',''));
    for (const {w} of routes) if (enabled(w) && (!branch.value || w.group === branch.value))
      conductor.add(new Option(w.name+'   '+w.start+' → '+w.end,w.name));
  }
  listWires();
  function inspectWire() {
    invalidate = true;
    const selected = onDeck() && routes.find(r=>enabled(r.w) && r.w.name===gateWire.value);
    biasLead.visible=onDeck() ? ['', 'B31', 'W069'].includes(gateWire.value) : ['verified','bleed','drain','series','loop','edge'].includes(sample?.rail) && mode!=='gate' && loom.visible;
    const filter = mode === 'board' && (conductor.value || branch.value);
    let caption = '';
    const board = mode === 'board' || mode === 'meter' || onDeck();
    const requested = routes.filter(({w}) => enabled(w) && (conductor.value ? w.name === conductor.value : w.group === branch.value));
    const probes = requested.some(({w}) => enabled(w) && ['local','backup'].includes(w.group));
    const paired=['paired','response','recovery','verified','bleed','drain','series','loop','edge'].includes(sample?.rail);
    trace.querySelector('#wire-list').href = probes ? (paired?'/paired-leads.csv':'/thermal-leads.csv') : '/circuit.csv';
    trace.querySelector('#wire-step').href = probes ? (paired?'/Q01-sensors.step':'/P01-sensors.step') : '/Harness-K.step';
    trace.querySelector('#wire-bom').href = probes ? (paired?'/paired-bom.csv':'/thermal-bom.csv') : '/harness-changes.csv';
    if(['series','loop','edge'].includes(sample?.rail) && requested.some(({w})=>substituted.has(w.name))){
      trace.querySelector('#wire-list').href='/series/leads.csv';
      trace.querySelector('#wire-step').href='/series/Leads.step';
      trace.querySelector('#wire-bom').href='/series/kit.csv';
    }
    if(['loop','edge'].includes(sample?.rail) && requested.some(({w})=>changedLeads.has(w.name))){
      trace.querySelector('#wire-list').href='/z-leads.csv';
      trace.querySelector('#wire-step').href='/ReturnLeads.step';
      trace.querySelector('#wire-bom').href=sample.rail==='edge'?'/aa-kit.csv':'/z-kit.csv';
    }
    const rear = !board || mode === 'board' && requested.some(({w}) => ['cooling','radio'].includes(w.group) || w.start.startsWith('BLE.'));
    const tool = !board || selected?.w?.group==='tools' || mode === 'board' && requested.some(({w}) => ['camera','tools'].includes(w.group));
    for (const layer of [layers.cooling,layers.fan]) layer.visible = rear;
    for (const layer of [layers.tools,layers.camera,layers.left,layers.right,toolLeads]) layer.visible = tool;
    if (onDeck()) toolLeads.visible=true;
    for (const [bolt] of fasteners) {
      const {x,y}=bolt.position;
      if (x === -116 || x === -55) bolt.visible=rear;
      if ((x === 79 || x === 113) && Math.abs(y)===35) bolt.visible=tool;
    }
    for (const {w,parent,overlay,mm} of routes) {
      if(!enabled(w)){
        parent.visible=overlay.visible=false;
        continue;
      }
      if(onDeck()) {
        overlay.visible = gateWire.value === w.name;
        parent.visible = !gateWire.value || overlay.visible || (gateWire.value==='B31' && w.name==='W069');
        continue;
      }
      const on = conductor.value ? w.name === conductor.value : w.group === branch.value;
      const covered = ['cooling','radio'].includes(w.group) || w.start.startsWith('BLE.');
      parent.visible = mode === 'meter' ? [w.start,w.end].some(k => k.startsWith('INA.')) :
        (!filter || on) && (!covered || rear);
      overlay.visible = Boolean(filter && on);
      const net = ['verified','bleed','drain','series','loop','edge'].includes(sample?.rail) && [w.start,w.end].some(key=>/^CH[012]\.1$/.test(key)) ? 'VOUT' : w.net;
      if (conductor.value && on) caption = net+'  ·  '+(w.awg ? w.awg+' AWG' : 'factory coax')+'  ·  '+mm.toFixed(1)+' mm  ·  '+w.start+' → '+w.end;
    }
    if (selected) {
      const {w,mm}=selected;
      document.querySelector('#description').textContent =
        w.name+'   ·   '+w.start+' → '+w.end+'   ·   '+mm.toFixed(1)+' mm routed   ·   X-ray';
    } else if(onDeck() && gateWire.value==='B31') {
      document.querySelector('#description').textContent=['bleed','drain','series','loop','edge'].includes(sample.rail)
        ? 'B31   ·   10 kΩ pull-up   ·   W069 lap 1.30 mm → J2.1 foot 0.93 mm'
        : 'B31   ·   10 kΩ OE pull-up   ·   Formed lead to J2.1';
    }
    if (mode === 'board') {
      document.querySelector('#description').textContent = caption || (filter ? 'Selected circuit shown through the chassis' : 'Select a circuit to trace its terminals');
      document.querySelector('#hint').hidden = !!caption;
    }
  }
  branch.onchange = () => { listWires(); inspectWire(); };
  conductor.onchange = inspectWire;
  const payload = group(scene);
  const token = group(payload);
  const amber = material(0xf65726, 0.13, 0.31);
  box(token, 18, 1, 30, amber, 0, 0, 0);
  for (const z of [-10, 10]) box(token, 18.08, 1.005, 1.2, white, 0, 0, z);
  const support = box(payload, 22, 6, 2, tin, 166, 0, 80.95);
  const grid = new T.GridHelper(2900, 58, 0x5a7486, 0x394854);
  grid.rotation.x = Math.PI / 2;
  grid.position.z = 0.1;
  grid.material.opacity = 0.55;
  grid.material.transparent = true;
  arena.add(grid);
  box(arena, 2900, 2900, 4, material(0x24303c), 0, 0, -2);
  cfg.blocks.forEach(([x, y, w, d, h], i) => {
    box(arena, w * 1000, d * 1000, h * 1000 - 6, material(0x394653), x * 1000, y * 1000, h * 500 - 3);
    box(
      arena,
      w * 1000,
      d * 1000,
      6,
      i < 4 ? tin : material(0xf4a33f),
      x * 1000,
      y * 1000,
      h * 1000 - 3,
    );
  });
  post(floor, 198, 6, material(0x162330, 0.27, 0.66), 0, 0, -3.5);
  post(floor, 194, 2, material(0x355467, 0.58, 0.3), 0, 0, -7.4);
  const ticks = new T.InstancedMesh(new T.BoxGeometry(1.4, 9, 0.18), tin, 120),
    o = new T.Object3D();
  for (let i = 0; i < 120; i++) {
    const a = (i * Math.PI) / 60;
    o.position.set(189 * Math.sin(a), 189 * Math.cos(a), -0.4);
    o.rotation.z = -a;
    o.scale.y = i % 5 ? 0.49 : 1;
    o.updateMatrix();
    ticks.setMatrixAt(i, o.matrix);
  }
  floor.add(ticks);
  const shade = mesh(
    floor,
    new T.PlaneGeometry(410, 410),
    new T.ShadowMaterial({ opacity: 0.27 }),
    0,
    0,
    -0.22,
  );
  shade.castShadow = false;
  let mode = 'assembly',
    spread = 0;
  const byId=id=>document.getElementById(id);
  const rearTime=byId('rearTime'), rearReset=byId('rearReset'), rearDrop=byId('rearDrop');
  const loadChoice=byId('rearLoad');
  const loadRows=(await fetch('/ae-fea.csv').then(r=>r.text())).trim().split(/\r?\n/);
  const fields=loadRows.shift().split(',');
  const loads=loadRows.map(row=>Object.fromEntries(row.split(',').map((v,i)=>[fields[i],v])));
  function loadCaption(){
    const peak=rev=>Math.max(...loads.filter(row=>row.version===rev && row.case===loadChoice.value &&
      +row.pitch_mm===1.25).map(row=>+row.max_mm));
    return 'Static FEA · Peak deflection · AC '+peak('AC').toFixed(4)+' mm → AE '+
      peak('AE').toFixed(4)+' mm · Ideal screw restraints';
  }
  loadChoice.onchange=()=>showDrop(0);
  const benchTop=box(floor,204,142,6,material(0x253646,.18,.67),-216,0,-3);
  let released=false,releaseClock=null;
  function showDrop(ms){
    // First 200 ms depict supported withdrawal, after the screws and leads are off.
    const slide=Math.min(1,ms/200);
    const i=Math.min(gravityTest.free.length-1,Math.round(Math.max(ms-200,0)/2));
    const [t,x,y,z,w,qx,qy,qz]=gravityTest.free[i];
    rearTime.value=Math.min(1200,ms);
    panelGroup.position.set(slide<1?-gravityTest.slide*slide*slide*(3-2*slide):x,y,z);
    panelGroup.quaternion.set(qx,qy,qz,w);
    rearReset.disabled=!released;
    loadChoice.disabled=released;
    byId('rearRead').textContent=released?(slide<1?'Slide':t+' ms'):'Bolted';
    if(mode==='rear'){
      loom.visible=!released;
      byId('description').textContent=released?
        (slide<1?'Supported withdrawal · Leads unplugged and four screws removed · 15 mm travel':
          'Gravity after withdrawal · ⅛ speed · Bench contact at '+gravityTest.first.toFixed(2)+' ms'):
        loadChoice.value?loadCaption():'AE01 · Four M3×8 screws · Integral posts between decks · '+Math.abs(gravityTest.gravity[2])+' m/s²';
    }
    rearLoose.forEach(p=>p.visible=!released);
    invalidate=true;
  }
  rearDrop.onclick=()=>{released=true;releaseClock=performance.now();showDrop(0);};
  rearTime.oninput=()=>{released=true;releaseClock=null;showDrop(+rearTime.value);};
  rearReset.onclick=()=>{released=false;releaseClock=null;showDrop(0);};
  let invalidate = true,
    rendered = -1;
  controls.addEventListener('change', () => (invalidate = true));
  function home() {
    invalidate = true;
    const w = canvas.clientWidth,
      h = canvas.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    const sensor=mode==='sensor', paired=['paired','response','recovery','verified','bleed','drain','series','loop','edge'].includes(sample?.rail);
    const gate=mode==='gate', bayMode=mode==='bay';
    bay.visible=bayMode;
    bayControls.hidden=!bayMode;
    gauges.visible=cells.getAttribute('aria-pressed')==='true';
    closedCase.visible=!gauges.visible;
    cells.textContent=gauges.visible?'Pack envelope':'Inside pack';
    const seated=onDeck();
    const mounted=seated || (!gate && ['verified','bleed','drain','series','loop','edge'].includes(sample?.rail));
    const drain=['series','drain','loop','edge'].includes(sample?.rail);
    const bleed=drain || sample?.rail==='bleed';
    const loop=['loop','edge'].includes(sample?.rail);
    const pairedJaws=sample?.rail==='edge';
    aaBoard.visible=pairedJaws;
    zBoard.visible=loop && !pairedJaws;
    xBoard.visible=drain && !loop;
    wBoard.visible=bleed && !drain;
    oldPullup.visible=legacyLead.visible=oldFeed.visible=!bleed;
    newFeed.visible=formed.visible=bleed;
    document.querySelector('#biasStep').hidden=!(bleed && seated && gateWire.value==='B31');
    uBoard.visible=!bleed;
    servoBoard.visible=gate || mounted;
    for(const part of originalServo) part.visible=!mounted;
    (mounted ? layers.control : scene).add(servoBoard);
    biasLead.visible=seated && !gateWire.value;
    gateWire.hidden=!seated;
    flip.hidden=seated;
    mount.textContent=seated ? 'Isolate' : 'Deck fit';
    document.querySelector('#gateLinks').hidden=!gate;
    detailPCB.visible=sensor;
    saddle.show(mode==='saddle');
    byId('rearLinks').hidden=mode!=='rear';
    benchTop.visible=mode==='rear';
    const photo = mode === 'photo';
    document.querySelector('#photographs').hidden = !photo;
    trace.hidden = mode !== "board";
    if (photo) {
      document.querySelector('[data-shot].active').click();
      return;
    }
    const meter = mode === 'meter', wheel = mode === 'wheel';
    const board = mode === 'board' || meter;
    loom.visible = board || mode === 'assembly' || mode==='rear' || seated;

    // The mesh origin is at the thread tip. Hide both bolts on each removed post.
    for (const [bolt] of fasteners) {
      const { x, y } = bolt.position;
      if ((x === 79 || x === 113) && Math.abs(y) === 35) bolt.visible = !board;
    }
    const big = mode === 'arena' || mode === 'camera',
      detail = mode === 'screw',
      apart = mode === 'exploded';
    const r = big ? 1700 : detail ? 12 : 315;
    light.position.set(240, -420, 680).multiplyScalar(big ? 4 : 1);
    Object.assign(light.shadow.camera, {
      left: -r,
      right: r,
      top: r,
      bottom: -r,
      near: 5,
      far: big ? 6000 : 1600,
    });
    light.shadow.camera.updateProjectionMatrix();
    camera.aspect = w / h;
    camera.near=sensor||gate?2:.25;
    camera.fov = mode === 'camera' ? 75 : 28;
    camera.updateProjectionMatrix();
    controls.enabled = mode !== 'camera';
    const grasp = mode === 'gripper';
    controls.minDistance = detail ? 5 : meter || wheel ? 20 : grasp || board ? 42 : 120;
    controls.maxDistance = big ? 9000 : detail ? 80 : 2600;
    controls.maxPolarAngle = detail || sensor || gate ? Math.PI : Math.PI * 0.49;
    if(sensor||gate||bayMode){controls.minDistance=18;controls.maxPolarAngle=Math.PI;}
    controls.enablePan=gate||bayMode;
    controls.target.set(0, 0, big || detail ? 0 : apart ? 130 : board ? 79 : 53);
    if (board) controls.target.set(-13,0,54);
    if (meter) controls.target.set(-65, 22, 68.8);
    if (sensor) controls.target.set(paired?100:92,0,48.8);
    if (gate) controls.target.set(61,0,seated?75:underside?56:61);
    if (wheel) controls.target.set(60.4, -67, 30);
    if (bayMode) controls.target.set(0,baySlide.position.y,12);
    if (grasp) controls.target.set(156, 0, 91);
    const scale = Math.max(1, (1.58 * h) / w);
    const distance = bayMode ? Math.max(312,252*h/w) : seated ? Math.max(145,185*h/w) : gate ? Math.max(115,168*h/w) : sensor ? (paired?62:53)*scale : wheel ? 156 * scale : meter ? 65 * scale : grasp
      ? 170 * scale
      : big
        ? Math.max(5000, (6300 * h) / w)
        : detail
          ? 24 * scale
          : apart
            ? 959 * scale
            : board
              ? 495 * scale
              : 701 * scale;
    camera.position.copy(controls.target).add(
      vec(
        ...(bayMode?[.54,-.97,1.18]:seated ? [-.7,-.24,1.8] : gate ? [1,-.15,underside?-2.4:2.4] : sensor?[.11,-.46,1]:wheel ? [0.49,-1,0.34] : meter ? [0.22,-0.55,1] : grasp
          ? [1, -0.88, 0.42]
          : big
            ? [0, -0.48, 1]
            : board
              ? [0.12, -0.56, 1]
              : [0.64, -1, 0.63]),
      )
        .normalize()
        .multiplyScalar(distance),
    );
    if(mode==='saddle'){
      controls.target.set(0,0,24);
      camera.position.copy(controls.target).addScaledVector(vec(1.16,-2.15,1.01).normalize(),Math.max(248,372*h/w));
      controls.minDistance=14;
      controls.maxPolarAngle=Math.PI;
      controls.enablePan=true;
    } else if(mode==='rear'){
      controls.target.set(-184,0,57);
      camera.position.copy(controls.target).addScaledVector(vec(-1.17,-1,.63).normalize(),Math.max(314,343*h/w));
      controls.minDistance=30;
      controls.maxPolarAngle=Math.PI;
      controls.enablePan=true;
    } else if(mode==='assembly'||mode==='board'){
      controls.target.x-=21;
      camera.position.x-=21;
      camera.position.sub(controls.target).multiplyScalar(1.13).add(controls.target);
    }
    if (seated && gateWire.value) {
      // Fit every waypoint in the usable area between the toolbar and the
      // caption. The deck datum in this view is 30 - 15.15 mm above zero.
      const route=routes.find(r=>enabled(r.w) && r.w.name===gateWire.value);
      const points=route ? route.w.points.slice() : [];
      if (['W069','B31'].includes(gateWire.value))
        points.push(harness.terminals['R_OE.1'].point,harness.terminals['R_OE.2'].point);
      const joint=bleed && gateWire.value==='B31';
      if (joint) points.push(...bias.paths.flat(),...bias.strip_path);
      const world=points.map(([x,y,z])=>vec(x,y,z+14.85));
      if (world.length) {
        new T.Box3().setFromPoints(world).getCenter(controls.target);
        const dir=(joint ? vec(1.4,.42,1.08) : vec(-.24,-.54,1.35)).normalize();
        const right=vec().crossVectors(camera.up,dir).normalize();
        const up=vec().crossVectors(dir,right);
        const slope=Math.tan(camera.fov*rad/2);
        const margin=joint?1:4;
        const distance=Math.max(joint?22:58,...world.map(p=>{
          const q=p.clone().sub(controls.target);
          return q.dot(dir)+Math.max((Math.abs(q.dot(right))+margin)/(.86*camera.aspect),
            (Math.abs(q.dot(up))+margin)/.49)/slope;
        }));
        camera.position.copy(controls.target).addScaledVector(dir,distance);
      }
    }
    if(gate && !seated){
      // Keep the component side clear of the downloads bar.
      const dir=camera.position.clone().sub(controls.target).normalize();
      const up=vec().crossVectors(dir,vec().crossVectors(camera.up,dir).normalize());
      const shift=Math.min(.09,Math.max(0,(document.querySelector('#gateLinks').offsetHeight-14)/h/2));
      const offset=2*distance*Math.tan(camera.fov*rad/2)*shift;
      controls.target.addScaledVector(up,offset);
      camera.position.addScaledVector(up,offset);
    }
    controls.update();
    macro.visible = detail;
    bot.visible = mode!=='saddle' && (seated || !bayMode && !detail && !sensor && !gate);
    arena.visible = big;
    floor.visible = mode!=='saddle' && !bayMode && !big && !detail && !sensor && !gate;
    scene.background = mode === 'camera' ? new T.Color(0x4e6072) : null;
    const [name, desc] = looks[mode];
    document.querySelector('#name').textContent = sensor?(paired?'TB-Q01 · Paired probes':'TB-P01 · Local probes'):name;
    document.querySelector('#description').textContent = mode === 'meter' && ['keyed','rolling','thick','thermal','paired','response','recovery','verified','bleed','drain','series','loop','edge'].includes(sample?.rail)
      ? 'TB-N01 · Six connected leads · Other cables and solder mask hidden' : desc;
    if(mode==='rear') showDrop(+rearTime.value);
    if (grasp && sample?.mobile) document.querySelector('#description').textContent='AB · Integral tapered toes · Paired drive pins · M2×8 retention';
    if(bayMode)document.querySelector('#description').textContent=gauges.visible?
      'Fit gauges only · Orange cells · Green protection volume · Lead exit in tan':
      'Sled and XF move together · XM held fixed · Shortened view of fixed leads';
    if(seated)document.querySelector('#description').textContent='Deck fit only · Tool bridge hidden · Live controls use the original drive';
    if(seated && sample?.rail==='verified') document.querySelector('#description').textContent='V · Live U01 · Tool bridge hidden · Wiring at the assembled datum';
    if(gate && pairedJaws){
      document.querySelector('#name').textContent='TB-AA01 · Paired jaws';
      document.querySelector('#description').textContent=seated?
        'AA · U18 sits between the PCA9685 and U5. Select a wire to isolate it.':
        '0x60 · U18 starts the right pulse when the left pulse ends';
    } else if(gate && loop) {
      document.querySelector('#name').textContent='TB-Z01 · Drive return';
      document.querySelector('#description').textContent=seated?
        'Z · Select W087 or W118 to trace the return circuit':'U17 · Reset supervisor   /   U16 → R12 → J7   /   To Z02 via the auxiliary switch';
    } else if(gate && drain) {
      document.querySelector('#name').textContent='TB-X01 · Contact monitor';
      document.querySelector('#description').textContent=seated?
        'X · Deck datum · Tool bridge hidden':'U9–U11 · Three 47 Ω paths · U15 latches a closed contact';
    } else if(gate && bleed) {
      document.querySelector('#name').textContent='TB-W01 · Servo discharge';
      document.querySelector('#description').textContent=seated?
        'W · Tool bridge hidden · Wiring at the assembled datum':
        'R3–R6 · Four 240 Ω discharge paths · C4 controls turn-on · Unbuilt';
    }
    if(sensor)document.querySelector('#description').textContent=(paired?'32 × 16 mm · U1 0x48 · U2 0x4A':'16 × 16 mm · U1 0x48')+' · Leads hidden · Orbit for underside';
    document.querySelector('#label').textContent = 'V2   /   0' + (Object.keys(looks).indexOf(mode) + 1);
    document.querySelector('#hint').hidden = mode === 'camera';
    inspectWire();
  }
  const isO = s => !s || ['rolling','thick','thermal','paired','response','recovery','verified','bleed','drain','series','loop','edge'].includes(s.rail);
  const bearings = {hero:'robotAE',rearO:'guardAE',sideAE:'sideAE',hub:'wheelO',board:'boardO',power:'powerO',drive:'driveO',monitor:'monitorO'};
  const updated = {registerN:'registerN',journalN:'journalN',hero:'registered',hub:'wheelN',board:'boardN',power:'powerN',drive:'driveN',monitor:'monitor'};
  const titles = { robotAE:'AE guard on O chassis',guardAE:'AE01 · Recessed rear switches',sideAE:'AE01 · Braced rear posts',rearO:'AC01 · Mounted switches',mountedO:'TitanBot V2 · O with rear carrier',integrated:'TitanBot V2 · O',wheelO:'Bearing wheel',boardO:'Control deck',powerO:'Converter carrier',driveO:'Bearing drive',monitorO:'INA260 · TB-N01', bearingO:'O · Bearing roller', registerN:'N · Rim joint',journalN:'N · Roller section',registered:'TitanBot V2 · N', wheelN:'Registered rim', boardN:'Control deck', powerN:'Converter carrier', driveN:'Registered drive', monitor:'INA260 · TB-N01', hub: 'Mecanum hub', seated: 'TitanBot V2', spring: 'Spring seat', retainer: 'Axle section', interface: 'Keyed coupling', gauge: 'Dry fit · D054', encoder: 'Axle encoder', hero: 'TitanBot V2', board: 'Control deck', power: 'Converter carrier', cooling: 'Blower and BLE slide', drive: 'Mecanum drive' };
  for (const btn of document.querySelectorAll('[data-shot]')) {
    btn.onclick = () => {
      const shot = btn.dataset.shot;
      const key = isO(sample) && bearings[shot] ? bearings[shot] : sample?.rail === 'keyed' && updated[shot] ? updated[shot]
        : shot === 'hero' && sample?.rail === 'seated' ? 'seated' : shot;
      for (const b of document.querySelectorAll('[data-shot]')) b.classList.toggle('active', btn === b);
      const image = document.querySelector('#still');
      if (!image.src.endsWith('/' + key + '.png')) image.src = '/' + key + '.png';
      image.alt = titles[key] + ' CAD render';
      document.querySelector('#full').href = image.src;
      document.querySelector('#name').textContent = titles[key];
      document.querySelector('#label').textContent = 'V2   /   ' + (key.endsWith('AE') ? 'AE' : key === 'bearingO' || Object.values(bearings).includes(key) ? 'O' : Object.values(updated).includes(key) ? 'N' : key === 'seated' ? 'M' : 'Reference');
      document.querySelector('#description').textContent = key === 'registerN' ? 'Top · Key and rebate. Bottom · M2 screw and integral post. Inner rim in teal.' :
        key === 'bearingO' ? 'O prototype · Gold MR52ZZ envelopes, blue aluminium core and a Ø1.992 mm removable screw axle' :
        key === 'journalN' ? 'Ø1.80 journal · 0.20 mm end gaps · M2.5 thread and hex recess on right' :
        key === 'wheelO' ? 'Keyed rim · Nine screw axles · Eighteen MR52ZZ bearing envelopes' :
        key === 'wheelN' ? 'One keyed joint · Five cross screws · Nine removable screw axles' :
        ['monitor','monitorO'].includes(key) ? '20 × 20 mm · U1 and C1 · Copper shown without solder mask' : key === 'hub' ? 'Ø29.60 mm · White PA12 · Ten graphite pockets' : key === 'spring' ? 'D062 compliant seat · 1.80 mm installed · D-111 spring · 0.29 mm stop gap' : key === 'retainer' ? 'M1.6 drawbar · Cut through the shaft and hub · Housing omitted' : key === 'interface' ? '60 mm wheel · Sleeve withdrawn 36 mm · Reconstructed hub' : key === 'gauge' ? 'Gauge against both shafts · Remove before fitting rotors' : key === 'encoder' ? 'Front pair · Shafts and deck hidden · 20 slots per turn' : key === 'cooling' ? 'ACM-01 · 16.8 × 12.8 mm discharge · 25 mm slide' : key === 'power' ? 'Wired cassette · 5 V logic, 3.3 V drive and 5 V servo' : 'CAD render · Open image for full resolution';
    };
  }
  function choose(btn) {
    if(mode==='rear') rearReset.onclick();
    mode = btn.dataset.view;
    for (const el of document.querySelectorAll('[data-view]')) el.classList.toggle('active', btn === el);
    home();
  }
  for (const btn of document.querySelectorAll('[data-view]')) btn.onclick = () => choose(btn);
  new ResizeObserver(home).observe(canvas);
  choose(document.querySelector('[data-view]'));
  const q = new T.Quaternion(), yAxis = vec(0, 1, 0);
  function draw() {
    requestAnimationFrame(draw);
    if (mode === 'photo' || !sample || !canvas.clientWidth || document.hidden) return;
    if (mode==='rear' && releaseClock!==null) {
      const t=(performance.now()-releaseClock)/8;
      showDrop(t);
      if(t>=1200) releaseClock=null;
    }
    if (!invalidate && rendered === sample.t && Math.abs(spread - (mode === 'exploded' ? 1 : 0)) < 0.001)
      return;
    rendered = sample.t;
    invalidate = false;
    const world = arena.visible,
      s = sample;
    const active = isO(s) ? 8 : s.rail === 'keyed' ? 4 : s.rail === 'seated' ? 2 : 1;
    for (const [part,ab] of jawParts) part.visible=ab===!!s.mobile;
    for (const [part, z] of returnParts) part.visible=z===(['loop','edge'].includes(s.rail));
    for (const [part, y] of sourceParts) part.visible=y===(['series','loop','edge'].includes(s.rail));
    for (const [part, mask] of swap) part.visible = !!(active & mask);
    spread += ((mode === 'exploded' ? 1 : 0) - spread) * 0.12;
    if (world) {
      bot.position.fromArray(s.pose).multiplyScalar(1000);
      bot.quaternion.set(s.pose[4], s.pose[5], s.pose[6], s.pose[3]);
    } else {
      bot.position.set(0, 0, 30);
      bot.quaternion.identity();
    }
    bot.translateZ(-15.15);
    for (const [layer, z] of Object.entries({
      drive: 6,
      control: 78,
      battery: 0,
      power: 27,
      cooling: 113,
      fan: 113,
      tools: 65,
      camera: 118,
      left: 88,
      right: 88,
    })) {
      layers[layer].position.z = (pivots[layer]?.[2] || 0) + spread * z;
    }
    for (const [p, y] of pack) p.position.y = y - spread * 116;
    for (const [p, v] of pins) {
      p.position.fromArray(v);
      if (v[2] === 0) p.position.z -= spread * 50;
      else p.position.y -= spread * 171;
    }
    for (const [p, z] of fasteners)
      p.position.z = z + spread * (z > 45 ? 148 : z > 30 ? 39 : z < 10 ? -24 : 15);
    layers.camera.rotation.z = (s.pan_position ?? s.out[4]) * 36 * rad;
    panLeads((s.pan_position ?? s.out[4]) * 36);
    layers.left.rotation.z = -(s.payload?.joints[0] ?? s.jaw_us * 0.09 * rad);
    layers.right.rotation.z = s.payload?.joints[1] ?? s.jaw_us * 0.09 * rad;
    payload.visible = mode!=='saddle' && mode!=='bay' && !!s.payload && mode !== 'gate' && mode !== 'sensor' && mode !== 'exploded' && mode !== 'board' && mode !== 'meter' && mode !== 'screw';
    if (payload.visible) {
      const p = s.payload;
      token.scale.y = p.width;
      token.position.fromArray(p.position).multiplyScalar(1000);
      token.quaternion.set(p.rotation[1], p.rotation[2], p.rotation[3], p.rotation[0]);
      support.visible = p.support;
      // Payload is a free body. In display modes undo the moving chassis frame.
      payload.quaternion.identity();
      payload.position.set(0, 0, 0);
      if (!world) {
        payload.quaternion.set(s.pose[4], s.pose[5], s.pose[6], s.pose[3]).invert();
        payload.position.fromArray(s.pose).applyQuaternion(payload.quaternion).multiplyScalar(-1000);
        payload.position.z += 30;
      }
    }
    // Slow motion at 1/40 speed, two falling edges per revolution.
    layers.fan.rotation.z = -(s.fan_turns || 0) * 2 * Math.PI / 40;
    saddle.draw(s.level,spread);
    wheels.forEach((w, i) => {
      layers[w].position.z=15.15+(s.level?.offsets[i]||0);
      layers[w].rotation.y = s.hubs[i];
      layers[w].position.y = pivots[w][1] + (i % 2 ? -1 : 1) * (spread * 47 + (s.axial_mm?.[i] || 0));
    });
    shafts.forEach(({ part, initial, initialY, side, coupling }) => {
      part.position.y = initialY - (side % 2 ? -1 : 1) * (s.axial_mm?.[side] || 0);
      const angle = (s.shafts?.[side] ?? s.hubs[side]) - s.hubs[side];
      // The solver has one relative joint. Display both serial fits in
      // proportion to their nominal angular travel for the adapter only.
      const ratio = coupling ? 3.066928 / (3.066928 + 0.880433) : 1;
      part.quaternion.copy(q.setFromAxisAngle(yAxis, ratio * angle)).multiply(initial);
    });
    rollers.forEach(({ part, axis, initial, side, i }) =>
      part.quaternion.copy(q.setFromAxisAngle(axis, s.rollers[side][i])).multiply(initial),
    );
    if (mode === 'camera') {
      layers.camera.updateWorldMatrix(true, false);
      camera.position.copy(layers.camera.localToWorld(vec(16, 0, 32)));
      camera.lookAt(layers.camera.localToWorld(vec(300, 0, 12)));
    } else controls.update();
    renderer.render(scene, camera);
  }
  draw();
  return (s) => {
    const changed = sample?.rail !== s.rail || sample?.mobile !== s.mobile || !!sample?.level !== !!s.level;
    sample = s;
    if (changed) {
      bayButton.hidden=!['series','loop','edge'].includes(s.rail);
      if(!['loop','edge'].includes(s.rail) && changedLeads.has(gateWire.value))gateWire.value='';
      for(const opt of returnOptions) {
        if(['loop','edge'].includes(s.rail))gateWire.add(opt);
        else opt.remove();
      }
      if(mode==='bay' && bayButton.hidden) choose(document.querySelector('[data-view="assembly"]'));
      const local=s.rail==='thermal',paired=['paired','response','recovery','verified','bleed','drain','series','loop','edge'].includes(s.rail);
      if(remoteSensor)remoteSensor.visible=!local&&!paired;
      for(const pad of originalPads)pad.visible=!paired;
      localBoard.mounted.visible=localBoard.isolated.visible=local;
      pairedBoard.mounted.visible=pairedBoard.isolated.visible=paired;
      document.querySelector('[data-view="sensor"]').hidden=!local&&!paired;
      if(mode==='sensor'){
        if(local||paired)home();
        else choose(document.querySelector('[data-view="board"]'));
      }
      localGroup.text=paired?'Q · Primary probes':'P · Temperature leads';
      localGroup.disabled=localGroup.hidden=!local&&!paired;
      backupGroup.disabled=backupGroup.hidden=!paired;
      if((!local&&!paired && branch.value==='local') || (!paired&&branch.value==='backup'))branch.value='';
      listWires();
      inspectWire();
      invalidate = true;
      if (mode==='photo' && ['verified','bleed','drain','series','loop','edge'].includes(s.rail)) choose(document.querySelector('[data-view="assembly"]'));
      else if (mode === 'photo') document.querySelector('[data-shot].active')?.click();
      else home();
    }
  };
}
