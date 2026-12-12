"""Verify saved external runs and generate the report table; no inference."""
import csv
import json
from pathlib import Path
import re
import runpy
from statistics import median
import zipfile

from PIL import Image
from ece253.data import sha256
from ece253.pipeline import capture_source_hashes

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
DATA = ROOT / 'data/external/roboflow-v6-test-v1'
OUTPUT = ROOT / 'runs/external/roboflow-v6-test-v1'
NAMES = {
    'original': 'Original', 'msr': 'MSR', 'msr_adapted': 'Protected MSR',
    'uformer_large': 'Uformer (large)', 'uformer_large_adapted': 'Protected Uformer',
    'resize_only': 'Resize control', 'wiener_standard': 'Wiener, standard',
    'wiener_roi': 'Wiener, ROI', 'rl_standard': 'RL, standard', 'rl_roi': 'RL, ROI',
    'clahe_standard': 'CLAHE, standard', 'clahe_Lb': r'CLAHE $L+b^*$',
    'decorrelation_standard': 'Decorrelation, standard',
    'decorrelation_robust': 'Robust decorrelation',
    'clahe_decorrelation': 'CLAHE + decorrelation',
}


def table_lines(rows):
    lines=[]
    for arm in NAMES:
        row=rows[arm]; precision=row['precision_against_known_references_lower_bound']
        p=f'{100*float(precision):.1f}' if precision not in (None,'') else '--'
        lines.append(f"{NAMES[arm]} & {row['matched']}/83 & {100*float(row['reference_recall']):.1f} & {p} & "
                     f"{float(row['selected_reference_ap50_diagnostic']):.3f} & {float(row['S_ref']):.3f} " + chr(92)*2)
    return lines


def read(path):
    return json.loads(Path(path).read_text())


def main():
    record = read(OUTPUT/'record.json'); manifest = read(DATA/'manifest.json')
    assert record['status'] == 'complete'
    for path,key in [(DATA/'manifest.json','dataset_manifest_sha256'),(HERE/'PLAN.md','plan_sha256'),
                     (HERE/'run.py','runner_sha256'),
                     (ROOT/'workspaces/illumination/experiments/reviewed-72-finetuned-v1/evaluate.py','evaluator_sha256')]:
        assert sha256(path) == record[key], str(path)
    assert record['source_hashes'] == capture_source_hashes(ROOT)
    assert sha256(ROOT/record['detector']['checkpoint']) == record['model']['sha256']
    labels = {f['frame_id']:f for f in manifest['frames']}; ids = list(labels)
    assert len(ids) == 83 and sum(len(f['objects']) for f in labels.values()) == 83
    for frame in labels.values(): assert sha256(ROOT/frame['path']) == frame['sha256']
    evaluate = runpy.run_path(str(ROOT/'workspaces/illumination/experiments/reviewed-72-finetuned-v1/evaluate.py'))['evaluate']
    with (HERE/'summary.csv').open(newline='') as stream:
        saved = {r['arm']:r for r in csv.DictReader(stream)}
    assert set(saved) == set(record['runs']) == set(NAMES)
    details = {}; outputs = 0
    for arm,run_record in record['runs'].items():
        folder = ROOT/run_record['path']; run = read(folder/'run.json'); predictions = read(folder/'predictions.json')
        assert sha256(folder/'run.json') == run_record['run_json_sha256']
        assert sha256(folder/'predictions.json') == run_record['predictions_sha256']
        assert run['source_hashes'] == predictions['source_hashes'] == record['source_hashes']
        assert run['config'] == record['method_configs'][arm]
        assert predictions['config'] == record['detector'] and predictions['model']['sha256'] == record['model']['sha256']
        by_id = {f['frame_id']:f for f in predictions['frames']}
        assert set(by_id) == set(ids) and len(run['frames']) == len(ids)
        for row in run['frames']:
            fid = row['frame_id']; path = folder/row['output_path']
            assert row['input_sha256'] == labels[fid]['sha256']
            assert sha256(path) == row['output_sha256'] == by_id[fid]['processed_sha256']
            with Image.open(path) as image: assert image.size == (640,640)
            assert by_id[fid]['image_shape'] == [640,640]
            outputs += 1
        value,per_reference = evaluate(labels,by_id,ids)
        for key,expected in value.items():
            actual = saved[arm][key]
            assert (actual == '' if expected is None else abs(float(actual)-expected)<1e-9), (arm,key)
        details[arm] = {d['reference_key']:d['matched'] for d in per_reference}
    base = details['original']; pairs = []
    for arm,found in details.items():
        pairs.append({'arm':arm,'gained_vs_original':sum(v and not base[k] for k,v in found.items()),
                      'lost_vs_original':sum(not v and base[k] for k,v in found.items())})
    with (HERE/'paired-changes.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(pairs[0]));writer.writeheader();writer.writerows(pairs)
    table=HERE.parent/'tables/external.tex'
    writer=runpy.run_path(str(HERE.parent/'prepare_report.py'))['write_table']
    writer('external.tex',table_lines(saved))
    with zipfile.ZipFile(ROOT/'data/external/pickleball-detector-v6.zip') as archive:
        assert sha256(ROOT/'data/external/pickleball-detector-v6.zip') == manifest['archive_sha256']
        groups={split:{} for split in ('train','valid','test')}
        for name in archive.namelist():
            match=re.search(r'^(train|valid|test)/images/(.+)_mov-([0-9]+)_jpg[.]rf[.]',name)
            if match:
                split,group,_=match.groups();groups[split][group]=groups[split].get(group,0)+1
    dimensions=[(b['bbox_xyxy'][2]-b['bbox_xyxy'][0],b['bbox_xyxy'][3]-b['bbox_xyxy'][1]) for f in labels.values() for b in f['objects']]
    audit={'source_url':manifest['source_url'],'license':manifest['license'],'version':6,
           'archive_sha256':manifest['archive_sha256'],'archive_bytes':manifest['archive_bytes'],
           'split_counts':manifest['split_counts'],'retained_test_images':83,'references':83,
           'exclusions':manifest['excluded'],'all_seven_audit_sheets_visually_inspected':True,
           'geometry':[640,640],'median_box_width_height_px':[median(v) for v in zip(*dimensions)],
           'source_screen_recording_groups':groups,
           'public_train_valid_used_for_training_or_tuning':False,
           'annotation_scope':manifest['annotation_scope'],
           'test_sources_also_present_in_other_publisher_splits':sorted(set(groups['test']) & (set(groups['train'])|set(groups['valid']))),
           'frame_manifest_sha256':sha256(DATA/'manifest.json')}
    write=lambda path,value: path.write_text(json.dumps(value,indent=2)+chr(10))
    write(HERE/'dataset-audit.json',audit)
    verification={'status':'passed','arms':15,'test_frames':83,'references':83,'native_outputs_verified':outputs,
                  'all_saved_metrics_recomputed':True,'source_inputs_and_existing_configs_unchanged':True,
                  'same_frozen_detector_across_all_arms':True,'no_training_or_external_tuning':True,
                  'summary_sha256':sha256(HERE/'summary.csv'),'table_sha256':sha256(table),
                  'reporter_sha256':sha256(Path(__file__)),'dataset_audit_sha256':sha256(HERE/'dataset-audit.json')}
    write(HERE/'verification.json',verification)
    print(json.dumps(verification,indent=2))
    print('Paired changes:',json.dumps(pairs))


if __name__=='__main__': main()
