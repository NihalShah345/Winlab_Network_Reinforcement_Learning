import re
import matplotlib.pyplot as plt
import numpy as np

with open("rllogs.txt", "r") as file:
    log_data = file.read()

# Regex patterns
iteration_re = re.compile(r"--- Iteration (\d+) ---")
per_re = re.compile(r"per:\s*([0-9.]+)", re.IGNORECASE)
reward_re = re.compile(r"Reward:\s*(-?[0-9.]+)", re.IGNORECASE)

# Extract values
iterations = [int(m) for m in iteration_re.findall(log_data)]
pers = [float(m) for m in per_re.findall(log_data)]
rewards = [float(m) for m in reward_re.findall(log_data)]

# Cumulative average PER
cumulative_avg_per = np.cumsum(pers) / np.arange(1, len(pers) + 1)

plt.figure(figsize=(10, 5))
plt.plot(iterations, cumulative_avg_per, marker='x',color='orange')
plt.xlabel("Iteration", fontsize=16)
plt.ylabel("Cumulative Average PER", fontsize=16)
plt.grid(True)
plt.xticks(fontsize=12)
plt.yticks(fontsize=12)
# Plotting
plt.figure(figsize=(10, 5))

plt.plot(iterations, rewards, marker='o')
plt.xlabel("Iteration", fontsize=16)
plt.ylabel("Reward", fontsize=16)
plt.grid(True)
plt.xticks(fontsize=12)
plt.yticks(fontsize=12)

plt.tight_layout()
plt.show()
