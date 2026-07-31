# Documentação Técnica — Monitor de Preços

## 1. Visão geral

O **Monitor de Preços** é uma aplicação Python que automatiza a tarefa de acompanhar o preço de produtos em sites de e-commerce, comparando o valor atual com um preço-alvo definido pelo usuário e enviando alertas via **Telegram** e **WhatsApp** quando o produto atinge o preço desejado.

O sistema roda de forma contínua (agendamento diário) ou pode ser executado sob demanda (`--once`), sendo adequado tanto para uso pessoal quanto como base para um serviço maior.

---

## 2. Arquitetura

```
monitor_precos/
├── config.py       Carregamento de .env e products.json, setup de logging
├── scraper.py       Requisições HTTP e extração/parsing de preços (requests + BeautifulSoup)
├── storage.py        Persistência do histórico de preços em JSON
├── monitor.py        Regras de negócio: checagem por produto e decisão de alerta
├── main.py            CLI: execução única ou agendada
└── notifiers/
    ├── telegram_notifier.py   Envio via python-telegram-bot
    └── whatsapp_notifier.py   Envio via Twilio ou CallMeBot
```

### Fluxo de execução (`main.py`)

1. Carrega configurações (`config.load_settings`) e produtos (`config.load_products`).
2. Instancia os notificadores (`TelegramNotifier`, `WhatsAppNotifier`), que ficam desabilitados automaticamente se as credenciais não estiverem presentes.
3. Executa `monitor.run_check`, que:
   - Para cada produto, chama `scraper.get_current_price(url, selector)`.
   - Persiste o novo preço em `storage.update_product_history`.
   - Decide se deve alertar (ver seção 4).
   - Se sim, envia a mesma mensagem para os dois canais configurados.
4. Se `--once` não for passado, agenda a execução diária com a lib `schedule` no horário definido em `CHECK_TIME`, rodando em loop com `time.sleep(30)` entre verificações do agendador.

### Por que essa separação de módulos?

- **scraper.py** não conhece regras de negócio — apenas sabe buscar HTML e extrair um preço a partir de um seletor CSS. Isso o torna reutilizável e fácil de testar isoladamente (veja `tests/test_scraper.py`).
- **storage.py** isola o formato de persistência (hoje um JSON simples). Trocar para SQLite/PostgreSQL no futuro exige mudar apenas este módulo.
- **monitor.py** conecta scraper + storage + notificadores, mas não sabe *como* cada notificação é enviada (apenas chama `.send(message)`), permitindo adicionar novos canais sem alterar essa camada.
- **notifiers/** seguem uma interface simples (`send(message: str) -> bool`), possibilitando adicionar e-mail, Slack, Discord, etc. sem alterar o restante do sistema.

---

## 3. Extração de preços (scraper.py)

A extração usa um **seletor CSS configurável por produto** (campo `selector` em `products.json`), pois cada site estrutura o HTML do preço de forma diferente. O texto extraído passa por `parse_price()`, que lida com formatos comuns:

| Entrada                  | Resultado |
|---------------------------|-----------|
| `R$ 1.234,56`              | `1234.56` |
| `R$ 99,90`                 | `99.90`   |
| `1234.56`                  | `1234.56` |
| `$1,234.56`                 | `1234.56` |
| `Por apenas R$ 4.500,00 à vista` | `4500.00` |

A lógica identifica qual caractere (`,` ou `.`) representa o separador decimal com base na posição e na quantidade de dígitos após o último separador.

Requisições HTTP incluem um `User-Agent` de navegador comum e possuem retry com backoff exponencial simples (`fetch_html`), reduzindo falhas por bloqueios temporários ou instabilidade de rede.

> ⚠️ **Sobre scraping**: sempre respeite os Termos de Uso e o `robots.txt` do site monitorado. Este projeto é uma referência técnica; o uso em produção deve considerar limites de requisições, autenticação, e possíveis proteções anti-bot do site-alvo.

---

## 4. Regra de disparo de alertas

Um alerta é enviado quando **todas** as condições abaixo são verdadeiras:

1. `preço_atual <= preço_alvo`
2. O preço **anterior registrado** (última execução) **não** estava já dentro do alvo.

Isso evita reenviar o mesmo alerta todos os dias enquanto o preço permanecer baixo — o usuário só é notificado na **transição** de "acima do alvo" para "dentro do alvo". Se o preço subir novamente e cair depois, um novo alerta é disparado.

O histórico (`data/price_history.json`) guarda, por produto: `last_price`, `previous_price`, `lowest_price` (menor preço já visto) e `last_checked_at`.

---

## 5. Notificações

### Telegram

Usa a biblioteca `python-telegram-bot`. Requer:

- `TELEGRAM_BOT_TOKEN`: token do bot, obtido com [@BotFather](https://t.me/BotFather).
- `TELEGRAM_CHAT_ID`: ID do chat/usuário que receberá as mensagens (obtido, por exemplo, com [@userinfobot](https://t.me/userinfobot)).

### WhatsApp

Como não existe uma API oficial simples e gratuita para WhatsApp, o projeto implementa **dois provedores intercambiáveis** via `WHATSAPP_PROVIDER`:

- **`twilio`** (recomendado para produção): usa a [WhatsApp Business API via Twilio](https://www.twilio.com/whatsapp). Requer conta Twilio, `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, número habilitado (`TWILIO_WHATSAPP_FROM`) e número de destino (`WHATSAPP_TO`).
- **`callmebot`**: serviço de terceiros gratuito voltado a uso pessoal/demonstrações, que exige apenas o número de telefone e uma API key obtida enviando uma mensagem ao bot do CallMeBot no WhatsApp. Ver instruções em [callmebot.com](https://www.callmebot.com/blog/free-api-whatsapp-messages/).

Ambos os notificadores são desabilitados automaticamente (sem lançar exceção) quando as credenciais correspondentes não estão presentes — apenas um log de aviso é emitido. Isso permite rodar o projeto em modo de demonstração usando só o Telegram, por exemplo.

---

## 6. Configuração (.env)

| Variável | Descrição |
|---|---|
| `TELEGRAM_BOT_TOKEN` | Token do bot do Telegram |
| `TELEGRAM_CHAT_ID` | ID do chat que recebe os alertas |
| `WHATSAPP_PROVIDER` | `twilio` ou `callmebot` |
| `TWILIO_ACCOUNT_SID` / `TWILIO_AUTH_TOKEN` | Credenciais da conta Twilio |
| `TWILIO_WHATSAPP_FROM` / `WHATSAPP_TO` | Números de origem/destino no formato `whatsapp:+55...` |
| `CALLMEBOT_PHONE` / `CALLMEBOT_APIKEY` | Credenciais do CallMeBot |
| `CHECK_TIME` | Horário diário da checagem automática (formato `HH:MM`) |
| `LOG_LEVEL` | Nível de log (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |

## 7. Cadastro de produtos (data/products.json)

```json
{
  "id": "identificador-unico",
  "name": "Nome amigável exibido nos alertas",
  "url": "URL da página do produto",
  "selector": "seletor CSS do elemento com o preço",
  "target_price": 999.90
}
```

Como descobrir o `selector`: abra a página do produto no navegador, clique com o botão direito sobre o preço → "Inspecionar" → identifique a tag e classe/id do elemento (ex: `span.price-value`, `div#price > strong`).

---

## 8. Logging

Logs são gravados simultaneamente no console e em `logs/monitor.log`, no formato:

```
2026-07-15 09:00:01 | INFO     | monitor_precos.monitor | Produto 'Notebook Dell G15': preço atual R$ 4.299,00 (alvo R$ 4.500,00) -> ALERTA
```

O nível é configurável via `LOG_LEVEL` no `.env`.

---

## 9. Testes

O projeto usa `pytest`. Os testes cobrem:

- `tests/test_scraper.py`: parsing de preços em diferentes formatos e extração via seletor CSS.
- `tests/test_storage.py`: persistência e atualização do histórico de preços.

```bash
pytest -v
```

---

## 10. Troubleshooting

| Problema | Causa provável | Solução |
|---|---|---|
| `ScrapingError: Seletor não encontrou nenhum elemento` | O seletor CSS está incorreto ou o site mudou o layout | Reabra a página e confira o seletor via "Inspecionar" |
| `Não foi possível acessar <url>` após 3 tentativas | Bloqueio anti-bot, timeout ou instabilidade de rede | Verifique se o site exige headers adicionais, cookies ou está bloqueando o IP |
| Telegram não envia mensagens | Token ou chat_id inválidos | Confirme o token com o BotFather e o chat_id com o userinfobot |
| WhatsApp (Twilio) retorna erro de autenticação | Credenciais Twilio incorretas ou sandbox não ativado | Verifique `TWILIO_ACCOUNT_SID`/`TWILIO_AUTH_TOKEN` e se o número de destino aderiu ao sandbox do WhatsApp |
| WhatsApp (CallMeBot) não envia | API key não ativada para o número | Envie a mensagem de ativação ao bot do CallMeBot conforme instruções oficiais |
| Alerta não dispara mesmo com preço baixo | O preço já estava abaixo do alvo na checagem anterior | Comportamento esperado — o alerta só dispara na transição para "abaixo do alvo" (ver seção 4) |

---

## 11. Limitações conhecidas

- O histórico é armazenado em um único arquivo JSON local, sem controle de concorrência — adequado para uso single-instance.
- O scraper depende de seletores CSS estáticos; mudanças no layout do site exigem atualização manual do `selector`.
- Não há suporte nativo a sites que carregam preços via JavaScript (SPA); nesses casos seria necessário um scraper com navegador headless (ex: Playwright/Selenium), fora do escopo atual.
