import math,os,urllib.request,concurrent.futures as cf,collections,sys
L0,L1,B0,B1=-81.8,-68.2,-18.8,.4;Z=10;n=2**Z
X=lambda l:int((l+180)/360*n);Y=lambda b:int((1-math.asinh(math.tan(math.radians(b)))/math.pi)/2*n)
T=[(x,y) for x in range(X(L0),X(L1)+1) for y in range(Y(B1),Y(B0)+1)];F=collections.Counter()
def f(t):
    p=f't10/{t[0]}_{t[1]}.png'
    if os.path.exists(p): return
    for k in range(4):
        try:
            r=urllib.request.urlopen(f'https://elevation-tiles-prod.s3.amazonaws.com/terrarium/{Z}/{t[0]}/{t[1]}.png',timeout=30);b=r.read();open(p,'wb').write(b);return [s.split('/')[0] for s in (r.headers.get('x-amz-meta-x-imagery-sources') or '?').split(',')]
        except Exception as e: err=e
    return ['FALLA']
with cf.ThreadPoolExecutor(40) as ex:
    for r in ex.map(f,T):
        for q in set(r or []): F[q.strip()]+=1
print(len(T),'mosaicos',dict(F));open('t10.fin','w').write(str(dict(F)))
