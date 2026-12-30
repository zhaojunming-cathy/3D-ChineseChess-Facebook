// Bright, Atmospheric 4-Season Chinese Ink-and-Gold Pavilion Panorama & Soft Sprite Weather System
// Replaces the dark void background with a warm, commercial-grade Chinese theatrical diorama world (~6 draw calls total!)
import * as THREE from 'three';

export const V4_SEASON_PALETTES = {
  spring: {
    label: '春 · 桃源晴昼',
    skyTop: '#5e97cf',
    skyMid: '#bfd9ec',
    skyHor: '#fce6ce',
    sunGlow: '#fff4d2',
    fogCol: 0xebd9cb,
    mtnNear: 0x5d828a,
    mtnFar: 0x9ab8c4,
    tableWood: 0x472818,
    sunCol: 0xfff3de,
    sunInt: 2.5,
    hemiSky: 0xdff0ff,
    hemiGnd: 0x8c6244,
    riverCol: 0x1ea89e,
    particleType: 'petal',
  },
  summer: {
    label: '夏 · 烟雨荷风',
    skyTop: '#2f6e82',
    skyMid: '#7fc2be',
    skyHor: '#d7f2e8',
    sunGlow: '#eafff8',
    fogCol: 0xb5ded6,
    mtnNear: 0x346361,
    mtnFar: 0x6ea39f,
    tableWood: 0x382216,
    sunCol: 0xe6fff8,
    sunInt: 2.3,
    hemiSky: 0xc2f2ea,
    hemiGnd: 0x4d6b58,
    riverCol: 0x127c84,
    particleType: 'lotus_mist',
  },
  autumn: {
    label: '秋 · 金风晚照',
    skyTop: '#4e5584',
    skyMid: '#d98952',
    skyHor: '#ffe09e',
    sunGlow: '#fff0b8',
    fogCol: 0xe8b982,
    mtnNear: 0x78442a,
    mtnFar: 0xb87648,
    tableWood: 0x4a2515,
    sunCol: 0xffcf86,
    sunInt: 2.7,
    hemiSky: 0xffe0b2,
    hemiGnd: 0x8a4b2a,
    riverCol: 0x2d7b74,
    particleType: 'leaf',
  },
  winter: {
    label: '冬 · 瑞雪霁晴',
    skyTop: '#4e79b0',
    skyMid: '#a9c7e8',
    skyHor: '#f7ece0',
    sunGlow: '#fff8eb',
    fogCol: 0xd4e2f0,
    mtnNear: 0x7892b0,
    mtnFar: 0xb8cce2,
    tableWood: 0x34231c,
    sunCol: 0xf2f7ff,
    sunInt: 2.35,
    hemiSky: 0xdcebff,
    hemiGnd: 0x7c8ca0,
    riverCol: 0x99daf5,
    particleType: 'snow',
  },
};

function createSoftParticleTexture(kind) {
  const c = document.createElement('canvas');
  c.width = 64;
  c.height = 64;
  const ctx = c.getContext('2d');
  ctx.clearRect(0, 0, 64, 64);

  if (kind === 'petal') {
    // Soft painted pink peach-blossom petal shape!
    ctx.translate(32, 32);
    ctx.rotate(0.35);
    const g = ctx.createRadialGradient(0, -4, 2, 0, 0, 24);
    g.addColorStop(0, 'rgba(255, 240, 245, 1)');
    g.addColorStop(0.55, 'rgba(255, 166, 190, 0.95)');
    g.addColorStop(1, 'rgba(245, 120, 155, 0)');
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.ellipse(0, 0, 15, 24, 0, 0, Math.PI * 2);
    ctx.fill();
  } else if (kind === 'leaf') {
    // Warm golden-crimson autumn maple/ginkgo leaf silhouette!
    ctx.translate(32, 32);
    ctx.rotate(-0.3);
    const g = ctx.createRadialGradient(0, 0, 2, 0, 0, 24);
    g.addColorStop(0, 'rgba(255, 212, 96, 1)');
    g.addColorStop(0.6, 'rgba(230, 98, 36, 0.95)');
    g.addColorStop(1, 'rgba(180, 48, 18, 0)');
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.moveTo(0, -24);
    ctx.quadraticCurveTo(20, -6, 12, 18);
    ctx.quadraticCurveTo(0, 24, -12, 18);
    ctx.quadraticCurveTo(-20, -6, 0, -24);
    ctx.fill();
  } else {
    // Soft glowing radial snowflake / summer firefly-mist orb (zero hard square edges!)
    const g = ctx.createRadialGradient(32, 32, 2, 32, 32, 28);
    const col = kind === 'snow' ? '255, 255, 255' : '200, 255, 240';
    g.addColorStop(0, `rgba(${col}, 1)`);
    g.addColorStop(0.45, `rgba(${col}, 0.7)`);
    g.addColorStop(1, `rgba(${col}, 0)`);
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(32, 32, 28, 0, Math.PI * 2);
    ctx.fill();
  }

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function buildMountainRingGeometry(radius, baseH, peakAmp, seedOffset, segments = 72) {
  const geo = new THREE.CylinderGeometry(radius, radius, 1, segments, 1, true);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i);
    const y = pos.getY(i);
    const z = pos.getZ(i);
    if (y > 0) {
      const ang = Math.atan2(z, x);
      const ridge =
        Math.sin(ang * 5.0 + seedOffset) * 0.45 +
        Math.sin(ang * 11.0 - seedOffset * 1.7) * 0.28 +
        Math.cos(ang * 19.0 + seedOffset * 0.6) * 0.14 +
        0.65;
      pos.setY(i, baseH + Math.max(0.1, ridge) * peakAmp);
    } else {
      pos.setY(i, -6.0);
    }
  }
  geo.computeVertexNormals();
  return geo;
}

export class ChineseEnvironment {
  constructor(scene) {
    this.scene = scene;
    this.group = new THREE.Group();
    this.scene.add(this.group);

    this.particleTextures = {
      petal: createSoftParticleTexture('petal'),
      leaf: createSoftParticleTexture('leaf'),
      snow: createSoftParticleTexture('snow'),
      lotus_mist: createSoftParticleTexture('lotus_mist'),
    };

    this._buildSkyDome();
    this._buildInkMountains();
    this._buildPavilionTabletop();
  }

  _buildSkyDome() {
    this.skyUniforms = {
      uTop: { value: new THREE.Color('#5e97cf') },
      uMid: { value: new THREE.Color('#bfd9ec') },
      uHor: { value: new THREE.Color('#fce6ce') },
      uSunGlow: { value: new THREE.Color('#fff4d2') },
      uSunDir: { value: new THREE.Vector3(0.45, 0.32, -0.82).normalize() },
    };

    const skyMat = new THREE.ShaderMaterial({
      side: THREE.BackSide,
      depthWrite: false,
      fog: false,
      uniforms: this.skyUniforms,
      vertexShader: `
        varying vec3 vWorldDir;
        void main() {
          vec4 wp = modelMatrix * vec4(position, 1.0);
          vWorldDir = normalize(position);
          gl_Position = projectionMatrix * viewMatrix * wp;
        }
      `,
      fragmentShader: `
        uniform vec3 uTop;
        uniform vec3 uMid;
        uniform vec3 uHor;
        uniform vec3 uSunGlow;
        uniform vec3 uSunDir;
        varying vec3 vWorldDir;
        void main() {
          vec3 d = normalize(vWorldDir);
          float h = clamp(d.y, -0.15, 1.0);
          vec3 col = mix(uHor, uMid, smoothstep(-0.05, 0.32, h));
          col = mix(col, uTop, smoothstep(0.28, 0.88, h));
          // Warm Chinese ink-scroll sun halo in distant sky
          float sunAmt = max(0.0, dot(d, uSunDir));
          col += uSunGlow * (pow(sunAmt, 18.0) * 0.35 + pow(sunAmt, 120.0) * 0.55);
          gl_FragColor = vec4(col, 1.0);
        }
      `,
    });

    this.skyDome = new THREE.Mesh(new THREE.SphereGeometry(75, 32, 20), skyMat);
    this.group.add(this.skyDome);
  }

  _buildInkMountains() {
    this.mtnFarMat = new THREE.MeshBasicMaterial({ color: 0x9ab8c4, side: THREE.BackSide, transparent: true, opacity: 0.72, fog: false });
    this.mtnNearMat = new THREE.MeshBasicMaterial({ color: 0x5d828a, side: THREE.BackSide, transparent: true, opacity: 0.86, fog: false });

    const farRing = new THREE.Mesh(buildMountainRingGeometry(58, 2.5, 9.5, 0.8), this.mtnFarMat);
    const nearRing = new THREE.Mesh(buildMountainRingGeometry(42, 0.5, 6.2, 2.4), this.mtnNearMat);
    this.group.add(farRing, nearRing);
  }

  _buildPavilionTabletop() {
    // Rich Rosewood & Inlaid Jade-Stone Pavilion Terrace beneath the sand-table (Y = -0.98)
    // Gives the sand-table a tangible physical tabletop home instead of floating in black space!
    const terraceGroup = new THREE.Group();
    terraceGroup.position.y = -0.98;

    this.tableMat = new THREE.MeshStandardMaterial({
      color: 0x472818,
      roughness: 0.52,
      metalness: 0.06,
    });
    const tableDisc = new THREE.Mesh(new THREE.CylinderGeometry(13.5, 14.2, 0.45, 8), this.tableMat);
    tableDisc.position.y = -0.225;
    tableDisc.rotation.y = Math.PI / 8;
    tableDisc.receiveShadow = true;
    terraceGroup.add(tableDisc);

    // Decorative brass octagonal inlay ring framing the sand-table
    const inlayMat = new THREE.MeshStandardMaterial({ color: 0xd9a848, roughness: 0.3, metalness: 0.86 });
    const inlayRing = new THREE.Mesh(new THREE.RingGeometry(8.2, 8.42, 8), inlayMat);
    inlayRing.rotation.x = -Math.PI / 2;
    inlayRing.rotation.z = Math.PI / 8;
    inlayRing.position.y = 0.008;
    terraceGroup.add(inlayRing);

    const outerRail = new THREE.Mesh(new THREE.RingGeometry(12.7, 13.1, 8), inlayMat);
    outerRail.rotation.x = -Math.PI / 2;
    outerRail.rotation.z = Math.PI / 8;
    outerRail.position.y = 0.01;
    terraceGroup.add(outerRail);

    this.group.add(terraceGroup);
    this.terraceGroup = terraceGroup;
  }

  applySeason(seasonKey) {
    const p = V4_SEASON_PALETTES[seasonKey] || V4_SEASON_PALETTES.spring;
    this.skyUniforms.uTop.value.set(p.skyTop);
    this.skyUniforms.uMid.value.set(p.skyMid);
    this.skyUniforms.uHor.value.set(p.skyHor);
    this.skyUniforms.uSunGlow.value.set(p.sunGlow);
    this.mtnFarMat.color.setHex(p.mtnFar);
    this.mtnNearMat.color.setHex(p.mtnNear);
    this.tableMat.color.setHex(p.tableWood);
    return p;
  }
}
