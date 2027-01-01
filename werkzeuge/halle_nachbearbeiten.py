import sys
from PIL import Image,ImageFilter,ImageChops
import numpy as np
def post(ein,aus,q=90):
    a=np.asarray(Image.open(ein).convert('RGB')).astype('f4')/255;H,W=a.shape[:2]
    hell=a*np.clip((a.max(-1,keepdims=True)-.45)/.4,0,1)*np.clip((a.max(-1,keepdims=True)-a.min(-1,keepdims=True))*2.2,0,1)
    im=Image.fromarray((hell*255).astype('u1'));g=np.zeros_like(a)
    for r,k in((W/500,.35),(W/140,.30),(W/45,.28)):g+=k*np.asarray(im.filter(ImageFilter.GaussianBlur(r))).astype('f4')/255
    o=1-(1-a)*(1-np.clip(g,0,1))
    i=Image.fromarray((np.clip(o,0,1)*255).astype('u1')).filter(ImageFilter.UnsharpMask(1.1,70,2));i.save(aus,**({'quality':q,'method':6} if aus.endswith('webp') else {}))
if __name__=='__main__':post(*sys.argv[1:3])
