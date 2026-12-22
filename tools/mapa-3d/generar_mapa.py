"""Genera assets/3d/peru.bin: modelo low-poly del Peru con relieve real.

Datos (todos de dominio publico):
  - Limite del pais, rios y lagos: Natural Earth 1:10m.
  - Relieve: NASA SRTM + USGS GMTED2010 (tierra) y NOAA ETOPO1 (mar), leidos de los
    mosaicos "terrarium" zoom 7 del registro abierto de AWS (elevation-tiles-prod).
    El encabezado x-amz-meta-x-imagery-sources de los 48 mosaicos usados solo
    nombra srtm, gmted y etopo1.

Uso:  python generar_mapa.py <carpeta con tiles/*.png y los .json> <salida.bin>
"""
import glob, json, math, os, struct, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import Delaunay, cKDTree
from scipy.interpolate import LinearNDInterpolator
from shapely.geometry import shape, LineString, Point, box
from shapely.ops import linemerge
from shapely import contains_xy
import contourpy

SRC, OUT = sys.argv[1], sys.argv[2]
Z, N = 7, 2 ** 7 * 256
LON0, LAT0 = -75.0, -9.2                      # centro del modelo
K = math.cos(math.radians(LAT0))              # correccion de longitud
rng = np.random.default_rng(2027)

# ---------- relieve ----------
tiles = {tuple(map(int, os.path.basename(f)[:-4].split('_'))): f for f in glob.glob(SRC + '/tiles/*.png')}
xs, ys = [k[0] for k in tiles], [k[1] for k in tiles]
x0, y0 = min(xs), min(ys)
dem = np.zeros(((max(ys) - y0 + 1) * 256, (max(xs) - x0 + 1) * 256), np.float32)
for (x, y), f in tiles.items():
    a = np.asarray(Image.open(f).convert('RGB')).astype(np.float32)
    dem[(y - y0) * 256:(y - y0 + 1) * 256, (x - x0) * 256:(x - x0 + 1) * 256] = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768

def pix(lon, lat):
    px = (np.asarray(lon) + 180) / 360 * N - x0 * 256 - .5
    py = (1 - np.arcsinh(np.tan(np.radians(lat))) / math.pi) / 2 * N - y0 * 256 - .5
    return py, px
def sampler(img): return lambda lon, lat: map_coordinates(img, pix(lon, lat), order=1, mode='nearest')
land = gaussian_filter(np.maximum(dem, 0), 3.2)       # ~3-4 km: conserva cumbres, quita ruido
elev, sea = sampler(land), sampler(gaussian_filter(dem, 7))
broad = sampler(gaussian_filter(np.maximum(dem, 0), 28))

# ---------- limite ----------
per = next(f for f in json.load(open(SRC + '/c50.json'))['features'] if f['properties']['ADM0_A3'] == 'PER')
poly = max(shape(per['geometry']).geoms, key=lambda g: g.area) if per['geometry']['type'] == 'MultiPolygon' else shape(per['geometry'])
ring = poly.simplify(.02).exterior
nB = int(ring.length / .11)
B = np.array([ring.interpolate(i / nB, normalized=True).coords[0] for i in range(nB)])
from shapely.geometry import Polygon
P = Polygon(B)
inner = P.buffer(-.07)

# ---------- triangulacion adaptativa ----------
bx0, by0, bx1, by1 = P.bounds
gx, gy = np.meshgrid(np.arange(bx0, bx1, .04), np.arange(by0, by1, .04))
cand = np.column_stack([gx.ravel(), gy.ravel()])
cand = cand[contains_xy(inner, cand[:, 0], cand[:, 1])]
cz = elev(cand[:, 0], cand[:, 1])
s = .46; hx = []
for j, y in enumerate(np.arange(by0, by1, s * .866)):
    for x in np.arange(bx0 + (j % 2) * s / 2, bx1, s):
        p = np.array([x, y]) + rng.uniform(-.12, .12, 2)
        if inner.contains(Point(p)): hx.append(p)
pts = np.vstack([B, np.array(hx)])
for it in range(16):
    e = np.abs(LinearNDInterpolator(pts, elev(pts[:, 0], pts[:, 1]))(cand) - cz)
    e = np.nan_to_num(e)
    d = cKDTree(pts).query(cand)[0]
    e[d < .115] = 0
    add = []
    for i in np.argsort(-e)[:2500]:
        if e[i] < 60: break
        if all((cand[i][0] - q[0]) ** 2 + (cand[i][1] - q[1]) ** 2 > .17 ** 2 for q in add):
            add.append(cand[i])
        if len(add) >= 160: break
    if not add: break
    pts = np.vstack([pts, add])
tri = Delaunay(pts).simplices
c = pts[tri].mean(1)
tri = tri[contains_xy(P, c[:, 0], c[:, 1])]
a, b, d = pts[tri[:, 0]], pts[tri[:, 1]], pts[tri[:, 2]]
area = (b[:, 0] - a[:, 0]) * (d[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (d[:, 0] - a[:, 0])
tri[area < 0] = tri[area < 0][:, ::-1]                # todas hacia arriba
h = elev(pts[:, 0], pts[:, 1])

# ---------- regiones: divisoria de los Andes por latitud ----------
lat_r = np.arange(-18.6, .4, .1); lon_r = np.arange(-81.6, -68.4, .05)
G = broad(*np.meshgrid(lon_r, lat_r)); 
MM = contains_xy(P, *np.meshgrid(lon_r, lat_r)); G = np.where(MM, G, -1)
div = np.array([lon_r[g.argmax()] if g.max() > 900 else np.nan for g in G])
ok = ~np.isnan(div); div = np.interp(lat_r, lat_r[ok], div[ok]); div = gaussian_filter(div, 4)
def region(lon, lat, z):
    west = lon < np.interp(lat, lat_r, div)
    f = lambda lo, hi: np.clip((hi - z) / (hi - lo), 0, 1)
    return np.where(west, f(350, 1100), 0), np.where(~west, f(500, 1400), 0)      # costa, selva
rc, rs = region(pts[:, 0], pts[:, 1], h)

# ---------- rios y lagos ----------
def lines_of(g):
    if g.is_empty: return []
    if g.geom_type == 'LineString': return [g]
    return [l for q in getattr(g, 'geoms', []) for l in lines_of(q)]
riv = []
for f in json.load(open(SRC + '/rivers.json'))['features']:
    if not f['geometry']: continue
    g = shape(f['geometry'])
    if g.intersects(P): riv += [(l, 0) for l in lines_of(g.intersection(P.buffer(-.02)))]
m = linemerge([l for l, _ in riv]); riv = [l for l in lines_of(m) if l.length > .35]
lakes = []
for f in json.load(open(SRC + '/lakes.json'))['features']:
    if not f['geometry']: continue
    g = shape(f['geometry'])
    if g.intersects(P) and g.area > .05: lakes += lines_of(g.boundary.intersection(P))
def densify(l, step):
    n = max(2, int(l.length / step)); return np.array([l.interpolate(i / n, normalized=True).coords[0] for i in range(n + 1)])
surf = LinearNDInterpolator(pts, h)
drape = [np.column_stack([q, np.nan_to_num(surf(q), nan=0) + 25]) for q in (densify(l.simplify(.012), .07) for l in riv + lakes)]

# ---------- curvas del fondo marino (ETOPO1), solo frente a la costa ----------
ox, oy = np.arange(-84.4, -69.5, .1), np.arange(-19.4, -2.2, .1)
O = sea(*np.meshgrid(np.clip(ox, -84.3, 0), oy))
cg = contourpy.contour_generator(ox, oy, O)
ocean = []
for lv in (-200, -1000, -2000, -3000, -4000, -5000, -6000):
    for l in cg.lines(lv):
        if len(l) < 14: continue
        q = densify(LineString(l).simplify(.03), .12)
        dist = np.array([P.exterior.distance(Point(p)) for p in q])
        near = (dist < 2.3) & ~contains_xy(P, q[:, 0], q[:, 1]) & (q[:, 0] < -70.3)
        k = 0
        while k < len(q):
            if near[k]:
                j = k
                while j < len(q) and near[j]: j += 1
                if j - k > 8: ocean.append(np.column_stack([q[k:j], dist[k:j] * 1000]))   # 3a columna: distancia a la costa
                k = j
            k += 1

# ---------- puntos de selva (copas) ----------
S = []
while len(S) < 2600:
    q = np.array([rng.uniform(bx0, bx1), rng.uniform(by0, by1)])
    if not inner.contains(Point(q)): continue
    z = float(elev(q[:1], q[1:])[0]); r = region(q[:1], q[1:], np.array([z]))[1][0]
    if rng.random() < r ** 2: S.append((q[0], q[1], float(np.nan_to_num(surf(q[None])[0])) + 60))
S = np.array(S)

# ---------- halo: distancia al pais (0 dentro, 255 = 2 grados o mas), para un brillo suave sin puntas ----------
HX0, HX1, HY0, HY1, HW, HH = -84.0, -66.0, -21.0, 3.0, 96, 128          # lon, lat, tamano de la textura
hx_, hy_ = np.meshgrid(HX0 + (np.arange(HW) + .5) / HW * (HX1 - HX0), HY1 - (np.arange(HH) + .5) / HH * (HY1 - HY0))
halo = np.array([0 if P.contains(Point(a, b)) else P.exterior.distance(Point(a, b)) for a, b in zip(hx_.ravel(), hy_.ravel())]).reshape(HH, HW)
halo = np.round(np.clip(gaussian_filter(halo, .8) / 2, 0, 1) * 255).astype('u1')

# ---------- paradas ----------
STOPS = {'costa': (-77.04, -12.05), 'sierra': (-71.97, -13.52), 'selva': (-73.25, -3.75)}
for k, (lo, la) in STOPS.items(): print('parada', k, lo, la, 'altura modelo', round(float(np.nan_to_num(surf([[lo, la]])[0]))), 'm')

# ---------- binario ----------
X = lambda lon: np.round((np.asarray(lon) - LON0) * K * 1000).astype('<i2')
ZZ = lambda lat: np.round(-(np.asarray(lat) - LAT0) * 1000).astype('<i2')
Y = lambda z: np.round(z).astype('<i2')
def poly_pack(ls):
    lens = np.array([len(l) for l in ls], '<u2'); q = np.vstack(ls)
    return lens, np.column_stack([X(q[:, 0]), Y(q[:, 2]), ZZ(q[:, 1])]).astype('<i2')
used = np.unique(tri); assert len(used) == len(pts) and len(pts) < 65536
rl, rp = poly_pack(drape); ol, op = poly_pack(ocean)
head = struct.pack('<8I', len(pts), len(tri), nB, len(rl), len(rp), len(ol), len(op), len(S))
parts = [head,
         np.column_stack([X(pts[:, 0]), Y(h), ZZ(pts[:, 1])]).astype('<i2').tobytes(),
         rp.tobytes(), op.tobytes(),
         np.column_stack([X(S[:, 0]), Y(S[:, 2]), ZZ(S[:, 1])]).astype('<i2').tobytes(),
         tri.astype('<u2').tobytes(), rl.tobytes(), ol.tobytes(),
         np.column_stack([np.round(rc * 255), np.round(rs * 255)]).astype('u1').tobytes(),
         halo.tobytes()]
open(OUT, 'wb').write(b''.join(parts))
print('vertices', len(pts), 'triangulos', len(tri), 'borde', nB, 'rios', len(rl), len(rp), 'mar', len(ol), len(op), 'altura max', int(h.max()), 'KB', round(os.path.getsize(OUT) / 1024, 1))
