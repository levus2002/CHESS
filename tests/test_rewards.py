import unittest

from Model.Dataclasses import MoveResult
from Model.GameModel import GameModel
from Persistence.Board import Board
from Persistence.Player import Player
from RL.Rewards import Rewards


class TestRewards(unittest.TestCase):
    def test_move_and_loss_rewards(self):
        cases = (
            (MoveResult(1), 0.0, 0.0),
            (MoveResult(1, captured_value=5, captured_player_active=True),
             5 * Rewards.CAPTURE_SCALE, -5 * Rewards.LOSS_SCALE),
            (MoveResult(1, captured_value=5, captured_player_active=False),
             0.0, 0.0),
            (MoveResult(1, promotion_value=9),
             8 * Rewards.PROMOTION_SCALE, 0.0),
            (MoveResult(1, captured_value=5, captured_player_active=True,
                        promotion_value=9),
             5 * Rewards.CAPTURE_SCALE + 8 * Rewards.PROMOTION_SCALE,
             -5 * Rewards.LOSS_SCALE),
        )
        for result, move_reward, loss_reward in cases:
            with self.subTest(result=result):
                self.assertAlmostEqual(Rewards.move_reward(result), move_reward)
                self.assertAlmostEqual(Rewards.loss_reward(result), loss_reward)

    def test_terminal_rewards(self):
        game = GameModel(Board(), {pid: Player(pid) for pid in range(1, 5)})
        self.assertEqual(Rewards.terminal_rewards(game), dict.fromkeys(range(1, 5), 0.0))

        game.isgameover = True
        game.winner_id = 2
        for pid in (1, 3, 4):
            game.players[pid].IsDefeated = True
        self.assertEqual(Rewards.terminal_rewards(game),
                         {1: 0.0, 2: Rewards.WIN_REWARD, 3: 0.0, 4: 0.0})

        game.winner_id = None
        game.players[4].IsDefeated = False
        self.assertEqual(Rewards.terminal_rewards(game),
                         {1: 0.0, 2: Rewards.DRAW_REWARD_POOL / 2,
                          3: 0.0, 4: Rewards.DRAW_REWARD_POOL / 2})


if __name__ == "__main__":
    unittest.main()
