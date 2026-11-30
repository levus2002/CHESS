import unittest
from unittest.mock import patch
import numpy as np

from Model.Dataclasses import Action
from Model.GameModel import GameModel
from Persistence.Figure import Figure
from Persistence.Type import Type
from RL.MatchRunner import MatchRunner
from RL.Rewards import Rewards


class ScriptedProvider:
    def __init__(self, *actions):
        self.actions = iter(actions)

    def get_action(self, game):
        return next(self.actions)


class TestMatchRunner(unittest.TestCase):
    def test_transitions_between_own_turns_and_draw(self):
        providers = {
            1: ScriptedProvider(Action(1, 6, 2, 6), Action(2, 6, 3, 6)),
            2: ScriptedProvider(Action(6, 12, 6, 11), Action(6, 11, 6, 10)),
            3: ScriptedProvider(Action(12, 6, 11, 6), Action(11, 6, 10, 6)),
            4: ScriptedProvider(Action(6, 1, 6, 2), Action(6, 2, 6, 3)),
        }
        result = MatchRunner(providers, learning_players={1}, max_turns=2).play_game()

        self.assertEqual(set(result.experiences), {1})
        self.assertIsNone(result.winner_id)
        self.assertEqual(result.survivors, frozenset(range(1, 5)))
        self.assertEqual(len(result.actions), 8)
        self.assertEqual(len(result.experiences[1]), 2)
        first, last = result.experiences[1]
        self.assertFalse(first.done)
        self.assertEqual(first.reward, 0.0)
        assert first.next_state is not None
        np.testing.assert_array_equal(first.next_state, last.state)
        self.assertTrue(any(np.array_equal(a, last.action) for a in first.next_actions))
        # The next state must include all four players' preceding moves.
        for channel, row, col in ((0, 2, 6), (6, 6, 11), (12, 11, 6), (18, 6, 2)):
            self.assertEqual(first.next_state[channel, row, col], 1.0)
        self.assertTrue(last.done)
        self.assertIsNone(last.next_state)
        self.assertEqual(last.next_actions, [])
        self.assertAlmostEqual(last.reward, Rewards.DRAW_REWARD_POOL / 4)

    def test_reward_accumulation_and_elimination(self):
        def setup_position(game):
            for row, col, kind, pid in (
                (5, 5, Type.Rook, 1), (8, 8, Type.Pawn, 1),
                (8, 10, Type.King, 1), (5, 7, Type.Pawn, 2),
                (8, 5, Type.Rook, 2), (10, 9, Type.King, 2),
            ):
                game.add_figure(Figure(row, col, kind, pid))
            game.players[3].IsDefeated = True
            game.players[4].IsDefeated = True

        providers = {
            1: ScriptedProvider(Action(5, 5, 5, 7), Action(5, 7, 5, 8)),
            2: ScriptedProvider(Action(8, 5, 8, 8), Action(8, 8, 8, 10)),
        }
        with patch.object(GameModel, "setup_players", setup_position):
            result = MatchRunner(providers, learning_players={1, 2}).play_game()

        pawn_value = Type.get_value(Type.Pawn)
        king_value = Type.get_value(Type.King)
        self.assertEqual(result.winner_id, 2)
        self.assertEqual(result.survivors, frozenset({2}))
        self.assertEqual(len(result.experiences[1]), 2)
        self.assertEqual(len(result.experiences[2]), 2)
        first, eliminated = result.experiences[1]
        winner = result.experiences[2][-1]
        self.assertFalse(first.done)
        self.assertEqual(first.action[4], 1.0) # Capture encoded before execution
        self.assertAlmostEqual(first.reward,
                               pawn_value * (Rewards.CAPTURE_SCALE - Rewards.LOSS_SCALE))
        self.assertAlmostEqual(eliminated.reward, -king_value * Rewards.LOSS_SCALE)
        self.assertAlmostEqual(winner.reward,
                               king_value * Rewards.CAPTURE_SCALE + Rewards.WIN_REWARD)
        for experience in (eliminated, winner):
            self.assertTrue(experience.done)
            self.assertIsNone(experience.next_state)
            self.assertEqual(experience.next_actions, [])


if __name__ == "__main__":
    unittest.main()
