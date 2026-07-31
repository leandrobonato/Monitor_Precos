"""Coleta e extração de preços de páginas de produtos via requests + BeautifulSoup."""
from __future__ import annotations

import logging
import re
import time

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger("monitor_precos.scraper")

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
}

# Aceita formatos como "R$ 1.234,56", "1234.56", "$1,234.56", "99,90"
PRICE_PATTERN = re.compile(r"(\d[\d.,]*\d|\d)")


class ScrapingError(Exception):
    """Erro ao buscar ou extrair o preço de uma página de produto."""


def fetch_html(url: str, timeout: int = 15, retries: int = 3, backoff: float = 2.0) -> str:
    """Baixa o HTML de uma URL com novas tentativas em caso de falha."""
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            response = requests.get(url, headers=DEFAULT_HEADERS, timeout=timeout)
            response.raise_for_status()
            return response.text
        except requests.RequestException as exc:
            last_error = exc
            logger.warning("Tentativa %s/%s falhou para %s: %s", attempt, retries, url, exc)
            if attempt < retries:
                time.sleep(backoff * attempt)
    raise ScrapingError(f"Não foi possível acessar {url}: {last_error}")


def parse_price(raw_text: str) -> float:
    """Converte um texto de preço (ex: 'R$ 1.234,56') em float (1234.56)."""
    match = PRICE_PATTERN.search(raw_text)
    if not match:
        raise ScrapingError(f"Não foi possível localizar um valor numérico em: '{raw_text}'")

    value = match.group(1)
    if "," in value and "." in value:
        # Ambos presentes: o último separador é o decimal (ex: 1.234,56 ou 1,234.56)
        if value.rfind(",") > value.rfind("."):
            value = value.replace(".", "").replace(",", ".")
        else:
            value = value.replace(",", "")
    elif "," in value:
        # Apenas vírgula: decimal se houver 2 dígitos após a última vírgula (ex: 99,90)
        decimals = value.split(",")[-1]
        if len(decimals) == 2:
            value = value.replace(".", "").replace(",", ".")
        else:
            value = value.replace(",", "")
    elif "." in value:
        # Apenas ponto: decimal se houver 2 dígitos após o último ponto (ex: 1234.56)
        decimals = value.split(".")[-1]
        if len(decimals) == 2:
            parts = value.split(".")
            value = "".join(parts[:-1]) + "." + parts[-1]
        else:
            value = value.replace(".", "")

    try:
        return round(float(value), 2)
    except ValueError as exc:
        raise ScrapingError(f"Valor de preço inválido: '{raw_text}'") from exc


def extract_price(html: str, selector: str) -> float:
    """Extrai o preço de um HTML usando um seletor CSS configurado por produto."""
    soup = BeautifulSoup(html, "lxml")
    element = soup.select_one(selector)
    if element is None:
        raise ScrapingError(f"Seletor '{selector}' não encontrou nenhum elemento na página.")
    return parse_price(element.get_text(strip=True))


def get_current_price(url: str, selector: str) -> float:
    """Busca a página do produto e retorna o preço atual como float."""
    html = fetch_html(url)
    return extract_price(html, selector)
