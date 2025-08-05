# qtable_utils.py

import pickle
import os

def load_q_table(path="q_table.pkl"):
    if os.path.exists(path):
        with open(path, "rb") as f:
            return pickle.load(f)
    else:
        return {}

def save_q_table(q_table, path="q_table.pkl"):
    with open(path, "wb") as f:
        pickle.dump(q_table, f)

def update_q_value(q_table, action, reward, alpha=0.1):
    if action not in q_table:
        q_table[action] = 0.0
    q_table[action] += alpha * (reward - q_table[action])
