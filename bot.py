import telebot
from datetime import datetime
import time
import sqlite3
import requests
from bs4 import BeautifulSoup
from config import TELEGRAM_TOKEN, BOT_USERNAME
from gpt import get_gpt_response
from search import search_web

# ------------------------------
# Bot Setup
# ------------------------------
bot = telebot.TeleBot(TELEGRAM_TOKEN)
BOT_ID = bot.get_me().id

conn = sqlite3.connect("memory.db", check_same_thread=False)
c = conn.cursor()

# ------------------------------
# DB Setup
# ------------------------------
c.execute("""CREATE TABLE IF NOT EXISTS user_memory (
    user_id INTEGER,
    message TEXT,
    timestamp TEXT
)""")

c.execute("""CREATE TABLE IF NOT EXISTS permanent_memory (
    user_id INTEGER,
    key TEXT,
    value TEXT,
    timestamp TEXT,
    UNIQUE(user_id, key)
)""")
conn.commit()

# ------------------------------
# Helpers
# ------------------------------
def add_memory(user_id, text):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("INSERT INTO user_memory VALUES (?, ?, ?)", (user_id, text, now))
    conn.commit()

def get_user_history(user_id, limit=5):
    c.execute("SELECT message FROM user_memory WHERE user_id=? ORDER BY rowid DESC LIMIT ?", (user_id, limit))
    return [r[0] for r in reversed(c.fetchall())]

def get_permanent_memory(user_id):
    c.execute("SELECT key, value FROM permanent_memory WHERE user_id=?", (user_id,))
    return {k: v for k, v in c.fetchall()}

def human_delay(text):
    return min(0.4 + len(text) * 0.02, 3)

# ------------------------------
# INTENT DETECTION (SMART)
# ------------------------------
def detect_intent(text):
    text = text.lower()
    if any(k in text for k in ["weather", "temperature", "rain"]):
        return "weather"
    elif any(k in text for k in ["news", "happening", "world", "update"]):
        return "news"
    elif any(k in text for k in ["time", "date"]):
        return "time"
    elif any(k in text for k in ["thanks", "thank you", "bye"]):
        return "end"
    elif text in ["hi", "hello", "hey", "yo"]:
        return "greeting"
    else:
        return "normal"

# ------------------------------
# LIVE WEATHER (GLOBAL via Web Search)
# ------------------------------
def get_weather(city=None):
    try:
        if not city:
            city = "current location"  # fallback

        # Construct Google search query
        query = f"{city} weather"
        url = f"https://www.google.com/search?q={query}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
        }

        res = requests.get(url, headers=headers, timeout=5)
        soup = BeautifulSoup(res.text, "html.parser")

        # Parse temperature and condition from Google snippet
        temp_tag = soup.find("div", class_="BNeawe iBp4i AP7Wnd")
        cond_tag = soup.find("div", class_="BNeawe tAd8D AP7Wnd")

        temp = temp_tag.text if temp_tag else "N/A"
        cond = cond_tag.text if cond_tag else "N/A"

        return f"🌦 Weather in {city}: {temp}, {cond}"

    except Exception as e:
        print(f"[Weather ERROR] {e}")
        return "Couldn't fetch weather."

# ------------------------------
# LIVE NEWS
# ------------------------------
NEWS_API_KEY = "bd0a6b4a7c7745d6ab8ef71c9b0b4038"

def get_news(query):
    try:
        url = f"https://newsapi.org/v2/everything?q={query}&pageSize=5&sortBy=publishedAt&apiKey={NEWS_API_KEY}"
        data = requests.get(url, timeout=5).json()

        articles = data.get("articles", [])
        results = []

        for a in articles[:5]:
            results.append(f"{a['title']}\n{a.get('description','')}")

        return "\n\n".join(results) if results else "No recent news found."
    except:
        return "Couldn't fetch news."

# ------------------------------
# CITY EXTRACTION (Optional)
# ------------------------------
def extract_city(text):
    # Look for "in <city>" pattern
    text = text.lower()
    if "in " in text:
        return text.split("in ")[-1].strip()
    return None

# ------------------------------
# MAIN HANDLER
# ------------------------------
@bot.message_handler(func=lambda message: True)
def handle_message(message):
    try:
        text = message.text
        if not text:
            return

        text = text.strip()
        user_id = message.from_user.id

        print(f"[DEBUG] {text}")

        # --------------------------
        # GROUP FIX
        # --------------------------
        if message.chat.type in ["group", "supergroup"]:
            mentioned = BOT_USERNAME.lower().replace("@", "") in text.lower()
            replied = (
                message.reply_to_message and
                message.reply_to_message.from_user and
                message.reply_to_message.from_user.id == BOT_ID
            )
            if not (mentioned or replied):
                return
            text = text.replace(BOT_USERNAME, "").strip()

        # --------------------------
        # INTENT
        # --------------------------
        intent = detect_intent(text)

        if intent == "greeting":
            bot.reply_to(message, "Hey! What do you need?")
            return

        if intent == "end":
            bot.reply_to(message, "Alright, see you later 👋")
            return

        if intent == "time":
            bot.reply_to(message, datetime.now().strftime("%H:%M, %A"))
            return

        if intent == "weather":
            city = extract_city(text)
            bot.reply_to(message, get_weather(city))
            return

        if intent == "news":
            bot.reply_to(message, get_news(text))
            return

        # --------------------------
        # MEMORY
        # --------------------------
        add_memory(user_id, text)
        history = get_user_history(user_id)
        memory = get_permanent_memory(user_id)

        # --------------------------
        # SEARCH + GPT
        # --------------------------
        web_data = search_web(text)

        bot.send_chat_action(message.chat.id, "typing")
        time.sleep(human_delay(text))

        reply = get_gpt_response(
            user_input=text,
            history=history,
            permanent_memory=memory,
            web_data=web_data
        )

        bot.reply_to(message, reply)

    except Exception as e:
        print(f"[ERROR] {e}")
        bot.reply_to(message, "Something went wrong.")

# ------------------------------
# RUN
# ------------------------------
print("Bot running...")
bot.infinity_polling()