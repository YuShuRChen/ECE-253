"""Prepare immutable native-geometry HLG annotation views, not model results.

uv run --frozen python scripts/prepare_annotation_seven.py
Fixed conversion is documented in docs/annotation-hlg-policy.md.
"""
from pathlib import Path
import hashlib,json
import av,cv2
import numpy as np
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[1]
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

def main():
    destination=ROOT/'data/frames/seven-candidates-v1';destination.mkdir(parents=True,exist_ok=True)
    previews=ROOT/'tmp/seven-annotations';previews.mkdir(parents=True,exist_ok=True)
    inventory=json.loads((ROOT/'data/manifests/video-metadata.json').read_text())
    frames=[]
    for capture in inventory['videos']:
        if capture['video_id'] not in ('IMG_2041','IMG_2044','IMG_2045'):continue
        source=ROOT/'data'/capture['path']
        assert hashlib.sha256(source.read_bytes()).hexdigest()==capture['sha256']
        assert capture['media']['color_transfer']==18
        with av.open(str(source)) as container:
            for i,frame in enumerate(container.decode(video=0)):
                if i%6:continue
                fid=f'{capture["video_id"]}_f{i:06d}';path=destination/f'{fid}.png'
                if not path.exists():Image.fromarray(convert(frame)).save(path)
                frames.append({'frame_id':fid,'video_id':capture['video_id'],'frame_index':i,
                    'timestamp_seconds':float(frame.time),'width':frame.width,'height':frame.height,
                    'path':str(path.relative_to(ROOT)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                    'source_path':capture['path'],'source_sha256':capture['sha256'],
                    'session_id':None,'split':'unassigned','source_split':'unassigned',
                    'annotation_purpose':'development_annotation_candidate_only',
                    'color_conversion':POLICY})
        print(capture['video_id'],'prepared',flush=True)
    doc={'dataset_revision':inventory['dataset']['hf_dataset_revision'],'color_policy':POLICY,
         'pyav_version':av.__version__,'opencv_version':cv2.__version__,
         'conversion_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
         'sampling':'every sixth decoded frame, source timestamp, no geometric resizing/rotation',
         'frames':frames}
    (destination/'frames.json').write_text(json.dumps(doc,indent=2)+'\n')
    for video in ('IMG_2041','IMG_2044','IMG_2045'):
        fs=[f for f in frames if f['video_id']==video]
        for page in range((len(fs)+5)//6):
            sheet=Image.new('RGB',(1920,3*570),'white');draw=ImageDraw.Draw(sheet)
            for k,f in enumerate(fs[page*6:page*6+6]):
                x=k%2*960;y=k//2*570
                sheet.paste(Image.open(ROOT/f['path']).resize((960,540)),(x,y+30))
                draw.text((x+5,y+5),f['frame_id']+' | HLG annotation view',fill='black')
            sheet.save(previews/f'{video}-{page+1:02}.jpg',quality=95)
    print('Prepared',len(frames),'HLG annotation candidates.',flush=True)

if __name__=='__main__':main()
