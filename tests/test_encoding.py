import unittest
import numpy as np

from Model.Dataclasses import Action
from Model.GameModel import GameModel
from Persistence.Board import Board
from Persistence.Figure import Figure
from Persistence.Player import Player
from Persistence.Type import Type
from RL.Encoding import encode_state, encode_action


class TestEncoding(unittest.TestCase):
    def setUp(self):
        self.game = GameModel(Board(), {pid: Player(pid) for pid in range(1, 5)})

    def test_state_relative_channels(self):
        pieces = (
            (4, 4, Type.Pawn, 1),
            (5, 5, Type.Knight, 2),
            (6, 6, Type.Rook, 3),
            (7, 7, Type.Queen, 4),
        )
        for row, col, kind, pid in pieces:
            piece = Figure(row, col, kind, pid)
            piece.HasMoved = pid == 3
            self.game.add_figure(piece)
        self.game.players[4].IsDefeated = True

        expected = np.zeros((29, 14, 14), dtype=np.float32)
        expected[1, 5, 5] = 1      # Player 2: own knight
        expected[9, 6, 6] = 1      # Player 3: rook
        expected[16, 7, 7] = 1     # Player 4: queen
        expected[18, 4, 4] = 1     # Player 1: pawn
        expected[24, 6, 6] = 1     # HasMoved
        expected[[25, 26, 28]] = 1 # Active players

        state = encode_state(self.game, 2)
        self.assertEqual(state.dtype, np.float32)
        np.testing.assert_array_equal(state, expected)

    def test_action_features(self):
        self.game.add_figure(Figure(7, 7, Type.Pawn, 2))
        cases = (
            (Action(6, 6, 6, 7), 0, 0, 0),
            (Action(6, 6, 7, 7, promotion="Q"), 1, 0, 4),
            (Action(1, 6, 3, 6, special="double"), 0, 1, 0),
            (Action(0, 6, 0, 4, special="KingCastle"), 0, 2, 0),
            (Action(0, 6, 0, 8, special="QueenCastle"), 0, 3, 0),
            (Action(6, 5, 7, 6, special="en_passant", promotion="N"), 1, 4, 1),
            (Action(6, 6, 7, 6, promotion="B"), 0, 0, 2),
            (Action(6, 6, 7, 6, promotion="R"), 0, 0, 3),
        )
        for action, capture, special, promotion in cases:
            with self.subTest(action=action):
                expected = np.zeros(15, dtype=np.float32)
                expected[:4] = np.array([
                    action.from_row, action.from_col,
                    action.to_row, action.to_col,
                ]) / 13
                expected[4] = capture
                expected[5 + special] = 1
                expected[10 + promotion] = 1
                features = encode_action(self.game, action)
                self.assertEqual(features.dtype, np.float32)
                np.testing.assert_allclose(features, expected)


if __name__ == "__main__":
    unittest.main()
