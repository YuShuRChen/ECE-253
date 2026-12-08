from pathlib import Path
import json
import numpy as np
from PIL import Image
import pytest
from workspaces.illumination import inspection
from workspaces.illumination.highlights import protected_blend


def test_inspection_consumes_pipeline_outputs_and_checks_pairing(tmp_path,monkeypatch):
    image=np.full((40,60,3),30,np.uint8);image[10:25,20:40]=255
    source=tmp_path/'training_frame.png';Image.fromarray(image).save(source)
    def process(rows,config,output):
        output.mkdir(parents=True)
        base=np.full_like(image,90)
        restored=protected_blend(image,base,config['params']['highlight_blend']) if 'highlight_blend' in config['params'] else base
        Image.fromarray(restored).save(output/'training_frame.png')
        (output/'run.json').write_text(json.dumps({'method_runtime':{'fixture':True},'frames':[{'preprocessing_seconds':0}]}))
    monkeypatch.setattr(inspection,'process_frames',process)
    page=inspection.run_comparison(source,tmp_path/'report')
    record=json.loads((page.parent/'comparison.json').read_text())
    assert record['input_unchanged'] and record['blend_checks']['uformer']['protected_core_exact']
    assert set(record['arms'])==set(inspection.ARMS)
    assert 'No labels or detector predictions' in page.read_text()
    with pytest.raises(FileExistsError):inspection.run_comparison(source,tmp_path/'report')
