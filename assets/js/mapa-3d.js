/* QORI AI · Mapa 3D del Perú (fase 2).
   Terreno real: relieve (SRTM / GMTED2010 / ETOPO1) y cobertura (Natural Earth), dominio público.
   Las imágenes de /assets/3d/ se generan con tools/mapa-3d/generar_terreno.py; el sol y las sombras
   ya vienen pintados en la textura. three.js va dentro del repo.
   Lo carga /assets/js/inicio.js cuando la página ya es interactiva. Aquí no hay textos ni botones.

   Paradas del recorrido (p = 0..3):  0 país completo, en oro · 1 Costa · 2 Sierra · 3 Selva.
   Para mover la cámara: TOMAS. Para cambiar cielo y ambiente de cada parada: AMBIENTE. */
import {
  WebGLRenderer, Scene, PerspectiveCamera, Mesh, BufferGeometry, BufferAttribute, ShaderMaterial, Vector3, Color,
  Texture, LinearFilter, LinearMipmapLinearFilter
} from './vendor/three-qori.min.js?v=2';

const ALTURA = 0.000135;         // unidades por metro (1 unidad = 1 grado): relieve exagerado unas 15 veces
const LON0 = -75, LAT0 = -9.2, K = Math.cos(LAT0 * Math.PI / 180);
const CAJA = [-84, -66, -21, 3]; // lon y lat que cubren las imágenes del terreno

const punto = (lon, lat, m) => new Vector3((lon - LON0) * K, m * ALTURA, LAT0 - lat);
export const PARADAS = {
  costa: punto(-77.04, -12.05, 200),
  sierra: punto(-71.97, -13.52, 3700),
  selva: punto(-73.25, -3.75, 150)
};

/* Cámara: mira a "t" desde una distancia "d"; "e" = altura sobre el horizonte y "g" = giro, en grados
   (g 0 = desde el sur, negativo = desde el Pacífico). */
const TOMAS = {
  escritorio: [
    { t: [0.1, 0, 0.25], d: 35.5, e: 57, g: -9 },
    { t: [-1.3, 0.05, 3.3], d: 7, e: 21, g: 18 },
    { t: [3.0, 0.45, 4.0], d: 6.5, e: 22, g: 38 },
    { t: [1.7, 0, -5.0], d: 6.4, e: 25, g: -10 }
  ],
  movil: [
    { t: [0, 0, 0.25], d: 64, e: 60, g: -7 },
    { t: [-1.75, 0.05, 2.75], d: 11.5, e: 17.5, g: 14 },
    { t: [2.75, 0.5, 3.8], d: 10, e: 18, g: 36 },
    { t: [1.6, 0, -5.1], d: 9.5, e: 22, g: -10 }
  ]
};
/* Dónde queda el centro de la toma dentro de la pantalla (0.5, 0.5 = centro). */
const ENCUADRE = { escritorio: [[0.69, 0.51], [0.71, 0.56], [0.77, 0.55], [0.79, 0.55]], movil: [[0.5, 0.33], [0.5, 0.30], [0.5, 0.30], [0.5, 0.30]] };

/* Cielo alto, horizonte (también es la bruma de lejos), cuánta bruma, y neblina baja de selva. */
const AMBIENTE = [
  { alto: '#050505', horizonte: '#0E0A06', tinte: '#FFFFFF', bruma: 0, niebla: 0 },
  { alto: '#5E8FA8', horizonte: '#F4B887', tinte: '#FFF4E2', bruma: 1, niebla: 0 },
  { alto: '#3E84BA', horizonte: '#BFDBE9', tinte: '#FFFFFF', bruma: 1, niebla: 0 },
  { alto: '#5E8F7E', horizonte: '#D3DFCB', tinte: '#D6E6CE', bruma: .85, niebla: .8 }
].map(a => ({ ...a, alto: new Color().setStyle(a.alto, ''), horizonte: new Color().setStyle(a.horizonte, ''), tinte: new Color().setStyle(a.tinte, '') }));

/* ---------- Shaders (colores ya en espacio de pantalla) ---------- */
const TERRENO_V = /* glsl */`
  uniform sampler2D uAlturas; varying vec2 vU; varying vec3 vW; varying float vD;
  void main(){
    vU = position.xy; vec2 c = clamp(vU, 0., 1.), o = abs(vU - .5) - .5; float h = texture2D(uAlturas, c).r * (1. - smoothstep(-.035, -.004, max(o.x, o.y)));      // en el borde de los datos, el relieve baja a cero
    float lon = mix(${CAJA[0].toFixed(1)}, ${CAJA[1].toFixed(1)}, vU.x), lat = mix(${CAJA[2].toFixed(1)}, ${CAJA[3].toFixed(1)}, vU.y);
    vW = vec3((lon - (${LON0.toFixed(1)})) * ${K.toFixed(6)}, h * h * ${(6500 * ALTURA).toFixed(5)}, ${LAT0.toFixed(1)} - lat);
    vec4 m = modelViewMatrix * vec4(vW, 1.); vD = -m.z; gl_Position = projectionMatrix * m;
  }`;
const TERRENO_F = /* glsl */`
  varying vec2 vU; varying vec3 vW; varying float vD;
  uniform sampler2D uTerreno, uMascara, uAlturas, uFrontera; uniform vec3 uHorizonte, uOrigen, uTinte;
  uniform float uNatural, uBruma, uNiebla, uLejos, uT, uCerca;
  float azar(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
  float ruido(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
    return mix(mix(azar(i), azar(i + vec2(1, 0)), f.x), mix(azar(i + vec2(0, 1)), azar(i + vec2(1, 1)), f.x), f.y); }
  float nubes(vec2 p){ return ruido(p) * .55 + ruido(p * 2.1 + 7.) * .28 + ruido(p * 4.3 + 19.) * .17; }
  const vec3 NOCHE = vec3(.055, .039, .024);
  vec3 oro(float l){                                                // relieve fundido en oro cálido, sin brillo de neón
    vec3 c = mix(vec3(.055,.034,.014), vec3(.36,.215,.065), smoothstep(.05, .34, l));
    c = mix(c, vec3(.80,.565,.215), smoothstep(.28, .62, l)); return mix(c, vec3(1.,.90,.68), smoothstep(.60, .98, l)); }
  void main(){
    vec2 u = clamp(vU, 0., 1.);
    vec3 nat = texture2D(uTerreno, u).rgb, m = texture2D(uMascara, u).rgb; float fr = texture2D(uFrontera, u).r;
    vec2 s = abs(vU - .5) - .5; float ext = smoothstep(-.05, .0, max(s.x, s.y));      // fuera de los datos: mar o selva lisos
    nat = mix(nat, mix(vec3(.17,.30,.19), vec3(.075,.29,.44), 1. - smoothstep(-.04, .06, vU.x - mix(.80, .33, clamp(vU.y, 0., 1.)))), ext);
    float fb = fwidth(fr), dentro = smoothstep(.5 - fb, .5 + fb, fr), agua = m.g;
    vec2 g = vW.xz * 58.; float grano = (ruido(g) - ruido(g + vec2(.55, .35))) * .6 + (ruido(g * 2.3) - ruido(g * 2.3 + vec2(.5, .3))) * .4;
    nat *= 1. + grano * mix(.34, .62, m.b) * uCerca * (1. - agua) * (1. - ext);      // copas y rocas finas, con la luz del mismo lado
    float l = dot(nat, vec3(.30, .58, .12));
    // El color natural nace en la costa y se extiende por el país
    float r = distance(vW.xz, uOrigen.xz) / 17. + (ruido(vW.xz * .8) - .5) * .10;
    float n = smoothstep(r - .08, r + .14, uNatural * 1.5 - .10); n = max(n, smoothstep(.86, 1., uNatural));
    float cerca = 1. - clamp((.5 - fr) * 2., 0., 1.);
    vec3 dorado = mix(NOCHE + vec3(.20, .125, .045) * pow(cerca, 6.) * (.45 + l), oro(l), dentro);      // afuera, solo un resplandor cálido
    nat *= uTinte; vec3 fuera = mix(vec3(l), nat, .84) * .90;
    vec3 c = mix(dorado, mix(fuera, nat, max(dentro, step(.5, agua) * .85)), n);
    // Curvas de nivel: muy finas y tenues
    float h = texture2D(uAlturas, u).r; h = h * h * 13.; float w = fwidth(h), q = abs(fract(h - .5) - .5) / max(w, 1e-4);
    c += vec3(1., .86, .58) * (1. - smoothstep(.0, 1.1, q)) * (1. - smoothstep(.10, .45, w)) * dentro * mix(.13, .07, n) * step(.35, h);
    // Frontera: una línea dorada fina
    c = mix(c, vec3(.97, .80, .46), (1. - smoothstep(fb * .6, fb * 1.8, abs(fr - .5))) * mix(.55, .28, n) * (1. - ext));
    // Neblina baja sobre la selva
    float nb = smoothstep(.40, .78, nubes(vW.xz * 1.15 + vec2(uT * .012, uT * .005))) * m.b * uNiebla;
    c = mix(c, vec3(.87, .92, .86), nb * .62);
    // Bruma: lo lejano se funde con el horizonte
    float f = (1. - exp(-pow(max(vD - uLejos * .92, 0.) / (uLejos * .95), 1.35))) * uBruma;
    c = mix(c, uHorizonte, f * n);
    gl_FragColor = vec4(c, 1.);
  }`;
const CIELO_F = /* glsl */`
  varying vec2 vS; uniform vec3 uAlto, uHorizonte; uniform float uLinea;
  void main(){ gl_FragColor = vec4(mix(uHorizonte, uAlto, smoothstep(uLinea, 1.05, vS.y)), 1.); }`;

function geometria(nx, ny) {
  const p = new Float32Array(nx * ny * 3), ix = new Uint32Array((nx - 1) * (ny - 1) * 6);
  const u = (i, n) => i === 0 ? -1.6 : i === n - 1 ? 2.6 : (i - 1) / (n - 3);       // el primer y último anillo van muy lejos: son el horizonte
  let k = 0;
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { p[k++] = u(i, nx); p[k++] = u(j, ny); p[k++] = 0; }
  k = 0;
  for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) { const a = j * nx + i, b = a + 1, c = a + nx, d = c + 1; ix[k++] = a; ix[k++] = b; ix[k++] = c; ix[k++] = b; ix[k++] = d; ix[k++] = c; }
  const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(p, 3)); g.setIndex(new BufferAttribute(ix, 1)); return g;
}
async function imagen(url) {
  const img = new Image(); img.src = url; await img.decode(); return img;
}

/* ---------- Escena ---------- */
export async function crearMapa({ canvas, base = '/assets/3d/', permitirSoftware = false, ligero = false }) {
  const renderer = new WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance', failIfMajorPerformanceCaveat: !permitirSoftware });
  renderer.setClearColor(0x050505, 1);
  let imgs;
  try { imgs = await Promise.all([ligero ? 'terreno-movil' : 'terreno', 'mascara', 'alturas', 'frontera'].map(n => imagen(`${base}${n}.webp?v=1`))); }
  catch (e) { renderer.dispose(); throw e; }
  const tex = imgs.map((im, i) => { const t = new Texture(im); t.minFilter = i > 1 ? LinearFilter : LinearMipmapLinearFilter; t.magFilter = LinearFilter; t.generateMipmaps = i < 2; t.anisotropy = i ? 1 : Math.min(8, renderer.capabilities.getMaxAnisotropy()); t.needsUpdate = true; return t; });

  const scene = new Scene(), camera = new PerspectiveCamera(30, 1, 0.5, 220);
  const u = {
    uTerreno: { value: tex[0] }, uMascara: { value: tex[1] }, uAlturas: { value: tex[2] }, uFrontera: { value: tex[3] }, uTinte: { value: new Color(1, 1, 1) },
    uAlto: { value: new Color() }, uHorizonte: { value: new Color() }, uOrigen: { value: PARADAS.costa },
    uNatural: { value: 0 }, uBruma: { value: 0 }, uNiebla: { value: 0 }, uLejos: { value: 40 }, uT: { value: 0 }, uCerca: { value: 0 }, uLinea: { value: 0.5 }
  };
  const cg = new BufferGeometry(); cg.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
  const cielo = new Mesh(cg, new ShaderMaterial({ uniforms: u, depthTest: false, depthWrite: false, vertexShader: 'varying vec2 vS; void main(){ vS = position.xy * .5 + .5; gl_Position = vec4(position.xy, 1., 1.); }', fragmentShader: CIELO_F }));
  cielo.frustumCulled = false; cielo.renderOrder = -1; scene.add(cielo);
  const terreno = new Mesh(ligero ? geometria(194, 258) : geometria(386, 514), new ShaderMaterial({ uniforms: u, vertexShader: TERRENO_V, fragmentShader: TERRENO_F }));
  terreno.frustumCulled = false; scene.add(terreno);

  /* ---------- Cámara ---------- */
  let W = 1, H = 1, tomas = TOMAS.escritorio, enc = ENCUADRE.escritorio, factor = 1, meta = 0, p = 0, reloj = 0, deriva = 1;
  const ojo = new Vector3(), mira = new Vector3(), v3 = new Vector3();
  const mez = (a, b, t) => a + (b - a) * t;
  const suave = t => t * t * t * (t * (t * 6 - 15) + 10);

  function tamano(dpr) {
    W = canvas.clientWidth || 1; H = canvas.clientHeight || 1;
    const vertical = W / H < 0.9;
    tomas = vertical ? TOMAS.movil : TOMAS.escritorio; enc = vertical ? ENCUADRE.movil : ENCUADRE.escritorio;
    // En pantallas más angostas que la de referencia, la cámara se aleja para que el mapa no se corte.
    factor = vertical ? Math.max(1, 0.46 / (W / H)) : Math.max(1, 1.6 / (W / H));
    renderer.setPixelRatio(dpr); renderer.setSize(W, H, false); camera.aspect = W / H;
  }

  /* Dibuja un cuadro. Devuelve true mientras algo se siga moviendo. */
  function cuadro(dt) {
    const quieto = Math.max(0, 1 - p * 3);                   // la deriva lenta solo existe en la portada
    deriva += (quieto - deriva) * (1 - Math.exp(-dt * 3)); reloj += dt * deriva;
    p += (meta - p) * (1 - Math.exp(-dt * 4.6)); if (Math.abs(meta - p) < 4e-4) p = meta;
    const i = Math.min(Math.floor(p), 2), f = suave(Math.min(Math.max(p - i, 0), 1)), a = tomas[i], b = tomas[i + 1], A = AMBIENTE[i], B = AMBIENTE[i + 1];
    mira.set(mez(a.t[0], b.t[0], f), mez(a.t[1], b.t[1], f), mez(a.t[2], b.t[2], f));
    const arco = Math.sin(f * Math.PI) * (i ? 3.4 : 0);                                   // sube un poco entre paradas
    const d = (mez(a.d, b.d, f) + arco) * factor;
    const e = (mez(a.e, b.e, f) + arco * 1.6 + Math.sin(reloj * 0.17) * 1.6 * deriva) * Math.PI / 180;
    const g = (mez(a.g, b.g, f) + Math.sin(reloj * 0.11) * 5.5 * deriva) * Math.PI / 180;
    ojo.set(Math.sin(g) * Math.cos(e), Math.sin(e), Math.cos(g) * Math.cos(e)).multiplyScalar(d).add(mira);
    camera.position.copy(ojo); camera.lookAt(mira);
    camera.setViewOffset(W, H, (0.5 - mez(enc[i][0], enc[i + 1][0], f)) * W, (0.5 - mez(enc[i][1], enc[i + 1][1], f)) * H, W, H);
    camera.updateMatrixWorld();
    u.uAlto.value.lerpColors(A.alto, B.alto, f); u.uHorizonte.value.lerpColors(A.horizonte, B.horizonte, f); u.uTinte.value.lerpColors(A.tinte, B.tinte, f);
    u.uNatural.value = Math.min(p * 1.35, 1); u.uBruma.value = mez(A.bruma, B.bruma, f); u.uNiebla.value = mez(A.niebla, B.niebla, f);
    u.uLejos.value = d; u.uT.value = reloj; u.uCerca.value = Math.min(p, 1);
    v3.copy(mira).sub(ojo); v3.y = 0; v3.normalize().multiplyScalar(150).add(ojo); v3.y = 0; v3.project(camera); u.uLinea.value = Math.min(Math.max(v3.y * .5 + .5, 0), 1);
    renderer.render(scene, camera);
    return p !== meta || deriva > .01;
  }

  /* Posición en pantalla (px) de cada parada, para las etiquetas HTML. */
  function etiquetas() {
    return Object.keys(PARADAS).map((k, n) => {
      v3.copy(PARADAS[k]).project(camera);
      return { k, x: (v3.x + 1) / 2 * W, y: (1 - v3.y) / 2 * H, a: Math.max(0, 1 - p * 3, 1 - Math.abs(p - (n + 1)) * 4) };
    });
  }

  tamano(1);
  if (renderer.extensions.has('KHR_parallel_shader_compile')) await renderer.compileAsync(scene, camera);

  return {
    tamano, cuadro, etiquetas,
    ir(n, ya) { meta = Math.min(Math.max(n, 0), 3); if (ya) p = meta; },
    progreso: () => p,
    probar(i, t, amb) { if (t) for (const q of [TOMAS.escritorio, TOMAS.movil]) Object.assign(q[i], t); if (amb) for (const k in amb) AMBIENTE[i][k] = k === 'alto' || k === 'horizonte' || k === 'tinte' ? new Color().setStyle(amb[k], '') : amb[k]; },
    destruir() { tex.forEach(t => t.dispose()); renderer.dispose(); renderer.forceContextLoss(); }
  };
}
