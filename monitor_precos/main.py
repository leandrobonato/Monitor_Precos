"""Ponto de entrada da aplicação: executa a checagem de preços uma vez ou em agendamento diário."""
from __future__ import annotations

import argparse
import time

import schedule

from monitor_precos.config import load_products, load_settings, setup_logging
from monitor_precos.monitor import run_check
from monitor_precos.notifiers.telegram_notifier import TelegramNotifier
from monitor_precos.notifiers.whatsapp_notifier import WhatsAppNotifier


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Monitor de Preços - checagem automática de preços com alertas.")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Executa uma única checagem imediatamente e encerra (em vez de agendar diariamente).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    settings = load_settings()
    logger = setup_logging(settings.log_level)
    products = load_products()

    telegram_notifier = TelegramNotifier(settings.telegram)
    whatsapp_notifier = WhatsAppNotifier(settings.whatsapp)

    if not settings.telegram.enabled:
        logger.warning("Notificações via Telegram estão desativadas (credenciais não configuradas).")
    if not settings.whatsapp.enabled:
        logger.warning("Notificações via WhatsApp estão desativadas (credenciais não configuradas).")

    def job() -> None:
        logger.info("Iniciando checagem de preços de %d produto(s)...", len(products))
        run_check(products, telegram_notifier, whatsapp_notifier)
        logger.info("Checagem concluída.")

    if args.once:
        job()
        return

    schedule.every().day.at(settings.check_time).do(job)
    logger.info("Agendamento ativo: checagem diária às %s. Pressione Ctrl+C para encerrar.", settings.check_time)

    job()  # roda uma checagem imediata ao iniciar

    while True:
        schedule.run_pending()
        time.sleep(30)


if __name__ == "__main__":
    main()
