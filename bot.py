import logging
from config import BOT_NAME
from utils.memory import add_memory, get_user_history, get_permanent_memory, add_permanent_memory, clear_user_memory, delete_permanent_key
from utils.search import get_weather, search_web
from gpt import get_gpt_response

# Basic logging setup
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def process_command(user_input, user_id):
    """Handles commands similar to the Telegram bot."""
    parts = user_input.split()
    cmd = parts[0].lower()

    if cmd == "/help":
        print("\nCommands:\n/clear - Clear short memory\n/remember <key> <value> - Save permanent info\n/myinfo - Show saved info\n/forget <key> - Delete saved key\n/exit - Close the bot\n")
    
    elif cmd == "/clear":
        clear_user_memory(user_id)
        print("Short-term memory cleared ✅")

    elif cmd == "/remember":
        try:
            key = parts[1]
            value = " ".join(parts[2:])
            add_permanent_memory(user_id, key, value)
            print(f"Remembered: {key} = {value}")
        except IndexError:
            print("Usage: /remember key value")

    elif cmd == "/myinfo":
        mem = get_permanent_memory(user_id)
        if not mem:
            print("No permanent info saved yet.")
        else:
            print("Your saved info:")
            for k, v in mem.items():
                print(f"• {k}: {v}")

    elif cmd == "/forget":
        try:
            key = parts[1]
            delete_permanent_key(user_id, key)
            print(f"Forgot {key}")
        except IndexError:
            print("Usage: /forget key")
    
    return True

def run_bot():
    # We use a static ID for the CLI user
    USER_ID = 1001 
    print(f"🚀 {BOT_NAME} is running... (Type /help for commands or /exit to quit)")

    while True:
        try:
            text = input("\nYou: ").strip()
            
            if not text:
                continue
            
            if text.lower() == "/exit":
                print("Goodbye!")
                break

            # Handle Commands
            if text.startswith("/"):
                process_command(text, USER_ID)
                continue

            # Logic Processing
            lower = text.lower()
            is_deep = any(word in lower for word in ["explain", "why", "how", "detail", "theory", "depth", "in-depth"])

            print(f"{BOT_NAME} is thinking...")

            if any(w in lower for w in ["weather", "temperature", "rain", "forecast"]):
                city = text.split("in")[-1].strip() if "in" in lower else None
                reply = get_weather(city)
            elif "news" in lower:
                reply = search_web(text, deep=True)
            else:
                add_memory(USER_ID, text)
                history = get_user_history(USER_ID)
                memory = get_permanent_memory(USER_ID)
                web_data = search_web(text, deep=is_deep)

                reply = get_gpt_response(
                    user_input=text,
                    history=history,
                    permanent_memory=memory,
                    web_data=web_data
                )

            print(f"\n{BOT_NAME}: {reply}")

        except KeyboardInterrupt:
            print("\nExiting...")
            break
        except Exception as e:
            logging.error(f"Error: {e}")
            print("Something went wrong. Please try again.")

if __name__ == "__main__":
    run_bot()