# bot.py
import telebot
from datetime import datetime
import time
import random
import sqlite3
from config import TELEGRAM_TOKEN, BOT_USERNAME
from search import search_web
from gpt import get_gpt_response

# ------------------------------
# Bot & Database Initialization
# ------------------------------
bot = telebot.TeleBot(TELEGRAM_TOKEN)
DB_FILE = "memory.db"

conn = sqlite3.connect(DB_FILE, check_same_thread=False)
c = conn.cursor()

# User memory (recent)
c.execute("""
CREATE TABLE IF NOT EXISTS user_memory (
    user_id INTEGER,
    message TEXT,
    timestamp TEXT
)
""")

# Permanent memory
c.execute("""
CREATE TABLE IF NOT EXISTS permanent_memory (
    user_id INTEGER,
    key TEXT,
    value TEXT,
    timestamp TEXT,
    UNIQUE(user_id, key)
)
""")
conn.commit()

# ------------------------------
# Helper Functions
# ------------------------------
def is_greeting(text):
    return text.lower() in ["hi", "hello", "hey", "yo", "sup"]

def add_memory(user_id, text):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("INSERT INTO user_memory VALUES (?, ?, ?)", (user_id, text, now))
    conn.commit()

def get_user_history(user_id, limit=5):
    c.execute(
        "SELECT message FROM user_memory WHERE user_id=? ORDER BY rowid DESC LIMIT ?",
        (user_id, limit)
    )
    rows = c.fetchall()
    return [r[0] for r in reversed(rows)]  # oldest first

def save_permanent_memory(user_id, key, value):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("""
        INSERT OR REPLACE INTO permanent_memory (user_id, key, value, timestamp)
        VALUES (?, ?, ?, ?)
    """, (user_id, key, value, now))
    conn.commit()

def get_permanent_memory(user_id, key):
    c.execute("""
        SELECT value FROM permanent_memory WHERE user_id=? AND key=?
    """, (user_id, key))
    row = c.fetchone()
    return row[0] if row else None

def get_news(query="latest"):
    news_data = search_web(f"{query} news")
    return news_data if news_data else "No news found at the moment."

def human_typing_delay(text):
    """Generate a realistic typing delay based on message length."""
    base = 0.5
    per_char = 0.03
    delay = base + len(text) * per_char
    delay *= random.uniform(0.8, 1.2)
    return min(delay, 5)  # max 5 seconds

# ------------------------------
# Main Handler
# ------------------------------
@bot.message_handler(func=lambda message: True)
def handle_message(message):
    text = message.text
    if not text:
        return
    text = text.strip()
    if not text:
        return

    user_id = message.from_user.id

    # Only respond in groups if bot mentioned or it's a reply
    if message.chat.type in ["group", "supergroup"]:
        if not (BOT_USERNAME in text or message.reply_to_message):
            return
        text = text.replace(BOT_USERNAME, "").strip()

    # Greetings
    if is_greeting(text):
        hour = datetime.now().hour
        greet = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"
        bot.reply_to(message, f"{greet}! How can I help you?")
        add_memory(user_id, text)
        return

    # /news command
    if text.lower().startswith("/news"):
        topic = text[5:].strip() or "latest"
        news = get_news(topic)
        bot.reply_to(message, f"Here are the latest news for '{topic}':\n{news}")
        add_memory(user_id, text)
        return

    # /anime command
    if text.lower().startswith("/anime"):
        topic = text[6:].strip() or "popular anime"
        anime_info = search_web(topic + " anime")
        bot.reply_to(message, f"Anime search results for '{topic}':\n{anime_info}")
        add_memory(user_id, text)
        return

    # Permanent memory save command
    if text.lower().startswith("remember that"):
        # format: "Remember that my favorite anime is Naruto"
        key_value = text[14:].split(" is ", 1)
        if len(key_value) == 2:
            key, value = key_value
            save_permanent_memory(user_id, key.strip(), value.strip())
            bot.reply_to(message, f"Got it! I’ll always remember that {key.strip()} is {value.strip()}.")
            add_memory(user_id, text)
            return
        else:
            bot.reply_to(message, "Sorry, I couldn't understand what to remember. Use: Remember that <key> is <value>.")
            return

    # Fetch user memory
    history = get_user_history(user_id)
    history_text = "\n".join(history) if history else "No prior messages."

    # Fetch permanent memory
    perm_mem_items = []
    c.execute("SELECT key, value FROM permanent_memory WHERE user_id=?", (user_id,))
    for k, v in c.fetchall():
        perm_mem_items.append(f"{k}: {v}")
    perm_mem_text = "\n".join(perm_mem_items) if perm_mem_items else "No permanent memory."

    # Save current message
    add_memory(user_id, text)

    # Typing effect
    bot.send_chat_action(message.chat.id, "typing")
    time.sleep(human_typing_delay(text))

    # GPT response
    try:
        web_data = search_web(text)
        reply = get_gpt_response(
            user_input=f"{text}\n\nUser history:\n{history_text}\nPermanent memory:\n{perm_mem_text}",
            web_data=web_data
        )
    except Exception as e:
        reply = f"Error generating response: {str(e)}"

    bot.reply_to(message, reply)

# ------------------------------
# Start the bot
# ------------------------------
if __name__ == "__main__":
    print("Bot is running...")
    bot.infinity_polling()