# Color del suelo sin luz: la misma paleta aprobada (generar_terreno.py), sin nieve, sin ríos y sin grano, que en la versión HD van aparte.
import os,re,sys
s=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','generar_terreno.py')).read()
s=s[:s.index("# ---------- luz ----------")]
def q(a,b,n=1):
    global s
    assert s.count(a)==n,(a,s.count(a));s=s.replace(a,b)
q("c = mez(c, plano('#F4F3EE'), ss(4780, 5180, Z2 + np.clip(tpi, -200, 500) * .55 + 70 * n2))\n","")
q("agua = np.clip(np.maximum(lagos, rio * (1 - .6 * pac) * ss(3600, 1500, Z2 - lagos * 9000)), 0, 1) * tierra","lagos = np.where((LON > -70.7) & (LON < -68.2) & (LAT < -15) & (LAT > -17), 0, lagos); agua = lagos * tierra")
q("n0, n1, n2, n3 = ruido(.8), ruido(2), ruido(9), ruido(34)","n0, n1, n2, n3 = ruido(3) * .3, ruido(4) * .6, ruido(9), ruido(34)")
q("c = mez(c, mc, mar)","c = mez(c, mc, mar); np.save(OUT + '/color.npy', c.astype(np.float32)); np.save(OUT + '/peru.npy', peru)")
sys.argv=['x',sys.argv[1],sys.argv[2],sys.argv[3]];exec(s)
