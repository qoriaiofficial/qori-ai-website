/* QORI AI · Mapa 3D del Perú (fase 1).
   Modelo: /assets/3d/peru.bin (Natural Earth + SRTM / GMTED2010 / ETOPO1, dominio público;
   se genera con tools/mapa-3d/generar_mapa.py). three.js va dentro del repo.
   Lo carga /assets/js/inicio.js cuando la página ya es interactiva. Aquí no hay textos
   ni botones: todo eso es HTML normal en index.html.

   Paradas del recorrido (p = 0..3):  0 país completo · 1 Costa · 2 Sierra · 3 Selva.
   Para mover la cámara en la fase 2, editar TOMAS. */
import {
  WebGLRenderer, Scene, PerspectiveCamera, Group, Mesh, Points, LineSegments,
  BufferGeometry, BufferAttribute, ShaderMaterial, PlaneGeometry,
  Vector3, AdditiveBlending, DoubleSide, DataTexture, RedFormat, LinearFilter
} from './vendor/three-qori.min.js?v=1';

const ALTURA = 0.00021;          // unidades por metro (1 unidad = 1 grado): relieve exagerado unas 23 veces
const LON0 = -75, LAT0 = -9.2, K = Math.cos(LAT0 * Math.PI / 180);
const FONDO = 0x050505;

const punto = (lon, lat, m) => new Vector3((lon - LON0) * K, m * ALTURA, LAT0 - lat);
export const PARADAS = {
  costa: punto(-77.04, -12.05, 179),
  sierra: punto(-71.97, -13.52, 3693),
  selva: punto(-73.25, -3.75, 125)
};

/* Cámara: mira a "t" desde una distancia "d"; "e" = altura sobre el horizonte y "g" = giro, en grados
   (g 0 = desde el sur, negativo = desde el Pacífico). "r" = regiones iluminadas: costa, sierra, selva. */
const TOMAS = {
  escritorio: [
    { t: [0.1, 0, 0.25], d: 35.5, e: 57, g: -9, r: [1, 1, 1] },
    { t: [-1.6, 0.3, 2.7], d: 12, e: 29, g: -54, r: [1, 0.34, 0.12] },
    { t: [2.9, 0.7, 4.2], d: 11, e: 25, g: 20, r: [0.12, 1, 0.15] },
    { t: [1.5, 0, -4.7], d: 13.5, e: 40, g: -30, r: [0.1, 0.24, 1] }
  ],
  movil: [
    { t: [0, 0, 0.25], d: 64, e: 60, g: -7, r: [1, 1, 1] },
    { t: [-1.5, 0.2, 2.6], d: 17, e: 31, g: -52, r: [1, 0.3, 0.12] },
    { t: [2.9, 0.5, 4.0], d: 15.5, e: 34, g: 22, r: [0.12, 1, 0.15] },
    { t: [1.4, 0, -4.9], d: 18, e: 44, g: -26, r: [0.1, 0.24, 1] }
  ]
};
/* Dónde queda el centro de la toma dentro de la pantalla (0.5, 0.5 = centro). */
const ENCUADRE = { escritorio: [0.69, 0.51], movil: [0.5, 0.33] };

/* ---------- Shaders (colores ya en espacio de pantalla) ---------- */
const COMUN = /* glsl */`
  uniform vec3 uR; uniform float uT;
  const vec3 ORO = vec3(.868,.678,.225);
  const vec3 LUZ = vec3(1.,.885,.60);
  const vec3 BRONCE = vec3(.50,.335,.095);
  vec3 metal(float i){ return i < .5 ? BRONCE * i * 2. : mix(BRONCE, ORO, (i - .5) * 2.); }   // sombras cálidas, no verdosas
  float luz(vec2 g){ return clamp(dot(vec3(g.x, 1.-g.x-g.y, g.y), uR), 0., 1.); }
  float lejos(float z, float a, float b){ return 1. - smoothstep(a, b, z); }`;

const TERRENO_V = /* glsl */`
  attribute vec2 region; varying vec3 vW; varying vec2 vG; varying float vH; varying float vZ;
  void main(){ vG = region; vW = position; vH = position.y / ${ALTURA};
    vec4 m = modelViewMatrix * vec4(position, 1.); vZ = -m.z; gl_Position = projectionMatrix * m; }`;
const TERRENO_F = /* glsl */`
  varying vec3 vW; varying vec2 vG; varying float vH; varying float vZ;
  uniform float uPulso, uLejos, uGrosor, uCerca; ${COMUN}
  float curva(float h, float paso, float ancho){
    float q = h / paso, w = fwidth(q), d = abs(fract(q - .5) - .5) / max(w, 1e-5);
    float linea = 1. - smoothstep(ancho - .6, ancho + .6, d);
    float halo = exp(-d * .42) * .34;
    return (linea + halo) * (1. - smoothstep(.22, .6, w));
  }
  void main(){
    vec3 n = normalize(cross(dFdx(vW), dFdy(vW))); if (n.y < 0.) n = -n;
    float alto = clamp(vH / 5200., 0., 1.), l = luz(vG);
    vec3 S = normalize(vec3(-.66, .40, -.52));                       // sol bajo del noroeste, como en los mapas de relieve
    float sol = max(dot(n, S), 0.), contra = max(dot(n, normalize(vec3(.5, .35, .7))), 0.);
    float brillo = pow(max(dot(n, normalize(normalize(cameraPosition - vW) + S)), 0.), 18.);
    float cara = (.80 * pow(sol, 1.5) * mix(.5, 1., alto) + .10 * contra) * mix(.34, 1., l);
    vec3 c = vec3(.026, .020, .012) + metal(clamp(cara, 0., 1.)) * .92 + LUZ * brillo * .22 * l;
    float k = curva(vH, 500., uGrosor) + .35 * curva(vH, 250., uGrosor * .6) * uCerca;
    float ola = exp(-pow((vH - uPulso) / 260., 2.));
    c += mix(ORO, LUZ, alto * .7 + ola * .5) * k * mix(.10, .52, l) * mix(.62, 1., uCerca) * (mix(.6, 1., alto) + ola * .9);
    c *= mix(.30, 1., lejos(vZ, uLejos, uLejos * 2.1));
    gl_FragColor = vec4(c, 1.);
  }`;

const CINTA_V = /* glsl */`
  attribute vec2 lado; varying vec2 vL; varying float vZ;
  void main(){ vL = lado; vec4 m = modelViewMatrix * vec4(position, 1.); vZ = -m.z; gl_Position = projectionMatrix * m; }`;

/* ---------- Lectura del modelo ---------- */
function leer(buf) {
  const [nV, nT, nB, nR, pR, nO, pO, nS] = new Uint32Array(buf, 0, 8);
  let o = 32;
  const i16 = n => { const a = new Int16Array(buf, o, n); o += n * 2; return a; };
  const u16 = n => { const a = new Uint16Array(buf, o, n); o += n * 2; return a; };
  const xyz = n => { const s = i16(n * 3), f = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) { f[i * 3] = s[i * 3] / 1000; f[i * 3 + 1] = s[i * 3 + 1]; f[i * 3 + 2] = s[i * 3 + 2] / 1000; } return f; };
  const vert = xyz(nV), rios = xyz(pR), mar = xyz(pO), copas = xyz(nS);
  const tri = u16(nT * 3), largoR = u16(nR), largoO = u16(nO);
  const region = new Uint8Array(buf, o, nV * 2);
  o += nV * 2;
  const halo = new Uint8Array(buf, o, 96 * 128);   // distancia al país, 18° x 24° (lon -84..-66, lat 3..-21)
  return { nV, nB, vert, rios, mar, copas, tri, largoR, largoO, region, halo };
}
const alza = f => { const a = f.slice(); for (let i = 1; i < a.length; i += 3) a[i] *= ALTURA; return a; };
function geo(atr, idx) {
  const g = new BufferGeometry();
  for (const k in atr) g.setAttribute(k, new BufferAttribute(...atr[k]));
  if (idx) g.setIndex(new BufferAttribute(idx, 1));
  return g;
}

/* ---------- Escena ---------- */
export async function crearMapa({ canvas, base = '/assets/3d/', permitirSoftware = false }) {
  const renderer = new WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance', failIfMajorPerformanceCaveat: !permitirSoftware });
  renderer.setClearColor(FONDO, 1);
  const res = await fetch(base + 'peru.bin?v=1');
  if (!res.ok) { renderer.dispose(); throw new Error('peru.bin ' + res.status); }
  const m = leer(await res.arrayBuffer());

  const scene = new Scene(), pais = new Group(); scene.add(pais);
  const camera = new PerspectiveCamera(30, 1, 0.5, 160);
  const u = { uR: { value: new Vector3(1, 1, 1) }, uT: { value: 0 }, uPulso: { value: 0 }, uLejos: { value: 40 }, uGrosor: { value: 1 }, uPx: { value: 1 }, uCerca: { value: 0 } };
  const material = (vertexShader, fragmentShader, extra) => new ShaderMaterial({ uniforms: { ...u, ...(extra && extra.uniforms) }, vertexShader, fragmentShader, ...(extra && extra.op) });
  const suma = { transparent: true, blending: AdditiveBlending, depthWrite: false, side: DoubleSide };

  // Relieve
  const pos = alza(m.vert);
  pais.add(new Mesh(geo({ position: [pos, 3], region: [m.region, 2, true] }, m.tri), material(TERRENO_V, TERRENO_F)));

  // Canto del bloque: baja desde el borde y se pierde en negro
  const nB = m.nB, canto = new Float32Array(nB * 6), cl = new Float32Array(nB * 4), ci = new Uint16Array(nB * 6);
  const filo = new Float32Array(nB * 6), fl = new Float32Array(nB * 4);
  for (let i = 0; i < nB; i++) {
    const j = (i + 1) % nB, h = (i + nB - 1) % nB, x = pos[i * 3], y = pos[i * 3 + 1], z = pos[i * 3 + 2];
    let nx = pos[j * 3 + 2] - pos[h * 3 + 2], nz = -(pos[j * 3] - pos[h * 3]); const L = Math.hypot(nx, nz) || 1; nx /= L; nz /= L;
    canto.set([x, y, z, x, -0.5, z], i * 6); cl.set([0, 0, 0, 1], i * 4);
    filo.set([x - nx * 0.022, y + 0.012, z - nz * 0.022, x + nx * 0.022, y + 0.012, z + nz * 0.022], i * 6); fl.set([i, -1, i, 1], i * 4);
    ci.set([i * 2, i * 2 + 1, j * 2, j * 2, i * 2 + 1, j * 2 + 1], i * 6);
  }
  pais.add(new Mesh(geo({ position: [canto, 3], lado: [cl, 2] }, ci), material(CINTA_V, `varying vec2 vL; varying float vZ; uniform float uLejos; ${COMUN}
    void main(){ float a = pow(1. - vL.y, 2.6); gl_FragColor = vec4(vec3(.020,.017,.010) + ORO * a * .42 * mix(.3, 1., lejos(vZ, uLejos, uLejos * 2.)), 1.); }`, { op: { side: DoubleSide } })));
  // Halo dorado alrededor del país
  {
    const tex = new DataTexture(m.halo, 96, 128, RedFormat); tex.magFilter = tex.minFilter = LinearFilter; tex.needsUpdate = true;
    const plano = new PlaneGeometry(18 * K, 24).rotateX(-Math.PI / 2).translate((-75 - LON0) * K, -0.3, LAT0 + 9);
    pais.add(new Mesh(plano, material('varying vec2 vU; void main(){ vU = vec2(uv.x, 1. - uv.y); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      `varying vec2 vU; uniform sampler2D uH; ${COMUN} void main(){ float d = texture2D(uH, vU).r * 2.;
        gl_FragColor = vec4(mix(BRONCE, ORO, exp(-d * 3.)) * (exp(-d * 4.2) * .50 + exp(-d * 1.7) * .13) * (1. - smoothstep(1.5, 2., d)) * (.88 + .12 * sin(uT * .6)), 1.); }`, { uniforms: { uH: { value: tex } }, op: suma })));
  }
  pais.add(new Mesh(geo({ position: [filo, 3], lado: [fl, 2] }, ci), material(CINTA_V, `varying vec2 vL; varying float vZ; uniform float uLejos; ${COMUN}
    void main(){ float a = 1. - abs(vL.y) * .55; gl_FragColor = vec4(mix(ORO, LUZ, .35) * a * .85 * mix(.25, 1., lejos(vZ, uLejos, uLejos * 2.)), 1.); }`, { op: suma })));

  // Ríos: cintas finas con un destello que avanza
  {
    const v = [], l = [], ix = []; let a = 0;
    for (const n of m.largoR) {
      const b0 = v.length / 3;
      for (let i = 0; i < n; i++) {
        const c = (a + i) * 3, p = (a + Math.max(i - 1, 0)) * 3, q = (a + Math.min(i + 1, n - 1)) * 3;
        let nx = m.rios[q + 2] - m.rios[p + 2], nz = -(m.rios[q] - m.rios[p]); const L = Math.hypot(nx, nz) || 1; nx = nx / L * 0.019; nz = nz / L * 0.019;
        const y = m.rios[c + 1] * ALTURA + 0.012, x = m.rios[c], z = m.rios[c + 2];
        v.push(x - nx, y, z - nz, x + nx, y, z + nz); l.push(i * 0.07, -1, i * 0.07, 1);
        if (i < n - 1) { const k = b0 + i * 2; ix.push(k, k + 1, k + 2, k + 2, k + 1, k + 3); }
      }
      a += n;
    }
    pais.add(new Mesh(geo({ position: [new Float32Array(v), 3], lado: [new Float32Array(l), 2] }, new Uint16Array(ix)), material(CINTA_V, `varying vec2 vL; varying float vZ; uniform float uLejos; ${COMUN}
      void main(){ float d = pow(.5 + .5 * sin(vL.x * 2.1 - uT * .9), 10.); float a = (1. - abs(vL.y) * .7) * mix(.16, .78, uR.z) * (.62 + d);
        gl_FragColor = vec4(mix(ORO, LUZ, d * .7) * a * mix(.2, 1., lejos(vZ, uLejos, uLejos * 2.)), 1.); }`, { op: { ...suma, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 } })));
  }

  // Fondo del Pacífico: curvas tenues que se apagan mar adentro
  {
    const v = [], d = []; let a = 0;
    for (const n of m.largoO) { for (let i = 0; i < n - 1; i++) for (const k of [a + i, a + i + 1]) { v.push(m.mar[k * 3], -0.12, m.mar[k * 3 + 2]); d.push(m.mar[k * 3 + 1] / 2300, 0); } a += n; }
    pais.add(new LineSegments(geo({ position: [new Float32Array(v), 3], lado: [new Float32Array(d), 2] }), material(CINTA_V, `varying vec2 vL; varying float vZ; ${COMUN}
      void main(){ gl_FragColor = vec4(ORO * pow(1. - clamp(vL.x, 0., 1.), 1.5) * mix(.10, .46, uR.x), 1.); }`, { op: suma })));
  }

  // Selva: copas de árboles como puntos de luz
  pais.add(new Points(geo({ position: [alza(m.copas), 3] }), material(`uniform float uPx; uniform float uT; varying float vA; varying float vZ;
      void main(){ vec4 q = modelViewMatrix * vec4(position, 1.); vZ = -q.z; vA = .55 + .45 * sin(uT * .8 + position.x * 9.1 + position.z * 13.7);
        gl_PointSize = clamp(44. * uPx / vZ, 1.3 * uPx, 6. * uPx); gl_Position = projectionMatrix * q; }`,
    `varying float vA; varying float vZ; ${COMUN}
      void main(){ float r = length(gl_PointCoord - .5); float a = smoothstep(.5, .08, r) * vA * mix(.10, .62, uR.z); gl_FragColor = vec4(mix(ORO, LUZ, vA * .4) * a, 1.); }`, { op: suma })));

  // Balizas de las tres paradas
  const balizas = Object.keys(PARADAS).map((k, i) => {
    const uA = { value: 0.7 }, g = new Group(), p = PARADAS[k]; g.position.copy(p);
    const plano = new PlaneGeometry(1.5, 1.5); plano.rotateX(-Math.PI / 2);
    const aro = new Mesh(plano, material('varying vec2 vU; void main(){ vU = uv - .5; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      `varying vec2 vU; uniform float uA; ${COMUN} void main(){ float r = length(vU) * 2., f = fract(uT * .32 + ${(i * 0.33).toFixed(2)});
        float a = smoothstep(.05, .0, abs(r - f)) * (1. - f) * .9 + smoothstep(.16, .02, r) + exp(-r * 5.) * .5; gl_FragColor = vec4(LUZ * a * uA * step(r, 1.), 1.); }`, { uniforms: { uA }, op: { ...suma, depthTest: false } }));
    aro.position.y = 0.05; g.add(aro);
    const haz = new Mesh(new PlaneGeometry(0.14, 1.5).translate(0, 0.75, 0), material('varying vec2 vU; void main(){ vU = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      `varying vec2 vU; uniform float uA; ${COMUN} void main(){ float x = abs(vU.x - .5) * 2.; float a = (exp(-x * 7.) + exp(-x * x * 5.) * .22) * pow(1. - vU.y, 1.4) * (1. - smoothstep(.8, 1., x)); gl_FragColor = vec4(LUZ * a * uA, 1.); }`, { uniforms: { uA }, op: { ...suma, depthTest: false } }));
    g.add(haz); pais.add(g);
    return { k, g, haz, uA, punta: new Vector3(p.x, p.y + 0.9, p.z) };
  });

  /* ---------- Cámara ---------- */
  let W = 1, H = 1, tomas = TOMAS.escritorio, enc = ENCUADRE.escritorio, factor = 1, meta = 0, p = 0, reloj = 0;
  const ojo = new Vector3(), mira = new Vector3(), v3 = new Vector3();
  const mez = (a, b, t) => a + (b - a) * t;
  const suave = t => t * t * (3 - 2 * t);

  function tamano(dpr) {
    W = canvas.clientWidth || 1; H = canvas.clientHeight || 1;
    const vertical = W / H < 0.9;
    tomas = vertical ? TOMAS.movil : TOMAS.escritorio; enc = vertical ? ENCUADRE.movil : ENCUADRE.escritorio;
    // En pantallas más angostas que la de referencia, la cámara se aleja para que el mapa no se corte.
    factor = vertical ? Math.max(1, 0.46 / (W / H)) : Math.max(1, 1.6 / (W / H));
    u.uPx.value = dpr; u.uGrosor.value = 0.55 * dpr;
    renderer.setPixelRatio(dpr); renderer.setSize(W, H, false);
    camera.aspect = W / H; camera.setViewOffset(W, H, (0.5 - enc[0]) * W, (0.5 - enc[1]) * H, W, H);
  }

  function cuadro(dt) {
    reloj += dt; p += (meta - p) * (1 - Math.exp(-dt * 4.2)); if (Math.abs(meta - p) < 1e-4) p = meta;
    const i = Math.min(Math.floor(p), 2), f = suave(Math.min(Math.max(p - i, 0), 1)), a = tomas[i], b = tomas[i + 1];
    mira.set(mez(a.t[0], b.t[0], f), mez(a.t[1], b.t[1], f), mez(a.t[2], b.t[2], f));
    const quieto = Math.max(0, 1 - p), arco = Math.sin(f * Math.PI) * (i ? 3.2 : 0);          // sube un poco entre paradas
    const d = (mez(a.d, b.d, f) + arco) * factor;
    const e = (mez(a.e, b.e, f) + Math.sin(reloj * 0.17) * (0.6 + quieto * 1.2)) * Math.PI / 180;
    const g = (mez(a.g, b.g, f) + Math.sin(reloj * 0.11) * (1.6 + quieto * 4.4)) * Math.PI / 180;   // deriva lenta
    ojo.set(Math.sin(g) * Math.cos(e), Math.sin(e), Math.cos(g) * Math.cos(e)).multiplyScalar(d).add(mira);
    camera.position.copy(ojo); camera.lookAt(mira); camera.updateMatrixWorld();
    u.uCerca.value = Math.min(p, 1); u.uT.value = reloj; u.uLejos.value = d * 1.02; u.uPulso.value = -600 + (reloj * 620) % 8200;
    u.uR.value.set(mez(a.r[0], b.r[0], f), mez(a.r[1], b.r[1], f), mez(a.r[2], b.r[2], f));
    balizas.forEach((q, n) => {
      const activa = Math.max(0, 1 - Math.abs(p - (n + 1)) * 1.6);
      q.uA.value = Math.max(quieto * 0.8, activa);
      const esc = mez(0.5, 1.15, quieto); q.g.scale.setScalar(esc);
      q.haz.rotation.y = Math.atan2(ojo.x - q.g.position.x, ojo.z - q.g.position.z);
    });
    renderer.render(scene, camera);
  }

  /* Posición en pantalla (px) de cada parada, para las etiquetas HTML. */
  function etiquetas() {
    return balizas.map(q => { v3.copy(q.g.position); v3.y += 1.5 * q.g.scale.x; v3.project(camera); return { k: q.k, x: (v3.x + 1) / 2 * W, y: (1 - v3.y) / 2 * H, a: q.uA.value }; });
  }

  // Los shaders se compilan en segundo plano (donde el equipo lo permite) para no trabar la página.
  tamano(1);
  if (renderer.extensions.has('KHR_parallel_shader_compile')) await renderer.compileAsync(scene, camera);

  return {
    tamano, cuadro, etiquetas,
    ir(n, ya) { meta = Math.min(Math.max(n, 0), 3); if (ya) p = meta; },
    progreso: () => p,
    destruir() { renderer.dispose(); renderer.forceContextLoss(); }
  };
}
