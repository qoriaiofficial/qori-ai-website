#!/usr/bin/env python3
"""Versiones livianas de las fotos (WebP), para que cada pantalla baje solo lo que muestra.
   Noticias:  assets/uploads/NOMBRE.jpg  ->  assets/img/noticias/NOMBRE-1050.webp (1050x591: la misma proporción exacta que 1400x788)
   Aprende:   assets/img/aprende/region-*.webp  ->  la misma carpeta, -800.webp
   Uso, desde la raíz del repo:  pip install pillow && python3 tools/fotos/fotos.py
   Si una foto nueva todavía no las tiene, el sitio usa la original: nada se rompe. La original nunca se toca."""
import glob, os
from PIL import Image

def hace(f, salida, anchos, q):
    im = Image.open(f).convert('RGB')
    for a in anchos:
        d = f'{salida}-{a}.webp'
        if a >= im.width or os.path.exists(d): continue
        im.resize((a, round(im.height * a / im.width)), Image.LANCZOS).save(d, 'WEBP', quality=q, method=6)
        if os.path.getsize(d) >= os.path.getsize(f): os.remove(d); continue      # no sirve si pesa más que la original
        print(d, os.path.getsize(d) // 1024, 'KB')

os.makedirs('assets/img/noticias', exist_ok=True)
for f in sorted(glob.glob('assets/uploads/*.jpg') + glob.glob('assets/uploads/*.jpeg') + glob.glob('assets/uploads/*.png')):
    hace(f, 'assets/img/noticias/' + os.path.splitext(os.path.basename(f))[0], (1050,), 90)
for f in sorted(x for x in glob.glob('assets/img/aprende/region-*.webp') if x.count('-') == 1):
    hace(f, f[:-5], (800,), 88)
# Portada de Aprende en teléfono: la foto de siempre recortada a lo que un teléfono llega a mostrar (los mismos píxeles, en el mismo sitio con background-position 55%).
if not os.path.exists('assets/img/hero-poster-v2-tel.avif'):
    im = Image.open('assets/img/hero-poster-v2.jpg').convert('RGB').crop((660, 0, 1380, 832))
    im.save('assets/img/hero-poster-v2-tel.avif', 'AVIF', quality=60, speed=2); im.save('assets/img/hero-poster-v2-tel.webp', 'WEBP', quality=80, method=6)
