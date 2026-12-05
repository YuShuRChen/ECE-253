"""Fixed native-geometry HLG annotation view; see docs/annotation-hlg-policy.md."""
import cv2
import numpy as np

POLICY='hlg1000-reinhard100-srgb-v1'

def primaries_matrix(points):
    xyz=np.array([[x/y,1,(1-x-y)/y] for x,y in points],dtype=np.float64).T
    x,y=.3127,.3290
    white=np.array([x/y,1,(1-x-y)/y])
    return xyz@np.diag(np.linalg.solve(xyz,white))

MATRIX=np.linalg.solve(primaries_matrix([(.64,.33),(.30,.60),(.15,.06)]),
                       primaries_matrix([(.708,.292),(.170,.797),(.131,.046)])).astype(np.float32)

def hlg_rgb_to_srgb(rgb):
    encoded=np.clip(np.asarray(rgb,dtype=np.float32),0,1)
    a=.17883277;b=1-4*a;c=.5-a*np.log(4*a)
    scene=np.where(encoded<=.5,encoded**2/3,(np.exp((encoded-c)/a)+b)/12)
    ys=scene@np.array([.2627,.6780,.0593],dtype=np.float32)
    display=1000*scene*np.maximum(ys,0)[...,None]**.2
    linear=display@MATRIX.T/100
    lum=np.maximum(linear@np.array([.2126,.7152,.0722],dtype=np.float32),0)
    # Fixed global luminance Reinhard, normalized so nominal 1000-nit white maps to 1.
    mapped=linear*(1.1/(1+lum))[...,None]
    mapped=np.clip(mapped,0,1)  # Explicit simple output-gamut clipping, no local processing.
    srgb=np.where(mapped<=.0031308,12.92*mapped,1.055*mapped**(1/2.4)-.055)
    return np.rint(np.clip(srgb,0,1)*255).astype(np.uint8)

def convert(frame):
    if frame.format.name!='yuv420p10le' or frame.color_range!=1 or frame.colorspace!=9:
        raise ValueError('This annotation recipe requires limited-range 10-bit BT.2020 NCL YUV420.')
    planes=[]
    for p in frame.planes:
        planes.append(np.frombuffer(p,dtype='<u2').reshape(p.height,p.line_size//2)[:,:p.width].astype(np.float32))
    y=(planes[0]-64)/876
    cb=cv2.resize((planes[1]-512)/896,(frame.width,frame.height),interpolation=cv2.INTER_LINEAR)
    cr=cv2.resize((planes[2]-512)/896,(frame.width,frame.height),interpolation=cv2.INTER_LINEAR)
    r=y+1.4746*cr;b=y+1.8814*cb;g=(y-.2627*r-.0593*b)/.6780
    return hlg_rgb_to_srgb(np.stack([r,g,b],axis=-1))

