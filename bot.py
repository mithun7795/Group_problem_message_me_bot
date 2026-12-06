
import os
import threading
import telebot
from flask import Flask

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

if not TOKEN or not ADMIN_ID:
    raise ValueError("BOT_TOKEN and ADMIN_ID are required")

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

message_users = {}

@app.route("/")
def home():
    return "Bot is running!"

@bot.message_handler(commands=["start"])
def start(message):
    bot.reply_to(
        message,
        "👋 Welcome!\n\n"
        "❤️ ನಮಸ್ಕಾರ!\n"
        "ನಿಮ್ಮ ಮೆಸೇಜ್ ಇಲ್ಲಿ ಕಳುಹಿಸಿ.\n"
        "Admin ನಿಮಗೆ Reply ಮಾಡುತ್ತಾರೆ. ✅"
    )

@bot.message_handler(
    func=lambda m: m.chat.id == ADMIN_ID,
    content_types=[
        "text", "photo", "video", "document",
        "audio", "voice", "sticker", "animation"
    ]
)
def admin_reply(message):
    if not message.reply_to_message:
        return

    user_id = message_users.get(
        message.reply_to_message.message_id
    )

    if not user_id:
        bot.reply_to(message, "User ಮಾಹಿತಿ ಸಿಗಲಿಲ್ಲ.")
        return

    try:
        bot.copy_message(
            user_id, ADMIN_ID, message.message_id
        )
        bot.reply_to(message, "✅ Reply ಕಳುಹಿಸಲಾಗಿದೆ.")
    except Exception:
        bot.reply_to(message, "❌ Reply ಕಳುಹಿಸಲು ಆಗಲಿಲ್ಲ.")

@bot.message_handler(
    func=lambda m: m.chat.type == "private" and m.chat.id != ADMIN_ID,
    content_types=[
        "text", "photo", "video", "document",
        "audio", "voice", "sticker", "animation"
    ]
)
def receive_message(message):
    try:
        sent = bot.forward_message(
            ADMIN_ID, message.chat.id, message.message_id
        )
        message_users[sent.message_id] = message.chat.id
        bot.reply_to(
            message,
            "✅ ನಿಮ್ಮ ಮೆಸೇಜ್ Admin ಅವರಿಗೆ ತಲುಪಿದೆ."
        )
    except Exception:
        bot.reply_to(message, "❌ ಮೆಸೇಜ್ ಕಳುಹಿಸಲು ಆಗಲಿಲ್ಲ.")

def run_bot():
    bot.infinity_polling(skip_pending=True)

threading.Thread(target=run_bot, daemon=True).start()
