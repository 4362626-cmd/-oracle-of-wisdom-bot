# Оракул Мудрости — Telegram Bot

## Быстрый старт

1. Установите зависимости:
   pip install -r requirements.txt

2. Задайте переменную окружения с токеном бота:
   export TELEGRAM_BOT_TOKEN=ваш_токен

3. Запустите в режиме polling (разработка):
   python bot.py

## Режимы работы

| Переменная       | Значение | Режим                        |
|------------------|----------|------------------------------|
| WEBHOOK_MODE     | не задана | Polling (разработка)         |
| WEBHOOK_MODE     | true      | Webhook (продакшн)           |

В webhook-режиме также требуется REPLIT_DOMAINS (или ваш домен).
Настройте вебхук вручную, передав URL через env-переменную WEBHOOK_URL,
или замените логику в main() в bot.py.

## Деплой на Render.com

1. Создайте новый Web Service на https://render.com
2. Загрузите этот репозиторий
3. Render автоматически подхватит render.yaml
4. В разделе Environment Variables добавьте:
   TELEGRAM_BOT_TOKEN = <ваш токен>

## Команды бота

/start     — Главное меню с инлайн-кнопками
/format    — Формат раскладов (видео)
/price     — Стоимость (₽ и $)
/payment   — Реквизиты оплаты
/booking   — Условия записи
/channel   — YouTube канал
/date      — Ближайшая дата записи
/stats     — Статистика использования

## HTTP-эндпоинты (всегда активны)

GET  /health   → OK  (health check)
POST /webhook  → приём обновлений от Telegram (только в webhook-режиме)
