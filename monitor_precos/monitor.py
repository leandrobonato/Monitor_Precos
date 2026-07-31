"""Regras de negócio: comparação de preços e disparo de alertas."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

from monitor_precos import storage
from monitor_precos.notifiers.telegram_notifier import TelegramNotifier
from monitor_precos.notifiers.whatsapp_notifier import WhatsAppNotifier
from monitor_precos.scraper import ScrapingError, get_current_price

logger = logging.getLogger("monitor_precos.monitor")


@dataclass
class CheckResult:
    product_id: str
    name: str
    current_price: Optional[float]
    target_price: float
    previous_price: Optional[float]
    price_dropped_to_target: bool
    error: Optional[str] = None


def build_alert_message(result: CheckResult, url: str) -> str:
    lines = [
        "🔔 Alerta de preço - Monitor de Preços",
        f"Produto: {result.name}",
        f"Preço atual: R$ {result.current_price:.2f}",
        f"Preço alvo: R$ {result.target_price:.2f}",
    ]
    if result.previous_price is not None:
        lines.append(f"Preço anterior: R$ {result.previous_price:.2f}")
    lines.append(f"Link: {url}")
    return "\n".join(lines)


def check_product(product: dict) -> CheckResult:
    """Consulta o preço atual de um produto e compara com o histórico e o preço alvo."""
    product_id = product["id"]
    name = product["name"]
    target_price = float(product["target_price"])
    previous_record = storage.get_product_history(product_id)
    previous_price = previous_record["last_price"] if previous_record else None

    try:
        current_price = get_current_price(product["url"], product["selector"])
    except ScrapingError as exc:
        logger.error("Erro ao monitorar '%s': %s", name, exc)
        return CheckResult(
            product_id=product_id,
            name=name,
            current_price=None,
            target_price=target_price,
            previous_price=previous_price,
            price_dropped_to_target=False,
            error=str(exc),
        )

    storage.update_product_history(product_id, name, current_price, product["url"])

    # Só alerta quando o preço está dentro do alvo E não estava no último check
    # (evita notificações repetidas todos os dias enquanto o preço permanece baixo)
    already_alerted = previous_price is not None and previous_price <= target_price
    price_dropped_to_target = current_price <= target_price and not already_alerted

    logger.info(
        "Produto '%s': preço atual R$ %.2f (alvo R$ %.2f)%s",
        name,
        current_price,
        target_price,
        " -> ALERTA" if price_dropped_to_target else "",
    )

    return CheckResult(
        product_id=product_id,
        name=name,
        current_price=current_price,
        target_price=target_price,
        previous_price=previous_price,
        price_dropped_to_target=price_dropped_to_target,
    )


def run_check(
    products: list[dict],
    telegram_notifier: TelegramNotifier,
    whatsapp_notifier: WhatsAppNotifier,
) -> list[CheckResult]:
    """Executa a checagem de preços de todos os produtos e dispara alertas quando necessário."""
    results = []
    for product in products:
        result = check_product(product)
        results.append(result)

        if result.price_dropped_to_target:
            message = build_alert_message(result, product["url"])
            telegram_notifier.send(message)
            whatsapp_notifier.send(message)

    return results
