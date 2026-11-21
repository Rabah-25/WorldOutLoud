from datetime import datetime, timezone, timedelta
import cv2
import numpy as np
import pytest
from backend import privacy
from backend.answers import memory_window


def test_encoded_face_masks_with_rotation_edges_and_two_sizes(monkeypatch):
    class Detector:
        calls=0
        def detectMultiScale(self, gray, **options):
            self.calls+=1
            return [(22,22,20,20),(52,52,35,34)] if self.calls==2 else []
    model=Detector();monkeypatch.setattr(privacy,'detector',lambda:model)
    frame=np.random.default_rng(4).integers(0,255,(90,110,3),dtype=np.uint8)
    encoded=cv2.imencode('.jpg',frame)[1].tobytes()
    recovered=cv2.imdecode(np.frombuffer(privacy.protected_jpeg(encoded),np.uint8),1)
    rotated=np.rot90(recovered)
    for region in [rotated[3:16,3:16],rotated[33:59,34:58]]:
        assert np.abs(region.astype(float)-96).max()<=8
    assert model.calls==4 and rotated[85:95,65:75].std()>20


def test_privacy_unavailable_never_returns_input(monkeypatch):
    monkeypatch.setattr(privacy,'detector',lambda: (_ for _ in ()).throw(ValueError('FACE_MODEL_UNAVAILABLE')))
    with pytest.raises(ValueError,match='FACE_MODEL_UNAVAILABLE'):
        privacy.protected_jpeg(cv2.imencode('.jpg',np.zeros((40,40,3),np.uint8))[1].tobytes())
    with pytest.raises(ValueError,match='INVALID_PRIVATE_IMAGE'): privacy.protected_jpeg(b'broken')


def test_relative_memory_utc():
    now=datetime(2026,11,21,12,tzinfo=timezone.utc)
    for text in ['five minutes ago','il y a cinq minutes']:
        assert memory_window(text,now)==tuple((now-timedelta(seconds=n)).isoformat() for n in (330,270))
    assert memory_window('les dix dernières minutes',now)==((now-timedelta(minutes=10)).isoformat(),now.isoformat())



def test_scoped_vectors_use_only_time_and_session_filtered_candidates(monkeypatch):
    import asyncio
    from backend import app as application
    class Model:
        model_id='test'
        def encode(self,q):return [1.,0.]
    class Repo:
        async def session_evidence(self,sid,since,until,query,limit,vectors=False):
            assert (sid,since,until)==('chosen','start','end')
            if not vectors:return [{'id':'lexical'}]
            return [{'id':key,'embedding_model':'test','embedding':v} for key,v in [('irrelevant','[0,1]'),('related','[1,0]')]]
    monkeypatch.setattr(application,'embedder',Model())
    rows=asyncio.run(application.scoped_search(Repo(),'chosen','start','end','sortie'))
    assert rows==[{'id':'lexical'},{'id':'related'}]
