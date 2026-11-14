from backend.store import Store


def test_memory_search_and_delete(tmp_path):
    store = Store(tmp_path)
    key = store.save(b'image', 'EXIT sortie', [{'label': 'door'}], 100)
    assert store.search('sortie')[0]['id'] == key
    assert store.search('door')[0]['id'] == key
    assert store.search('missing') == []
    assert store.search(since='9999') == []
    store.delete(key)
    assert store.search() == []
    assert not (tmp_path / (key + '.jpg')).exists()


def test_retention_includes_questions(tmp_path):
    store = Store(tmp_path)
    store.save(b'x', 'old', [], 1)
    store.question('q', 'a', 'en', [])
    assert store.prune('9999') == 1
    assert store.history() == []
