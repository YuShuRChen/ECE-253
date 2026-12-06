"""train-sweep-v3 label loader and frame lists (PLAN.md, "Code changes needed")."""
import importlib.util
import json
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location('train_sweep_v3', HERE / 'sweep.py')
sweep = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sweep)

needs_labels = pytest.mark.skipif(
    not all(p.exists() for p, _ in sweep.LABEL_SOURCES.values()),
    reason='reviewed labels are local bulk data; restore the datasets and apply both review records first')


def reviewed_eleven(split):
    record = json.loads(sweep.LABEL_SOURCES[sweep.ELEVEN][1].read_text())
    return sum(d['split'] == split and d['human_decision']['action'] != 'excluded' for d in record['decisions'].values())


@needs_labels
def test_loader_returns_reviewed_frames_and_shares_only_session_004():
    lab, train = sweep.labels_by_split('train')
    _, validation = sweep.labels_by_split('validation')

    def count(ids, revision):
        return sum(lab[k]['label_source'] == revision for k in ids)

    assert count(train, sweep.SEVEN) == 90 and count(train, sweep.ELEVEN) == reviewed_eleven('train')
    assert count(validation, sweep.SEVEN) == 10 and count(validation, sweep.ELEVEN) == reviewed_eleven('validation')
    assert not set(train) & set(validation)
    assert not {lab[k]['video_id'] for k in train} & {lab[k]['video_id'] for k in validation}
    assert {lab[k]['session_id'] for k in train} & {lab[k]['session_id'] for k in validation} == {'session-004'}


@needs_labels
def test_frame_lists_cover_reviewed_frames_and_carry_no_labels():
    lab = sweep.all_labels()
    for split in sweep.SPLITS:
        rows = sweep.frame_rows(split, lab)
        ids = [r['frame_id'] for r in rows]
        assert len(ids) == len(set(ids))
        assert set(ids) == {k for k, f in lab.items() if f['split'] == split}
        assert not any({'objects', 'proposed_objects'} & set(r) for r in rows)
