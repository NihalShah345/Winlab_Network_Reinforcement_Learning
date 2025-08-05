# q_learning_real.py

from reward_function import compute_reward
from experiment_runner import run_experiment
from qtable_utils import load_q_table, save_q_table, update_q_value

import random

GAINS = [0.4, 0.5, 0.6, 0.7, 0.8, 0.90, 1.0]
FREQS = list(range(3492, 3509, 3)) + [3500,3508]
FREQS = sorted(set(FREQS)) # 3492, 3495, ..., 3507

def choose_action(q_table, epsilon):
    if random.random() < epsilon:
        gain = random.choice(GAINS)
        freq = random.choice(FREQS)
        return gain, freq
    else:
        best_value = -float("inf")
        best_action = (0.0, 3500)
        for g in GAINS:
            for f in FREQS:
                val = q_table.get((g, f), 0.0)
                if val > best_value:
                    best_value = val
                    best_action = (g, f)
        return best_action

def main():
    q_table = load_q_table()
    epsilon = 1.0       # Start with full exploration
    gamma = 0.96        # Epsilon decay factor
    iterations = 75

    for i in range(iterations):
        print(f"\n--- Iteration {i+1} ---")

        gain, cf = choose_action(q_table, epsilon)
        print(f"Running experiment at CF={cf} MHz, Gain={gain}")

        try:
            fft, snr, per = run_experiment(cf * 1e6, gain)
        except Exception as e:
            print(f"Experiment failed: {e}")
            continue

        reward = compute_reward(fft, snr, per, cf)
        print(f"FFT SINR: {fft:.2f}, OFDM SNR: {snr:.2f}, PER: {per:.2f}, Reward: {reward:.2f}")

        update_q_value(q_table, (gain, cf), reward)
        print(f"Updated Q[(gain={gain}, cf={cf})] = {q_table[(gain, cf)]:.2f}")

        save_q_table(q_table)

        epsilon *= gamma
        epsilon = max(epsilon, 0.01)  # Prevent epsilon from going too low
        print(f"Epsilon decayed to {epsilon:.4f}")

if __name__ == "__main__":
    main()
