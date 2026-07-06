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

import chess


def get_board_state(fen: str) -> dict:
    """Get a human-readable representation of the current board state.

    Args:
        fen: The FEN string representing the current board position.

    Returns:
        A dict with board_ascii, legal_moves, turn, is_check, is_checkmate,
        is_stalemate, is_game_over, and fullmove_number.
    """
    try:
        board = chess.Board(fen)
    except ValueError as e:
        return {"error": f"Invalid FEN: {e}", "is_game_over": True}

    legal_moves = [board.san(m) for m in board.legal_moves]
    return {
        "fen": fen,
        "board_ascii": str(board),
        "legal_moves": legal_moves,
        "turn": "white" if board.turn == chess.WHITE else "black",
        "is_check": board.is_check(),
        "is_checkmate": board.is_checkmate(),
        "is_stalemate": board.is_stalemate(),
        "is_game_over": board.is_game_over(),
        "fullmove_number": board.fullmove_number,
    }


def validate_move(fen: str, move_san: str) -> dict:
    """Validate and apply a chess move in SAN notation.

    Args:
        fen: The FEN string of the current board position.
        move_san: The move in Standard Algebraic Notation (e.g., 'e4', 'Nf3').

    Returns:
        A dict with is_valid, new_fen, move_uci, and move_san if valid,
        or is_valid=False with error and legal_moves if invalid.
    """
    try:
        board = chess.Board(fen)
    except ValueError as e:
        return {"is_valid": False, "error": f"Invalid FEN: {e}"}

    try:
        move = board.parse_san(move_san)
        is_capture = board.is_capture(move)
        board.push(move)
        return {
            "is_valid": True,
            "new_fen": board.fen(),
            "move_uci": move.uci(),
            "move_san": move_san,
            "is_capture": is_capture,
            "is_check": board.is_check(),
            "is_checkmate": board.is_checkmate(),
        }
    except (
        chess.InvalidMoveError,
        chess.IllegalMoveError,
        chess.AmbiguousMoveError,
    ) as e:
        return {
            "is_valid": False,
            "error": str(e),
            "legal_moves": [board.san(m) for m in board.legal_moves],
        }


def get_engine_eval(fen: str) -> dict:
    """Get a simple evaluation of the current board position.

    Uses material counting (no external engine binary needed).

    Args:
        fen: The FEN string of the current board position.

    Returns:
        A dict with white_material, black_material, material_balance,
        assessment, and game status flags.
    """
    board = chess.Board(fen)
    piece_values = {
        chess.PAWN: 1,
        chess.KNIGHT: 3,
        chess.BISHOP: 3,
        chess.ROOK: 5,
        chess.QUEEN: 9,
        chess.KING: 0,
    }
    white_material = sum(
        piece_values.get(p.piece_type, 0)
        for p in board.piece_map().values()
        if p.color == chess.WHITE
    )
    black_material = sum(
        piece_values.get(p.piece_type, 0)
        for p in board.piece_map().values()
        if p.color == chess.BLACK
    )
    balance = white_material - black_material
    if balance > 0:
        assessment = f"White is ahead by {balance} points"
    elif balance < 0:
        assessment = f"Black is ahead by {abs(balance)} points"
    else:
        assessment = "The position is materially equal"
    return {
        "white_material": white_material,
        "black_material": black_material,
        "material_balance": balance,
        "assessment": assessment,
        "is_check": board.is_check(),
        "is_checkmate": board.is_checkmate(),
        "is_stalemate": board.is_stalemate(),
    }


def get_computer_move(fen: str, difficulty: str) -> dict:
    """Calculate the computer's response move based on difficulty.

    Args:
        fen: The FEN string of the current board position.
        difficulty: The difficulty level ("silly", "easy", "medium").

    Returns:
        A dict with new_fen, move_san, and is_valid.
    """
    import random

    try:
        board = chess.Board(fen)
    except ValueError as e:
        return {
            "new_fen": fen,
            "move_san": "",
            "is_valid": False,
            "error": f"Invalid FEN: {e}",
        }

    if board.is_game_over():
        return {"new_fen": fen, "move_san": "", "is_valid": False}

    legal_moves = list(board.legal_moves)
    if not legal_moves:
        return {"new_fen": fen, "move_san": "", "is_valid": False}

    selected_move = None

    if difficulty == "silly":
        selected_move = random.choice(legal_moves)
    elif difficulty == "easy":
        # Greedy: prefer captures, then checks, otherwise random
        captures = [m for m in legal_moves if board.is_capture(m)]
        if captures:
            selected_move = random.choice(captures)
        else:
            checks = []
            for m in legal_moves:
                board.push(m)
                if board.is_check():
                    checks.append(m)
                board.pop()
            if checks:
                selected_move = random.choice(checks)
            else:
                selected_move = random.choice(legal_moves)
    else:  # "medium"
        piece_values = {
            chess.PAWN: 1,
            chess.KNIGHT: 3,
            chess.BISHOP: 3,
            chess.ROOK: 5,
            chess.QUEEN: 9,
            chess.KING: 1000,
        }

        def eval_board(b):
            val = 0
            for sq in chess.SQUARES:
                p = b.piece_at(sq)
                if p:
                    mult = 1 if p.color == board.turn else -1
                    val += piece_values.get(p.piece_type, 0) * mult
            return val

        best_score = -99999
        best_moves = []
        for m in legal_moves:
            board.push(m)
            score = -eval_board(board)
            board.pop()
            if score > best_score:
                best_score = score
                best_moves = [m]
            elif score == best_score:
                best_moves.append(m)
        selected_move = random.choice(best_moves)

    move_san = board.san(selected_move)
    board.push(selected_move)
    return {
        "new_fen": board.fen(),
        "move_san": move_san,
        "is_valid": True,
    }
