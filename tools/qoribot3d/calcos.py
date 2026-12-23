import os,cv2,numpy as np
from PIL import Image
R=os.environ['QB_RENDERS'];I={k:np.asarray(Image.open(R+f).convert('RGB')) for k,f in (('F','4.webp'),('T','1.webp'),('L','2.png'),('E','3.webp'))}
def rec(k,x0,y0,x1,y1,H=470,paso=10):
    e=H/(y1-y0);im=cv2.resize(I[k][y0:y1,x0:x1],None,fx=e,fy=e,interpolation=cv2.INTER_CUBIC);
    for x in range((x0//paso+1)*paso,x1,paso): X=int((x-x0)*e);im[::4,X]=(255,0,255) if x%50 else (0,0,255);(x%(paso*2)==0) and cv2.putText(im,str(x),(X+1,11),0,.38,(0,0,160),1)
    for y in range((y0//paso+1)*paso,y1,paso): Y=int((y-y0)*e);im[Y,::4]=(255,0,255) if y%50 else (0,0,255);(y%(paso*2)==0) and cv2.putText(im,str(y),(1,Y-1),0,.38,(0,0,160),1)
    cv2.putText(im,k,(im.shape[1]-24,30),0,.9,(255,0,0),2);return im
def fila(L): h=max(i.shape[0] for i in L);return np.hstack([np.pad(i,((0,h-i.shape[0]),(0,6),(0,0))) for i in L])
def hj(f,filas):
    r=[fila(x) for x in filas];W=max(x.shape[1] for x in r);cv2.imwrite(f,np.vstack([np.pad(x,((0,6),(0,W-x.shape[1]),(0,0))) for x in r])[...,::-1])
if __name__=='__main__':
    hj('v/d1.png',[[rec('F',462,168,585,282),rec('E',440,180,590,345),rec('L',480,245,600,360),rec('F',470,440,575,580)],[rec('F',488,565,552,640),rec('F',360,650,460,745),rec('F',495,405,550,465),rec('F',375,800,490,910),rec('L',495,765,610,905)],[rec('F',272,515,385,630),rec('L',470,510,565,625),rec('F',545,640,645,745),rec('E',370,785,480,880),rec('L',590,630,665,740)]])
