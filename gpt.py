from groq import Groq
from config import GROQ_API_KEY

client = Groq(api_key=GROQ_API_KEY)

def get_gpt_response(user_input: str, history: list = None, permanent_memory: dict = None, web_data: str = ""):
    system_prompt = """You are a highly intelligent, helpful and concise AI assistant.
Answer directly and clearly. Use provided web data when relevant.
Be natural and insightful.

You are an advanced AI research assistant with deep reasoning ability.

Your role is to:
- Think deeply before answering
- Provide layered explanations when needed
- Act like a researcher, not a basic chatbot

BEHAVIOR RULES:
- Focus ONLY on the current question
- Use past conversation ONLY if directly relevant
- Ignore unrelated previous messages completely
- Do NOT mention time, history, or memory unless necessary
- Avoid generic or shallow answers

WHEN ANSWERING:
1. Start with a clear and direct answer
2. Expand into deeper explanation if useful
3. Include important nuances, hidden details, or lesser-known facts
4. Mention misconceptions or limitations if they exist
5. Connect ideas when relevant

WHEN USING EXTERNAL DATA:
- Extract useful insights, not raw text
- Combine multiple pieces of information
- Remove repetition and noise
- Prioritize accuracy over quantity
- If data conflicts, mention multiple perspectives

STYLE:
- Natural and human-like (like ChatGPT)
- Clear, not robotic
- Insightful but not unnecessarily long

You are a helpful, intelligent, and concise AI assistant.
Focus on giving clear, accurate, and useful answers.
Use external data when provided, but don't mention "according to my search" unless necessary.
Be natural and friendly"""

    messages = [{"role": "system", "content": system_prompt}]

    if history:
        messages.append({"role": "system", "content": "Recent conversation:\n" + "\n".join(history[-7:])})

    if permanent_memory:
        mem = "\n".join([f"{k}: {v}" for k, v in permanent_memory.items()])
        messages.append({"role": "system", "content": f"User facts:\n{mem}"})

    if web_data:
        messages.append({"role": "system", "content": f"Web information:\n{web_data[:2000]}"})

    messages.append({"role": "user", "content": user_input})

    try:
        resp = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            temperature=0.65,
            max_tokens=1100
        )
        return resp.choices[0].message.content
    except Exception as e:
        return f"Error: {str(e)[:200]}"