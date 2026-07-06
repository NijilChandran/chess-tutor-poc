# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import uuid

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from google.adk.runners import InMemoryRunner
from google.genai import types
from pydantic import BaseModel

from app.agent import app as adk_app


class ChatRequest(BaseModel):
    """Request body for the /chat endpoint."""

    fen: str
    message: str
    difficulty: str = "easy"


class ChatResponse(BaseModel):
    """Response body for the /chat endpoint."""

    fen: str
    response: str
    computer_move: str | None = None


# Create the FastAPI application
fast_api_app = FastAPI(
    title="Chess Tutor POC",
    description="A gamified chess tutor API for young children, powered by ADK 2.0",
    version="0.1.0",
)

# CORS middleware for React frontend
fast_api_app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create the ADK runner
runner = InMemoryRunner(app=adk_app)


@fast_api_app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    """Process a chess tutor chat message.

    Accepts a FEN string (board state) and the child's natural language input,
    routes it through the ADK workflow graph, and returns a validated FEN
    string and a child-friendly pedagogical response.

    Args:
        request: ChatRequest with fen and message fields.

    Returns:
        ChatResponse with updated fen and tutor response.
    """
    import re

    from app.chess_tools import get_computer_move, validate_move

    # 0. Check if this is a request for the computer to make the first move as White
    if request.message.strip() == "Start the game! Make your first move.":
        comp_result = get_computer_move(request.fen, request.difficulty)
        if comp_result.get("is_valid"):
            new_fen = comp_result["new_fen"]
            comp_move_san = comp_result["move_san"]

            comp_desc = ""
            if comp_move_san.startswith("N"):
                comp_desc = f"I jumped my bouncy horse 🐴 to {comp_move_san}! 🐴"
            else:
                comp_desc = f"I pushed my pawn ♟️ to {comp_move_san}! ♟️"

            response = f"I am White, so I played first!\n\n🤖 My opening move: {comp_desc}\n\nYour turn! 🌟"
            return ChatResponse(
                fen=new_fen, response=response, computer_move=comp_move_san
            )

    # 1. Check if this is a drag-and-drop move from the board
    move_match = re.match(r"^I want to play (.+)$", request.message.strip())
    if move_match:
        move_san = move_match.group(1)
        # Validate locally using python-chess (no LLM calls)
        result = validate_move(request.fen, move_san)

        if result.get("is_valid"):
            new_fen = result["new_fen"]
            # Generate a fun template-based child response
            response = ""
            if "#" in move_san:
                response = "🏆 CHECKMATE! You won the game, little champion! 🎉 That was magical! 👑"
            elif "+" in move_san:
                response = "Whoa! You put the King in CHECK! ♚⚡ You are so smart! ⭐"
            elif "x" in move_san:
                response = (
                    "Oh wow! You captured their piece! 🏆 You're doing awesome! 🌟"
                )
            elif move_san.startswith("N"):
                response = (
                    f"Wheee! Your bouncy horse 🐴 jumped to {move_san}! Great job! 🌟"
                )
            elif move_san.startswith("B"):
                response = f"Your pointy-hat bishop 🧙‍♂️ slid diagonally to {move_san}! Beautiful! 🪄"
            elif move_san.startswith("R"):
                response = (
                    f"Your mighty castle 🏰 marched straight to {move_san}! Awesome! 🏰"
                )
            elif move_san.startswith("Q"):
                response = (
                    f"The powerful Queen 👑 marched to {move_san}! Go Queen! 👑✨"
                )
            elif move_san.startswith("K"):
                response = (
                    f"The King 👑 took a careful step to {move_san}! Safe and sound! 🛡️"
                )
            else:
                response = f"Awesome! Your pawn ♟️ marched forward to {move_san}! Keep it up! 🚀"

            # Check if game is over after user's move
            import chess

            board_after_user = chess.Board(new_fen)
            comp_move_san = None
            if not board_after_user.is_game_over():
                # Run the computer's move immediately
                comp_result = get_computer_move(new_fen, request.difficulty)
                if comp_result.get("is_valid"):
                    new_fen = comp_result["new_fen"]
                    comp_move_san = comp_result["move_san"]

                    # Generate a child-friendly response for the computer's move
                    comp_desc = ""
                    if "#" in comp_move_san:
                        comp_desc = (
                            "And checkmate! 🏆 Game over! What a fantastic game! 🎉"
                        )
                    elif "+" in comp_move_san:
                        comp_desc = f"Watch out! I put your King in check! ⚡ I played {comp_move_san}! 👑"
                    elif "x" in comp_move_san:
                        comp_desc = (
                            f"Yum! 🏆 I captured your piece at {comp_move_san}! 😋"
                        )
                    elif comp_move_san.startswith("N"):
                        comp_desc = f"I jumped my bouncy horse 🐴 to {comp_move_san}! Bouncy bounce! 🐴"
                    elif comp_move_san.startswith("B"):
                        comp_desc = (
                            f"I slid my pointy-hat bishop 🧙‍♂️ to {comp_move_san}! 🪄"
                        )
                    elif comp_move_san.startswith("R"):
                        comp_desc = (
                            f"My castle 🏰 rolled straight to {comp_move_san}! 🏰"
                        )
                    elif comp_move_san.startswith("Q"):
                        comp_desc = f"My powerful Queen 👑 marched to {comp_move_san}! Look out! 👑✨"
                    elif comp_move_san.startswith("K"):
                        comp_desc = f"My King 👑 took a safe step to {comp_move_san}! 🛡️"
                    else:
                        comp_desc = f"I pushed my pawn ♟️ to {comp_move_san}! ♟️"

                    response = f"{response}\n\n🤖 My turn! {comp_desc}"
            else:
                if board_after_user.is_checkmate():
                    response = f"{response}\n\n🏆 CHECKMATE! You won the game, little champion! 🎉"
                elif board_after_user.is_stalemate():
                    response = (
                        f"{response}\n\n🤝 It's a draw! Stalemate! Great game! 🌟"
                    )
                else:
                    response = f"{response}\n\n🤝 It's a draw! Great game! 🌟"

            return ChatResponse(
                fen=new_fen, response=response, computer_move=comp_move_san
            )
        else:
            # Move was invalid (fallback fallback)
            return ChatResponse(
                fen=request.fen,
                response="Oops! That piece can't go there right now. 🤔 Let's try another move!",
            )

    # 2. If it's a natural language question, fall back to the Gemini LLM
    formatted_input = f"[fen:{request.fen}] {request.message}"

    user_id = f"user_{uuid.uuid4().hex[:8]}"
    session = await runner.session_service.create_session(
        app_name="app", user_id=user_id
    )

    final_response = ""
    final_fen = request.fen

    try:
        async for event in runner.run_async(
            user_id=user_id,
            session_id=session.id,
            new_message=types.Content(
                role="user",
                parts=[types.Part.from_text(text=formatted_input)],
            ),
        ):
            if event.message and event.message.content and event.message.content.parts:
                text = event.message.content.parts[0].text
                if text:
                    try:
                        import json

                        cleaned_text = (
                            text.replace("```json", "").replace("```", "").strip()
                        )
                        result = json.loads(cleaned_text)
                        final_response = result.get("response", "")
                        final_fen = result.get("new_fen", request.fen)
                    except Exception:
                        final_response = text
    except Exception as e:
        # Gracefully handle API Key errors, rate limits, 429s
        print(f"Backend LLM Error: {e}")
        final_response = (
            "My thinking brain is taking a quick nap! 😴 but I can still play! "
            "I'll be back to answer questions soon! ♟️"
        )

    if not final_response:
        final_response = (
            "Hmm, I got a little confused! 🤔 Can you try saying that again? "
            "You can tell me a move like 'e4' or ask me a question about chess! ♟️"
        )

    return ChatResponse(fen=final_fen, response=final_response)


@fast_api_app.get("/health")
async def health_check() -> dict:
    """Health check endpoint."""
    return {"status": "healthy", "service": "chess-tutor-poc"}


@fast_api_app.get("/test", response_class=HTMLResponse)
async def test_page() -> HTMLResponse:
    """Serve the window.ai diagnostics test page under localhost context."""
    import os

    # Go up to the root folder of the project to find the test html file
    file_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), "test_chrome_ai.html"
    )
    with open(file_path, encoding="utf-8") as f:
        html_content = f.read()
    return HTMLResponse(content=html_content)


# Main execution
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(fast_api_app, host="127.0.0.1", port=8000)
