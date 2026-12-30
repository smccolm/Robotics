import * as T from 'three';

// CAD components use the O deck datum. Artwork uses the upper left corner,
// viewed through the component side. Each canvas unit is one millimetre.
export async function servoView(scene, mesh, material, finish, bleed = false) {
  const [file, art] = await Promise.all([
    fetch(bleed==='edge' ? '/edge.bin' : bleed==='loop' ? '/loop.bin' : bleed==='drain' ? '/drain.bin' : bleed ? '/bleed.bin' : '/window.bin').then(r => r.arrayBuffer()),
    fetch(bleed==='edge' ? '/aa-art.json' : bleed==='loop' ? '/z-art.json' : bleed==='drain' ? '/x-art.json' : bleed ? '/w-art.json' : '/u-art.json').then(r => r.json()),
  ]);
  const board = new T.Group();
  scene.add(board);
  const length = new DataView(file).getUint32(0, true);
  const parts = JSON.parse(new TextDecoder().decode(new Uint8Array(file, 4, length)));
  const surfaces = new Map();
  for (const {color, span:[offset, count], pos, rot} of parts) {
    const geometry = new T.BufferGeometry();
    const vertices = new Float32Array(file, 4 + length + offset, count * 3);
    geometry.setAttribute('position', new T.BufferAttribute(vertices, 3));
    geometry.computeVertexNormals();
    if (!surfaces.has(color)) {
      const metal = ['#b2b8be','#bac2cb','#d6a34a','#748493'].includes(color);
      surfaces.set(color, finish(material(color, metal ? .68 : .09, metal ? .28 : .5), metal));
    }
    mesh(board, geometry, surfaces.get(color), ...pos).rotation.set(
      ...rot.map(v => v * Math.PI/180), 'ZYX');
  }

  function overlay(w, h, x, y, z, back, paint, label = false) {
    const canvas = document.createElement('canvas');
    canvas.width = Math.ceil(w * 56);
    canvas.height = Math.ceil(h * 56);
    const ctx = canvas.getContext('2d');
    ctx.scale(canvas.width/w, canvas.height/h);
    if (back) { ctx.translate(w, 0); ctx.scale(-1, 1); }
    paint(ctx);
    const map = new T.CanvasTexture(canvas);
    map.colorSpace = T.SRGBColorSpace;
    map.anisotropy = 8;
    const ink = new T.MeshStandardMaterial({
      map, roughness: label ? .72 : .34, metalness: label ? 0 : .2,
      transparent:label, depthWrite:!label, alphaTest:label ? .01 : .45,
    });
    const layer = mesh(board, new T.PlaneGeometry(w, h), ink, x, y, z);
    layer.castShadow = false;
    if (back) layer.rotation.y = Math.PI;
  }

  for (const back of [false, true]) {
    overlay(25.4, 62.23, 61, 0, back ? 57.997 : 59.538, back, ctx => {
      ctx.fillStyle = '#0d4844';
      ctx.fillRect(0, 0, 25.4, 62.23);
      ctx.lineCap = 'round';
      ctx.strokeStyle = '#23705b';
      for (const [x,y,u,v,w,layer] of art.tracks) {
        if (layer !== (back ? 'B.Cu' : 'F.Cu')) continue;
        ctx.lineWidth = w;
        ctx.beginPath();
        ctx.moveTo(x, y);
        ctx.lineTo(u, v);
        ctx.stroke();
      }
      if (!back) {
        ctx.fillStyle = '#fcf7df';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.font = 'bold 1.28px monospace';
        for (const [text,x,y] of art.legend) ctx.fillText(text,x,y);
      }
      for (const [x,y,d] of art.holes) {
        // Tented vias and exposed annuli on the reverse of through-hole pads.
        ctx.fillStyle = d < .5 ? '#296754' : '#d9ac53';
        ctx.beginPath();
        const radius = d < .5 ? .30 : d > 1.05 ? 1.275 : .875;
        const pinOne = d > 1.05 ? Math.abs(y-32.915)<.001 : Math.abs(x-18.91)<.001;
        if (d > 1 && pinOne) ctx.rect(x-radius,y-radius,2*radius,2*radius);
        else ctx.arc(x, y, radius, 0, 2*Math.PI);
        ctx.fill();
        ctx.globalCompositeOperation = 'destination-out';
        ctx.beginPath();
        ctx.arc(x, y, d/2, 0, 2*Math.PI);
        ctx.fill();
        ctx.globalCompositeOperation = 'source-over';
      }
    });
  }

  // Reference designators aid inspection. These are not factory lot codes.
  const names = {U1:'PCA9685', U5:'LVC08A', U7:'22990', Y1:'24.576'};
  for (const [ref,u,v,w,d,h,angle] of art.packages) {
    if (bleed && (['drain','loop','edge'].includes(bleed) ? /^R[3-5]$/ : /^R[3-6]$/).test(ref)) {
      // Component ID overlay for inspection, independent of vendor marks.
      overlay(w,d,48.30+u,31.115-v,59.58+h,false,ctx => {
        ctx.textAlign='center'; ctx.textBaseline='middle';
        ctx.fillStyle='#efeadb'; ctx.font='bold .82px monospace';
        ctx.fillText(ref,w/2,d/2);
      },true);
      continue;
    }
    if (!/^[UY]/.test(ref)) continue;
    overlay(w,d,48.30+u,31.115-v,59.58+h,false,ctx => {
      ctx.translate(w/2,d/2);
      ctx.rotate(angle*Math.PI/180);
      const a = angle%180 ? d : w, b = angle%180 ? w : d;
      ctx.fillStyle = ref==='Y1' ? '#20282c' : '#d4d4ce';
      ctx.beginPath();
      ctx.arc(-a/2+.32, (ref==='Y1'?1:-1)*(b/2-.32), .13,0,2*Math.PI);
      ctx.fill();
      if (b>a) ctx.rotate(-Math.PI/2);
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.font = 'bold ' + Math.min(.97,Math.min(a,b)*.32) + 'px monospace';
      ctx.fillText(names[ref] || ref,0,0,Math.max(a,b)-.9);
    },true);
  }
  return board;
}
