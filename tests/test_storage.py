import importlib

import monitor_precos.config as config_module


def test_update_and_get_product_history(tmp_path, monkeypatch):
    monkeypatch.setattr(config_module, "HISTORY_FILE", tmp_path / "price_history.json")
    import monitor_precos.storage as storage
    importlib.reload(storage)
    monkeypatch.setattr(storage, "HISTORY_FILE", config_module.HISTORY_FILE)

    assert storage.get_product_history("produto-x") is None

    record = storage.update_product_history("produto-x", "Produto X", 100.0, "http://example.com")
    assert record["last_price"] == 100.0
    assert record["lowest_price"] == 100.0
    assert record["previous_price"] is None

    record2 = storage.update_product_history("produto-x", "Produto X", 80.0, "http://example.com")
    assert record2["last_price"] == 80.0
    assert record2["lowest_price"] == 80.0
    assert record2["previous_price"] == 100.0

    record3 = storage.update_product_history("produto-x", "Produto X", 90.0, "http://example.com")
    assert record3["last_price"] == 90.0
    assert record3["lowest_price"] == 80.0
