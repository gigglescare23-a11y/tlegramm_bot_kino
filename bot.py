import os
from flask import Flask, request
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# Muhim o'zgaruvchilarni muhitdan (Environment Variables) olish
BOT_TOKEN = os.getenv("BOT_TOKEN", "8744991351:AAGVE82fuE3k910i-Xk-GG8_qGDgYzeWQOY")
RENDER_EXTERNAL_URL = os.getenv("RENDER_EXTERNAL_URL")  # Render avtomatik beradigan URL

app_flask = Flask(__name__)

# --- BARCHA MA'LUMOTLAR TO'G'RIDAN-TO'G'RI KOD ICHIDA ---
# video_cache.json dagi ma'lumotlar shu yerga yozildi:
video_cache = {
    "5": "BAACAgIAAxkDAAMzanSuQ8uPU_WU9la9OX3Z3diG1oYAAmWjAAJreKBLrsnJZpG7dOc9BA",
    "10": "BAACAgIAAxkDAAM5anSvZphAFjePvizygqarqvSbcPAAAmujAAJreKBL-KzivVHlsyk9BA",
    "12": "BAACAgIAAxkDAANZanSxynMKBIzXLv3lsGTx5hZYAv8AAnujAAJreKBLuqKOhS89-Qk9BA",
    "80": "BAACAgIAAxkDAANtanSyYiOYkBr8qiH0CqD2Yvy6DVwAAtWrAAJj3qBL3yGV0leUUoM9BA"
}

# users.json dagi ma'lumotlar shu yerga yozildi:
users = {
    "7349877336": "X_o_12_05_10",
    "1258037455": "samixon_252"
}
# --------------------------------------------------------


def register_user(update: Update):
    user = update.effective_user
    if not user:
        return
    user_id = str(user.id)
    if user_id not in users:
        users[user_id] = user.username or user.full_name
        # Ma'lumot kod ichida saqlangani uchun faylga yozish shart emas


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    register_user(update)
    await update.message.reply_text("Salom! Video kodini kiriting (masalan: 2):")


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    register_user(update)
    total = len(users)
    await update.message.reply_text(f"👥 Botdan foydalanuvchilar soni: {total} ta")


async def send_movie(update: Update, context: ContextTypes.DEFAULT_TYPE):
    register_user(update)
    code = update.message.text.strip()
    file_name = f"{code}.mp4"

    # Avval keshda file_id bor-yo'qligini tekshiramiz
    if code in video_cache:
        try:
            await update.message.reply_video(video=video_cache[code])
            return
        except Exception:
            # Agar file_id eskirgan bo'lib ishlamasa, keshdan o'chiramiz
            del video_cache[code]

    if os.path.exists(file_name):
        msg = await update.message.reply_video(
            video=open(file_name, "rb"),
            read_timeout=120,
            write_timeout=120,
            connect_timeout=60,
        )
        file_id = msg.video.file_id
        video_cache[code] = file_id  # Yangi file_id ni xotiraga qo'shamiz
    else:
        await update.message.reply_text("❌ Bunday koddagi kino topilmadi.")


# Telegram Application obyektini global yaratamiz
telegram_app = (
    Application.builder()
    .token(BOT_TOKEN)
    .read_timeout(120)
    .write_timeout(120)
    .connect_timeout(60)
    .build()
)

telegram_app.add_handler(CommandHandler("start", start))
telegram_app.add_handler(CommandHandler("stats", stats))
telegram_app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, send_movie))


@app_flask.route(f"/{BOT_TOKEN}", methods=["POST"])
def webhook():
    """Telegramdan keladigan POST so'rovlarni qabul qilish uchun"""
    if request.method == "POST":
        update = Update.de_json(request.get_json(force=True), telegram_app.bot)
        telegram_app.update_queue.put(update)
    return "ok", 200


@app_flask.route("/")
def index():
    return "Bot ishlayapti!", 200


async def setup_webhook():
    if RENDER_EXTERNAL_URL:
        webhook_url = f"{RENDER_EXTERNAL_URL}/{BOT_TOKEN}"
        await telegram_app.bot.set_webhook(url=webhook_url)
        print(f"Webhook o'rnatildi: {webhook_url}")


if __name__ == "__main__":
    import asyncio

    asyncio.run(telegram_app.initialize())
    asyncio.run(setup_webhook())
    asyncio.run(telegram_app.start())

    # Flask serverini Render talab qiladigan portda ishga tushiramiz
    port = int(os.environ.get("PORT", 5000))
    app_flask.run(host="0.0.0.0", port=port)