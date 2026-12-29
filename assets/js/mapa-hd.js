/* QORI AI · El mapa en alta definición (fase final, look de cine).
   Se baja después de que la página, el mapa y QoriBot ya están listos, y solo en computadoras y teléfonos capaces (ver inicio.js).
   Entra de a poco sobre el mapa de siempre: mismo encuadre, mismos pines, mismo oro. Si algo falla, queda el de siempre.
   Las imágenes de /assets/3d/hd/ se generan con tools/mapa-3d/hd/ (relieve NASA SRTM, agua JRC/Google, Natural Earth). Fuentes en assets/3d/FUENTES.md.

     luz       sol bajo del oeste, sombras largas, sombra de valle y filo de cresta (gris)
     color     color del suelo sin luz (la misma paleta del mapa de siempre)
     alturas   relieve fino para la malla
     frontera  distancia a la frontera
     rios      distancia a los cinco ríos: Amazonas, Ucayali, Marañón, Huallaga y Madre de Dios; y, en su recuadro, el lago Titicaca
     nieve     mar (0 a .4 según lo lejos de la costa), tierra (.6), nieve (1) */
import { Mesh, BufferGeometry, BufferAttribute, ShaderMaterial, Texture, AdditiveBlending } from './vendor/three-qori.min.js?v=3';

const FINA = [-81.8, -68.2, -18.725, .4];      // lon y lat que cubren las imágenes finas
const f = n => n.toFixed(6);

/* ---------- Lo que se agrega a los shaders de mapa-3d.js, en sus marcas //#v y //#f ---------- */
const COMUN = C => /* glsl */`
  uniform float uHD, uTn; uniform sampler2D uAlturasF;
  vec2 fina(vec2 v){ return (vec2(mix(${f(C[0])}, ${f(C[1])}, v.x), mix(${f(C[2])}, ${f(C[3])}, v.y)) - vec2(${f(FINA[0])}, ${f(FINA[3])})) / vec2(${f(FINA[1] - FINA[0])}, ${f(FINA[2] - FINA[3])}); }
  float dentroF(vec2 q){ vec2 a = min(q, 1. - q) * vec2(13.6, 19.125); return smoothstep(.02, .55, min(a.x, a.y)); }`;
/* La malla fina arranca con la forma exacta de la malla de siempre (los mismos triángulos) y desde ahí crece: así el cambio no da ningún salto. */
const V1 = /* glsl */`{
      vec2 q = fina(c); float k = dentroF(q) * uHD, h2 = h * h;
      if (uHD < 1. && max(o.x, o.y) < -.01) { vec2 g = c * uMalla, i = floor(g), r = g - i;
        #define ALTO(x, y) pow(texture2D(uAlturas, (i + vec2(x, y)) / uMalla).r, 2.)
        float hb = ALTO(1., 0.), hc = ALTO(0., 1.); h2 = r.x + r.y < 1. ? ALTO(0., 0.) * (1. - r.x - r.y) + hb * r.x + hc * r.y : ALTO(1., 1.) * (r.x + r.y - 1.) + hc * (1. - r.x) + hb * (1. - r.y); }
      if (k > 0.) { float hf = texture2D(uAlturasF, q).r; h2 = mix(h2, hf * hf, k); }
      h = sqrt(h2); }`;
const F0 = C => COMUN(C) + /* glsl */`
  uniform sampler2D uLuzF, uColorF, uRiosF, uNieveF, uFronteraF; uniform vec3 uOjo; uniform vec2 uLuzT;
  vec3 oroF(float t){                                                // el mismo oro, con más recorrido: negro tibio en los valles, metal limpio en las laderas y casi blanco en el filo
    vec3 c = mix(vec3(.020, .012, .004), vec3(.33, .215, .050), smoothstep(.0, .30, t));
    c = mix(c, vec3(.74, .545, .150), smoothstep(.24, .54, t)); c = mix(c, vec3(.957, .800, .335), smoothstep(.50, .78, t)); return mix(c, vec3(1., .955, .79), smoothstep(.76, 1.04, t)); }
  float rayo(vec2 g){ vec2 i = floor(g), p = fract(g) - .5; float a = azar(i); return (1. - smoothstep(.12, .42, fwidth(g.y))) * smoothstep(.46, .0, length(p + (vec2(a, azar(i + 9.)) - .5) * .5)) * pow(.5 + .5 * sin(uTn * (.5 + a * .9) + a * 40.), 10.); }
  // Titicaca: espejo de oro. Refleja un cielo dorado y las montañas de la orilla de enfrente, apenas movido por el viento.
  vec3 espejo(vec3 w, vec3 ojo){
    vec3 v = normalize(w - ojo); vec2 g = w.xz * 26.; float t = uTn * .05;
    vec2 n = vec2(ruido(g + t) - ruido(g + vec2(.7, 0.) + t), ruido(g * 1.3 - t) - ruido(g * 1.3 + vec2(0., .7) - t)) * .030;
    vec3 r = normalize(vec3(v.x + n.x, -v.y, v.z + n.y)); float sube = clamp(r.y, 0., 1.);
    float largo = dot(w.xz - vec2(5.35, 6.75), vec2(.78, -.62)), banda = largo * 1.25 + r.x * .55 + .30 * sin(uTn * .07);      // el lustre cruza despacio la plancha
    vec3 c = mix(vec3(.60, .405, .105), vec3(.56, .380, .100), smoothstep(.15, .85, sube));
    c = mix(c, vec3(.957, .775, .300), .85 * exp(-banda * banda * 5.)); c = mix(c, vec3(1., .955, .78), .92 * exp(-banda * banda * 34.));
    c *= 1. + (ruido(vec2(dot(w.xz, vec2(.62, .78)) * 70., largo * 9.) + t * 3.) - .5) * .16;      // rizos finos del viento
    float lustre = pow(max(dot(r, normalize(vec3(-.62, .50, -.60))), 0.), 24.);
    float monte = 0.; vec2 d = r.xz / max(length(r.xz), .001); float s = r.y / max(length(r.xz), .001), x = .03;
    for (int i = 0; i < 9; i++) { vec2 z = w.xz + d * x; vec2 q = vec2((z.x / ${'${K}'} + ${'${LON}'} - ${f(FINA[0])}) / ${f(FINA[1] - FINA[0])}, (${f(FINA[3])} - ${'${LAT}'} + z.y) / ${f(FINA[3] - FINA[2])}); float a = textureLod(uAlturasF, q, 0.).r; monte = max(monte, smoothstep(.0, .02, a * a * .8775 - (w.y + s * x))); x *= 1.42; }
    return mix(c, vec3(.115, .072, .022), monte * .78) + vec3(1., .93, .70) * lustre * .55; }`;
const F1 = /* glsl */`
    vec2 qf = fina(u); float kf = dentroF(qf) * uHD * (1. - ext), luzF = .45, alt0 = texture2D(uAlturas, u).r, nieveF = 0., marF = 0., costaF = 1., rioF = 0., brilloF = 0., lagoF = 0., orillaF = 0., frF = .5; vec3 natF = nat;
    { float mr = max(m.g * (1. - ext), ext * step(vU.x, mix(.80, .33, clamp(vU.y, 0., 1.)))) * uHD * step(alt0, .06); nat *= mix(vec3(1.), vec3(.70, .78, .86), mr * (1. - kf)); }
    if (kf > 0.) {
      luzF = texture2D(uLuzF, qf).r; vec3 suelo = texture2D(uColorF, qf).rgb; float m3 = texture2D(uNieveF, qf).r; frF = texture2D(uFronteraF, qf).r; float ri = textureLod(uRiosF, qf, 0.).r;
      nieveF = smoothstep(mix(.625, .66, uCerca), mix(.73, .94, uCerca), m3); marF = 1. - smoothstep(.44, .56, m3); costaF = clamp(m3 / .40, 0., 1.);      // 1 en la orilla, 0 mar adentro
      vec2 lc = vec2(mix(${f(FINA[0])}, ${f(FINA[1])}, qf.x), mix(${f(FINA[3])}, ${f(FINA[2])}, qf.y)); float recuadro = step(-70.6, lc.x) * step(lc.x, -68.25) * step(lc.y, -15.) * step(-17., lc.y);
      lagoF = recuadro * smoothstep(.5 - max(fwidth(ri), .012), .5 + max(fwidth(ri), .012), ri); orillaF = 1. - smoothstep(.0, max(.07, fwidth(ri) * 2.), ri - .5);
      float dr = (1. - ri) * 24., pr = 1.;      // distancia al cauce y ancho de un píxel de pantalla, los dos en puntos de la imagen fina
      vec2 hx = dFdx(qf) * vec2(4096., 5760.), hy = dFdy(qf) * vec2(4096., 5760.);
      if (ri > .02) { vec2 e = vec2(3. / 4096., 3. / 5760.), gr = vec2(textureLod(uRiosF, qf + vec2(e.x, 0.), 0.).r - textureLod(uRiosF, qf - vec2(e.x, 0.), 0.).r, textureLod(uRiosF, qf + vec2(0., e.y), 0.).r - textureLod(uRiosF, qf - vec2(0., e.y), 0.).r); gr /= max(length(gr), .02); pr = max(length(vec2(dot(gr, hx), dot(gr, hy))), .35 * max(length(hx), length(hy))); }
      rioF = (1. - recuadro) * (1. - smoothstep(max(.9, pr * .55), max(2.0, pr * 1.45), dr)) * step(.02, ri); brilloF = (1. - recuadro) * exp(-dr * .20) * step(.02, ri);
      // sombra de nubes: muy grande, muy lenta, solo sobre los Andes
      luzF = clamp(luzF + (luzF - textureLod(uLuzF, qf, 2.6).r) * .75 * uCerca, 0., 1.15);      // de cerca, más filo
      float sierraF = smoothstep(.40, .62, texture2D(uAlturasF, qf).r), nub = smoothstep(.50, .80, nubes(vW.xz * .62 + vec2(uTn * .010, uTn * .0045))) * sierraF;
      luzF *= 1. - nub * .34;
      vec3 lz = mix(vec3(.16, .185, .25), vec3(1.36, 1.24, 1.05), smoothstep(.0, .46, luzF)) + vec3(1.05, .74, .32) * smoothstep(.48, 1., luzF);
      natF = pow(suelo, vec3(1.12)) * lz * 1.08; natF *= 1. + grano * mix(.16, .55, m.b) * uCerca;
      natF = mix(natF, mix(vec3(.60, .545, .50), vec3(1.30, 1.20, 1.02), smoothstep(.02, .50, luzF)), nieveF);
      natF = natF / (1. + natF * .22) * 1.14;
      vec3 hondo = nat * mix(vec3(.70, .78, .86), vec3(.92, .95, .96), costaF * costaF);      // el Pacífico, más hondo mar adentro
      natF = mix(natF, hondo, marF);
      nat = mix(nat, natF, kf); agua = mix(agua, max(marF, lagoF), kf);
    }`;
const F2 = /* glsl */`
    if (kf > 0.) {
      float fbF = fwidth(frF), dF = smoothstep(.5 - fbF, .5 + fbF, frF); float base = mix(.45, textureLod(uLuzF, qf, 6.).r, .75 * (1. - uCerca)), tono = mix(.505, .45, uCerca) + (luzF - base) * mix(1.8, 1., uCerca) + (base - .45) * .35 + .07 * exp(-brillo * brillo * .06) - dot(vW.xz, vec2(.004, .004)) + smoothstep(.22, .55, alt) * .05 * (1. - uCerca);
      vec3 metalF = oroF(tono); metalF = mix(metalF, mix(vec3(.70, .565, .33), vec3(1., .98, .91), smoothstep(.02, .42, luzF)), nieveF * .96);
      vec3 noche = NOCHE + vec3(.100, .072, .022) * exp(-dot(lej, lej) * 2.4) + vec3(.66, .47, .13) * pow(cerca, 9.);
      dorado = mix(dorado, mix(noche, metalF, dF), kf); dentro = mix(dentro, dF, kf); alt = mix(alt, texture2D(uAlturasF, qf).r, kf);
    }`;
const F3 = /* glsl */`
    if (kf > 0.) {
      float pF = abs(frF - .5) / max(fwidth(frF), 1e-4);      // frontera, fina y nítida a cualquier distancia
      c = mix(c, mix(vec3(1., .885, .53), vec3(.97, .80, .46), n), (1. - smoothstep(.6, mix(1.5, 1.8, n), pF)) * mix(.95, .28, n) * kf);
      // El Pacífico junto a la costa: un temblor oscuro con hilos de luz
      float ola = nubes(vW.xz * vec2(9., 15.) + vec2(uTn * .10, -uTn * .06)), orilla = marF * costaF * costaF * mix(smoothstep(.30, .62, cerca), 1., n); vec2 g2 = vW.xz * vec2(30., 44.);
      c += marF * kf * (vec3(.40, .285, .085) * mix(1., .55, n) * (smoothstep(.56, .84, ola) * orilla * .42 + rayo(g2) * orilla * .75) - vec3(.02, .035, .045) * smoothstep(.55, .25, ola) * orilla * n);
      // Los cinco ríos: hilos de oro encendido
      float corre = .86 + .14 * sin((vW.x * 2.1 - vW.z * 1.7) * 5. + uTn * .55 + ruido(vW.xz * 3.) * 6.), en = kf * mix(dentro, max(dentro, .8), n);
      c = mix(c, c * .72, brilloF * en * .55); c += vec3(1., .70, .24) * brilloF * en * .30 * corre; c = mix(c, vec3(1., .915, .60) * (.92 + .16 * corre), rioF * en * .96);
      // Lago Titicaca
      if (lagoF * kf > 0.) { vec3 lagoC = espejo(vW, uOjo); lagoC = mix(lagoC, vec3(1., .90, .60), orillaF * .75); c = mix(c, lagoC, lagoF * kf * mix(dentro, 1., n)); }
      // Aire: los valles y lo lejano, un poco más suaves
      float aire = (1. - exp(-max(vD - uLejos * .55, 0.) / uLejos * 1.1)) * (1. - smoothstep(.0, .62, alt)) * n * uBruma * (1. - marF); c = mix(c, uHorizonte, aire * .30 * kf);
      c = mix(c, vec3(.105, .078, .034) + c * .80, smoothstep(.96, 1.22, vD / uLejos) * (1. - n) * dentro * .55 * kf);
    }`;

/* ---------- Un punto de luz tibia al pie de cada pin, como una ciudad de noche ---------- */
const LUZ_V = /* glsl */`
  attribute vec2 aEsq; attribute vec3 aDato; varying vec2 vP; varying float vA, vI; uniform vec3 uVer; uniform vec2 uPant; uniform float uPin, uLejos, uBruma, uHD;
  void main(){
    float ver = aDato.x < .5 ? uVer.x : aDato.x < 1.5 ? uVer.y : uVer.z, t = clamp(ver * 1.5 - aDato.y * .5, 0., 1.); vec4 c = projectionMatrix * modelViewMatrix * vec4(position, 1.);
    vA = t * uHD * (1. - smoothstep(1.35, 2.1, c.w / uLejos) * uBruma); vP = aEsq; vI = aDato.z; gl_Position = c + vec4(aEsq * vec2(1.75, 1.05) * uPin * 2. / uPant * c.w, 0., 0.);
  }`;
const LUZ_F = /* glsl */`
  varying vec2 vP; varying float vA, vI; uniform float uNatural, uTn;
  float azar(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
  void main(){
    float r = length(vP); if (r > 1.) discard;
    float halo = pow(1. - r, 2.6) * .62, centro = exp(-r * r * 60.); vec2 g = vP * 9. + vI * 3.7, i = floor(g), q = fract(g) - .5; float a = azar(i);
    float casas = step(.52, a) * smoothstep(.30, .05, length(q + (vec2(azar(i + 3.), azar(i + 7.)) - .5) * .5)) * (1. - smoothstep(.18, .52, r)) * (.72 + .28 * sin(uTn * (.7 + a) + a * 30.));
    gl_FragColor = vec4((vec3(1., .66, .24) * halo + vec3(1., .86, .56) * (centro + casas * .75)) * vA * mix(1., .85, uNatural), 1.);
  }`;

/* ---------- Bajar, preparar y montar, sin trabar la página ---------- */
const respira = () => new Promise(r => requestAnimationFrame(() => setTimeout(r)));
async function trae(url) {
  const r = await fetch(url, { priority: 'low' }); if (!r.ok) throw new Error(url);
  return createImageBitmap(await r.blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
}

/* Las mismas líneas de la malla de siempre (n0); dentro del Perú, cada cuadro se parte en dos. Se arma por partes. */
async function malla(n0, C) {
  const lin = (n, a, b) => { const L = [-1.6]; for (let i = 0; i < n - 2; i++) { const x = i / (n - 3), y = (i + 1) / (n - 3); L.push(x); if (x > a && y < b) L.push((x + y) / 2); } L.push(2.6); return L; };
  const X = lin(n0[0], (FINA[0] - C[0]) / (C[1] - C[0]), (FINA[1] - C[0]) / (C[1] - C[0])), Y = lin(n0[1], (FINA[2] - C[2]) / (C[3] - C[2]), (FINA[3] - C[2]) / (C[3] - C[2])), nx = X.length, ny = Y.length;
  const p = new Float32Array(nx * ny * 3), ix = new Uint32Array((nx - 1) * (ny - 1) * 6); let k = 0, q = 0, t = performance.now();
  for (let j = 0; j < ny; j++) {
    for (let i = 0; i < nx; i++) { p[k++] = X[i]; p[k++] = Y[j]; k++; if (i < nx - 1 && j < ny - 1) { const a = j * nx + i, c = a + nx; ix[q++] = a; ix[q++] = a + 1; ix[q++] = c; ix[q++] = a + 1; ix[q++] = c + 1; ix[q++] = c; } }
    if (!(j & 7) && performance.now() - t > 6) { await respira(); t = performance.now(); }
  }
  const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(p, 3)); g.setIndex(new BufferAttribute(ix, 1)); return g;
}

export async function montar({ renderer, scene, camera, terreno, u, movil, V, F, CAJA, base, K, LON0, LAT0, lugares, base0, ya = false }) {
  const gl = renderer.getContext(), max = gl.getParameter(gl.MAX_TEXTURE_SIZE), grande = !movil && max >= 8192, v = '.avif?v=1';
  const nombres = ['color', 'rios', 'nieve', 'frontera', 'alturas'], tiras = grande ? ['luz-1', 'luz-2', 'luz-3', 'luz-4'] : ['luz-movil'];
  const [bs, ts] = await Promise.all([Promise.all(nombres.map(n => trae(base + n + v))), Promise.all(tiras.map(n => trae(base + n + v)))]);
  const mias = [];
  /* Las texturas suben a la tarjeta gráfica por tiras, una por cuadro: así la cámara no da ningún tirón. */
  async function sube(partes, color, mapas) {
    const t = gl.createTexture(), w = partes[0].width, h = partes.reduce((a, b) => a + b.height, 0), T = gl.TEXTURE_2D, [int, fmt] = color ? [gl.RGBA8, gl.RGBA] : [gl.R8, gl.RED]; let y = 0;
    const ata = () => { gl.activeTexture(gl.TEXTURE0); gl.bindTexture(T, t); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.pixelStorei(gl.UNPACK_ROW_LENGTH, 0); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); };
    ata(); gl.texStorage2D(T, mapas ? Math.floor(Math.log2(Math.max(w, h))) + 1 : 1, int, w, h);
    gl.texParameteri(T, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(T, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); gl.texParameteri(T, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.texParameteri(T, gl.TEXTURE_MIN_FILTER, mapas ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
    const an = mapas && gl.getExtension('EXT_texture_filter_anisotropic'); if (an) gl.texParameterf(T, an.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(movil ? 4 : 8, renderer.capabilities.getMaxAnisotropy()));
    renderer.resetState();
    for (const b of partes) { ata(); gl.texSubImage2D(T, 0, 0, y, fmt, gl.UNSIGNED_BYTE, b); y += b.height; b.close(); renderer.resetState(); if (!ya) await respira(); }
    if (mapas) { ata(); gl.generateMipmap(T); renderer.resetState(); if (!ya) await respira(); }
    const x = new Texture(); x.generateMipmaps = false; const q = renderer.properties.get(x); q.__webglTexture = t; q.__webglInit = true; mias.push(t); return x;      // three la usa tal cual
  }
  const luz = await sube(ts, false, true), T = []; for (const [i, b] of bs.entries()) T.push(await sube([b], i === 0, i !== 1 && i < 4));
  const U = { ...u, uHD: { value: 0 }, uTn: { value: 0 }, uMalla: { value: { x: base0[0] - 3, y: base0[1] - 3, isVector2: true } }, uOjo: { value: camera.position }, uLuzF: { value: luz }, uColorF: { value: T[0] }, uRiosF: { value: T[1] }, uNieveF: { value: T[2] }, uFronteraF: { value: T[3] }, uAlturasF: { value: T[4] } };
  const mete = (s, o) => { for (const k in o) { if (!s.includes('//#' + k + '\n')) throw new Error(k); s = s.replace('//#' + k + '\n', () => o[k] + '\n'); } return s; };
  const f0 = F0(CAJA).replace('${K}', f(K)).replace('${LON}', '(' + f(LON0) + ')').replace('${LAT}', '(' + f(LAT0) + ')');
  const mat = new ShaderMaterial({ uniforms: U, vertexShader: mete(V, { v0: COMUN(CAJA) + 'uniform vec2 uMalla;', v1: V1 }), fragmentShader: mete(F, { f0, f1: F1, f2: F2, f3: F3 }) });
  const geo = await malla(base0, CAJA);
  const nuevo = new Mesh(geo, mat); nuevo.frustumCulled = false; nuevo.renderOrder = terreno.renderOrder;
  // luces al pie de los pines
  const N = lugares.length, p = new Float32Array(N * 12), e = new Float32Array(N * 8), d = new Float32Array(N * 12), ix = new Uint16Array(N * 6);
  lugares.forEach((c, i) => { for (let q = 0; q < 4; q++) { c.pos.toArray(p, (i * 4 + q) * 3); e.set([q & 1 ? 1 : -1, q & 2 ? 1 : -1], (i * 4 + q) * 2); d.set([c.r, c.orden, i], (i * 4 + q) * 3); } ix.set([0, 1, 2, 1, 3, 2].map(v => v + i * 4), i * 6); });
  const lg = new BufferGeometry(); lg.setAttribute('position', new BufferAttribute(p, 3)); lg.setAttribute('aEsq', new BufferAttribute(e, 2)); lg.setAttribute('aDato', new BufferAttribute(d, 3)); lg.setIndex(new BufferAttribute(ix, 1));
  const luces = new Mesh(lg, new ShaderMaterial({ uniforms: U, vertexShader: LUZ_V, fragmentShader: LUZ_F, transparent: true, blending: AdditiveBlending, depthTest: false, depthWrite: false })); luces.frustumCulled = false; luces.renderOrder = 1;
  // Se compila aparte y recién entonces entra
  nuevo.visible = luces.visible = false; scene.add(nuevo, luces);
  if (!ya && renderer.extensions.has('KHR_parallel_shader_compile')) { nuevo.visible = luces.visible = true; const q = renderer.compileAsync(scene, camera); nuevo.visible = luces.visible = false; await q; await respira(); }
  const fuera = () => { scene.remove(nuevo, luces); geo.dispose(); mat.dispose(); lg.dispose(); luces.material.dispose(); mias.forEach(x => gl.deleteTexture(x)); };
  for (const m of [mat, luces.material]) { const q = renderer.properties.get(m).currentProgram; if (q && !gl.getProgramParameter(q.program, gl.LINK_STATUS)) { fuera(); throw new Error('sin alta definición'); } }      // si esta tarjeta gráfica no lo acepta, queda el mapa de siempre
  nuevo.visible = luces.visible = true; terreno.visible = false;
  let t = ya ? 1 : 0;
  const pon = () => { const k = t * t * (3 - 2 * t); U.uHD.value = k; u.uBorde.value = 1 - k; };
  pon();
  return {
    cuadro(dt) { U.uTn.value += Math.min(dt, .1); if (t < 1) { t = Math.min(1, t + Math.min(dt, .05) / 2.2); pon(); } return true; },
    get listo() { return t >= 1; },
    quitar() { terreno.visible = true; u.uBorde.value = 1; fuera(); }
  };
}
