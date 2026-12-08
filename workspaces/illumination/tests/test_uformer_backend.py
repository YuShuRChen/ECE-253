from types import SimpleNamespace
import pytest
from workspaces.illumination import uformer_backend as backend


def fake_torch(cuda=False,mps=False):
    return SimpleNamespace(cuda=SimpleNamespace(is_available=lambda:cuda),backends=SimpleNamespace(mps=SimpleNamespace(is_available=lambda:mps)))


@pytest.mark.parametrize('cuda,mps,expected',[(True,True,'cuda'),(False,True,'mps'),(False,False,'cpu')])
def test_auto_device_is_explicitly_resolved(monkeypatch,cuda,mps,expected):
    monkeypatch.setattr(backend,'_torch',lambda:fake_torch(cuda,mps))
    assert backend.resolve_device('auto')==expected
    assert backend.resolve_device('cpu')=='cpu'


@pytest.mark.parametrize('device',['cuda','mps'])
def test_explicit_unavailable_device_does_not_silently_fall_back(monkeypatch,device):
    monkeypatch.setattr(backend,'_torch',lambda:fake_torch())
    with pytest.raises(RuntimeError,match='unavailable'):backend.resolve_device(device)


@pytest.mark.parametrize('params',[{'tile_size':256},{'tile_size':True},{'overlap':512},{'overlap':-1},{'mystery':1}])
def test_unsupported_model_geometry_is_rejected_before_loading_weights(params):
    with pytest.raises(ValueError):backend._settings(params)
