import { useState, useRef, useEffect, useCallback } from 'react';
import { Chessboard } from 'react-chessboard';
import { Chess } from 'chess.js';
import './App.css';

const API_URL = 'http://127.0.0.1:8000';

function App() {
  const [game, setGame] = useState(new Chess());
  const [messages, setMessages] = useState([
    {
      role: 'tutor',
      text: "Hi there, little chess champion! 🌟 I'm your chess buddy! Ready to play? Make a move by dragging a piece, or ask me anything about chess! ♟️✨",
    },
  ]);
  const [inputText, setInputText] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isBackendReady, setIsBackendReady] = useState(false);
  const [moveHistory, setMoveHistory] = useState([]);
  const [difficulty, setDifficulty] = useState('easy');
  const [userColor, setUserColor] = useState('white');
  const [optionSquares, setOptionSquares] = useState({});
  const chatEndRef = useRef(null);

  // Check backend health on mount
  useEffect(() => {
    let active = true;
    const checkHealth = async () => {
      try {
        const res = await fetch(`${API_URL}/health`);
        if (res.ok) {
          const data = await res.json();
          if (data.status === 'healthy' && active) {
            setIsBackendReady(true);
          }
        }
      } catch (err) {
        // Backend not ready yet, retry in 2 seconds
        if (active) {
          setTimeout(checkHealth, 2000);
        }
      }
    };
    checkHealth();
    return () => { active = false; };
  }, []);

  const scrollToBottom = () => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const sendToBackend = useCallback(async (fen, message) => {
    setIsLoading(true);
    try {
      // Route the request to the FastAPI backend
      const res = await fetch(`${API_URL}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ fen, message, difficulty }),
      });
      if (!res.ok) throw new Error('Failed to get response');
      const data = await res.json();

      // Update the board if FEN changed
      if (data.fen && data.fen !== fen) {
        const newGame = new Chess(data.fen);
        setGame(newGame);
      }

      // Add computer move to history if present
      if (data.computer_move) {
        setMoveHistory((prev) => [...prev, data.computer_move]);
      }

      // Add tutor response to chat
      setMessages((prev) => [
        ...prev,
        { role: 'tutor', text: data.response },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: 'tutor',
          text: "Oops! I got a little dizzy! 🌀 Can you try again? 🙏",
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  }, [difficulty]);

  const onDrop = useCallback(
    (sourceSquare, targetSquare, piece) => {
      if (isLoading) return false;

      // Only allow dropping pieces of the user's selected color
      const allowedPrefix = userColor === 'white' ? 'w' : 'b';
      if (!piece.startsWith(allowedPrefix)) return false;

      const gameCopy = new Chess(game.fen());
      let move = null;

      try {
        move = gameCopy.move({
          from: sourceSquare,
          to: targetSquare,
          promotion: 'q',
        });
      } catch {
        return false;
      }

      if (move === null) return false;

      // Update local game state
      setGame(gameCopy);
      setMoveHistory((prev) => [...prev, move.san]);
      setOptionSquares({}); // Clear hover highlights on drop

      // Add move to chat
      setMessages((prev) => [
        ...prev,
        { role: 'child', text: `I moved ${move.san}! ♟️` },
      ]);

      // Send to backend
      sendToBackend(game.fen(), `I want to play ${move.san}`);

      return true;
    },
    [game, isLoading, sendToBackend, userColor]
  );

  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!inputText.trim() || isLoading) return;

    const message = inputText.trim();
    setInputText('');

    // Add child's message to chat
    setMessages((prev) => [...prev, { role: 'child', text: message }]);

    // Send to backend
    await sendToBackend(game.fen(), message);
  };

  const handleNewGame = async (selectedColor = userColor) => {
    const newGame = new Chess();
    setGame(newGame);
    setMoveHistory([]);
    setOptionSquares({});

    if (selectedColor === 'black') {
      setIsLoading(true);
      setMessages([
        {
          role: 'tutor',
          text: "Starting new game... I am playing White, so I am choosing my opening move! 🤖",
        },
      ]);
      try {
        const res = await fetch(`${API_URL}/chat`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            fen: newGame.fen(),
            message: "Start the game! Make your first move.",
            difficulty,
          }),
        });
        if (!res.ok) throw new Error('Failed to start game');
        const data = await res.json();
        if (data.fen) {
          const gameAfterWhite = new Chess(data.fen);
          setGame(gameAfterWhite);
        }
        if (data.computer_move) {
          setMoveHistory([data.computer_move]);
        }
        setMessages([
          {
            role: 'tutor',
            text: data.response,
          },
        ]);
      } catch (err) {
        setMessages([
          {
            role: 'tutor',
            text: "Oops, I got a little dizzy starting the game! 🌀 Can you try clicking 'New Game' again? 🙏",
          },
        ]);
      } finally {
        setIsLoading(false);
      }
    } else {
      setMessages([
        {
          role: 'tutor',
          text: "New game! 🎉 Let's go, champion! You are White, so you move first. What's your first move? 🏁",
        },
      ]);
    }
  };

  const selectColorAndStart = (color) => {
    if (isLoading) return;
    setUserColor(color);
    handleNewGame(color);
  };

  const onMouseOverSquare = (square) => {
    if (isLoading || !isBackendReady) return;
    // Only show moves if it's the user's turn
    if (game.turn() !== userColor[0]) return;

    // Get the piece on the hovered square
    const piece = game.get(square);
    if (!piece || piece.color !== userColor[0]) return;

    const moves = game.moves({
      square: square,
      verbose: true,
    });
    if (moves.length === 0) return;

    const newSquareStyles = {};
    // Highlight the hovered square
    newSquareStyles[square] = {
      backgroundColor: 'rgba(255, 215, 0, 0.35)',
    };

    moves.forEach((move) => {
      newSquareStyles[move.to] = {
        background: move.captured
          ? 'rgba(255, 75, 75, 0.4)'
          : 'radial-gradient(circle, rgba(0, 184, 148, 0.6) 24%, transparent 28%)',
        borderRadius: '50%',
      };
    });
    setOptionSquares(newSquareStyles);
  };

  const onMouseOutSquare = () => {
    setOptionSquares({});
  };

  const onPieceDragBegin = (piece, sourceSquare) => {
    if (isLoading || !isBackendReady) return;
    if (game.turn() !== userColor[0]) return;

    const allowedPrefix = userColor === 'white' ? 'w' : 'b';
    if (!piece.startsWith(allowedPrefix)) return;

    const moves = game.moves({
      square: sourceSquare,
      verbose: true,
    });
    if (moves.length === 0) return;

    const newSquareStyles = {};
    newSquareStyles[sourceSquare] = {
      backgroundColor: 'rgba(255, 215, 0, 0.35)',
    };

    moves.forEach((move) => {
      newSquareStyles[move.to] = {
        background: move.captured
          ? 'rgba(255, 75, 75, 0.4)'
          : 'radial-gradient(circle, rgba(0, 184, 148, 0.6) 24%, transparent 28%)',
        borderRadius: '50%',
      };
    });
    setOptionSquares(newSquareStyles);
  };

  const onPieceDragEnd = () => {
    setOptionSquares({});
  };

  const getStatusText = () => {
    if (!isBackendReady) return '⏳ Connecting to Chess Buddy...';
    if (game.isCheckmate()) return '🏆 Checkmate! Game Over!';
    if (game.isDraw()) return "🤝 It's a Draw!";
    if (game.isStalemate()) return '😮 Stalemate!';
    if (game.isCheck()) return '⚡ Check!';
    return game.turn() === 'w' ? "⬜ White's Turn" : "⬛ Black's Turn";
  };

  return (
    <div className="app">
      <header className="app-header">
        <h1>♟️ Chess Buddy 🌟</h1>
        <p className="subtitle">Your Magical Chess Adventure!</p>
      </header>

      <div className="main-container">
        {/* Left: Chessboard */}
        <div className="board-section">
          <div className="status-bar">
            <span className="status-text">{getStatusText()}</span>
            <div className="status-controls">
              <div className="color-selector">
                <button
                  className={`color-btn ${userColor === 'white' ? 'active' : ''}`}
                  onClick={() => selectColorAndStart('white')}
                  disabled={isLoading || !isBackendReady}
                  title="Play as White"
                >
                  ⬜ White
                </button>
                <button
                  className={`color-btn ${userColor === 'black' ? 'active' : ''}`}
                  onClick={() => selectColorAndStart('black')}
                  disabled={isLoading || !isBackendReady}
                  title="Play as Black"
                >
                  ⬛ Black
                </button>
              </div>
              <select
                value={difficulty}
                onChange={(e) => setDifficulty(e.target.value)}
                className="difficulty-select"
                disabled={isLoading || !isBackendReady}
              >
                <option value="silly">Silly 🐴</option>
                <option value="easy">Easy 🏰</option>
                <option value="medium">Medium 🧠</option>
              </select>
              <button className="new-game-btn" onClick={() => handleNewGame()}>
                🔄 New Game
              </button>
            </div>
          </div>

          <div className="board-wrapper">
            <Chessboard
              id="chess-board"
              position={game.fen()}
              onPieceDrop={onDrop}
              arePiecesDraggable={isBackendReady && !isLoading}
              boardOrientation={userColor}
              customSquareStyles={optionSquares}
              onMouseOverSquare={onMouseOverSquare}
              onMouseOutSquare={onMouseOutSquare}
              onPieceDragBegin={onPieceDragBegin}
              onPieceDragEnd={onPieceDragEnd}
              boardWidth={480}
              customBoardStyle={{
                borderRadius: '12px',
                boxShadow: '0 8px 32px rgba(0, 0, 0, 0.3)',
              }}
              customDarkSquareStyle={{ backgroundColor: '#7B61FF' }}
              customLightSquareStyle={{ backgroundColor: '#E8E0FF' }}
              animationDuration={300}
            />
          </div>

          {moveHistory.length > 0 && (
            <div className="move-history">
              <span className="move-history-label">📜 Moves: </span>
              {moveHistory.map((move, i) => (
                <span key={i} className="move-badge">
                  {i + 1}. {move}
                </span>
              ))}
            </div>
          )}
        </div>

        {/* Right: Chat Panel */}
        <div className="chat-section">
          <div className="chat-header">
            <span className="chat-title">💬 Chat with Chess Buddy</span>
          </div>

          <div className="chat-messages">
            {messages.map((msg, i) => (
              <div
                key={i}
                className={`message ${msg.role === 'tutor' ? 'tutor-msg' : 'child-msg'}`}
              >
                <div className="message-avatar">
                  {msg.role === 'tutor' ? '🤖' : '👧'}
                </div>
                <div className="message-bubble">
                  <p>{msg.text}</p>
                </div>
              </div>
            ))}
            {isLoading && (
              <div className="message tutor-msg">
                <div className="message-avatar">🤖</div>
                <div className="message-bubble loading">
                  <div className="typing-dots">
                    <span></span><span></span><span></span>
                  </div>
                </div>
              </div>
            )}
            <div ref={chatEndRef} />
          </div>

          <form className="chat-input-form" onSubmit={handleSendMessage}>
            <input
              type="text"
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              placeholder={isBackendReady ? "Ask me anything about chess! 🎯" : "Connecting to server..."}
              className="chat-input"
              disabled={isLoading || !isBackendReady}
            />
            <button
              type="submit"
              className="send-btn"
              disabled={isLoading || !isBackendReady || !inputText.trim()}
            >
              🚀
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}

export default App;
