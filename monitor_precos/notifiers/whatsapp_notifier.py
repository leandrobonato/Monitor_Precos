"""Envio de alertas via WhatsApp, com suporte a dois provedores: Twilio e CallMeBot."""
from __future__ import annotations

import logging

import requests
from twilio.base.exceptions import TwilioRestException
from twilio.rest import Client as TwilioClient

from monitor_precos.config import WhatsAppConfig

logger = logging.getLogger("monitor_precos.whatsapp")

CALLMEBOT_URL = "https://api.callmebot.com/whatsapp.php"


class WhatsAppNotifier:
    """
    Abstrai o envio de mensagens de WhatsApp por dois provedores possíveis:

    - "twilio": API oficial de negócios do WhatsApp via Twilio (recomendado para produção).
    - "callmebot": serviço gratuito e simples, indicado para uso pessoal/demonstrações.
    """

    def __init__(self, config: WhatsAppConfig):
        self._config = config

    def send(self, message: str) -> bool:
        if not self._config.enabled:
            logger.warning(
                "WhatsApp não configurado para o provedor '%s'. Alerta ignorado.", self._config.provider
            )
            return False

        if self._config.provider == "twilio":
            return self._send_via_twilio(message)
        if self._config.provider == "callmebot":
            return self._send_via_callmebot(message)

        logger.error("Provedor de WhatsApp desconhecido: %s", self._config.provider)
        return False

    def _send_via_twilio(self, message: str) -> bool:
        try:
            client = TwilioClient(self._config.twilio_account_sid, self._config.twilio_auth_token)
            client.messages.create(
                from_=self._config.twilio_from,
                to=self._config.twilio_to,
                body=message,
            )
            logger.info("Alerta enviado via WhatsApp (Twilio).")
            return True
        except TwilioRestException as exc:
            logger.error("Falha ao enviar alerta via WhatsApp (Twilio): %s", exc)
            return False

    def _send_via_callmebot(self, message: str) -> bool:
        params = {
            "phone": self._config.callmebot_phone,
            "text": message,
            "apikey": self._config.callmebot_apikey,
        }
        try:
            response = requests.get(CALLMEBOT_URL, params=params, timeout=15)
            response.raise_for_status()
            logger.info("Alerta enviado via WhatsApp (CallMeBot).")
            return True
        except requests.RequestException as exc:
            logger.error("Falha ao enviar alerta via WhatsApp (CallMeBot): %s", exc)
            return False
