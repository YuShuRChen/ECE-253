"""Create explicitly unreviewed annotation records; never infer negative labels."""
import json
from pathlib import Path


def create_template(frame_manifest, output):
    output = Path(output)
    if output.exists():
        return json.loads(output.read_text())
    manifest = json.loads(Path(frame_manifest).read_text())
    rows = []
    for frame in manifest['frames']:
        rows.append({k: frame[k] for k in ('frame_id', 'path', 'width', 'height', 'session_id', 'split')})
        rows[-1].update(annotation_status='unreviewed', annotator=None, second_review=None, objects=None,
                        issues={'illumination_glare': None, 'motion_blur': None, 'background_similarity': None},
                        ignore_regions=[], exclude_from_scoring=False, notes='')
    result = {'schema_version': 1, 'frame_manifest': 'data/frames/pilot-v1/frames.json',
              'note': 'objects:null means unlabeled; only a reviewed objects:[] frame is a negative example', 'frames': rows}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + '\n')
    return result
