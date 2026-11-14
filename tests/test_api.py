import asyncio
import os
import tempfile

os.environ['APP_TOKEN'] = 'test-secret-with-at-least-24-characters'
os.environ['DATA_DIR'] = tempfile.mkdtemp()

import cv2
import numpy as np
from fastapi.testclient import TestClient
from backend.app import app

HEADERS = {'Authorization': 'Bearer ' + os.environ['APP_TOKEN']}


def test_auth_and_evidence_flow(monkeypatch):
    monkeypatch.setattr('backend.vision.shutil.which', lambda _: None)
    with TestClient(app) as client:
        assert client.get('/api/status').status_code == 401
        assert client.get('/api/status', headers=HEADERS).status_code == 200
        assert client.post('/api/frame', content=b'invalid', headers=HEADERS).status_code == 422
        picture = np.random.default_rng(20).integers(0, 255, (128, 128, 3), np.uint8)
        jpg = cv2.imencode('.jpg', picture)[1].tobytes()
        assert client.post('/api/frame', content=jpg, headers=HEADERS).status_code == 200
        rows = client.get('/api/observations', headers=HEADERS).json()
        assert rows
        key = rows[0]['id']
        assert client.get('/api/observations/'+key+'/image').status_code == 401
        assert client.get('/api/observations/'+key+'/image', headers=HEADERS).status_code == 200
        assert client.post('/api/ask', headers=HEADERS, json={'question':'hello','language':'ar'}).status_code == 422
        result = client.post('/api/ask', headers=HEADERS, json={'question':'What is here?','language':'fr'}).json()
        assert 'pas assez' in result['answer']
        assert result['evidence'] == [key]
        assert client.delete('/api/observations/'+key, headers=HEADERS).status_code == 200
        assert client.get('/api/observations/'+key+'/image', headers=HEADERS).status_code == 404
