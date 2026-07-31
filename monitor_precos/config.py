"""Carregamento de configurações do projeto (.env e cadastro de produtos)."""
from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"

PRODUCTS_FILE = DATA_DIR / "products.json"
HISTORY_FILE = DATA_DIR / "price_history.json"

load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class TelegramConfig:
    bot_token: str
    chat_id: str

    @property
    def enabled(self) -> bool:
        return bool(self.bot_token and self.chat_id)


@dataclass(frozen=True)
class WhatsAppConfig:
    provider: str
    twilio_account_sid: str
    twilio_auth_token: str
    twilio_from: str
    twilio_to: str
    callmebot_phone: str
    callmebot_apikey: str

    @property
    def enabled(self) -> bool:
        if self.provider == "twilio":
            return bool(self.twilio_account_sid and self.twilio_auth_token and self.twilio_from and self.twilio_to)
        if self.provider == "callmebot":
            return bool(self.callmebot_phone and self.callmebot_apikey)
        return False


@dataclass(frozen=True)
class Settings:
    telegram: TelegramConfig
    whatsapp: WhatsAppConfig
    check_time: str
    log_level: str


def load_settings() -> Settings:
    """Lê as variáveis de ambiente e monta o objeto de configurações da aplicação."""
    telegram = TelegramConfig(
        bot_token=os.getenv("TELEGRAM_BOT_TOKEN", ""),
        chat_id=os.getenv("TELEGRAM_CHAT_ID", ""),
    )
    whatsapp = WhatsAppConfig(
        provider=os.getenv("WHATSAPP_PROVIDER", "twilio").strip().lower(),
        twilio_account_sid=os.getenv("TWILIO_ACCOUNT_SID", ""),
        twilio_auth_token=os.getenv("TWILIO_AUTH_TOKEN", ""),
        twilio_from=os.getenv("TWILIO_WHATSAPP_FROM", ""),
        twilio_to=os.getenv("WHATSAPP_TO", ""),
        callmebot_phone=os.getenv("CALLMEBOT_PHONE", ""),
        callmebot_apikey=os.getenv("CALLMEBOT_APIKEY", ""),
    )
    return Settings(
        telegram=telegram,
        whatsapp=whatsapp,
        check_time=os.getenv("CHECK_TIME", "09:00"),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
    )


def load_products() -> list[dict]:
    """Carrega a lista de produtos monitorados a partir de data/products.json."""
    if not PRODUCTS_FILE.exists():
        raise FileNotFoundError(
            f"Arquivo de produtos não encontrado: {PRODUCTS_FILE}. "
            "Crie o arquivo com base em data/products.json.example."
        )
    with PRODUCTS_FILE.open("r", encoding="utf-8") as fh:
        products = json.load(fh)

    required_fields = {"id", "name", "url", "selector", "target_price"}
    for product in products:
        missing = required_fields - product.keys()
        if missing:
            raise ValueError(f"Produto '{product.get('id', '?')}' está sem os campos: {missing}")
    return products


def setup_logging(log_level: str = "INFO") -> logging.Logger:
    """Configura logging para console e arquivo (logs/monitor.log)."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("monitor_precos")
    logger.setLevel(log_level)
    logger.propagate = False

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    file_handler = logging.FileHandler(LOGS_DIR / "monitor.log", encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger
