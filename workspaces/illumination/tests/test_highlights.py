import numpy as np
import pytest
from workspaces.illumination.highlights import HighlightOptions, protection_mask, blend_with_mask, protected_blend
from workspaces.illumination.methods import msr,uformer


def scene():
    image=np.full((80,100,3),30,np.uint8);image[20:40,30:50]=255;image[60,70]=255;return image


def test_large_core_protection_small_target_gate_and_smooth_feather():
    image=scene();before=image.copy()
    mask=protection_mask(image,{'threshold':.95,'min_area_fraction':.01,'feather_fraction':.1})
    assert mask.shape==image.shape[:2] and mask.dtype==np.float32
    assert np.all(mask[20:40,30:50]==1) and mask[60,70]==0 and mask[0,0]==0
    assert 1>mask[25,29]>mask[25,26]>mask[25,21]>0
    assert np.isfinite(mask).all() and mask.min()>=0 and mask.max()<=1
    np.testing.assert_array_equal(image,before)


def test_protected_core_is_exact_original_and_other_pixels_are_blended():
    image=scene();restored=np.full_like(image,100)
    result=protected_blend(image,restored,{'min_area_fraction':.01,'feather_fraction':0,'strength':.5})
    np.testing.assert_array_equal(result[20:40,30:50],image[20:40,30:50])
    assert np.all(result[0,0]==65) and np.all(result[60,70]==178)
    assert np.all(restored==100) and not np.shares_memory(result,image)


def test_zero_strength_and_full_protection_are_exact_identity():
    image=scene();restored=255-image
    np.testing.assert_array_equal(protected_blend(image,restored,{'strength':0}),image)
    np.testing.assert_array_equal(blend_with_mask(image,restored,np.ones(image.shape[:2],np.float32),strength=1),image)
    np.testing.assert_array_equal(blend_with_mask(image,restored,np.zeros(image.shape[:2],np.float32),strength=1),restored)


def test_no_bright_components_and_uniform_white_are_well_defined():
    black=np.zeros((5,7,3),np.uint8);white=np.full_like(black,255)
    assert not protection_mask(black,{}).any()
    assert np.all(protection_mask(white,{})==1)


@pytest.mark.parametrize('params',[{'threshold':float('nan')},{'threshold':1.1},{'min_area_fraction':-1},{'feather_fraction':.2},{'strength':True},{'strength':float('inf')},{'strength':'0.5'},{'unexpected':1}])
def test_invalid_options_fail_even_on_constant_msr(params):
    with pytest.raises(ValueError):msr(np.zeros((8,8,3),np.uint8),{'highlight_blend':params})


def test_methods_share_exact_same_blending_policy(monkeypatch):
    from workspaces.illumination import methods,uformer_backend
    image=scene();base=np.full_like(image,100);options={'min_area_fraction':.01,'feather_fraction':.02,'strength':.4}
    monkeypatch.setattr(methods,'_msr_baseline',lambda *_:base.copy())
    monkeypatch.setattr(uformer_backend,'restore',lambda *_:base.copy())
    expected=protected_blend(image,base,options)
    np.testing.assert_array_equal(msr(image,{'highlight_blend':options}),expected)
    np.testing.assert_array_equal(uformer(image,{'highlight_blend':options}),expected)


@pytest.mark.parametrize('mask',[np.zeros((2,2),np.float32),np.zeros((80,100),np.uint8),np.full((80,100),np.nan,np.float32),np.full((80,100),1.1,np.float32)])
def test_invalid_masks_fail(mask):
    with pytest.raises(ValueError):blend_with_mask(scene(),scene(),mask,strength=.5)
