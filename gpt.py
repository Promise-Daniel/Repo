# gpt.py
from datetime import datetime
from groq import Groq
from config import GROQ_API_KEY

# Initialize Groq client
client = Groq(api_key=GROQ_API_KEY)

def get_gpt_response(user_input, web_data, history="", permanent_memory=""):
    """
    user_input: string of user's current message
    web_data: string of results from search_web()
    history: string of recent user messages
    permanent_memory: string of user's permanent facts
    """
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Build system prompt with context
    system_prompt = f"""
You are a helpful, human-like assistant.
- Include the current time/date when relevant: {now}
- Use recent user history for context: {history if history else 'No recent history.'}
- Use user's permanent memory for context: {permanent_memory if permanent_memory else 'No permanent memory.'}
- Use the provided web data to answer questions accurately: {web_data if web_data else 'No web data provided.'}
- Keep answers polite, clear, concise, and human-like.
- If the question is about a topic you don't have info for, try searching the web or giving a helpful response.
"""

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_input}
            ],
            temperature=0.2,
            max_tokens=500
        )

        # Access message content correctly for Groq
        content = response.choices[0].message.content
        return content

    except Exception as e:
        return f"Error generating response: {str(e)}"