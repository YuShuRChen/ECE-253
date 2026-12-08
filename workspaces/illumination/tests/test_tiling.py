import numpy as np
import pytest
from workspaces.illumination.tiling import restore_tiled, tile_starts


@pytest.mark.parametrize('shape', [(1,1), (1,17), (7,13), (8,8), (16,16), (19,27)])
@pytest.mark.parametrize('overlap', [0,2,7])
def test_native_identity_tiles_cover_edges_without_coordinate_drift(shape, overlap):
    image=np.random.default_rng(3).integers(0,256,(*shape,3),dtype=np.uint8);before=image.copy();seen=[]
    def predict(tile):
        assert tile.shape==(8,8,3);seen.append(tile.copy());return tile.astype(np.float32)/255
    out=restore_tiled(image,predict,tile_size=8,overlap=overlap)
    np.testing.assert_array_equal(out,image);np.testing.assert_array_equal(image,before)
    assert out.dtype==np.uint8 and seen and not np.shares_memory(out,image)


def test_tile_callback_cannot_mutate_input():
    image=np.full((9,11,3),90,np.uint8)
    def predict(tile):
        tile[:]=0;return tile.astype(np.float32)
    restore_tiled(image,predict,tile_size=8,overlap=2)
    assert np.all(image==90)


@pytest.mark.parametrize('prediction', [np.zeros((8,8,2),np.float32), np.zeros((8,8,3),np.uint8), np.full((8,8,3),np.nan,np.float32),np.full((8,8,3),1.1,np.float32)])
def test_invalid_backend_output_is_not_accepted(prediction):
    with pytest.raises(ValueError):restore_tiled(np.zeros((8,8,3),np.uint8),lambda _:prediction,tile_size=8,overlap=2)


@pytest.mark.parametrize('settings', [(10,8,8),(0,8,2),(10,0,0),(10,8,-1),(10,8.0,2),(True,8,2)])
def test_invalid_geometry_fails(settings):
    with pytest.raises(ValueError):tile_starts(*settings)
