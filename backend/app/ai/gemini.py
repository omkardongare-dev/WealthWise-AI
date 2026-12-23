from app.core.config import settings

async def ask_gemini(message: str, context: str = "") -> str:
    if not settings.gemini_api_key:
        return ("Gemini is not configured yet. Add GEMINI_API_KEY to backend/.env and restart the API. "
                "Meanwhile, I can still help with the dashboard's built-in financial analytics.")
    try:
        from google import genai
        client = genai.Client(api_key=settings.gemini_api_key)
        prompt = (
            "You are WealthWise AI, an educational personal-finance assistant. "
            "Be clear, cautious, and do not guarantee returns or claim to detect confirmed fraud. "
            "Do not ask for passwords, bank credentials, card numbers, or OTPs. "
            "Provide educational information, not regulated financial advice.\n"
            f"User financial context (only data supplied by this app): {context}\n"
            f"User question: {message}"
        )
        response = client.models.generate_content(model=settings.gemini_model, contents=prompt)
        return response.text or "I couldn't generate a response. Please try again."
    except Exception:
        return "The AI service is temporarily unavailable. Check your Gemini API key, model access and quota."
