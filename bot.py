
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

# BOT - NON THREADED
bot = telebot.TeleBot(TOKEN, threaded=False)
app = Flask(__name__)

# MESSAGE MAPPING
message_users = {}

CONTENT_TYPES = [
    "text", "photo", "video", "document",
    "audio", "voice", "sticker", "animation",
    "video_note", "contact", "location"
]


@app.route("/")
def home():
    return "Telegram Bot is running!"


# START
@bot.message_handler(commands=["start"], content_types=["text"])
def start(message):
    logging.info("START HANDLER WORKING: %s", message.chat.id)

    try:
        bot.send_message(
            message.chat.id,
            "✨ 𝐇𝐄𝐘 𝐅𝐑𝐈𝐄𝐍𝐃! ❤️\n\n"
            "ಸ್ವಾಗತ ಗೆಳೆಯರೇ! 🤝\n\n"
            "💬 ಗ್ರೂಪ್‌ಗೆ ಸಂಬಂಧಪಟ್ಟ ಯಾವುದೇ ವಿಷಯವಿದ್ದರೆ ಮೆಸೇಜ್ ಮಾಡಿ.\n\n"
            "ನಿಮ್ಮ ಮೆಸೇಜ್ ನನಗೆ ತಲುಪುತ್ತದೆ. "
            "ಗ್ರೂಪ್‌ಗೆ ಸಂಬಂಧಪಟ್ಟ ಮೆಸೇಜ್‌ಗಳಿಗೆ ಮಾತ್ರ Reply ನೀಡುತ್ತೇನೆ.\n\n"
            "━━━━━━━━━━━━━━\n\n"
            "🔥 Welcome to My Personal Inbox!\n\n"
            "I will reply only to messages related to the group.\n\n"
            "❤️ Thanks for reaching out!"
        )
        logging.info("START REPLY SENT")
    except Exception:
        logging.exception("START REPLY ERROR")


# ADMIN REPLY
@bot.message_handler(
    func=lambda m: m.chat.id == ADMIN_ID,
    content_types=CONTENT_TYPES
)
def admin_reply(message):
    if not message.reply_to_message:
        logging.info("ADMIN MESSAGE IS NOT A REPLY")
        return

    user_id = message_users.get(
        message.reply_to_message.message_id
    )

    if not user_id:
        bot.reply_to(message, "❌ User ಮಾಹಿತಿ ಸಿಗಲಿಲ್ಲ.")
        logging.warning("ADMIN USER MAPPING NOT FOUND")
        return

    try:
        bot.copy_message(
            chat_id=user_id,
            from_chat_id=ADMIN_ID,
            message_id=message.message_id
        )
        bot.reply_to(message, "✅ Reply ಕಳುಹಿಸಲಾಗಿದೆ.")
        logging.info("ADMIN REPLY SENT TO USER: %s", user_id)

    except Exception:
        logging.exception("ADMIN REPLY ERROR")
        bot.reply_to(message, "❌ Reply ಕಳುಹಿಸಲು ಆಗಲಿಲ್ಲ.")


# RECEIVE USER MESSAGE
@bot.message_handler(
    func=lambda m: m.chat.type == "private" and m.chat.id != ADMIN_ID,
    content_types=CONTENT_TYPES
)
def receive_message(message):
    logging.info(
        "USER MESSAGE HANDLER WORKING: %s",
        message.chat.id
    )

    try:
        sent = bot.forward_message(
            chat_id=ADMIN_ID,
            from_chat_id=message.chat.id,
            message_id=message.message_id
        )

        message_users[sent.message_id] = message.chat.id

        # No acknowledgement message to the user
        logging.info("MESSAGE FORWARDED TO ADMIN")

    except Exception:
        logging.exception("MESSAGE SEND ERROR")


# OTHER / UNSUPPORTED MESSAGES
@bot.message_handler(func=lambda m: True, content_types=CONTENT_TYPES)
def other_messages(message):
    logging.info(
        "UNHANDLED MESSAGE: chat_id=%s type=%s",
        message.chat.id,
        message.content_type
    )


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

        bot.process_new_updates([update])

        logging.info("UPDATE HANDLING COMPLETED")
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
