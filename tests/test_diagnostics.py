import json
from pathlib import Path
import pytest
from PIL import Image
from ece253.data import sha256
from ece253.diagnostics import summarize_runs


def runs(root):
    result={}
    original=root/'original.png';Image.new('RGB',(8,8),(80,80,80)).save(original)
    for name in ('identity','msr','wiener','clahe'):
        path=root/name;path.mkdir()
        Image.new('RGB',(8,8),(90,90,90)).save(path/'a.png')
        digest=sha256(path/'a.png')
        frame={'frame_id':'a','input_path':str(original),'input_sha256':sha256(original),'output_sha256':digest,'output_path':'a.png','preprocessing_seconds':0.1}
        processing={'frames':[frame], 'source_hashes':{'methods.py':'same-source'}, 'config':{'method':name}}
        prediction={'frame_id':'a','processed_sha256':digest,'confidence':[0.5],'class_ids':[32],'boxes_xyxy':[[1,2,3,4]]}
        detector={'model':{'sha256':'same-weights'}, 'config':{'conf':0.05},'frames':[prediction], 'source_hashes':processing['source_hashes']}
        (path/'run.json').write_text(json.dumps(processing));(path/'predictions.json').write_text(json.dumps(detector));result[name]=path
    return result


def test_summary_is_paired_and_explicitly_not_accuracy(tmp_path):
    result=summarize_runs(runs(tmp_path))
    assert len(result['summary'])==4
    assert result['summary'][0]['total_predicted_boxes']==1
    assert result['paired'][0]['frame_id']=='a'
    assert result['evidence_status']=='unlabeled development diagnostics; no accuracy metrics'
    assert 'AP50' not in result['summary'][0]


@pytest.mark.parametrize('change',['settings','frames','source','weights','stale-output'])
def test_reject_unpaired_or_stale_results(tmp_path,change):
    directories=runs(tmp_path);p=directories['clahe']
    processed=json.loads((p/'run.json').read_text());predicted=json.loads((p/'predictions.json').read_text())
    if change=='settings':predicted['config']['conf']=0.9
    if change=='frames':predicted['frames'][0]['frame_id']='different'
    if change=='source':processed['frames'][0]['input_sha256']='other-image'
    if change=='weights':predicted['model']['sha256']='different-model'
    if change=='stale-output':predicted['frames'][0]['processed_sha256']='old-file'
    (p/'run.json').write_text(json.dumps(processed));(p/'predictions.json').write_text(json.dumps(predicted))
    with pytest.raises(ValueError):summarize_runs(directories)
