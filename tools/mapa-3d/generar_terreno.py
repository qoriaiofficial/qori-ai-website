"""Genera las imágenes del terreno natural del Perú (fase 2) que usa assets/js/mapa-3d.js.

Datos (todos de dominio público):
  - Relieve: NASA SRTM + USGS GMTED2010 (tierra) y NOAA ETOPO1 (mar), mosaicos "terrarium"
    zoom 8 del registro abierto de AWS (elevation-tiles-prod). Las cabeceras de los 266
    mosaicos solo nombran srtm, gmted y etopo1.
  - Cobertura del suelo: Natural Earth I, 1:10m (NE1_HR_LC). Solo se usa para saber dónde hay
    bosque, desierto, puna o hielo; los colores finales son propios.
  - Frontera, ríos y lagos: Natural Earth 1:10m.
La luz (sol cálido del oeste-noroeste, sombras suaves y cielo) se calcula aquí y queda pintada en
la textura: así el teléfono no tiene que calcularla.

Uso:  python generar_terreno.py <carpeta t8/ y ne/> <carpeta con c50.json, rivers.json, lakes.json> <salida>
"""
import glob, json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt
from shapely.geometry import shape
Image.MAX_IMAGE_PIXELS = None
SRC, GEO, OUT = sys.argv[1:4]
L0, L1, B0, B1 = -84., -66., -21., 3.                      # caja del modelo (18 x 24 grados)
W, H = 2592, 3456                                          # 144 px por grado
PX = W / (L1 - L0)
lon = L0 + (np.arange(W) + .5) / PX; lat = B1 - (np.arange(H) + .5) / PX
LON, LAT = np.meshgrid(lon, lat)
rng = np.random.default_rng(2027)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mez(a, b, t): return a + (b - a) * t[..., None]
def col(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)

# ---------- relieve ----------
T = {tuple(map(int, os.path.basename(p)[:-4].split('_'))): p for p in glob.glob(SRC + '/t8/*.png')}
x0, y0 = min(k[0] for k in T), min(k[1] for k in T)
d = np.zeros(((max(k[1] for k in T) - y0 + 1) * 256, (max(k[0] for k in T) - x0 + 1) * 256), np.float32)
for (x, y), p in T.items():
    a = np.asarray(Image.open(p).convert('RGB')).astype(np.float32)
    d[(y - y0) * 256:(y - y0 + 1) * 256, (x - x0) * 256:(x - x0 + 1) * 256] = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
N = 256 * 256
py = (1 - np.arcsinh(np.tan(np.radians(lat))) / math.pi) / 2 * N - y0 * 256 - .5
Z = map_coordinates(d, np.meshgrid(py, (lon + 180) / 360 * N - x0 * 256 - .5, indexing='ij'), order=1, mode='nearest').astype(np.float32)

# ---------- cobertura ----------
im = Image.open(SRC + '/ne/NE1_HR_LC.tif'); f = im.size[0] / 360
ne = np.asarray(im.crop((int((L0 + 180) * f), int((90 - B1) * f), int((L1 + 180) * f), int((90 - B0) * f))).convert('RGB').resize((W, H), Image.BICUBIC)).astype(np.float32) / 255
ne = np.stack([gaussian_filter(ne[..., i], 1.2) for i in range(3)], -1)
r, g, b = ne[..., 0], ne[..., 1], ne[..., 2]
bosque = ss(.02, .10, g - r) * ss(.0, .08, g - b)
seco = ss(.06, .16, g - b) * (1 - bosque)                  # sabana, cultivos, monte seco
desierto = ss(.05, .15, r - b) * ss(.02, .07, r - g)

# ---------- máscaras ----------
def rellena(geoms, esc=1):
    m = Image.new('L', (W * esc, H * esc)); dr = ImageDraw.Draw(m)
    for q in geoms:
        for p in getattr(q, 'geoms', [q]):
            dr.polygon([((x - L0) * PX * esc, (B1 - y) * PX * esc) for x, y in p.exterior.coords], fill=255)
            for i in p.interiors: dr.polygon([((x - L0) * PX * esc, (B1 - y) * PX * esc) for x, y in i.coords], fill=0)
    return np.asarray(m.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
paises = json.load(open(GEO + '/c50.json'))['features']
peru = rellena([shape(next(q for q in paises if q['properties']['ADM0_A3'] == 'PER')['geometry'])], 2)
lagos = rellena([shape(q['geometry']) for q in json.load(open(GEO + '/lakes.json'))['features'] if q['geometry'] and shape(q['geometry']).is_valid])
tierra = ss(-6, 4, gaussian_filter(Z, .8)); tierra = np.maximum(tierra, ss(.4, .6, peru)); mar = 1 - tierra
rio = Image.new('L', (W * 2, H * 2)); dr = ImageDraw.Draw(rio)
for q in json.load(open(GEO + '/rivers.json'))['features']:
    if not q['geometry']: continue
    g_ = shape(q['geometry']); s = q['properties'].get('scalerank', 8); s = 8 if s is None else s
    for l in getattr(g_, 'geoms', [g_]):
        c = [((x - L0) * PX * 2, (B1 - y) * PX * 2) for x, y in l.coords]
        if any(0 < x < W * 2 and 0 < y < H * 2 for x, y in c): dr.line(c, fill=255, width=max(2, int(9 - s * .85)), joint='curve')
rio = np.asarray(rio.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
ribera = np.clip(gaussian_filter(rio, 7) * 5, 0, 1)

# ---------- colores ----------
def ruido(s): n = gaussian_filter(rng.standard_normal((H // 2, W // 2)).astype(np.float32), s); n = (n - n.mean()) / n.std(); return np.asarray(Image.fromarray(n).resize((W, H), Image.BICUBIC))
n0, n1, n2, n3 = ruido(.8), ruido(2), ruido(9), ruido(34)
Zt = np.maximum(Z, 0); Z2 = gaussian_filter(Zt, 2)
gy, gx = np.gradient(gaussian_filter(Zt, 1.0)); pend = np.hypot(gx, gy) / (111000 / PX)      # tangente de la pendiente real
tpi = Z2 - gaussian_filter(Zt, 22)                          # positivo en crestas, negativo en valles
# Vertiente del Pacífico: al oeste de la divisoria de los Andes, desde el norte del Perú hacia el sur
G = gaussian_filter(Zt, 40); div = lon[np.argmax(np.where(LON < -66.5, G, 0), 1)]
for k, la in enumerate(lat):                                # la cresta más occidental que ya es alta
    q = np.nonzero(G[k] > .82 * G[k].max())[0]; div[k] = lon[q[0]]
div = gaussian_filter(div, 60)
pac = ss(.25, -.35, LON - div[:, None]) * ss(-3.6, -5.2, LAT) * tierra
def plano(h): return np.broadcast_to(col(h), (H, W, 3))
def par(a, b, t): return mez(plano(a), plano(b), np.clip(t, 0, 1))
# selva: dosel oscuro con grano fino; más claro en terrazas y donde el mapa de cobertura lo dice
claro = np.clip((ne.mean(-1) - .70) * 4, -.4, .6)
c = par('#23472C', '#4F743C', .40 + .10 * n0 + .07 * n1 + .07 * n2 + .05 * n3 + claro * .5)
c = mez(c, par('#7E8C48', '#B3A562', .45 + .18 * n2 + .1 * n1), seco * (1 - pac))
# sierra: pajonal verde dorado, laderas verdes, roca y nieve
alto = ss(2700, 3700, Z2)
c = mez(c, par('#6F8447', '#A69A5C', .46 + .20 * n2 + .12 * n3 + .08 * n1 + tpi / 1400), alto * (1 - .5 * bosque * ss(4000, 3000, Z2)))
c = mez(c, plano('#55793F'), ss(1500, 2500, Z2) * ss(3900, 3200, Z2) * ss(150, -350, tpi) * .75)
c = mez(c, par('#8E8273', '#A3937E', .5 + .3 * n1), np.clip(ss(4400, 4950, Z2 + 90 * n2) * .9 + ss(.24, .5, pend) * alto * .55, 0, 1))
# costa: arena, dunas y quebradas ocres; valles de riego
sube = ss(200, 2500, Z2)
arena = mez(par('#E8C894', '#D8AB70', .45 + .16 * n2 + .08 * n1), par('#B9804F', '#9C6C48', .45 + .2 * n2 + .1 * n1), sube)
c = mez(c, arena, np.clip(pac * ss(3700, 2700, Z2 + 140 * n2), 0, 1))
riego = pac * ss(1100, 250, Z2) * np.maximum(ss(-25, -130, tpi) * ss(.05, .015, pend), ribera * .9)
c = mez(c, par('#5F8E45', '#86A354', .5 + .3 * n1), np.clip(riego, 0, .85))
c = mez(c, plano('#F4F3EE'), ss(4780, 5180, Z2 + np.clip(tpi, -200, 500) * .55 + 70 * n2))
orilla = distance_transform_edt(tierra > .5)
c = mez(c, plano('#EFD9AE'), np.clip(ss(9, 1, orilla) * (Z2 < 160) * np.maximum(pac, .25), 0, 1) * .85)
agua = np.clip(np.maximum(lagos, rio * (1 - .6 * pac) * ss(3600, 1500, Z2 - lagos * 9000)), 0, 1) * tierra
c = mez(c, mez(plano('#7FB0A8'), plano('#2F7396'), lagos), agua)
fondo = gaussian_filter(Z, 3)
mc = par('#6CC2B4', '#2F93A8', ss(-10, -150, fondo))
mc = mez(mc, plano('#1D6A90'), ss(-150, -2200, fondo)); mc = mez(mc, plano('#134A70'), ss(-2000, -5600, fondo))
c = mez(c, mc, mar)

# ---------- luz ----------
def corre(a, dy, dx):
    o = np.full_like(a, 0); h, w = a.shape
    ys, yd = (slice(dy, h), slice(0, h - dy)) if dy >= 0 else (slice(0, h + dy), slice(-dy, h))
    xs, xd = (slice(dx, w), slice(0, w - dx)) if dx >= 0 else (slice(0, w + dx), slice(-dx, w))
    o[yd, xd] = a[ys, xs]; return o
EX = 7.5                                                    # exageración del relieve para la luz
z = np.where(mar > .5, np.maximum(gaussian_filter(Z, 2.4), -7000) * .10, gaussian_filter(np.maximum(Z, 0), .7) + gaussian_filter(np.clip(Z, 0, 420), 1.6) * 2.2) / 111000 * PX * EX      # en píxeles
ny, nx = np.gradient(z); n = 1 / np.sqrt(nx ** 2 + ny ** 2 + 1); nx, ny, nz = -nx * n, -ny * n, n
az, el = math.radians(296), math.radians(34)                # sol: oeste-noroeste, tarde
S_ = np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)])
dif = np.clip(nx * S_[0] + ny * S_[1] + nz * S_[2], 0, 1)
def horizonte(ax, pasos):
    m = np.zeros_like(z)
    for k in pasos:
        dx, dy = int(round(math.sin(ax) * k)), int(round(-math.cos(ax) * k)); m = np.maximum(m, (corre(z, dy, dx) - z) / math.hypot(dx, dy))
    return np.arctan(m)
sombra = np.mean([1 - ss(el - .13, el + .13, horizonte(az + o, [2, 4, 7, 11, 16, 23, 32, 44, 60])) for o in (-.12, 0, .12)], 0)
cielo = np.mean([1 - np.sin(horizonte(math.radians(q), [2, 5, 10, 18, 32])) for q in range(0, 360, 36)], 0)
sol = (dif / math.sin(el)) * gaussian_filter(sombra, 1.1)
luz = sol[..., None] * np.array([1.06, .88, .64]) * .84 + (cielo ** 1.25)[..., None] * np.array([.50, .55, .66]) * 1.02
luz = np.where(mar[..., None] > .5, .80 + (luz - .80) * .35, luz)
x = c ** 1.12 * luz * 1.08
x = x / (1 + x * .22) * 1.14
gris = x.mean(-1, keepdims=True); x = np.clip(gris + (x - gris) * 1.0, 0, 1)
rgb = Image.fromarray((x * 255).astype('u1'))
os.makedirs(OUT, exist_ok=True)
for nom, w, q in (('terreno', 2048, 80), ('terreno-movil', 1152, 78)):
    rgb.resize((w, w * 4 // 3), Image.LANCZOS).save(f'{OUT}/{nom}.webp', quality=q, method=6)

# ---------- datos: alturas (raíz, 8 bits) y frontera (distancia con signo) y máscara (G agua, B bosque) ----------
w, h = 384, 512
zz = np.sqrt(np.clip(gaussian_filter(np.maximum(Z, 0), 2.6) / 6500, 0, 1))
A = Image.fromarray(zz.astype(np.float32)).resize((w, h), Image.BOX)
Image.fromarray(np.round(np.clip(np.asarray(A), 0, 1) * 255).astype('u1')).convert('RGB').save(f'{OUT}/alturas.webp', lossless=True, method=6)
sd = (distance_transform_edt(peru > .5) - distance_transform_edt(peru <= .5)) / PX
fr = Image.fromarray(gaussian_filter(np.clip(.5 + sd / 2, 0, 1), 3.2).astype(np.float32)).resize((768, 1024), Image.BOX)
Image.fromarray(np.round(np.clip(np.asarray(fr), 0, 1) * 255).astype('u1')).save(f'{OUT}/frontera.webp', quality=92, method=6)
m = np.stack([np.zeros_like(sd), np.maximum(mar, agua), gaussian_filter(bosque * ss(1500, 500, Z), 8)], -1).astype(np.float32)
m = np.stack([np.asarray(Image.fromarray(m[..., i]).resize((576, 768), Image.BOX)) for i in range(3)], -1)
Image.fromarray(np.round(np.clip(m, 0, 1) * 255).astype('u1')).save(f'{OUT}/mascara.webp', quality=88, method=6)
for q in ('terreno', 'terreno-movil', 'alturas', 'frontera', 'mascara'): print(q, os.path.getsize(f'{OUT}/{q}.webp') // 1024, 'KB')
