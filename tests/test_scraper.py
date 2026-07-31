import pytest

from monitor_precos.scraper import ScrapingError, extract_price, parse_price


@pytest.mark.parametrize(
    "raw_text, expected",
    [
        ("R$ 1.234,56", 1234.56),
        ("R$ 99,90", 99.90),
        ("1234.56", 1234.56),
        ("$1,234.56", 1234.56),
        ("Por apenas R$ 4.500,00 à vista", 4500.00),
        ("789", 789.0),
    ],
)
def test_parse_price(raw_text, expected):
    assert parse_price(raw_text) == expected


def test_parse_price_invalid_raises():
    with pytest.raises(ScrapingError):
        parse_price("indisponível")


def test_extract_price_from_html():
    html = "<html><body><span class='price-value'>R$ 4.499,90</span></body></html>"
    assert extract_price(html, "span.price-value") == 4499.90


def test_extract_price_missing_selector_raises():
    html = "<html><body><span class='other'>R$ 10,00</span></body></html>"
    with pytest.raises(ScrapingError):
        extract_price(html, "span.price-value")
