# Chess Tutor POC

A gamified chess tutor designed for young children, powered by Google ADK 2.0 and Gemini. 

This project consists of:
- A Python FastAPI backend using an optimized local validation system and a Google ADK 2.0 Gemini agent (`tutor_agent`).
- A React frontend using `react-chessboard` for a fun, interactive experience with hover move guidelines.

## Prerequisites

- Node.js and npm installed
- Python 3.11+ and `uv` installed
- Google Cloud credentials set up (`gcloud auth application-default login`) OR a `GEMINI_API_KEY` set in a `.env` file (optional: only required for natural language chat questions; standard chess play is 100% local and free).

## How to Run

You need to run both the backend server and the frontend development server concurrently.

### 1. Start the Backend (FastAPI + ADK 2.0)

Open a terminal in the `chess-tutor-poc` root directory and run:

```bash
uv run python app/fast_api_app.py
```

This will start the API server on `http://localhost:8000`. 
- The `/chat` endpoint accepts chess moves and natural language questions.
- Health check is available at `http://localhost:8000/health`.

### 2. Start the Frontend (React + Vite)

Open a **second** terminal, navigate to the `frontend` directory, and start the development server:

```bash
cd frontend
npm run dev
```

This will start the frontend on `http://127.0.0.1:5173`. Open that URL in your browser to start playing!

---

## Architecture Diagram

The diagram below showcases the components and interactions between the frontend, backend, local validation engine, and the Gemini LLM:

```mermaid
graph TD
    %% Frontend Components
    subgraph Frontend [React Frontend - Port 5173]
        UI[App.jsx UI Layout]
        Board[react-chessboard Component]
        State[chess.js Engine State]
        ChromeAI[window.ai / Gemini Nano Fallback]
    end

    %% Backend Components
    subgraph Backend [FastAPI Backend - Port 8000]
        API[fast_api_app.py Controller]
        ChessTools[app/chess_tools.py Local Chess Rules]
        ADK[app/agent.py Google ADK 2.0]
    end

    %% External Services
    subgraph LLM_Cloud [Google GenAI Cloud]
        Gemini[Gemini API]
    end

    %% Interactions
    UI -->|Renders FEN| Board
    Board -->|Mouse Over / Drag Piece| State
    State -->|Highlight Legal Moves| Board
    
    %% Startup Check
    UI -->|Poll readiness check| API
    
    %% Input Routing
    UI -->|A. Drag & Drop Move| API
    UI -->|B. Chat Question| ChromeAI
    
    %% Local Interception
    API -->|1. Validate Move & Compute Opponent Move| ChessTools
    
    %% Fallback/Chat Routing
    API -->|2. Natural Language Fallback| ADK
    ADK -->|Query Gemini| Gemini
    
    %% Responses
    ChromeAI -.->|1a. Render Local Response| UI
    API -.->|2a. Return Updated FEN + Tutor Text| UI
```

