"""Numerical checks for the fixed annotation-view conversion, not image quality."""
import runpy
from pathlib import Path
import av
import numpy as np
import pytest

MODULE=runpy.run_path(str(Path(__file__).resolve().parents[1]/'scripts/prepare_annotation_seven.py'))

def test_neutral_ramp_is_monotone_and_maps_endpoints():
    ramp=np.repeat(np.linspace(0,1,513,dtype=np.float32)[:,None],3,axis=1)[None]
    out=MODULE['hlg_rgb_to_srgb'](ramp)
    assert out.dtype==np.uint8 and out.shape==ramp.shape
    assert np.all(out[0,0]==0) and np.all(out[0,-1]==255)
    assert np.all(np.diff(out[0,:,0].astype(int))>=0)
    assert np.max(np.ptp(out.astype(int),axis=-1))<=1

def test_hlg_half_signal_matches_reference_neutral_calculation():
    y=10*(1/12)**1.2
    linear=1.1*y/(1+y)
    expected=round((1.055*linear**(1/2.4)-.055)*255)
    assert np.all(abs(MODULE['hlg_rgb_to_srgb'](np.full((1,1,3),.5)).astype(int)-expected)<=1)

def test_limited_range_yuv_black_white_preserve_native_geometry():
    for value,expected in [(64,0),(940,255)]:
        f=av.VideoFrame(16,8,'yuv420p10le');f.color_range=1;f.colorspace=9
        for i,p in enumerate(f.planes):
            buf=np.full((p.height,p.line_size//2),value if i==0 else 512,dtype='<u2')
            p.update(buf.tobytes())
        out=MODULE['convert'](f)
        assert out.shape==(8,16,3) and np.all(out==expected)

def test_unsupported_input_is_rejected():
    with pytest.raises(ValueError,match='limited-range'):
        MODULE['convert'](av.VideoFrame(16,8,'rgb24'))
