# bot.py
import telebot
from datetime import datetime
import time
import requests
import random
import sqlite3
from config import TELEGRAM_TOKEN, BOT_USERNAME
from gpt import get_gpt_response
from search import search_web, needs_deep_search

# ------------------------------
# Optional: Live news API
# ------------------------------
import requests
NEWSAPI_KEY = "YOUR_NEWSAPI_KEY_HERE"  # get free key from https://newsapi.org

def get_live_news(query, limit=5):
    url = f"https://newsapi.org/v2/everything?q={query}&pageSize={limit}&sortBy=publishedAt&apiKey={NEWSAPI_KEY}"
    try:
        res = requests.get(url, timeout=5).json()
        articles = res.get("articles", [])
        results = []
        for a in articles:
            title = a.get("title", "")
            desc = a.get("description", "")
            results.append(f"{title}\n{desc}")
        return "\n\n".join(results[:limit]) if results else "No recent news found."
    except Exception as e:
        print(f"[ERROR] Live news fetch failed: {e}")
        return "Could not fetch live news."

def get_current_time():
    now = datetime.now()
    return now.strftime("It is %H:%M on %A, %B %d, %Y")

# ------------------------------
# Bot Initialization
# ------------------------------
bot = telebot.TeleBot(TELEGRAM_TOKEN)
DB_FILE = "memory.db"

conn = sqlite3.connect(DB_FILE, check_same_thread=False)
c = conn.cursor()

# ------------------------------
# Database Tables
# ------------------------------
c.execute("""
CREATE TABLE IF NOT EXISTS user_memory (
    user_id INTEGER,
    message TEXT,
    timestamp TEXT
)
""")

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
    return [r[0] for r in reversed(rows)]

def get_permanent_memory(user_id):
    c.execute("SELECT key, value FROM permanent_memory WHERE user_id=?", (user_id,))
    rows = c.fetchall()
    return {k: v for k, v in rows}

def human_typing_delay(text):
    base = 0.4
    per_char = 0.02
    delay = base + len(text) * per_char
    return min(delay, 3)

# ------------------------------
# Main Bot Handler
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

    # --------------------------
    # Group Handling
    # --------------------------
    if message.chat.type in ["group", "supergroup"]:
        mentioned = BOT_USERNAME.lower() in text.lower()
        replied_to_bot = False

        if message.reply_to_message and message.reply_to_message.from_user:
            replied_to_bot = (message.reply_to_message.from_user.username or "").lower() == BOT_USERNAME.lower()

        if not (mentioned or replied_to_bot):
            return

        if mentioned:
            text = text.replace(BOT_USERNAME, "").strip()
    # --------------------------
    # Greeting
    # --------------------------
    if is_greeting(text):
        bot.reply_to(message, "Hey! What do you need?")
        add_memory(user_id, text)
        return

    # --------------------------
    # Save Current Message
    # --------------------------
    add_memory(user_id, text)

    # --------------------------
    # Fetch Context
    # --------------------------
    history = get_user_history(user_id)
    permanent_memory = get_permanent_memory(user_id)
    use_context = len(history) > 1

    # --------------------------
    # Handle Real-time Queries
    # --------------------------
    web_data = None
    if any(k in text.lower() for k in ["time", "date"]):
        reply = get_current_time()
        bot.reply_to(message, reply)
        return
    elif any(k in text.lower() for k in ["news", "happening", "update"]):
        reply = get_live_news(text)
        bot.reply_to(message, reply)
        return
    elif needs_deep_search(text):
        try:
            web_data = search_web(text)
        except Exception as e:
            print(f"[ERROR] Web search failed for '{text}': {e}")
            web_data = None
    else:
        try:
            web_data = search_web(text)
        except Exception as e:
            web_data = None

NEWSAPI_KEY = "YOUR_NEWSAPI_KEY"
def get_live_news(query, limit=5):
    url = f"https://newsapi.org/v2/everything?q={query}&pageSize={limit}&sortBy=publishedAt&apiKey={NEWSAPI_KEY}"
    try:
        res = requests.get(url, timeout=5).json()
        articles = res.get("articles", [])
        results = []
        for a in articles:
            title = a.get("title", "")
            desc = a.get("description", "")
            results.append(f"{title}\n{desc}")
        return "\n\n".join(results[:limit]) if results else "No recent news found."
    except Exception as e:
        print(f"[ERROR] NewsAPI fetch failed: {e}")
        return "Could not fetch live news."            

    # --------------------------
    # Human-like Typing Effect
    # --------------------------
    bot.send_chat_action(message.chat.id, "typing")
    time.sleep(human_typing_delay(text))

    # --------------------------
    # Generate GPT Response
    # --------------------------
    try:
        reply = get_gpt_response(
            user_input=text,
            history=history if use_context else [],
            permanent_memory=permanent_memory,
            web_data=web_data
        )
    except Exception as e:
        print(f"[ERROR] GPT failed for user {user_id}: {e}")
        reply = "Sorry, I had trouble generating a response."

    # --------------------------
    # Reply to User
    # --------------------------
    bot.reply_to(message, reply)

# ------------------------------
# Run Bot
# ------------------------------
if __name__ == "__main__":
    print("Bot running...")
    bot.infinity_polling()