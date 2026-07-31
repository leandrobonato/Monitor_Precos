# 💰 Monitor de Preços

Sistema automatizado em Python para **monitorar preços de produtos em sites de e-commerce** e enviar **alertas instantâneos via Telegram e WhatsApp** assim que o preço cai abaixo do valor desejado.

Projeto pensado para casos de uso reais: acompanhar promoções, evitar comprar caro e automatizar uma tarefa manual repetitiva (ficar checando preço todo dia).

---

## ✨ Funcionalidades

- 🔍 **Monitoramento diário automático** do preço de qualquer produto configurado
- 🎯 **Comparação com preço-alvo** definido individualmente por produto
- 📲 **Alertas em tempo real** via **Telegram** e **WhatsApp** quando o preço cai
- 📉 Histórico de preços com **menor preço já registrado** por produto
- 🔁 Não repete alertas todos os dias enquanto o preço permanecer baixo (evita spam)
- ⚙️ Totalmente configurável via arquivo `.env` e `products.json` — sem alterar código
- 🧱 Arquitetura modular (scraper, notificadores, storage, agendador) fácil de estender para novos canais ou sites
- 📝 Logs estruturados em console e arquivo para auditoria e troubleshooting

---

## 🛠️ Stack técnica

| Camada              | Tecnologia                                  |
|---------------------|----------------------------------------------|
| Coleta de dados      | `requests` + `BeautifulSoup4` (`lxml`)       |
| Notificação Telegram | `python-telegram-bot`                        |
| Notificação WhatsApp | `Twilio API` (produção) ou `CallMeBot` (uso pessoal/gratuito) |
| Agendamento          | `schedule`                                   |
| Configuração         | `python-dotenv`                              |
| Persistência         | Arquivo JSON local (histórico de preços)     |
| Testes               | `pytest`                                     |

---

## 📦 Como funciona

```
┌──────────────┐     ┌───────────────┐     ┌────────────────┐     ┌──────────────────┐
│ products.json │ ──▶ │   Scraper     │ ──▶ │  Comparador de  │ ──▶ │  Notificadores    │
│ (preço-alvo)  │     │ (requests +   │     │  preços +       │     │  Telegram /       │
│               │     │  BeautifulSoup)│     │  histórico JSON │     │  WhatsApp         │
└──────────────┘     └───────────────┘     └────────────────┘     └──────────────────┘
```

1. O sistema lê a lista de produtos monitorados (`data/products.json`), cada um com URL, seletor CSS do preço e preço-alvo.
2. Todos os dias (horário configurável), faz o scraping da página de cada produto e extrai o preço atual.
3. Compara o preço atual com o preço-alvo definido e com o histórico salvo.
4. Se o preço caiu para o valor desejado (e ainda não havia sido notificado), dispara um alerta simultâneo por **Telegram** e **WhatsApp**.
5. Atualiza o histórico local com o preço mais recente e o menor preço já visto.

---

## 🚀 Instalação e uso

### 1. Clonar e instalar dependências

```bash
git clone <url-do-repositorio>
cd Monitor_Precos
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

### 2. Configurar credenciais

Copie `.env.example` para `.env` e preencha:

```bash
cp .env.example .env
```

- **Telegram**: crie um bot com [@BotFather](https://t.me/BotFather) e obtenha o `TELEGRAM_BOT_TOKEN`; descubra seu `TELEGRAM_CHAT_ID` com [@userinfobot](https://t.me/userinfobot).
- **WhatsApp**: escolha um provedor em `WHATSAPP_PROVIDER`:
  - `twilio` — recomendado para uso profissional/produção ([WhatsApp Business API via Twilio](https://www.twilio.com/whatsapp)).
  - `callmebot` — alternativa simples e gratuita para uso pessoal ([CallMeBot](https://www.callmebot.com/blog/free-api-whatsapp-messages/)).

### 3. Cadastrar produtos

Edite `data/products.json`:

```json
[
  {
    "id": "notebook-dell-g15",
    "name": "Notebook Dell G15",
    "url": "https://www.loja.com.br/produto/notebook-dell-g15",
    "selector": "span.price-value",
    "target_price": 4500.00
  }
]
```

> O campo `selector` é o seletor CSS do elemento HTML que contém o preço na página do produto (identifique via "Inspecionar" no navegador).

### 4. Executar

```bash
# Executa uma única checagem imediatamente
python -m monitor_precos.main --once

# Executa em modo contínuo, checando todo dia no horário definido em CHECK_TIME
python -m monitor_precos.main
```

---

## 🧪 Testes

```bash
pytest
```

---

## 📁 Estrutura do projeto

```
Monitor_Precos/
├── monitor_precos/
│   ├── config.py           # Configurações (.env e products.json)
│   ├── scraper.py          # Coleta e extração de preços
│   ├── storage.py          # Histórico de preços (JSON)
│   ├── monitor.py          # Regras de negócio (comparação e alertas)
│   ├── main.py             # CLI e agendamento
│   └── notifiers/
│       ├── telegram_notifier.py
│       └── whatsapp_notifier.py
├── data/
│   └── products.json       # Produtos monitorados
├── tests/                  # Testes automatizados (pytest)
├── docs/
│   └── DOCUMENTATION.md    # Documentação técnica detalhada
├── logs/                   # Logs de execução
├── .env.example
└── requirements.txt
```

Documentação técnica completa (arquitetura, decisões de design, troubleshooting) disponível em [`docs/DOCUMENTATION.md`](docs/DOCUMENTATION.md).

---

## 💡 Possíveis evoluções

- Suporte a múltiplos e-commerces com parsers dedicados por domínio
- Dashboard web para visualizar histórico de preços e gráficos de tendência
- Persistência em banco de dados (SQLite/PostgreSQL) no lugar do JSON
- Deploy como serviço em nuvem com agendamento via cron/GitHub Actions

---

## 👤 Autor

Projeto desenvolvido como parte de portfólio de automação e web scraping em Python.
