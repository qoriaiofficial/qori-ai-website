"""Genera los SVG de curvas de nivel (tarjetas y cierre) con los mismos datos que generar_mapa.py.
Uso:  python generar_curvas.py <carpeta con tiles/> <carpeta de salida>"""
import glob, math, os, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
from shapely.geometry import LineString
import contourpy
SRC, OUT = sys.argv[1], sys.argv[2]
N = 2 ** 7 * 256
T = {tuple(map(int, os.path.basename(f)[:-4].split('_'))): f for f in glob.glob(SRC + '/tiles/*.png')}
x0, y0 = min(k[0] for k in T), min(k[1] for k in T)
dem = np.zeros(((max(k[1] for k in T) - y0 + 1) * 256, (max(k[0] for k in T) - x0 + 1) * 256), np.float32)
for (x, y), f in T.items():
    a = np.asarray(Image.open(f).convert('RGB')).astype(np.float32)
    dem[(y - y0) * 256:(y - y0 + 1) * 256, (x - x0) * 256:(x - x0 + 1) * 256] = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
def svg(nombre, lon, lat, ancho, w, h, suave, niveles, color, grosor, minimo, tol=.6):
    img = gaussian_filter(dem, suave); gx, gy = np.meshgrid(np.linspace(0, w, w // 3), np.linspace(0, h, h // 3))
    lo = lon + (gx / w - .5) * ancho; la = lat - (gy - h / 2) / w * ancho
    px = (lo + 180) / 360 * N - x0 * 256 - .5; py = (1 - np.arcsinh(np.tan(np.radians(la))) / math.pi) / 2 * N - y0 * 256 - .5
    z = map_coordinates(img, [py, px], order=1, mode='nearest')
    if niveles == 'cuantiles': niveles = np.quantile(z, np.linspace(.04, .97, 15))
    g = contourpy.contour_generator(gx[0], gy[:, 0], z); d = []
    for lv in niveles:
        for l in g.lines(float(lv)):
            s = LineString(l)
            if s.length < minimo: continue
            q = np.round(np.array(s.simplify(tol).coords)).astype(int)
            d.append('M%d %d' % tuple(q[0]) + 'l' + ' '.join('%d %d' % tuple(b - a) for a, b in zip(q, q[1:])))
    t = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid slice"><path fill="none" stroke="{color}" stroke-width="{grosor}" stroke-linejoin="round" d="{"".join(d)}"/></svg>'
    open(f'{OUT}/{nombre}.svg', 'w').write(t); print(nombre, round(len(t) / 1024, 1), 'KB')
O = '#2A1B02'
svg('curvas-costa', -76.75, -12.0, 1.7, 420, 520, 3, [0, 100, 300, 600, 1000, 1500, 2000, 2500, 3000, 3500, 4000, 4500, 5000], O, 1.5, 70, 1.0)
svg('curvas-sierra', -71.9, -13.4, 1.9, 420, 520, 3.4, range(1000, 6200, 350), O, 1.5, 70, 1.1)
svg('curvas-selva', -73.6, -4.2, 3.2, 420, 520, 5, 'cuantiles', O, 1.5, 90, 1.1)
svg('curvas-cierre', -76.6, -10.3, 9.5, 1600, 900, 5, [-5000, -4000, -3000, -2000, -1000, -200, 0, 500, 1200, 2000, 2800, 3600, 4400], '#D4AF37', 1.3, 130, 1.4)
