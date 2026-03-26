import telebot
import logging
from config import TELEGRAM_TOKEN, BOT_USERNAME
from utils.memory import add_memory, get_user_history, get_permanent_memory, add_permanent_memory, clear_user_memory, delete_permanent_key
from utils.search import get_weather, search_web
from gpt import get_gpt_response

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

bot = telebot.TeleBot(TELEGRAM_TOKEN)
BOT_ID = bot.get_me().id

def should_reply(message):
    if message.chat.type in ["private"]:
        return True
    text = (message.text or "").lower()
    mentioned = BOT_USERNAME.lower() in text
    replied = message.reply_to_message and message.reply_to_message.from_user.id == BOT_ID
    return mentioned or replied

@bot.message_handler(commands=['start'])
def start(message):
    bot.reply_to(message, "Hey! I'm your advanced AI assistant.\nAsk me anything or use /help")

@bot.message_handler(commands=['help'])
def help_cmd(message):
    bot.reply_to(message, 
        "Commands:\n"
        "/start - Start\n"
        "/help - This message\n"
        "/clear - Clear short memory\n"
        "/remember <key> <value> - Save permanent info\n"
        "/myinfo - Show saved info\n"
        "/forget <key> - Delete saved key"
    )

@bot.message_handler(commands=['clear'])
def clear_cmd(message):
    clear_user_memory(message.from_user.id)
    bot.reply_to(message, "Short-term memory cleared ✅")

@bot.message_handler(commands=['remember'])
def remember_cmd(message):
    try:
        _, key, *value = message.text.split()
        value = " ".join(value)
        add_permanent_memory(message.from_user.id, key, value)
        bot.reply_to(message, f"Remembered: {key} = {value}")
    except:
        bot.reply_to(message, "Usage: /remember key value")

@bot.message_handler(commands=['myinfo'])
def myinfo_cmd(message):
    mem = get_permanent_memory(message.from_user.id)
    if not mem:
        bot.reply_to(message, "No permanent info saved yet.")
    else:
        text = "\n".join([f"• {k}: {v}" for k, v in mem.items()])
        bot.reply_to(message, f"Your saved info:\n{text}")

@bot.message_handler(commands=['forget'])
def forget_cmd(message):
    try:
        _, key = message.text.split(maxsplit=1)
        delete_permanent_key(message.from_user.id, key)
        bot.reply_to(message, f"Forgot {key}")
    except:
        bot.reply_to(message, "Usage: /forget key")

@bot.message_handler(func=lambda m: True)
def handle_message(message):
    if not message.text or not should_reply(message):
        return

    text = message.text.strip()
    user_id = message.from_user.id

    if BOT_USERNAME in text:
        text = text.replace(BOT_USERNAME, "").strip()

    if not text:
        return

    logging.info(f"[{user_id}] {text}")

    try:
        bot.send_chat_action(message.chat.id, "typing")

        lower = text.lower()
        is_deep = any(word in lower for word in ["explain", "why", "how", "detail", "theory", "depth", "in-depth"])

        if any(w in lower for w in ["weather", "temperature", "rain", "forecast"]):
            city = text.split("in")[-1].strip() if "in" in lower else None
            reply = get_weather(city)
        elif "news" in lower:
            reply = search_web(text, deep=True)
        else:
            add_memory(user_id, text)
            history = get_user_history(user_id)
            memory = get_permanent_memory(user_id)
            web_data = search_web(text, deep=is_deep)

            reply = get_gpt_response(
                user_input=text,
                history=history,
                permanent_memory=memory,
                web_data=web_data
            )

        bot.reply_to(message, reply)

    except Exception as e:
        logging.error(f"Error: {e}")
        bot.reply_to(message, "Something went wrong. Please try again.")

print("🚀 AI Bot is running...")
bot.infinity_polling()