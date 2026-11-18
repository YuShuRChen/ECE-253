import numpy as np
import pytest
from workspaces.deblurring.methods import wiener, linear_motion_psf, psf_to_otf


def test_psf_normalized_symmetric_and_otf_has_correct_origin():
    psf=linear_motion_psf(7,0)
    assert psf.shape==(7,7) and np.isclose(psf.sum(),1)
    np.testing.assert_allclose(psf,psf[::-1,::-1])
    delta=np.zeros((3,3));delta[1,1]=1
    np.testing.assert_allclose(psf_to_otf(delta,(31,33)),np.ones((31,17)))


def test_known_psf_restoration_reduces_synthetic_error():
    clean=np.zeros((64,64),dtype=np.float32)
    clean[16:48,16:48]=160;clean[25:37,25:37]=240
    h=psf_to_otf(linear_motion_psf(7,0),clean.shape)
    blurred=np.clip(np.rint(np.fft.irfft2(np.fft.rfft2(clean)*h,s=clean.shape)),0,255).astype(np.uint8)
    image=np.repeat(blurred[:,:,None],3,axis=2);before=image.copy()
    output=wiener(image,{'length_px':7,'angle_deg':0,'regularization':0.001,'pad':0})
    assert np.mean((output[:,:,0].astype(float)-clean)**2)<np.mean((blurred.astype(float)-clean)**2)
    np.testing.assert_array_equal(image,before)
    assert output.shape==image.shape and output.dtype==np.uint8


@pytest.mark.parametrize('params',[{'length_px':0},{'length_px':4},{'regularization':0},{'regularization':float('nan')},{'pad':-1},{'angle_deg':float('inf')}])
def test_wiener_rejects_invalid_params(params):
    with pytest.raises(ValueError):wiener(np.zeros((16,16,3),dtype=np.uint8),params)
