/* QORI AI · Mapa 3D del Perú (fase 2).
   Terreno real: relieve (SRTM / GMTED2010 / ETOPO1) y cobertura (Natural Earth), dominio público.
   Las imágenes de /assets/3d/ se generan con tools/mapa-3d/generar_terreno.py; el sol y las sombras
   ya vienen pintados en la textura. three.js va dentro del repo.
   Lo carga /assets/js/inicio.js cuando la página ya es interactiva. Los pines salen de _data/pines.yml (pines.js).

   Paradas del recorrido (p = 0..3):  0 país completo, en oro · 1 Costa · 2 Sierra · 3 Selva.
   Para mover la cámara: TOMAS. Para cambiar cielo y ambiente de cada parada: AMBIENTE. */
import {
  WebGLRenderer, Scene, PerspectiveCamera, Mesh, BufferGeometry, BufferAttribute, ShaderMaterial, Vector3, Color,
  Texture, LinearFilter, LinearMipmapLinearFilter
} from './vendor/three-qori.min.js?v=3';
import { PINES } from './pines.js';
export { crearRotulo } from './ciudades.js?v=3';

const ALTURA = 0.000135;         // unidades por metro (1 unidad = 1 grado): relieve exagerado unas 15 veces
const LON0 = -75, LAT0 = -9.2, K = Math.cos(LAT0 * Math.PI / 180);
const CAJA = [-84, -66, -21, 3]; // lon y lat que cubren las imágenes del terreno

const punto = (lon, lat, m) => new Vector3((lon - LON0) * K, m * ALTURA, LAT0 - lat);
export const PARADAS = {        // dónde va el nombre de cada región en la portada: sin tapar ningún pin
  costa: punto(-78.95, -11.45, 0),
  sierra: punto(-71.97, -13.52, 3700),
  selva: punto(-74.7, -5.5, 150)
};
const LIMA = punto(-77.04, -12.05, 200);      // de aquí nace el color natural

/* Cámara: mira a "t" desde una distancia "d"; "e" = altura sobre el horizonte y "g" = giro, en grados
   (g 0 = desde el sur, negativo = desde el Pacífico). Cada parada se encuadra para que se vean los pines de su región.
   Si se cambia una toma, hay que volver a sacar su imagen fija (assets/img/recorrido/mapa-*.webp). */
const TOMAS = {
  escritorio: [
    { t: [0.1, 0, 0.25], d: 35.5, e: 57, g: -9 },
    { t: [-1.93, 0.05, 2.97], d: 7.7, e: 21.7, g: 17.5 },
    { t: [2.5, 0.45, 4.48], d: 8, e: 23, g: 36 },
    { t: [-0.45, 0, -1.1], d: 7.4, e: 24.8, g: -6 }
  ],
  movil: [
    { t: [0, 0, 0.25], d: 64, e: 60, g: -7 },
    { t: [-1.62, 0.05, 4.6], d: 17, e: 15, g: 9 },
    { t: [4.43, 0.5, 6.24], d: 13.7, e: 15.0, g: 38 },
    { t: [-0.92, 0, -2.82], d: 11.6, e: 19.5, g: -18 }
  ]
};
/* Dónde queda el centro de la toma dentro de la pantalla (0.5, 0.5 = centro). */
const ENCUADRE = { escritorio: [[0.69, 0.51], [0.71, 0.56], [0.77, 0.55], [0.79, 0.55]], movil: [[0.5, 0.33], [0.5, 0.30], [0.5, 0.30], [0.5, 0.30]] };

/* Cielo alto, horizonte (también es la bruma de lejos), cuánta bruma, y neblina baja de selva. */
const AMBIENTE = [
  { alto: '#050505', horizonte: '#060605', tinte: '#FFFFFF', bruma: 0, niebla: 0 },
  { alto: '#5E8FA8', horizonte: '#F4B887', tinte: '#FFF4E2', bruma: 1, niebla: 0 },
  { alto: '#3E84BA', horizonte: '#BFDBE9', tinte: '#FFFFFF', bruma: 1, niebla: 0 },
  { alto: '#5E8F7E', horizonte: '#D3DFCB', tinte: '#D6E6CE', bruma: .85, niebla: .8 }
].map(a => ({ ...a, alto: new Color().setStyle(a.alto, ''), horizonte: new Color().setStyle(a.horizonte, ''), tinte: new Color().setStyle(a.tinte, '') }));

/* ---------- Shaders (colores ya en espacio de pantalla) ---------- */
const TERRENO_V = /* glsl */`
  uniform sampler2D uAlturas; varying vec2 vU; varying vec3 vW; varying float vD;
  //#v0
  void main(){
    vU = position.xy; vec2 c = clamp(vU, 0., 1.), o = abs(vU - .5) - .5; float h = texture2D(uAlturas, c).r * (1. - smoothstep(-.035, -.004, max(o.x, o.y)));      // en el borde de los datos, el relieve baja a cero
    //#v1
    float lon = mix(${CAJA[0].toFixed(1)}, ${CAJA[1].toFixed(1)}, vU.x), lat = mix(${CAJA[2].toFixed(1)}, ${CAJA[3].toFixed(1)}, vU.y);
    vW = vec3((lon - (${LON0.toFixed(1)})) * ${K.toFixed(6)}, h * h * ${(6500 * ALTURA).toFixed(5)}, ${LAT0.toFixed(1)} - lat);
    vec4 m = modelViewMatrix * vec4(vW, 1.); vD = -m.z; gl_Position = projectionMatrix * m;
  }`;
const TERRENO_F = /* glsl */`
  varying vec2 vU; varying vec3 vW; varying float vD;
  uniform sampler2D uTerreno, uMascara, uAlturas, uFrontera; uniform vec3 uHorizonte, uOrigen, uTinte;
  uniform float uNatural, uBruma, uNiebla, uLejos, uT, uCerca, uBorde;
  float azar(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
  float ruido(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
    return mix(mix(azar(i), azar(i + vec2(1, 0)), f.x), mix(azar(i + vec2(0, 1)), azar(i + vec2(1, 1)), f.x), f.y); }
  float nubes(vec2 p){ return ruido(p) * .55 + ruido(p * 2.1 + 7.) * .28 + ruido(p * 4.3 + 19.) * .17; }
  const vec3 NOCHE = vec3(.024, .022, .019);
  vec3 oro(float t){                                                // metal: bronce hondo en la sombra, oro limpio en la luz y un filo casi blanco en las cumbres
    vec3 c = mix(vec3(.050, .031, .008), vec3(.40, .270, .062), smoothstep(.0, .34, t));
    c = mix(c, vec3(.78, .580, .165), smoothstep(.26, .56, t)); c = mix(c, vec3(.957, .800, .335), smoothstep(.50, .80, t)); return mix(c, vec3(1., .955, .77), smoothstep(.80, 1.12, t)); }
  //#f0
  void main(){
    vec2 u = clamp(vU, 0., 1.);
    vec3 nat = texture2D(uTerreno, u).rgb, m = texture2D(uMascara, u).rgb; float fr = texture2D(uFrontera, u).r;
    vec2 s = abs(vU - .5) - .5; float ext = smoothstep(-.05, .0, max(s.x, s.y));      // fuera de los datos: mar o selva lisos
    nat = mix(nat, mix(vec3(.17,.30,.19), vec3(.075,.29,.44), 1. - smoothstep(-.04, .06, vU.x - mix(.80, .33, clamp(vU.y, 0., 1.)))), ext);
    float fb = fwidth(fr), dentro = smoothstep(.5 - fb, .5 + fb, fr), agua = m.g;
    vec2 g = vW.xz * 58.; float grano = (ruido(g) - ruido(g + vec2(.55, .35))) * .6 + (ruido(g * 2.3) - ruido(g * 2.3 + vec2(.5, .3))) * .4;
    nat *= 1. + grano * mix(.34, .62, m.b) * uCerca * (1. - agua) * (1. - ext);      // copas y rocas finas, con la luz del mismo lado
    //#f1
    float l = dot(nat, vec3(.30, .58, .12));
    // El color natural nace en la costa y se extiende por el país
    float r = distance(vW.xz, uOrigen.xz) / 17. + (ruido(vW.xz * .8) - .5) * .10;
    float n = smoothstep(r - .08, r + .14, uNatural * 1.5 - .10); n = max(n, smoothstep(.86, 1., uNatural));
    float cerca = 1. - clamp((.5 - fr) * 2., 0., 1.);
    // Portada en negro y oro. El tono sale del relieve (lo que cada punto se aparta de su entorno), no del color del suelo: así brillan las crestas y no los desiertos.
    float alt = texture2D(uAlturas, u).r, entorno = dot(texture2D(uTerreno, u, 4.5).rgb, vec3(.30, .58, .12)); vec2 lej = (vW.xz - vec2(.1, .25)) / vec2(8.5, 11.);
    float monte = smoothstep(.22, .55, alt), brillo = dot(vW.xz, vec2(.60, .80)) + 3.6;
    float metal = .435 + (l - entorno) * mix(1.15, 1.8, monte) + monte * .075 + .085 * exp(-brillo * brillo * .07) - dot(vW.xz, vec2(.004, .004));      // y un reflejo ancho, como en una plancha de metal
    vec3 dorado = mix(NOCHE + vec3(.100, .072, .022) * exp(-dot(lej, lej) * 2.4) + vec3(.66, .47, .13) * pow(cerca, 9.), oro(metal), dentro);      // detrás del mapa, una luz cálida y suave
    //#f2
    nat *= uTinte; vec3 fuera = mix(vec3(l), nat, .84) * .90;
    vec3 c = mix(dorado, mix(fuera, nat, max(dentro, step(.5, agua) * .85)), n);
    // Curvas de nivel: muy finas y tenues
    float h = alt * alt * 13.; float w = fwidth(h), q = abs(fract(h - .5) - .5) / max(w, 1e-4);
    c += vec3(1., .86, .58) * (1. - smoothstep(.0, 1.1, q)) * (1. - smoothstep(.10, .45, w)) * dentro * mix(.13, .07, n) * uBorde * step(.35, h);
    // Frontera: una línea dorada fina
    c = mix(c, mix(vec3(1., .885, .53), vec3(.97, .80, .46), n), (1. - smoothstep(fb * .6, fb * mix(1.5, 1.8, n), abs(fr - .5))) * mix(.95, .28, n) * (1. - ext) * uBorde);
    //#f3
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

/* ---------- Pines de ciudades: un solo dibujo para todos, siempre del mismo tamaño en pantalla ---------- */
const PIN_V = /* glsl */`
  attribute vec2 aEsq; attribute vec3 aDato; varying vec2 vP; varying float vA, vSel; uniform vec3 uVer; uniform vec2 uPant; uniform float uPin, uSel, uLejos, uBruma;
  void main(){
    float ver = aDato.x < .5 ? uVer.x : aDato.x < 1.5 ? uVer.y : uVer.z, t = clamp(ver * 1.5 - aDato.y * .5, 0., 1.); vSel = step(abs(aDato.z - uSel), .5);
    vec4 c = projectionMatrix * modelViewMatrix * vec4(position, 1.);
    float lejos = 1. - smoothstep(1.35, 2.1, c.w / uLejos) * uBruma; vA = t * lejos;
    float h = uPin * (1. + .28 * vSel) * mix(.4, 1., t * (2. - t));
    vP = vec2(aEsq.x * .62, aEsq.y * .72 + .5); gl_Position = c + vec4(vP * h * 2. / uPant * c.w, 0., 0.);
  }`;
const PIN_F = /* glsl */`
  varying vec2 vP; varying float vA, vSel; uniform float uNatural;
  float gota(vec2 p){ const float r1 = .035, r2 = .30, h = .665; p.x = abs(p.x); float b = (r1 - r2) / h, a = sqrt(1. - b * b), k = dot(p, vec2(-b, a));      // punta abajo, cabeza redonda arriba
    return k < 0. ? length(p) - r1 : k > a * h ? length(p - vec2(0., h)) - r2 : dot(p, vec2(a, b)) - r1; }
  void main(){
    float d = gota(vP), w = fwidth(d), borde = max(.055, w * 1.15);
    vec3 oro = mix(mix(vec3(.957,.78,.24), vec3(.80,.56,.13), uNatural), mix(vec3(1.,.95,.70), vec3(1.,.90,.58), uNatural), smoothstep(.25, 1., vP.y - vP.x * .5));      // en la portada, el oro limpio del logo
    oro = mix(oro, vec3(1.,.97,.86), vSel * .75);
    float ojo = 1. - smoothstep(-w * .7, w * .7, length(vP - vec2(0., .665)) - .115);
    vec3 c = mix(oro, mix(vec3(.03,.022,.01), vec3(.13,.08,.02), uNatural), max(smoothstep(-w * .7, w * .7, d), ojo * .92));
    float a = 1. - smoothstep(borde - w * .7, borde + w * .7, d), sombra = .42 * (1. - smoothstep(.0, .24, length(vP * vec2(1., 2.1))));
    gl_FragColor = vec4(mix(vec3(.05,.03,.01), c, a), max(a, sombra) * vA);
  }`;
const REGIONES = ['costa', 'sierra', 'selva'];
const LUGARES = REGIONES.flatMap((k, r) => PINES.filter(d => d.region === k).map((d, j, L) => ({ ...d, n: d.lugar, r, lat: d.mapa[0], pos: punto(d.mapa[1], d.mapa[0], d.mapa[2]), orden: j / L.length }))).sort((a, b) => b.lat - a.lat);      // de norte a sur: los de adelante tapan a los de atrás
function geometriaPines() {
  const N = LUGARES.length, p = new Float32Array(N * 12), e = new Float32Array(N * 8), d = new Float32Array(N * 12), ix = new Uint16Array(N * 6);
  LUGARES.forEach((c, i) => {
    for (let q = 0; q < 4; q++) { c.pos.toArray(p, (i * 4 + q) * 3); e.set([q & 1 ? 1 : -1, q & 2 ? 1 : -1], (i * 4 + q) * 2); d.set([c.r, c.orden, i], (i * 4 + q) * 3); }
    ix.set([0, 1, 2, 1, 3, 2].map(v => v + i * 4), i * 6);
  });
  const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(p, 3)); g.setAttribute('aEsq', new BufferAttribute(e, 2)); g.setAttribute('aDato', new BufferAttribute(d, 3)); g.setIndex(new BufferAttribute(ix, 1)); return g;
}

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
export async function crearMapa({ canvas, base = '/assets/3d/', permitirSoftware = false, ligero = false, conPines = true }) {
  const renderer = new WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance', failIfMajorPerformanceCaveat: !permitirSoftware });
  renderer.setClearColor(0x050505, 1);
  let imgs;
  try { imgs = await Promise.all([ligero ? 'terreno-movil' : 'terreno', 'mascara', 'alturas', 'frontera'].map(n => imagen(`${base}${n}.webp?v=1`))); }
  catch (e) { renderer.dispose(); throw e; }
  const tex = imgs.map((im, i) => { const t = new Texture(im); t.minFilter = i > 1 ? LinearFilter : LinearMipmapLinearFilter; t.magFilter = LinearFilter; t.generateMipmaps = i < 2; t.anisotropy = i ? 1 : Math.min(8, renderer.capabilities.getMaxAnisotropy()); t.needsUpdate = true; return t; });

  const scene = new Scene(), camera = new PerspectiveCamera(30, 1, 0.5, 220);
  const u = {
    uTerreno: { value: tex[0] }, uMascara: { value: tex[1] }, uAlturas: { value: tex[2] }, uFrontera: { value: tex[3] }, uTinte: { value: new Color(1, 1, 1) },
    uAlto: { value: new Color() }, uHorizonte: { value: new Color() }, uOrigen: { value: LIMA },
    uNatural: { value: 0 }, uBruma: { value: 0 }, uNiebla: { value: 0 }, uLejos: { value: 40 }, uT: { value: 0 }, uCerca: { value: 0 }, uBorde: { value: 1 }, uLinea: { value: 0.5 },
    uVer: { value: new Vector3(1, 1, 1) }, uPant: { value: { x: 1, y: 1, isVector2: true } }, uPin: { value: 12 }, uSel: { value: -9 }
  };
  const cg = new BufferGeometry(); cg.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
  const cielo = new Mesh(cg, new ShaderMaterial({ uniforms: u, depthTest: false, depthWrite: false, vertexShader: 'varying vec2 vS; void main(){ vS = position.xy * .5 + .5; gl_Position = vec4(position.xy, 1., 1.); }', fragmentShader: CIELO_F }));
  cielo.frustumCulled = false; cielo.renderOrder = -1; scene.add(cielo);
  const base0 = ligero ? [194, 258] : [386, 514];
  const terreno = new Mesh(geometria(...base0), new ShaderMaterial({ uniforms: u, vertexShader: TERRENO_V, fragmentShader: TERRENO_F }));
  terreno.frustumCulled = false; scene.add(terreno);
  const pines = new Mesh(geometriaPines(), new ShaderMaterial({ uniforms: u, vertexShader: PIN_V, fragmentShader: PIN_F, transparent: true, depthTest: false, depthWrite: false }));
  pines.frustumCulled = false; pines.renderOrder = 2; pines.visible = conPines; scene.add(pines);      // sin pines: solo para sacar las imágenes fijas

  /* ---------- Cámara ---------- */
  let fina = null;                                         // el terreno en alta definición, cuando ya llegó (mapa-hd.js)
  let W = 1, H = 1, tomas = TOMAS.escritorio, enc = ENCUADRE.escritorio, factor = 1, meta = 0, p = 0, reloj = 0, deriva = 1, altoPin = [12, 25];
  const ojo = new Vector3(), mira = new Vector3(), v3 = new Vector3();
  const mez = (a, b, t) => a + (b - a) * t;
  const suave = t => t * t * t * (t * (t * 6 - 15) + 10);

  function tamano(dpr) {
    W = canvas.clientWidth || 1; H = canvas.clientHeight || 1;
    const vertical = W / H < 0.9;
    tomas = vertical ? TOMAS.movil : TOMAS.escritorio; enc = vertical ? ENCUADRE.movil : ENCUADRE.escritorio;
    // En pantallas más angostas que la de referencia, la cámara se aleja para que el mapa no se corte.
    factor = vertical ? Math.max(1, 0.46 / (W / H)) : Math.max(1, 1.6 / (W / H));
    u.uPant.value.x = W; u.uPant.value.y = H; altoPin = vertical ? [10, 21] : [12.5, 25];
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
    // En la portada, todos los pines; en cada parada, solo los de su región
    const paso = (x, a, b) => { x = Math.min(Math.max((x - a) / (b - a), 0), 1); return x * x * (3 - 2 * x); }, todos = 1 - paso(p, .12, .5);
    u.uVer.value.set(p < 1 ? 1 : 1 - paso(p, 1.08, 1.4), Math.max(todos, 1 - paso(Math.abs(p - 2), .08, .4)), Math.max(todos, 1 - paso(Math.abs(p - 3), .08, .4)));
    u.uPin.value = mez(altoPin[0], altoPin[1], paso(p, .1, .9));
    const vive = fina ? fina.cuadro(dt, p) : false;
    renderer.render(scene, camera);
    return p !== meta || deriva > .01 || (vive && 'ambiente');      // 'ambiente': la cámara está quieta y solo se mueven las nubes y el agua
  }

  /* Posición en pantalla (px) del nombre de cada región. Solo en la portada: en las paradas ya lo dice la ficha. */
  function etiquetas() {
    return Object.keys(PARADAS).map(k => {
      v3.copy(PARADAS[k]).project(camera);
      return { k, x: (v3.x + 1) / 2 * W, y: (1 - v3.y) / 2 * H - u.uPin.value - 5, a: Math.max(0, 1 - p * 3) };
    });
  }

  /* Cada pin en pantalla (px): x, y de la punta, h = alto, a = cuánto se ve. Misma cuenta que PIN_V. */
  function ciudades() {
    const V = [u.uVer.value.x, u.uVer.value.y, u.uVer.value.z], h = u.uPin.value;
    return LUGARES.map((c, i) => {
      v3.copy(c.pos).applyMatrix4(camera.matrixWorldInverse); const lejos = -v3.z / u.uLejos.value; v3.applyMatrix4(camera.projectionMatrix);
      const t = Math.min(Math.max(V[c.r] * 1.5 - c.orden * .5, 0), 1), f = Math.min(Math.max((lejos - 1.35) / .75, 0), 1);
      return { i, n: c.n, r: c.r, h, x: (v3.x + 1) / 2 * W, y: (1 - v3.y) / 2 * H, a: lejos < 0 ? 0 : t * (1 - f * f * (3 - 2 * f) * u.uBruma.value) };
    }).filter(c => c.a > 0 && c.x > 0 && c.x < W && c.y > 0 && c.y - c.h < H);
  }

  /* Espacio que ocupan los pines con la parada k ya abierta, en px: [izquierda, arriba, derecha, abajo]. En la portada, todo lo que
     recorren con la deriva de la cámara. Los globos de QoriBot se colocan fuera de aquí (guia.js). */
  function zonas(k) {
    if (canvas.clientWidth !== W || canvas.clientHeight !== H) tamano(renderer.getPixelRatio());
    const c2 = camera.clone(), T = tomas[k], h = altoPin[k ? 1 : 0], D = T.d * factor, L = [];
    const lista = LUGARES.filter(c => !k || c.r === k - 1).map(c => c.pos).concat(k ? [] : Object.values(PARADAS)), n = lista.length - (k ? 0 : 3);
    for (const dg of k ? [0] : [-5.5, 0, 5.5]) for (const de of k ? [0] : [-1.6, 0, 1.6]) {
      const e = (T.e + de) * Math.PI / 180, g = (T.g + dg) * Math.PI / 180; mira.set(...T.t);
      c2.position.set(Math.sin(g) * Math.cos(e), Math.sin(e), Math.cos(g) * Math.cos(e)).multiplyScalar(D).add(mira); c2.lookAt(mira);
      c2.setViewOffset(W, H, (.5 - enc[k][0]) * W, (.5 - enc[k][1]) * H, W, H); c2.updateMatrixWorld();
      lista.forEach((pos, i) => {
        v3.copy(pos).applyMatrix4(c2.matrixWorldInverse); const lejos = -v3.z / D; if (k && lejos > 1.95) return; v3.applyMatrix4(c2.projectionMatrix);
        const x = (v3.x + 1) / 2 * W, y = (1 - v3.y) / 2 * H, q = L[i] || (L[i] = [1e9, 1e9, -1e9, -1e9, i >= n]);
        q[0] = Math.min(q[0], x - h * .36); q[1] = Math.min(q[1], y - h); q[2] = Math.max(q[2], x + h * .36); q[3] = Math.max(q[3], y + 2);
      });
    }
    return L.filter(Boolean);
  }

  tamano(1);
  if (renderer.extensions.has('KHR_parallel_shader_compile')) await renderer.compileAsync(scene, camera);

  return {
    tamano, cuadro, etiquetas, ciudades, zonas, lugares: LUGARES, pedir() {},
    /* Terreno en alta definición: se baja aparte y después de todo lo demás, y entra de a poco. Si algo falla, queda el de siempre. */
    async fino(o = {}) {
      const m = await import('./mapa-hd.js?v=1');
      fina = await m.montar({ renderer, scene, camera, terreno, u, movil: ligero, base0, lugares: LUGARES, V: TERRENO_V, F: TERRENO_F, CAJA, base: base + 'hd/', K, LON0, LAT0, ...o });
    },
    basico() { if (fina) fina.quitar(); fina = null; },
    get vivo() { return fina; },
    marcar(i) { u.uSel.value = i < 0 ? -9 : i; },
    ir(n, ya) { meta = Math.min(Math.max(n, 0), 3); if (ya) p = meta; },
    progreso: () => p,
    probar(i, t, amb) { if (t) for (const q of [TOMAS.escritorio, TOMAS.movil]) Object.assign(q[i], t); if (amb) for (const k in amb) AMBIENTE[i][k] = k === 'alto' || k === 'horizonte' || k === 'tinte' ? new Color().setStyle(amb[k], '') : amb[k]; },
    destruir() { tex.forEach(t => t.dispose()); renderer.dispose(); renderer.forceContextLoss(); }
  };
}
