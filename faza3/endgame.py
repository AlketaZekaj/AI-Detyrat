"""Compare plain MiniMax and Alpha-Beta pruning on a queen endgame."""

import argparse
from dataclasses import dataclass
from time import perf_counter

import chess


FEN = "8/5pk1/6p1/3q4/3P4/5Q2/5PK1/8 w - - 0 1"
MATE = 100_000
VALUE = {
    chess.PAWN: 100, chess.KNIGHT: 320, chess.BISHOP: 330,
    chess.ROOK: 500, chess.QUEEN: 900, chess.KING: 0,
}
CENTER = (chess.D4, chess.E4, chess.D5, chess.E5)
CENTER_BONUS = tuple(
    4 * (3 - min(chess.square_distance(square, target) for target in CENTER))
    for square in chess.SQUARES
)


def starting_board(turn):
    board = chess.Board(FEN)
    board.turn = turn
    return board


def evaluate(board):
    """Static score in centipawns for a non-terminal board, from White's view."""
    score = 0
    for square, piece in board.piece_map().items():
        color = piece.color
        points = VALUE[piece.piece_type]
        if piece.piece_type == chess.PAWN:
            rank = chess.square_rank(square)
            advances = rank - 1 if color == chess.WHITE else 6 - rank
            points += 10 * advances
        elif piece.piece_type == chess.KING and board.queens:
            # Nearby friendly pawns shelter the king while queens are in play.
            neighbors = chess.BB_KING_ATTACKS[square]
            shelter = neighbors & board.pawns & board.occupied_co[color]
            points += 12 * chess.popcount(shelter)
        else:
            # Reward central pieces, including active kings in pawn endings.
            points += CENTER_BONUS[square]
        score += points if color == chess.WHITE else -points

    for square in CENTER:
        if board.is_attacked_by(chess.WHITE, square):
            score += 5
        if board.is_attacked_by(chess.BLACK, square):
            score -= 5
    if board.is_check():
        score += -25 if board.turn == chess.WHITE else 25
    return score


@dataclass(frozen=True)
class Result:
    score: int
    pv: tuple[chess.Move, ...]
    nodes: int
    milliseconds: float

    @property
    def best_move(self):
        return self.pv[0] if self.pv else None


def search(board, depth, *, pruning):
    """Run the same MiniMax recurrence with or without Alpha-Beta cutoffs."""
    if depth < 0:
        raise ValueError("depth must be non-negative")
    nodes = 0

    def move_priority(move):
        captured = 0
        if board.is_capture(move):
            victim = board.piece_type_at(move.to_square) or chess.PAWN  # en passant
            captured = VALUE[victim]
        return captured, CENTER_BONUS[move.to_square]

    def minimax(remaining, alpha, beta):
        nonlocal nodes
        nodes += 1
        outcome = board.outcome()
        if outcome is not None:
            if outcome.winner is None:
                return 0, ()
            # Prefer earlier wins and delay forced losses.
            mate_score = MATE - (depth - remaining)
            return (mate_score if outcome.winner == chess.WHITE else -mate_score), ()
        if remaining == 0:
            return evaluate(board), ()

        maximizing = board.turn == chess.WHITE
        best = -float("inf") if maximizing else float("inf")
        line = ()
        # Try higher-value captures first, breaking ties by proximity to the center.
        for move in sorted(board.legal_moves, key=move_priority, reverse=True):
            board.push(move)
            try:
                score, continuation = minimax(remaining - 1, alpha, beta)
            finally:
                board.pop()

            if (maximizing and score > best) or (not maximizing and score < best):
                best = score
                line = (move,) + continuation

            if pruning:
                if maximizing:
                    alpha = max(alpha, best)
                else:
                    beta = min(beta, best)
                if alpha >= beta:
                    break
        return best, line

    start = perf_counter()
    score, pv = minimax(depth, -float("inf"), float("inf"))
    elapsed = (perf_counter() - start) * 1000
    return Result(score, pv, nodes, elapsed)


def compare(board, max_depth):
    """Print Markdown tables with timings, principal variations and savings."""
    side = "White" if board.turn == chess.WHITE else "Black"
    print(f"## {side} to move\n")
    print("| Depth | Algorithm | Nodes | Time (ms) | Best move | Score (cp) | Principal variation |")
    print("|---:|---|---:|---:|---|---:|---|")
    comparisons = []
    for depth in range(1, max_depth + 1):
        plain = search(board, depth, pruning=False)
        pruned = search(board, depth, pruning=True)
        if (plain.score, plain.pv) != (pruned.score, pruned.pv):
            raise AssertionError(f"Searches disagree for {side} at depth {depth}")
        for name, result in (("MiniMax", plain), ("Alpha-Beta", pruned)):
            move = board.san(result.best_move)
            line = board.variation_san(result.pv)
            print(f"| {depth} | {name} | {result.nodes:,} | {result.milliseconds:.3f} "
                  f"| {move} | {result.score:+} | {line} |")
        savings = 100 * (1 - pruned.nodes / plain.nodes)
        speedup = plain.milliseconds / pruned.milliseconds
        comparisons.append(f"| {depth} | {savings:.2f}% | {speedup:.2f}× |")

    print("\n| Depth | Nodes saved | Speedup |")
    print("|---:|---:|---:|")
    print("\n".join(comparisons))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-depth", type=int, default=4, help="maximum depth in plies (default 4)")
    parser.add_argument("--side", choices=("white", "black", "both"), default="both")
    args = parser.parse_args()
    if args.max_depth < 1:
        parser.error("--max-depth must be positive")
    for side, turn in (("white", chess.WHITE), ("black", chess.BLACK)):
        if args.side in (side, "both"):
            compare(starting_board(turn), args.max_depth)
            print()


if __name__ == "__main__":
    main()
