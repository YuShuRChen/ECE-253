"""Prepare immutable native-geometry HLG annotation views, not model results.

uv run --frozen python scripts/prepare_annotation_seven.py
Fixed conversion is documented in docs/annotation-hlg-policy.md.
"""
from pathlib import Path
import hashlib,json
import av,cv2
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[1]
# Keep the original script entry point, using the shared, unchanged conversion.
import sys
sys.path.insert(0,str(ROOT/'src'))
from ece253.color import POLICY,convert,hlg_rgb_to_srgb,primaries_matrix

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
         'conversion_module_sha256':hashlib.sha256((ROOT/'src/ece253/color.py').read_bytes()).hexdigest(),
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
