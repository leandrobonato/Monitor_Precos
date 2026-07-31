"""Envio de alertas via Telegram usando python-telegram-bot."""
from __future__ import annotations

import asyncio
import logging

from telegram import Bot
from telegram.error import TelegramError

from monitor_precos.config import TelegramConfig

logger = logging.getLogger("monitor_precos.telegram")


class TelegramNotifier:
    def __init__(self, config: TelegramConfig):
        self._config = config
        self._bot = Bot(token=config.bot_token) if config.enabled else None

    def send(self, message: str) -> bool:
        """Envia uma mensagem de texto para o chat configurado. Retorna True se enviada com sucesso."""
        if not self._config.enabled:
            logger.warning("Telegram não configurado (TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID ausentes). Alerta ignorado.")
            return False
        try:
            asyncio.run(self._bot.send_message(chat_id=self._config.chat_id, text=message))
            logger.info("Alerta enviado via Telegram.")
            return True
        except TelegramError as exc:
            logger.error("Falha ao enviar alerta via Telegram: %s", exc)
            return False
