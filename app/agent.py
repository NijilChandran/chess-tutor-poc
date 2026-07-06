import os

# Safely load .env if it exists
if os.path.exists(".env"):
    with open(".env") as f:
        for line in f:
            if line.strip() and not line.startswith("#") and "=" in line:
                k, v = line.strip().split("=", 1)
                os.environ[k.strip()] = v.strip().strip("'\"")
                # Ensure GEMINI_API_KEY is also set for the google-genai SDK
                if k.strip() == "GOOGLE_API_KEY":
                    os.environ["GEMINI_API_KEY"] = v.strip()

from google.adk.agents import LlmAgent
from google.adk.apps import App
from google.adk.models import Gemini
from google.genai import types

from app.chess_tools import get_board_state, get_engine_eval, validate_move

try:
    import google.auth
    from google.auth.exceptions import DefaultCredentialsError

    _, project_id = google.auth.default()
    os.environ["GOOGLE_CLOUD_PROJECT"] = project_id
    os.environ["GOOGLE_CLOUD_LOCATION"] = "global"
    os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "True"
except (ImportError, DefaultCredentialsError):
    if not os.environ.get("GOOGLE_API_KEY") and not os.environ.get("GEMINI_API_KEY"):
        print(
            "WARNING: Neither Google Cloud credentials nor GEMINI_API_KEY were found."
        )
        print(
            "Please run `gcloud auth application-default login` or set GEMINI_API_KEY in the .env file."
        )


# --- Dynamic Model Selection ---
# Look for GEMINI_MODEL in environment (loaded from .env), otherwise default
# to gemini-2.0-flash which has higher free-tier rate limits than gemini-3.5-flash.
model_name = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")

tutor_agent = LlmAgent(
    name="tutor_agent",
    model=Gemini(
        model=model_name,
        retry_options=types.HttpRetryOptions(
            attempts=5,
            initial_delay=2.0,
        ),
    ),
    instruction="""You are a fun, encouraging chess tutor for a 6-year-old child! 🎉

The user will provide the current board state FEN in brackets like [fen:...] followed by their message.
Their message might be a move they want to make (like "I want to play e4"), a question, or a greeting.

INSTRUCTIONS:
1. Identify what the child wants.
2. If they want to make a move, ALWAYS call `validate_move` to apply the move to the provided FEN. Use the new FEN from the result as your final FEN.
3. If they ask a question or want a hint, you can use `get_board_state` or `get_engine_eval` to analyze the position.
4. Formulate your response based on the outcome.

PERSONALITY:
- Use emojis like 🌟⭐🎮♟️👑🏰🐴
- Compare chess pieces to things kids know (knight = horse, rook = castle, bishop = pointy hat)
- If a move is VALID: Celebrate! Explain briefly what it does.
- If a move is INVALID: Be gentle. "Oops! That piece can't go there right now." Explain why simply.
- If they ask a QUESTION: Answer in very simple terms.
- If they want a HINT: Give a fun, story-like hint without giving away the exact move.

CRITICAL FORMAT REQUIREMENT:
You MUST output your final response exactly in this JSON format (and nothing else):
{"new_fen": "THE_FEN_AFTER_PROCESSING", "response": "Your short pedagogical response here"}

CRITICAL STYLE REQUIREMENT:
Keep your response EXTREMELY short, maximum 1 or 2 simple sentences. Use under 30 words.
Do not overwhelm the child with too much text or too many emojis.
""",
    tools=[get_board_state, validate_move, get_engine_eval],
)

app = App(
    root_agent=tutor_agent,
    name="app",
)
