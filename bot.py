import asyncio
import json
import logging
import os
from datetime import datetime, timedelta

from aiohttp import web
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

STATS_FILE = os.path.join(os.path.dirname(__file__), "stats.json")

RUSSIAN_MONTHS = {
    1: "января", 2: "февраля", 3: "марта", 4: "апреля",
    5: "мая", 6: "июня", 7: "июля", 8: "августа",
    9: "сентября", 10: "октября", 11: "ноября", 12: "декабря",
}

COMMAND_LABELS = {
    "start":      "🪬 /start",
    "format":     "🎞️ /format",
    "price":      "💰 /price",
    "payment":    "💳 /payment",
    "date":       "📆 /date",
    "conditions": "📋 Условия",
    "booking":    "📝 Записаться",
    "channel":    "📢 /channel",
}


def russian_date(dt: datetime) -> str:
    return f"{dt.day} {RUSSIAN_MONTHS[dt.month]}"


def load_stats() -> dict:
    if os.path.exists(STATS_FILE):
        with open(STATS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {key: 0 for key in COMMAND_LABELS}


def save_stats(stats: dict) -> None:
    with open(STATS_FILE, "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)


def track(key: str) -> None:
    stats = load_stats()
    stats[key] = stats.get(key, 0) + 1
    save_stats(stats)


def main_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("Формат", callback_data="format"),
            InlineKeyboardButton("Стоимость", callback_data="price"),
        ],
        [
            InlineKeyboardButton("Оплата", callback_data="payment"),
            InlineKeyboardButton("Дата", callback_data="date"),
        ],
        [
            InlineKeyboardButton("Условия", callback_data="conditions"),
            InlineKeyboardButton("Канал", callback_data="channel"),
        ],
        [
            InlineKeyboardButton("📝 Записаться", url="https://t.me/wisdomoracle_om"),
        ],
    ])


def back_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🏠 В главное меню", callback_data="start")]
    ])


START_TEXT = (
    "Добро пожаловать в пространство «Оракул Мудрости»🪬\n\n"
    "Здесь вы можете узнать информацию о личных раскладах, стоимости, формате консультаций и ближайших датах записи."
)

FORMAT_TEXT = (
    "🎞️Личный расклад делается только в формате видео, по подобию общего. Вы получаете ссылку 🔗 на готовую видеозапись. \n\n"
    "📲 возможность провести расклад по видеосвязи отсутствует 🚫"
)

PRICE_TEXT = (
    "💚 Получасовой расклад (рассмотрим 4 вопроса в одной теме или по 2 вопроса на разные темы) — 4000₽\n"
    "Стоимость для других стран — 55$\n\n"
    "🩷 Часовой расклад, глубокий анализ (рассмотрим 8-10 вопросов в одной или нескольких темах) — 6000₽ "
    "Стоимость для других стран — 75$\n\n"
    "🩵 Расклад в течение 24 часов с момента обращения + 2000₽ к стоимости.\n"
    "Стоимость для других стран + 25$\n\n"
    "‼️Также, есть возможность записаться со скидкой 💸1000₽ (10$ для других стран), но без определенной даты, "
    "расклад будет готов в течении недели с момента записи 📝 на консультацию.\n\n"
    "Про возможность сделать расклад в течение 24ч, пожалуйста уточняйте 🙏🏼\n\n"
    "*стоимость для других стран указана БЕЗ учета комиссии сервиса."
)

PAYMENT_TEXT = (
    "Для оплаты из России 🇷🇺\n"
    "Перевод по СБП +79112276606 на карту Райффайзен банка 2200 3005 8664 2058\n"
    "Получатель: Луиза Яковлевна К.\n\n"
    "🇺🇦 для оплаты из Украины карта 4441 1111 6580 1790\n"
    "🇺🇿 для оплаты из Узбекистана карта\n"
    "4140 8400 0417 2302\n\n"
    "Для перевода в Индию🇮🇳\n"
    "Банк получателя Canara bank \n"
    "Code swift CNRBINBBBFD\n"
    "IFSC code CNRB0002062\n"
    "Name: DARIIA ARORA (это не ошибка действительно две буквы i)\n"
    "Account number: 112000884461\n\n"
    "Для перевода в Узбекистан🇺🇿 \n"
    "Наименование банка: JSCB KAPITALBANK\n"
    "Владелец счета: DARIIA ARORA XXX\n"
    "Счёт получателя: 20206 840 590189141 001\n"
    "SWIFT код: KACHUZ22\n"
    "МФО: 01158\n\n"
    "Для других стран 🌎\n"
    "Удобные сервисы переводов (по банковской карте) в Индию 🇮🇳: \n"
    "🇺🇸 для США \n"
    "https://wise.com/us/\n"
    "🇪🇺 для Европы\n"
    "https://www.westernunion.com\n"
    "🇮🇱 для Израиля  \n"
    "https://www.rewire.co.il\n"
    "Для перевода в Узбекистан 🇺🇿:\n"
    "Золотая Корона https://koronapay.com"
)

BOOKING_TEXT = (
    "📆Запись на расклад производится только после внесения оплаты.\n\n"
    "✅Что необходимо:\n\n"
    "🧾Квитанция о переводе.\n"
    "💬Текстовое сообщение по примеру — Иван 01.01.19ХХ, Мария 02.02.19ХХ\n"
    "🎙️Аудиосообщение с Вашей историей.\n"
    "❓Текстовое сообщение с вопросами.\n\n"
    "‼️ ВАЖНАЯ ИНФОРМАЦИЯ:\n"
    "🃏Каждый аркан таро имеет более 50 значений, чтобы я могла их трактовать в соответствии с Вашей ситуацией, "
    "необходимо в предистории рассказать *МАКСИМАЛЬНО ПОЛНУЮ ИНФОРМАЦИЮ*. Если Вы знаете, что мужчина женат или "
    "есть соперница, дети и так далее, это необходимо прог ...\n"
    "🖼️ Фото присылать НЕ нужно 🙏🏼"
)

CHANNEL_TEXT = "https://youtube.com/@wisdomoracle_om"


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    track("start")
    await update.message.reply_text(START_TEXT, reply_markup=main_keyboard())


async def format_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    track("format")
    await update.message.reply_text(FORMAT_TEXT, reply_markup=back_keyboard())


async def price(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    track("price")
    await update.message.reply_text(PRICE_TEXT, reply_markup=back_keyboard())


async def payment(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    track("payment")
    await update.message.reply_text(PAYMENT_TEXT, reply_markup=back_keyboard())


async def booking(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    track("booking")
    await update.message.reply_text(BOOKING_TEXT, reply_markup=back_keyboard())


async def channel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    track("channel")
    await update.message.reply_text(CHANNEL_TEXT, reply_markup=back_keyboard())


async def date_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    track("date")
    target_date = datetime.now() + timedelta(days=2)
    await update.message.reply_text(
        f"📆 Ближайшая дата записи: {russian_date(target_date)}",
        reply_markup=back_keyboard(),
    )


async def stats_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    stats = load_stats()
    sorted_stats = sorted(stats.items(), key=lambda x: x[1], reverse=True)
    total = sum(stats.values())
    lines = ["📊 *Статистика использования бота*\n"]
    for key, count in sorted_stats:
        label = COMMAND_LABELS.get(key, key)
        lines.append(f"{label} — *{count}*")
    lines.append(f"\n👥 Всего обращений: *{total}*")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    if query.data == "start":
        track("start")
        await query.message.reply_text(START_TEXT, reply_markup=main_keyboard())
        return

    track(query.data)

    if query.data == "date":
        target_date = datetime.now() + timedelta(days=2)
        text = f"📆 Ближайшая дата записи: {russian_date(target_date)}"
    else:
        responses = {
            "format":     FORMAT_TEXT,
            "price":      PRICE_TEXT,
            "payment":    PAYMENT_TEXT,
            "conditions": BOOKING_TEXT,
            "channel":    CHANNEL_TEXT,
        }
        text = responses.get(query.data, "Неизвестная команда")

    await query.message.reply_text(text, reply_markup=back_keyboard())


def build_application(token: str):
    application = ApplicationBuilder().token(token).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("format", format_cmd))
    application.add_handler(CommandHandler("price", price))
    application.add_handler(CommandHandler("payment", payment))
    application.add_handler(CommandHandler("booking", booking))
    application.add_handler(CommandHandler("channel", channel))
    application.add_handler(CommandHandler("date", date_cmd))
    application.add_handler(CommandHandler("stats", stats_cmd))
    application.add_handler(CallbackQueryHandler(button_handler))
    return application


async def health_handler(request: web.Request) -> web.Response:
    return web.Response(text="OK", content_type="text/plain")


async def telegram_webhook(request: web.Request) -> web.Response:
    application = request.app["bot_application"]
    data = await request.json()
    update = Update.de_json(data, application.bot)
    await application.process_update(update)
    return web.Response(text="OK")


async def run_server(application, port: int, webhook_url: str | None = None) -> None:
    """
    Always starts an HTTP server on PORT (required for Replit port detection).
    - Production (webhook_url set): registers Telegram webhook, handles POST /webhook
    - Development (no webhook_url): runs polling in the background, serves GET /health only
    """
    await application.initialize()
    await application.start()

    web_app = web.Application()
    web_app["bot_application"] = application
    web_app.router.add_get("/health", health_handler)

    if webhook_url:
        await application.bot.set_webhook(
            url=webhook_url,
            allowed_updates=Update.ALL_TYPES,
            drop_pending_updates=True,
        )
        web_app.router.add_post("/webhook", telegram_webhook)
        logger.info(f"WEBHOOK mode — registered at: {webhook_url}")
    else:
        # Polling runs as a background task inside this event loop
        await application.updater.start_polling(allowed_updates=Update.ALL_TYPES)
        logger.info("POLLING mode — background polling started")

    runner = web.AppRunner(web_app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info(f"Health server listening on port {port}")

    try:
        await asyncio.Event().wait()
    finally:
        await runner.cleanup()
        if not webhook_url:
            await application.updater.stop()
        await application.stop()
        await application.shutdown()


def main() -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not set")

    application = build_application(token)
    port = int(os.environ.get("PORT", 5000))
    webhook_mode = os.environ.get("WEBHOOK_MODE", "").lower() == "true"

    if webhook_mode:
        domains = os.environ.get("REPLIT_DOMAINS", "")
        primary_domain = domains.split(",")[0].strip()
        if not primary_domain:
            raise RuntimeError("REPLIT_DOMAINS is not set — cannot build webhook URL")
        webhook_url = f"https://{primary_domain}/webhook"
        asyncio.run(run_server(application, port, webhook_url))
    else:
        asyncio.run(run_server(application, port))


if __name__ == "__main__":
    main()
