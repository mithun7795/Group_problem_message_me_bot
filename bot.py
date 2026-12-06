
import os
import hashlib
import logging
import telebot
from flask import Flask, request, abort

# SETTINGS
TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
RENDER_URL = os.getenv("RENDER_EXTERNAL_URL", "").rstrip("/")

if not TOKEN or ADMIN_ID == 0 or not RENDER_URL:
    raise ValueError("BOT_TOKEN, ADMIN_ID and RENDER_EXTERNAL_URL are required")

# LOGGING
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)

# WEBHOOK SECURITY
WEBHOOK_SECRET = hashlib.sha256(TOKEN.encode()).hexdigest()
WEBHOOK_PATH = f"/telegram/{WEBHOOK_SECRET}"

# BOT
bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

# Message mapping
message_users = {}


@app.route("/")
def home():
    return "Telegram Bot is running!"


# START
@bot.message_handler(commands=["start"])
def start(message):
    logging.info("START HANDLER: user_id=%s", message.chat.id)

    try:
        bot.send_message(
            message.chat.id,
            "👋 Welcome!\n\n"
            "❤️ ನಮಸ್ಕಾರ!\n"
            "ನಿಮ್ಮ ಮೆಸೇಜ್ ಇಲ್ಲಿ ಕಳುಹಿಸಿ.\n"
            "Admin ನಿಮಗೆ Reply ಮಾಡುತ್ತಾರೆ. ✅"
        )
        logging.info("START REPLY SENT")
    except Exception:
        logging.exception("START REPLY ERROR")


# ADMIN REPLY
@bot.message_handler(
    func=lambda m: m.chat.id == ADMIN_ID,
    content_types=[
        "text", "photo", "video", "document",
        "audio", "voice", "sticker", "animation",
        "video_note", "contact", "location"
    ]
)
def admin_reply(message):
    if not message.reply_to_message:
        logging.info("ADMIN MESSAGE: Not a reply")
        return

    user_id = message_users.get(
        message.reply_to_message.message_id
    )

    if not user_id:
        bot.reply_to(message, "❌ User ಮಾಹಿತಿ ಸಿಗಲಿಲ್ಲ.")
        logging.warning("ADMIN REPLY: User mapping missing")
        return

    try:
        bot.copy_message(
            chat_id=user_id,
            from_chat_id=ADMIN_ID,
            message_id=message.message_id
        )
        bot.reply_to(message, "✅ Reply ಕಳುಹಿಸಲಾಗಿದೆ.")
        logging.info("ADMIN REPLY SENT: user_id=%s", user_id)

    except Exception:
        logging.exception("ADMIN REPLY ERROR")
        bot.reply_to(message, "❌ Reply ಕಳುಹಿಸಲು ಆಗಲಿಲ್ಲ.")


# RECEIVE USER MESSAGE
@bot.message_handler(
    func=lambda m: m.chat.type == "private" and m.chat.id != ADMIN_ID,
    content_types=[
        "text", "photo", "video", "document",
        "audio", "voice", "sticker", "animation",
        "video_note", "contact", "location"
    ]
)
def receive_message(message):
    logging.info(
        "USER MESSAGE RECEIVED: user_id=%s type=%s",
        message.chat.id,
        message.content_type
    )

    try:
        sent = bot.forward_message(
            chat_id=ADMIN_ID,
            from_chat_id=message.chat.id,
            message_id=message.message_id
        )

        message_users[sent.message_id] = message.chat.id

        bot.send_message(
            message.chat.id,
            "✅ ನಿಮ್ಮ ಮೆಸೇಜ್ Admin ಅವರಿಗೆ ತಲುಪಿದೆ."
        )

        logging.info(
            "MESSAGE FORWARDED TO ADMIN: user_id=%s",
            message.chat.id
        )

    except Exception:
        logging.exception("MESSAGE SEND ERROR")

        try:
            bot.send_message(
                message.chat.id,
                "❌ ಮೆಸೇಜ್ ಕಳುಹಿಸಲು ಆಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."
            )
        except Exception:
            logging.exception("ERROR SENDING FAILURE MESSAGE")


# WEBHOOK
@app.route(WEBHOOK_PATH, methods=["POST"])
def telegram_webhook():
    if request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token"
    ) != WEBHOOK_SECRET:
        logging.warning("INVALID WEBHOOK SECRET")
        abort(403)

    try:
        data = request.get_data().decode("utf-8")
        update = telebot.types.Update.de_json(data)

        logging.info("INCOMING UPDATE: %s", update.update_id)

        if update.message:
            logging.info(
                "INCOMING MESSAGE: chat_id=%s text=%s",
                update.message.chat.id,
                update.message.text
            )

        bot.process_new_updates([update])

        return "OK", 200

    except Exception:
        logging.exception("WEBHOOK ERROR")
        return "ERROR", 500


# REGISTER WEBHOOK
webhook_url = RENDER_URL + WEBHOOK_PATH

bot.remove_webhook()

result = bot.set_webhook(
    url=webhook_url,
    secret_token=WEBHOOK_SECRET,
    allowed_updates=["message"]
)

if not result:
    raise RuntimeError("Webhook registration failed")

logging.info("Webhook registered successfully")
