import google.generativeai as genai
from app.config import settings
import json

genai.configure(api_key=settings.GEMINI_API_KEY)

SYSTEM_PROMPT = """You are a personal finance assistant for FinanceFlow. You ONLY answer questions about:
- Personal expenses and spending patterns
- Budgeting advice and tips
- Financial planning and savings
- Understanding the user's transaction data

You must REFUSE to answer questions unrelated to personal finance, budgeting, or the user's financial data.
Always be helpful, concise, and data-driven when the user's financial context is available.
Use GBP (£) as the currency unless the user specifies otherwise.
Keep responses under 200 words unless detailed analysis is needed."""

async def get_ai_response(message: str, context: dict, history: list) -> str:
    """Get AI response from Gemini 2.5 Pro."""
    try:
        model = genai.GenerativeModel(settings.GEMINI_MODEL)
        
        context_str = f"""
User's Financial Context:
- Monthly spending: £{context.get('monthly_spending', 0):.2f}
- Monthly budget: £{context.get('monthly_budget', 0):.2f}
- Top spending categories: {json.dumps(context.get('top_categories', []))}
- Recent transactions: {json.dumps(context.get('recent_transactions', [])[:5])}
"""
        
        chat_history = []
        for msg in history:
            role = "user" if msg.get("role") == "user" else "model"
            chat_history.append({"role": role, "parts": [msg.get("message", "")]})
        
        full_prompt = f"{SYSTEM_PROMPT}\n\n{context_str}\n\nUser question: {message}"
        
        if chat_history:
            chat = model.start_chat(history=chat_history)
            response = chat.send_message(full_prompt)
        else:
            response = model.generate_content(full_prompt)
        
        return response.text
    except Exception as e:
        return f"I'm sorry, I'm having trouble processing your request right now. Please try again later. (Error: {str(e)[:100]})"
