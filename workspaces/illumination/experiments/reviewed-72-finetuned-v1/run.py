"""Run frozen methods on every accepted image; preserve immutable run outputs."""
from collections import Counter
import json
import os
from pathlib import Path
import shutil
import sys
import time

from ece253.data import sha256
from ece253.detector import detect_processed_run, validate_checkpoint
from ece253.pipeline import capture_source_hashes, process_frames

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
OUTPUT = ROOT/'runs/illumination/reviewed-72-finetuned-v1'
ARMS = ['original','msr','msr_adapted','uformer_large','uformer_large_adapted','resize_only']


def main():
    os.environ.setdefault('YOLO_CONFIG_DIR',str(ROOT/'tmp/ultralytics'))
    os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'tmp/matplotlib'))
    os.environ.setdefault('YOLO_AUTOINSTALL','false')
    if OUTPUT.exists(): raise FileExistsError('Choose a fresh experiment version; preserve earlier outputs')
    previous_path=HERE.parent/'reviewed-seven-finetuned-v1/record.json'
    previous=json.loads(previous_path.read_text())
    packet=HERE.parent/'broader100-review-v1'
    confirmation=json.loads((packet/'confirmation-record.json').read_text())
    label_path=ROOT/confirmation['labels_path']; labels=json.loads(label_path.read_text())
    assert sha256(label_path)==confirmation['labels_sha256']
    accepted=[x for x in labels['frames'] if x['annotation_status']=='human_reviewed']
    assert len(accepted)==72 and sum(len(x['objects']) for x in accepted)==78
    assert len(labels['frames'])==100 and sum(x['deferred'] for x in labels['frames'])==28
    frames=[]
    old=json.loads((ROOT/'data/annotations/seven100-v1-review1/labels.json').read_text())
    training={x['frame_id'] for x in old['frames'] if x['split']=='train'}
    for row in accepted:
        assert row['approved_fields']==['objects'] and row['review_decision']=='accepted_boxes_unchanged'
        assert row['split']==row['source_split']=='unassigned' and not row['complete_frame_checked']
        assert not row['artifact_flags_human_reviewed'] and row['frame_id'] not in training
        assert row['session_id'] in ['session-003','session-004']
        assert sha256(ROOT/row['path'])==row['sha256']
        frames.append({**row,'path':str(ROOT/row['path'])})
    assert len({f['frame_id'] for f in frames})==72
    detector=previous['detector'];_,model=validate_checkpoint(ROOT,detector)
    assert model['sha256']==previous['model']['sha256']
    configs={a:previous['method_configs'][a] for a in ARMS}
    sources=capture_source_hashes(ROOT)
    record={'status':'in_progress','run_root':str(OUTPUT.relative_to(ROOT)),
            'scope':'72 human-confirmed selected-reference images, 78 boxes; not an independent test',
            'frames':[{**f,'path':str(Path(f['path']).relative_to(ROOT))} for f in frames],
            'sessions':dict(Counter(f['session_id'] for f in frames)),
            'clips':len({f['video_id'] for f in frames}),
            'labels_path':str(label_path.relative_to(ROOT)),'labels_sha256':sha256(label_path),
            'confirmation_record_sha256':sha256(packet/'confirmation-record.json'),
            'prior_config_record_sha256':sha256(previous_path),'source_hashes':sources,
            'plan_sha256':sha256(HERE/'PLAN.md'),'runner_sha256':sha256(Path(__file__)),
            'method_configs':configs,'detector':detector,'model':model,
            'operating_confidence':.25,'match_iou':.5,'source_splits_preserved':True,
            'source_labels_unchanged':True,'settings_changed_after_results':False,'runs':{}}
    OUTPUT.mkdir(parents=True)
    for name in ['PLAN.md','run.py','evaluate.py']:shutil.copy2(HERE/name,OUTPUT/name)
    def save():
        text=json.dumps(record,indent=2)+'\n'
        (OUTPUT/'record.json').write_text(text);(HERE/'record.json').write_text(text)
    save()
    for arm,config in configs.items():
        start=time.perf_counter();print('PROCESS',arm,'72 full native images',flush=True)
        process_frames(frames,config,OUTPUT/arm,identity_storage='hardlink' if arm=='original' else 'png')
        print('DETECT',arm,flush=True)
        detect_processed_run(ROOT,OUTPUT/arm,detector)
        record['runs'][arm]={'path':str((OUTPUT/arm).relative_to(ROOT)),
                            'run_json_sha256':sha256(OUTPUT/arm/'run.json'),
                            'predictions_sha256':sha256(OUTPUT/arm/'predictions.json'),
                            'wall_seconds':round(time.perf_counter()-start,3)}
        save();print('DONE',arm,record['runs'][arm]['wall_seconds'],'seconds',flush=True)
    assert capture_source_hashes(ROOT)==sources and sha256(label_path)==record['labels_sha256']
    assert sha256(HERE/'PLAN.md')==record['plan_sha256'] and sha256(Path(__file__))==record['runner_sha256']
    record.update(status='inference_complete');save()
    print('INFERENCE COMPLETE',OUTPUT,flush=True)


if __name__=='__main__':main()
