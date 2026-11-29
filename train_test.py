
from RL.MoveScorer import MoveScorer
from RL.DQNAgent import DQNAgent
from RL.DQNTrainer import DQNTrainer
from RL.DQNActionProvider import DQNActionProvider
from RL.ReplayBuffer import ReplayBuffer
from RL.MatchRunner import MatchRunner
from Controllers.RandomPlayer import RandomPlayer
from RL.AgentStorage import AgentStorage
import csv

def main():
    model = MoveScorer()
    buffer = ReplayBuffer(capacity=50000)

    agent = DQNAgent(model)
    trainer = DQNTrainer(
        model=model,
        buffer=buffer,
        batch_size=64,
    )

    dqn_provider = DQNActionProvider(agent, epsilon=0.2)

    providers = {
        1: dqn_provider,
        2: RandomPlayer(),
        3: RandomPlayer(),
        4: RandomPlayer(),
    }

    runner = MatchRunner(
        providers=providers,
        learning_players={1},
        max_turns=100,
    )

    wins = 0
    draws = 0
    eval_wins = 0
    eval_draws = 0

    training_matches = 800
    eval_matches = 100
    total_matches = training_matches + eval_matches

    with open("train_test_results.csv", "w", newline="") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow([
            "match",
            "phase",
            "rounds",
            "winner",
            "win",
            "draw",
            "loss",
            "training_loss",
        ])

        for match_number in range(1, total_matches + 1):
            is_training = match_number <= training_matches

            if match_number == training_matches + 1:
                AgentStorage.save(agent, "agents/dqn_800_repeat.pt")
                dqn_provider.epsilon = 0.0

            result = runner.play_game()

            for experience in result.experiences[1]:
                buffer.add(
                    experience.state,
                    experience.action,
                    experience.reward,
                    experience.next_state,
                    experience.next_actions,
                    experience.done,
                )

            loss = None
            if is_training:
                for _ in range(4):
                    loss = trainer.train_step()

            is_win = result.winner_id == 1
            is_draw = (
                result.winner_id is None
                and 1 in result.survivors
            )
            is_loss = not is_win and not is_draw

            if is_win:
                wins += 1
            elif result.winner_id is None:
                draws += 1

            if not is_training:
                eval_wins += int(is_win)
                eval_draws += int(is_draw)

            writer.writerow([
                match_number,
                "training" if is_training else "evaluation",
                result.move_count,
                result.winner_id,
                int(is_win),
                int(is_draw),
                int(is_loss),
                loss,
            ])
            csv_file.flush()

            loss_text = f"{loss:.4f}" if loss is not None else "waiting"

            print(
                f"Match {match_number:3d}/{total_matches} | "
                f"Rounds: {result.move_count:4d} | "
                f"Winner: {result.winner_id} | "
                f"DQN wins: {wins:3d} | "
                f"Draws: {draws:3d} | "
                f"Buffer: {len(buffer):5d} | "
                f"Loss: {loss_text}",
                flush=True,
            )

    eval_losses = eval_matches - eval_wins - eval_draws

    print(f"\nDQN wins: {wins}/{total_matches}")

    print("\n===== EVALUATION =====")
    print(f"Wins: {eval_wins}/{eval_matches}")
    print(f"Draws: {eval_draws}/{eval_matches}")
    print(f"Losses: {eval_losses}/{eval_matches}")
    print(f"Win rate: {eval_wins / eval_matches:.2%}")
    print("Results saved to: train_test_results.csv")


if __name__ == "__main__":
    main()
