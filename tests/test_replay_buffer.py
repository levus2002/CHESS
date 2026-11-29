import unittest
import numpy as np

from RL.ReplayBuffer import ReplayBuffer


class TestReplayBuffer(unittest.TestCase):
    def test_store_experience(self):
        buffer = ReplayBuffer(capacity=2)
        state = np.zeros((29, 14, 14), dtype=np.float32)
        action = np.zeros(15, dtype=np.float32)
        next_state = np.ones_like(state)
        next_actions = [np.ones_like(action)]

        buffer.add(state, action, 0.5, next_state, next_actions, False)
        self.assertEqual(len(buffer), 1)
        experience = buffer.sample(1)[0]
        np.testing.assert_array_equal(experience.state, state)
        np.testing.assert_array_equal(experience.action, action)
        self.assertEqual(experience.reward, 0.5)
        np.testing.assert_array_equal(experience.next_state, next_state)
        self.assertEqual(len(experience.next_actions), 1)
        np.testing.assert_array_equal(experience.next_actions[0], next_actions[0])
        self.assertFalse(experience.done)

    def test_capacity_and_sampling(self):
        buffer = ReplayBuffer(capacity=2)
        state = np.zeros((29, 14, 14), dtype=np.float32)
        action = np.zeros(15, dtype=np.float32)
        for reward in (1.0, 2.0, 3.0):
            buffer.add(state, action, reward, None, [], True)

        self.assertEqual(len(buffer), 2)
        batch = buffer.sample(2)
        self.assertEqual(len(batch), 2)
        self.assertEqual({e.reward for e in batch}, {2.0, 3.0})
        self.assertTrue(all(e.done and e.next_state is None and not e.next_actions
                            for e in batch))
        self.assertEqual(len(buffer), 2)


if __name__ == "__main__":
    unittest.main()
