/* QORI AI: QoriBot en 3D. Modelo original (tools/qoribot3d); aquí viven su luz y sus movimientos.
   Lo carga guia.js cuando la página ya respondió y el equipo puede con 3D. Sin sonido. Nunca vuela: los
   pies están siempre en el suelo y al caminar los pasos salen de la distancia que recorre.
   crearQoriBot({ lienzo, ligero }) → { tamano, cuadro, gesto, haciendo, destruir } */
import {
  WebGLRenderer, Scene, PerspectiveCamera, Mesh, MeshBasicMaterial, ShaderMaterial, PlaneGeometry, SphereGeometry, CanvasTexture,
  PMREMGenerator, DirectionalLight, AnimationMixer, Vector3, Euler, Quaternion, Color, ACESFilmicToneMapping, PCFShadowMap, BackSide, DoubleSide, AdditiveBlending, LoadingManager
} from './vendor/three-qori.min.js?v=3';
import { GLTFLoader, MeshoptDecoder } from './vendor/gltf-qori.min.js?v=1';

const V = 2;                      // versión de los modelos
const PASO = .72;                 // cuánto avanza en un ciclo completo de caminar (1 = media figura)
const suave = (dt, r) => 1 - Math.exp(-dt * r), entre = (x, a, b) => Math.min(Math.max(x, a), b);

/* Entorno de estudio: cajas de luz que el oro refleja, sin descargar ninguna imagen. */
function estudio(r) {
  const e = new Scene(), caja = (w, h, x, y, z, c, i) => { const m = new Mesh(new PlaneGeometry(w, h), new MeshBasicMaterial({ color: new Color(c).multiplyScalar(i), side: DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 1, 0); e.add(m); };
  e.add(new Mesh(new SphereGeometry(20, 32, 24), new ShaderMaterial({ side: BackSide, vertexShader: 'varying vec3 p;void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: 'varying vec3 p;void main(){float h=p.y;vec3 a=vec3(.34,.27,.20),b=vec3(.50,.48,.46),c=vec3(.95,.97,1.02);gl_FragColor=vec4(h<0.?mix(b*.62,a*.55,smoothstep(0.,-.7,h)):mix(b,c,smoothstep(.0,.95,h)),1.);}' })));
  caja(5, 7, -6, 6, 7, '#fff1dc', 7.5); caja(2.2, 8, 7.5, 3.5, 5, '#e8f1ff', 4.2); caja(9, 2.4, 0, 10, 1, '#ffffff', 6);
  caja(1.6, 9, -8, 3, -5, '#ffe2b4', 9); caja(1.6, 9, 8, 3.5, -5.5, '#d6e8ff', 9); caja(7, 1.2, 1, .8, 9, '#ffe9cc', 1.6); caja(3, 9, -3.2, 2, -10, '#1a1714', 1);
  const pm = new PMREMGenerator(r), t = pm.fromScene(e, .012, .1, 60).texture; pm.dispose();
  e.traverse(o => { if (o.isMesh) { o.geometry.dispose(); o.material.dispose(); } }); return t;
}

export async function crearQoriBot({ lienzo, ligero }) {
  ligero = ligero || !window.DecompressionStream;
  const r = new WebGLRenderer({ canvas: lienzo, alpha: true, antialias: true, powerPreference: 'low-power' });
  r.toneMapping = ACESFilmicToneMapping; r.toneMappingExposure = 1.06;
  const escena = new Scene(), camara = new PerspectiveCamera(14, 1, .5, 60);
  escena.environment = estudio(r); escena.environmentIntensity = .72;
  const luz = (c, i, x, y, z) => { const l = new DirectionalLight(c, i); l.position.set(x, y, z); escena.add(l); return l; };
  const sol = luz('#ffecd2', 2.25, -1.9, 4.6, 3.6); luz('#cfe0ff', .5, 3.4, 1.6, 2.6); luz('#ffd79a', 2.6, -2.6, 2.8, -3.4); luz('#bfe0ff', 2, 2.9, 2.4, -3.2);      // clave, relleno y dos contraluces
  if (!ligero) {
    r.shadowMap.enabled = true; r.shadowMap.type = PCFShadowMap; sol.castShadow = true; sol.shadow.mapSize.set(1024, 1024);
    Object.assign(sol.shadow.camera, { left: -1.35, right: 1.35, top: 1.6, bottom: -1.4, near: 1, far: 10 }); sol.shadow.radius = 5; sol.shadow.bias = -.0004; sol.shadow.normalBias = .012; sol.target.position.set(0, 1, 0); escena.add(sol.target);
  }
  // Sombra de contacto, para que se note el suelo
  const cv = document.createElement('canvas'); cv.width = cv.height = 128; const x = cv.getContext('2d'), g = x.createRadialGradient(64, 64, 6, 64, 64, 62);
  g.addColorStop(0, 'rgba(8,6,3,.72)'); g.addColorStop(.5, 'rgba(8,6,3,.38)'); g.addColorStop(1, 'rgba(8,6,3,0)'); x.fillStyle = g; x.fillRect(0, 0, 128, 128);
  const piso = new Mesh(new PlaneGeometry(1.35, 1.05), new MeshBasicMaterial({ map: new CanvasTexture(cv), transparent: true, depthWrite: false, toneMapped: false })); piso.rotation.x = -Math.PI / 2; piso.position.set(0, .002, .02); escena.add(piso);

  const cargador = new GLTFLoader(); cargador.setMeshoptDecoder(MeshoptDecoder);
  if (!ligero) {
    // El lector de texturas viaja comprimido (233 KB en vez de 527) y se abre aquí.
    const [{ KTX2Loader }, wasm] = await Promise.all([import('./vendor/ktx2-qori.min.js?v=1'), fetch('/assets/js/vendor/basis/basis_transcoder.wasm.bin?v=2').then(x => new Response(x.body.pipeThrough(new DecompressionStream('gzip'))).blob())]);
    const lector = URL.createObjectURL(wasm), rutas = new LoadingManager(); rutas.setURLModifier(u => /basis_transcoder\.wasm/.test(u) ? lector : u);
    cargador.setKTX2Loader(new KTX2Loader(rutas).setTranscoderPath('/assets/js/vendor/basis/').setWorkerLimit(2).detectSupport(r));
  }
  const gltf = await cargador.loadAsync('/assets/3d/qoribot' + (ligero ? '-movil' : '') + '.glb?v=' + V), bot = gltf.scene, H = {};
  bot.traverse(o => {
    if (o.isBone) H[o.name] = o; if (!o.isMesh) return;
    o.frustumCulled = false; const m = o.material, n = m.name, brilla = /^(Halo|Brillo)/.test(n); o.castShadow = o.receiveShadow = !ligero && !brilla;
    if (brilla || n === 'Cristal' || n === 'Luz') m.toneMapped = false;                                                     // los que dan luz conservan su color puro
    if (brilla) { m.depthWrite = false; m.blending = AdditiveBlending; o.renderOrder = 5; }
    // La cara manda: se dibuja siempre encima del visor, sin prueba de profundidad, con color constante. Nada puede taparla, apagarla ni hacerla parpadear.
    if (n === 'Cara' || n === 'Halo') { m.depthTest = m.depthWrite = false; m.toneMapped = false; m.fog = false; m.transparent = true; o.renderOrder = n === 'Cara' ? 8 : 7; o.castShadow = o.receiveShadow = false; }
    if (n === 'Cristal') { m.color.setRGB(1, .36, .02); m.emissive.setRGB(1, .50, .02); m.emissiveIntensity = 2.6; m.envMapIntensity = .55; }      // cristal dorado
    if (n === 'BrilloCristal') m.color.setRGB(1, .42, .03);
    for (const k of ['map', 'normalMap', 'roughnessMap', 'emissiveMap']) if (m[k]) m[k].anisotropy = 4;
  });
  escena.add(bot);

  /* ---------- Movimientos ---------- */
  const mezcla = new AnimationMixer(bot), A = {}, peso = {}, dura = {};
  gltf.animations.forEach(c => { const a = A[c.name] = mezcla.clipAction(c); a.play(); a.paused = true; peso[c.name] = c.name === 'quieto' ? 1 : 0; dura[c.name] = c.duration; });
  const T = { quieto: 0, camina: 0, habla: 0, saluda: 0, senala: 0 }, E = new Euler(), Q = new Quaternion(), Q2 = new Quaternion(), tope = (a, l) => l * Math.tanh(a / l), v1 = new Vector3(), v2 = new Vector3(), v3 = new Vector3();
  const ojos = ['ojoL', 'ojoR', 'boca'].map(n => H[n]), base = ojos.map(o => o.position.clone());
  let gesto = '', andar = 0, giro = 0, mx = 0, my = 0, apunta = 0, W = 1, Al = 1, px = 100;
  function gira(h, a, b, c, o) { H[h].quaternion.premultiply(Q.setFromEuler(E.set(a, b, c, o || 'XYZ'))); }

  /* s = { avance: px recorridos desde el cuadro anterior (con signo), mira: [x, y] de -1 a 1, boton: {x, y} en px del lienzo, o null, alza: cuánto puede subir el brazo al señalar } */
  function cuadro(dt, s) {
    const vel = dt ? s.avance / dt : 0, camina = Math.abs(vel) > 9;
    andar += ((camina ? 1 : 0) - andar) * suave(dt, camina ? 11 : 7); if (andar < .004) andar = 0;
    // Mira hacia donde va: a la derecha al bajar, a la izquierda al subir. Quieto, de frente.
    giro += ((camina ? Math.sign(vel) * .98 : 0) - giro) * suave(dt, camina ? 9 : 6);
    if (camina && gesto) gesto = '';
    T.quieto = (T.quieto + dt) % dura.quieto; T.camina = (T.camina + Math.min(Math.abs(s.avance) / px / PASO, dt * 2.6)) % dura.camina;
    if (gesto) {
      T[gesto] += dt;
      if (gesto === 'senala' && s.boton && T.senala > 2.45 && T.senala < 2.62 && ++apunta < 5) T.senala = 1.72;               // se queda señalando un rato
      if (T[gesto] >= dura[gesto]) gesto = '';
    }
    // Pesos: siempre suman 1
    let resto = 1 - andar; for (const n of ['saluda', 'senala', 'habla']) { peso[n] += ((gesto === n ? 1 : 0) - peso[n]) * suave(dt, 8); if (peso[n] < .003) peso[n] = 0; }
    const suma = Math.max(1, peso.saluda + peso.senala + peso.habla); peso.camina = andar; peso.quieto = 1;
    for (const n of ['saluda', 'senala', 'habla']) { const p = peso[n] / suma * resto; A[n].setEffectiveWeight(p); A[n].enabled = p > 0; A[n].time = Math.min(T[n], dura[n] - .001); peso.quieto -= p; }
    peso.quieto -= andar; A.camina.setEffectiveWeight(andar); A.camina.enabled = andar > 0; A.camina.time = T.camina; A.quieto.setEffectiveWeight(Math.max(0, peso.quieto)); A.quieto.enabled = peso.quieto > 0; A.quieto.time = T.quieto;
    mezcla.update(0); bot.rotation.y = giro;

    // Cabeza y ojos siguen el puntero o el dedo
    const f = 1 - andar * .75; mx += (s.mira[0] * f - mx) * suave(dt, 7); my += (s.mira[1] * f - my) * suave(dt, 7);
    const c = 1 - peso.senala * .55; gira('neck', -my * .12 * c, mx * .22 * c, 0, 'YXZ'); gira('head', -my * .24 * c, mx * .42 * c, -mx * .03, 'YXZ'); gira('chest', 0, mx * .10 * c, 0);
    // Los ojos acompañan un poco la mirada. No parpadea: la cara está completa siempre.
    ojos.forEach((o, i) => { const b = base[i]; o.position.set(b.x + mx * .004, b.y + my * .006, b.z); });
    // Límite de la cabeza: haga lo que haga el cuerpo (caminar de lado, señalar, mirar), la cara queda hacia quien mira, con los dos ojos y la sonrisa a la vista.
    bot.updateMatrixWorld(true); E.setFromQuaternion(H.head.getWorldQuaternion(Q), 'YXZ'); E.set(tope(E.x, .20), tope(E.y, .37), tope(E.z, .16), 'YXZ');
    H.head.quaternion.copy(H.head.parent.getWorldQuaternion(Q2).invert().multiply(Q.setFromEuler(E)));

    // Al señalar, el brazo apunta de verdad al botón
    if (peso.senala > .02 && s.boton) {
      bot.updateMatrixWorld(true); H.upperarmL.getWorldPosition(v1).project(camara); H.index3L.getWorldPosition(v2).project(camara);
      const X = v => (v.x + 1) * W / 2, Y = v => (1 - v.y) * Al / 2, ahora = Math.atan2(Y(v2) - Y(v1), X(v2) - X(v1)), meta = Math.max(Math.atan2(s.boton.y - Y(v1), s.boton.x - X(v1)), s.alza ? -.84 : -3);      // con el brazo muy en alto, la mano no llega a su casco
      gira('upperarmL', 0, 0, -entre(meta - ahora, -(s.alza || .55), .10) * peso.senala);      // hacia abajo solo un poco: con el brazo colgando no se nota que señala
    }
    r.render(escena, camara);
  }
  function tamano(w, h, escala, dpr, pie) {                                                              // escala: px por unidad (la figura mide 2) · pie: px bajo los pies
    W = w; Al = h; px = escala; r.setPixelRatio(dpr); r.setSize(w, h, false); camara.aspect = w / h;
    const d = h / escala / 2 / Math.tan(camara.fov * Math.PI / 360), el = .055, cy = (h / 2 - pie) / escala;
    camara.position.set(0, cy + Math.sin(el) * d, Math.cos(el) * d); camara.lookAt(0, cy, 0); camara.updateProjectionMatrix(); camara.updateMatrixWorld();
  }
  tamano(200, 220, 100, 1, 14); if (r.extensions.has('KHR_parallel_shader_compile')) await r.compileAsync(escena, camara); else r.compile(escena, camara);
  return {
    tamano, cuadro, haciendo: () => gesto, andando: () => andar > .02, info: () => ({ gesto, andar, giro, mx, my, peso: { ...peso }, triangulos: r.info.render.triangles }),
    gesto(n) { if (gesto === n) return; gesto = n; if (n) { T[n] = 0; apunta = 0; } },
    punto(n) { H[n].getWorldPosition(v3).project(camara); return { x: (v3.x + 1) * W / 2, y: (1 - v3.y) * Al / 2 }; },
    destruir() { r.dispose(); const p = r.getContext().getExtension('WEBGL_lose_context'); if (p) p.loseContext(); }
  };
}
