import unittest

import chess

from endgame import FEN, MATE, evaluate, search, starting_board


class EndgameTests(unittest.TestCase):
    def test_initial_positions(self):
        for turn, count in ((chess.WHITE, 8), (chess.BLACK, 28)):
            board = starting_board(turn)
            self.assertTrue(board.is_valid())
            self.assertEqual(board.fen(), FEN if turn else FEN.replace(" w ", " b "))
            self.assertEqual(board.legal_moves.count(), count)

    def test_searches_agree_and_lines_are_legal(self):
        for turn in (chess.WHITE, chess.BLACK):
            board = starting_board(turn)
            original = board.fen()
            for depth in range(1, 5):
                with self.subTest(turn=turn, depth=depth):
                    plain = search(board, depth, pruning=False)
                    pruned = search(board, depth, pruning=True)
                    self.assertEqual(board.fen(), original)
                    self.assertEqual(board.move_stack, [])
                    self.assertEqual(plain.score, pruned.score)
                    self.assertEqual(plain.pv, pruned.pv)
                    self.assertEqual(len(plain.pv), depth)
                    if depth == 1:
                        self.assertEqual(plain.nodes, 1 + board.legal_moves.count())
                        self.assertEqual(pruned.nodes, plain.nodes)
                        self.assertEqual(board.san(plain.best_move), "Qxd5" if turn else "Qxf3+")
                    else:
                        self.assertLess(pruned.nodes, plain.nodes)

                    replay = board.copy()
                    for move in plain.pv:
                        self.assertIn(move, replay.legal_moves)
                        replay.push(move)
                    self.assertEqual(evaluate(replay), plain.score)

    def test_color_symmetry(self):
        board = starting_board(chess.WHITE)
        board.push_san("Qxd5")
        self.assertEqual(evaluate(board), -evaluate(board.mirror()))

    def test_checkmate_at_depth_limit(self):
        board = chess.Board("7k/8/5KQ1/8/8/8/8/8 w - - 0 1")
        for position, sign in ((board, 1), (board.mirror(), -1)):
            result = search(position, 1, pruning=True)
            self.assertEqual(result.score, sign * (MATE - 1))
            position.push(result.best_move)
            self.assertTrue(position.is_checkmate())

    def test_stalemate(self):
        board = chess.Board("7k/8/5KQ1/8/8/8/8/8 b - - 0 1")
        self.assertTrue(board.is_stalemate())
        result = search(board, 3, pruning=False)
        self.assertEqual((result.score, result.nodes, result.pv), (0, 1, ()))
        self.assertIsNone(result.best_move)


if __name__ == "__main__":
    unittest.main()
