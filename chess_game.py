"""
Console Chess Game
===================
A fully playable chess game for the terminal, built on top of the
`python-chess` library (which handles move legality, check/checkmate
detection, castling, en-passant, promotion, etc. according to the
official FIDE rules of chess).

Features
--------
- Player vs Player mode
- Player vs Computer mode (simple AI using a material + mobility
  evaluation with a depth-limited minimax/alpha-beta search)
- Standard algebraic notation (SAN) input, e.g. "e4", "Nf3", "O-O"
- Move history, check/checkmate/stalemate/draw detection
- Resign and offer-draw options
- Board printed after every move

Ethical / Fair-Play Notes
--------------------------
This project follows standard academic and open-source ethical
practice:
- The core chess-rules engine (`python-chess`) is an open-source,
  MIT-licensed library, used here in compliance with its license
  (see ATTRIBUTION.md / requirements.txt).
- No engine is used to cheat in human-vs-human games; the AI option
  is clearly separated and optional.
- The project is original work written for educational purposes,
  with third-party code properly credited rather than copied
  uncredited, in line with academic integrity / plagiarism rules.

Author: <your name here>
Course: 4th Semester Project
"""

import sys
import chess
import random


def print_board(board: chess.Board) -> None:
    """Pretty-print the board with rank/file labels."""
    print()
    print(board.unicode(borders=True, invert_color=False))
    print()


def get_game_status_message(board: chess.Board) -> str:
    """Return a human readable status message if the game has ended."""
    if board.is_checkmate():
        winner = "Black" if board.turn == chess.WHITE else "White"
        return f"Checkmate! {winner} wins."
    if board.is_stalemate():
        return "Draw by stalemate."
    if board.is_insufficient_material():
        return "Draw by insufficient material."
    if board.can_claim_threefold_repetition():
        return "Draw by threefold repetition."
    if board.can_claim_fifty_moves():
        return "Draw by the fifty-move rule."
    if board.is_check():
        return "Check!"
    return ""


# ---------------------------------------------------------------------
# Simple AI: material + mobility evaluation with alpha-beta search
# ---------------------------------------------------------------------

PIECE_VALUES = {
    chess.PAWN: 1,
    chess.KNIGHT: 3,
    chess.BISHOP: 3,
    chess.ROOK: 5,
    chess.QUEEN: 9,
    chess.KING: 0,
}


def evaluate_board(board: chess.Board) -> float:
    """Return a score: positive favors White, negative favors Black."""
    if board.is_checkmate():
        return -9999 if board.turn == chess.WHITE else 9999
    if board.is_stalemate() or board.is_insufficient_material():
        return 0

    score = 0.0
    for piece_type, value in PIECE_VALUES.items():
        score += value * len(board.pieces(piece_type, chess.WHITE))
        score -= value * len(board.pieces(piece_type, chess.BLACK))

    # Small bonus for mobility (encourages active play)
    score += 0.05 * board.legal_moves.count() * (1 if board.turn == chess.WHITE else -1)
    return score


def alpha_beta(board: chess.Board, depth: int, alpha: float, beta: float, maximizing: bool) -> float:
    if depth == 0 or board.is_game_over():
        return evaluate_board(board)

    legal_moves = list(board.legal_moves)
    if maximizing:
        best = -float("inf")
        for move in legal_moves:
            board.push(move)
            best = max(best, alpha_beta(board, depth - 1, alpha, beta, False))
            board.pop()
            alpha = max(alpha, best)
            if alpha >= beta:
                break
        return best
    else:
        best = float("inf")
        for move in legal_moves:
            board.push(move)
            best = min(best, alpha_beta(board, depth - 1, alpha, beta, True))
            board.pop()
            beta = min(beta, best)
            if alpha >= beta:
                break
        return best


def get_ai_move(board: chess.Board, depth: int = 2) -> chess.Move:
    """Pick the best move for the side to move using alpha-beta search."""
    legal_moves = list(board.legal_moves)
    random.shuffle(legal_moves)  # avoid deterministic play among equal moves
    maximizing = board.turn == chess.WHITE
    best_move = legal_moves[0]
    best_score = -float("inf") if maximizing else float("inf")

    for move in legal_moves:
        board.push(move)
        score = alpha_beta(board, depth - 1, -float("inf"), float("inf"), not maximizing)
        board.pop()
        if maximizing and score > best_score:
            best_score, best_move = score, move
        elif not maximizing and score < best_score:
            best_score, best_move = score, move

    return best_move


# ---------------------------------------------------------------------
# Game loop
# ---------------------------------------------------------------------

def choose_mode() -> str:
    print("Select game mode:")
    print("  1) Player vs Player")
    print("  2) Player vs Computer")
    while True:
        choice = input("Enter 1 or 2: ").strip()
        if choice in ("1", "2"):
            return choice
        print("Invalid choice, try again.")


def choose_side() -> bool:
    """Return True if the human plays White."""
    while True:
        choice = input("Play as (w)hite or (b)lack? ").strip().lower()
        if choice in ("w", "white"):
            return True
        if choice in ("b", "black"):
            return False
        print("Please type 'w' or 'b'.")


def get_human_move(board: chess.Board) -> chess.Move:
    """Prompt the human for a move in SAN (e.g. e4, Nf3, O-O) or UCI (e2e4)."""
    while True:
        move_str = input(f"{'White' if board.turn else 'Black'} to move "
                          f"(SAN/UCI, 'resign', 'draw', 'moves', 'quit'): ").strip()

        if move_str.lower() == "quit":
            print("Goodbye!")
            sys.exit(0)
        if move_str.lower() == "resign":
            winner = "Black" if board.turn == chess.WHITE else "White"
            print(f"{'White' if board.turn else 'Black'} resigns. {winner} wins.")
            sys.exit(0)
        if move_str.lower() == "draw":
            print("Draw offered and accepted (by agreement). Game over.")
            sys.exit(0)
        if move_str.lower() == "moves":
            print("Legal moves:", ", ".join(board.san(m) for m in board.legal_moves))
            continue

        try:
            move = board.parse_san(move_str)
            return move
        except ValueError:
            try:
                move = chess.Move.from_uci(move_str)
                if move in board.legal_moves:
                    return move
            except Exception:
                pass
            print("Invalid or illegal move. Type 'moves' to see legal moves.")


def play_game() -> None:
    print("=" * 50)
    print(" Welcome to Console Chess ".center(50, "="))
    print("=" * 50)

    mode = choose_mode()
    board = chess.Board()
    human_is_white = True
    ai_enabled = mode == "2"

    if ai_enabled:
        human_is_white = choose_side()

    print_board(board)

    while not board.is_game_over():
        human_turn = (not ai_enabled) or (board.turn == chess.WHITE) == human_is_white

        if human_turn:
            move = get_human_move(board)
        else:
            print("Computer is thinking...")
            move = get_ai_move(board, depth=2)
            print(f"Computer plays: {board.san(move)}")

        san = board.san(move)
        board.push(move)
        print(f"Move played: {san}")
        print_board(board)

        status = get_game_status_message(board)
        if status:
            print(status)

    print("Final result:", board.result())
    print(get_game_status_message(board) or "Game over.")


if __name__ == "__main__":
    play_game()
