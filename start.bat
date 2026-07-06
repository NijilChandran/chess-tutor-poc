@echo off
:: Set your Gemini API Key here (or leave blank if using Google Cloud auth)


echo Starting Chess Tutor POC...

:: Start the FastAPI Backend in a new window
echo Starting the Backend...
start "Chess Tutor Backend" cmd /k "uv run python app/fast_api_app.py"

:: Start the Vite React Frontend in a new window
echo Starting the Frontend...
start "Chess Tutor Frontend" cmd /k "cd frontend && npm run dev"

echo Both servers are starting up!
echo The frontend should automatically open in your default browser at http://localhost:5173 once ready.
echo Close the newly opened terminal windows to stop the servers.
pause
