"""Persistência do histórico de preços em um arquivo JSON local."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from monitor_precos.config import HISTORY_FILE


def _read_all() -> dict:
    if not HISTORY_FILE.exists():
        return {}
    with HISTORY_FILE.open("r", encoding="utf-8") as fh:
        try:
            return json.load(fh)
        except json.JSONDecodeError:
            return {}


def _write_all(history: dict) -> None:
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    with HISTORY_FILE.open("w", encoding="utf-8") as fh:
        json.dump(history, fh, ensure_ascii=False, indent=2)


def get_product_history(product_id: str) -> Optional[dict]:
    """Retorna o último registro salvo para um produto, ou None se nunca monitorado."""
    return _read_all().get(product_id)


def update_product_history(product_id: str, name: str, price: float, url: str) -> dict:
    """Atualiza o histórico de um produto com o preço atual e o menor preço já visto."""
    history = _read_all()
    previous = history.get(product_id, {})
    lowest_price = min(price, previous.get("lowest_price", price))

    record = {
        "name": name,
        "url": url,
        "last_price": price,
        "lowest_price": lowest_price,
        "last_checked_at": datetime.now().isoformat(timespec="seconds"),
        "previous_price": previous.get("last_price"),
    }
    history[product_id] = record
    _write_all(history)
    return record
