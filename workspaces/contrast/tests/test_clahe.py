import numpy as np
import pytest
from workspaces.contrast.methods import clahe


def test_clahe_operates_on_luminance_and_preserves_input():
    gray=np.tile(np.arange(80,144,dtype=np.uint8),(48,1))
    image=np.repeat(gray[:,:,None],3,axis=2);before=image.copy()
    out=clahe(image,{'clip_limit':2.0,'tile_grid':[4,4]})
    assert out.shape==image.shape and out.dtype==np.uint8
    assert np.max(np.abs(out[:,:,0].astype(int)-out[:,:,1]))<=1
    assert not np.array_equal(out,image)
    np.testing.assert_array_equal(image,before)


@pytest.mark.parametrize('params',[{'clip_limit':0},{'tile_grid':[0,8]},{'tile_grid':[4]},{'tile_grid':[2.5,4]},{'clip_limit':float('nan')}])
def test_clahe_rejects_invalid_parameters(params):
    with pytest.raises(ValueError):clahe(np.zeros((16,16,3),dtype=np.uint8),params)
