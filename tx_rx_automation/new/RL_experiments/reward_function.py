# reward_function.py

ADJACENT_CHANNEL_FREQS = [3492, 3508]

def compute_reward(fft_sinr, ofdm_snr, dvb_per, cf_mhz):
    
    fft_score = (fft_sinr - 5) / 5

    ofdm_score = (ofdm_snr - 3)/3 if ofdm_snr < 3 else -0.01
    
    per_score = -2 * (dvb_per/100) 

    cf_score = 1 - abs(cf_mhz - 3500)/8

    reward = 0.3 * fft_score + 0.3 * ofdm_score + 0.4 * per_score + cf_score

    if cf_mhz in ADJACENT_CHANNEL_FREQS:
        reward -= 0.5

    return reward
