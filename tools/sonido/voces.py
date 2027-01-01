"""Voces 2 y 3 de QoriBot para altavoz de teléfono: menos subgrave, más presencia, y la misma sonoridad que las voces 1 y 4.
Entrada: 1.wav a 4.wav (48 kHz) en la carpeta de trabajo. Salida: n2.wav y n3.wav, que se pasan a AAC (68 kb/s)."""
import numpy as np,subprocess,sys
from scipy.signal import butter,sosfiltfilt,lfilter
def lee(p):
    c=int(subprocess.run(['ffprobe','-v','error','-show_entries','stream=channels','-of','csv=p=0',p],capture_output=True,text=True).stdout.strip().split(',')[0])   # como Web Audio: un canal suena entero en los dos
    r=subprocess.run(['ffmpeg','-loglevel','error','-i',p,'-ar','48000','-f','f32le','-'],capture_output=True).stdout
    x=np.frombuffer(r,np.float32).reshape(-1,c).astype(float);return np.repeat(x,2,1) if c==1 else x
def K(x,fs=48000):   # ponderación K (BS.1770)
    y=lfilter([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,.73248077421585],x,axis=0)
    return lfilter([1,-2,1],[1,-1.99004745483398,.99007225036621],y,axis=0)
def lufs(x):         # sonoridad máxima en ventana de 100 ms y en todo lo que suena
    y=K(x);e=(y**2).sum(1);n=4800;m=np.convolve(e,np.ones(n)/n,'valid');return -.691+10*np.log10(m.max()),-.691+10*np.log10(m[m>m.max()*.01].mean())
from scipy.signal import butter,sosfilt,sosfiltfilt
from scipy.io import wavfile
fs=48000
def shelf(x,f0,g,Q=.7):
    A=10**(g/40);w=2*np.pi*f0/fs;a=np.sin(w)/(2*Q);c=np.cos(w);r=2*np.sqrt(A)*a
    b=[A*((A+1)+(A-1)*c+r),-2*A*((A-1)+(A+1)*c),A*((A+1)+(A-1)*c-r)];d=[(A+1)-(A-1)*c+r,2*((A-1)-(A+1)*c),(A+1)-(A-1)*c-r]
    return lfilter(np.array(b)/d[0],np.array(d)/d[0],x)
def campana(x,f0,g,Q):
    A=10**(g/40);w=2*np.pi*f0/fs;a=np.sin(w)/(2*Q);c=np.cos(w);b=[1+a*A,-2*c,1-a*A];d=[1+a/A,-2*c,1-a/A];return lfilter(np.array(b)/d[0],np.array(d)/d[0],x)
def nivel(x): s=np.repeat(x[:,None],2,1);ph=sosfiltfilt(butter(2,450,'hp',fs=fs,output='sos'),s,axis=0);return lufs(s)[0],lufs(ph)[0]
ref=[]
for i in(1,4): x=lee(f'{i}.wav');ph=sosfiltfilt(butter(2,450,'hp',fs=fs,output='sos'),x,axis=0);ref.append((lufs(x)[0],lufs(ph)[0]))
meta=np.mean(ref,0);print('voces 1 y 4: entero',round(meta[0],1),'en teléfono',round(meta[1],1))
for i,(hp,sh,g,pf,pg,dr) in {2:(170,430,8,620,4,1.9),3:(170,400,10,600,4,2.6)}.items():
    x=lee(f'{i}.wav').mean(1);x=x/np.abs(x).max()
    y=sosfilt(butter(2,hp,'hp',fs=fs,output='sos'),x);y=campana(shelf(y,sh,g),pf,pg,1.0)
    # armónicos suaves de la misma voz: donde no hay nada que realzar, un ecualizador solo sube ruido
    e=y/np.abs(y).max();sat=np.tanh(e*dr)/np.tanh(dr);arm=sosfilt(butter(2,420,'hp',fs=fs,output='sos'),sat-e*np.dot(sat,e)/np.dot(e,e));y=e+arm*.9
    y=sosfilt(butter(2,4200,'lp',fs=fs,output='sos'),y);y=sosfilt(butter(1,150,'hp',fs=fs,output='sos'),y)
    a,b=nivel(y);gan=((meta[0]-a)+(meta[1]-b))/2;y=y*10**(gan/20);pk=20*np.log10(np.abs(y).max())
    n=int(.004*fs);y[:n]*=np.linspace(0,1,n);m=int(.03*fs);y[-m:]*=np.cos(np.linspace(0,np.pi/2,m))**2
    print(i,'entero %.1f teléfono %.1f pico %.1f'%(*nivel(y),pk));wavfile.write(f'n{i}.wav',fs,(np.clip(y,-1,1)*32767).astype(np.int16))
