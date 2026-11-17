import numpy as np
import pytest
from workspaces.illumination.methods import msr


def test_msr_preserves_constant_black_and_input():
    for value in (0, 90, 255):
        image=np.full((24, 32, 3),value,dtype=np.uint8);before=image.copy()
        result=msr(image,{'sigmas':[2,4,8]})
        np.testing.assert_array_equal(image,before)
        np.testing.assert_array_equal(result,image)
        assert not np.shares_memory(result,image)


def test_msr_enhances_nonuniform_input_without_nonfinite_values():
    gradient=np.tile(np.linspace(50,110,64,dtype=np.uint8),(48,1))
    image=np.repeat(gradient[:,:,None],3,axis=2)
    result=msr(image,{'sigmas':[2,4,8]})
    assert result.shape==image.shape and result.dtype==np.uint8
    assert np.isfinite(result).all() and not np.array_equal(result,image)
    np.testing.assert_array_equal(result[:,:,0],result[:,:,1])


@pytest.mark.parametrize('params',[{'sigmas':[]},{'sigmas':[0,2]},{'epsilon':0},{'percentiles':[90,10]},{'sigmas':[float('nan')]}])
def test_msr_rejects_invalid_params(params):
    with pytest.raises(ValueError):msr(np.zeros((8,8,3),dtype=np.uint8),params)
