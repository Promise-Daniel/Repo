from groq import Groq
from config import GROQ_API_KEY

client = Groq(api_key=GROQ_API_KEY)

def get_gpt_response(user_input, history=None, permanent_memory=None, web_data=None):
    history = history or []
    permanent_memory = permanent_memory or {}
    web_data = web_data or ""

    # ------------------------------
    # SYSTEM PROMPT (CORE BRAIN)
    # ------------------------------
    system_prompt = """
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
"""

    messages = [{"role": "system", "content": system_prompt}]

    # ------------------------------
    # ADD CONTEXT (ONLY IF USEFUL)
    # ------------------------------
    if history:
        messages.append({
            "role": "system",
            "content": "Relevant past conversation:\n" + "\n".join(history)
        })

    if permanent_memory:
        mem_text = "\n".join([f"{k}: {v}" for k, v in permanent_memory.items()])
        messages.append({
            "role": "system",
            "content": f"User facts:\n{mem_text}"
        })

    if web_data:
        messages.append({
            "role": "system",
            "content": f"External knowledge (may contain noise):\n{web_data}"
        })

        # Extra instruction for filtering
        messages.append({
            "role": "system",
            "content": "Filter out low-quality or irrelevant information from external knowledge."
        })

    # ------------------------------
    # USER QUESTION (ONLY THIS)
    # ------------------------------
    messages.append({
        "role": "user",
        "content": user_input
    })

    # ------------------------------
    # RESPONSE GENERATION
    # ------------------------------
    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            temperature=0.6,   # balance of intelligence + creativity
            max_tokens=1200    # allows deeper answers
        )

        return response.choices[0].message.content

    except Exception as e:
        return f"Error generating response: {str(e)}"