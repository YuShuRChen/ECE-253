"""Check frozen sources, geometry, draft boundary, links and generated UI behavior."""
from collections import Counter
import json
from pathlib import Path
import re
import runpy
import subprocess

from ece253.data import sha256
from ece253.pipeline import capture_source_hashes

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
OUTPUT = ROOT / 'runs/illumination/broader100-review-v1'


def main():
    record = json.loads((HERE/'record.json').read_text())
    sample = json.loads((HERE/'selection.json').read_text())
    packet = json.loads((HERE/'review-selection.json').read_text())
    assert packet == json.loads((OUTPUT/'selection.json').read_text())
    assert record == json.loads((OUTPUT/'record.json').read_text())
    for field, path in [('sampling_selection_sha256',HERE/'selection.json'),
                        ('review_selection_sha256',HERE/'review-selection.json'),
                        ('ai_decisions_sha256',HERE/'ai-decisions.json'),
                        ('builder_sha256',HERE/'build.py'),('preparer_sha256',HERE/'prepare.py'),
                        ('baseline_predictions_sha256',OUTPUT/'original/predictions.json'),
                        ('html_sha256',OUTPUT/'index.html'),('review_html_sha256',OUTPUT/'review.html')]:
        assert record[field] == sha256(path), field
    run = json.loads((OUTPUT/'original/run.json').read_text())
    pred = json.loads((OUTPUT/'original/predictions.json').read_text())
    assert pred['source_hashes'] == capture_source_hashes(ROOT)
    assert pred['processing_config']['method']=='identity'
    assert pred['model']['sha256']==record['model_sha256']==sha256(ROOT/pred['model']['path'])
    assert pred['config']['classes']==[0] and pred['config']['conf']==.05 and pred['config']['imgsz']==1280
    expected={r['frame']['frame_id'] for r in sample['frames']}
    assert len(expected)==100 and not expected.intersection(sample['excluded_frame_ids'])
    assert {r['frame']['frame_id'] for r in packet['frames']}==expected
    assert {r['frame_id'] for r in pred['frames']}==expected
    assert len(run['frames'])==100 and {r['frame_id'] for r in run['frames']}==expected
    processed={r['frame_id']:r for r in run['frames']}
    for r in pred['frames']:
        original=processed[r['frame_id']]
        assert original['input_sha256']==original['output_sha256']==r['processed_sha256']
        assert sha256(OUTPUT/'original'/original['output_path'])==original['output_sha256']
    assert len({r['review_id'] for r in packet['frames']})==100
    assert Counter(r['frame']['session_id'] for r in packet['frames'])=={'session-003':50,'session-004':50}
    assert len({r['frame']['video_id'] for r in packet['frames']})==15
    validate = runpy.run_path(str(HERE.parent/'illumination-review-v1/import_review.py'))
    export_rows=[]
    for row in packet['frames']:
        f=row['frame']; assert sha256(ROOT/f['path'])==f['sha256']
        assert f['split']=='unassigned' and row['objects'] is None and not row['human_attestation']
        assert not row['complete_frame_checked'] and row['annotation_status']=='unreviewed'
        assert row['reviewer'] is None and row['review_date'] is None and not row['eligible_for_scoring']
        assert all(v is None for v in row['issues'].values())
        validate['validate_boxes'](row['proposed_objects'],f['width'],f['height'])
        assert bool(row['proposed_objects'])==(row['proposed_ball_state']=='visible')
        assert (OUTPUT/row['image_url']).resolve()==(ROOT/f['path']).resolve()
        for n in row['neighbors']:
            assert sha256((OUTPUT/n['image_url']).resolve())==n['sha256']
        export_rows.append({**{k:f[k] for k in ['frame_id','sha256','width','height','session_id']},
            'review_id':row['review_id'],'source_split':f['split'],'annotation_status':'unreviewed',
            'objects':row['proposed_objects'],'human_attestation':False})
    export={'version':packet['version'],'selection_sha256':record['review_selection_sha256'],'frames':export_rows}
    try: validate['validate_export'](packet,record['review_selection_sha256'],export)
    except ValueError as exc: assert 'No explicit human reviews' in str(exc)
    else: raise AssertionError('AI draft imported as human ground truth')
    # A synthetic partial human review tests importer routing; it is never saved as annotations.
    reviewed=next(r for r in packet['frames'] if r['proposed_ball_state']=='visible')
    row=export['frames'][packet['frames'].index(reviewed)]
    row.update(annotation_status='human_reviewed',ball_state='visible',human_attestation=True,
        reviewer='Synthetic test only',review_date='2026-12-06',complete_frame_checked=False,
        issues=reviewed['proposed_issues'],artifact_regions=[])
    approved=validate['validate_export'](packet,record['review_selection_sha256'],export)
    assert len(approved)==1 and not approved[0]['eligible_for_scoring']
    assert approved[0]['label_scope']=='selected_reference_only'
    for rel,digest in record['assets_sha256'].items():assert sha256(OUTPUT/rel)==digest
    for path in [OUTPUT/'index.html',OUTPUT/'review.html']:
        for link in re.findall(r'(?:href|src)="([^"]+)"',path.read_text()):
            if link.startswith(('#','http','data:')):continue
            assert (path.parent/link.split('#')[0]).exists(),link
    js=subprocess.run(['node',str(HERE/'check-review.cjs'),str(OUTPUT/'review.html')],text=True,capture_output=True)
    if js.returncode:raise RuntimeError(js.stderr)
    result={'status':'passed','frames':100,'sources_and_neighbor_hashes':True,
        'sampling_and_training_exclusion':True,'native_geometry':True,'drafts_rejected_by_importer':True,
        'partial_human_import_boundary':True,'generated_ui_checks':json.loads(js.stdout),
        'asset_hashes':True,'html_links':True,'reviewed_frames_created':0,'accuracy_metrics_computed':False,
        'verifier_sha256':sha256(Path(__file__)),'ui_checker_sha256':sha256(HERE/'check-review.cjs'),
        'review_selection_sha256':record['review_selection_sha256']}
    (OUTPUT/'verification.json').write_text(json.dumps(result,indent=2)+'\n')
    (HERE/'verification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
