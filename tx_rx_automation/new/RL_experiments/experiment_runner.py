# experiment_runner.py

import subprocess
import time
import re

def run_experiment(ofdm_cf, ofdm_gain):
    print(f"Running experiment at {ofdm_cf} MHz, gain {ofdm_gain}")
    subprocess.run([
    "./run_exp.sh",
    "dvbs2-tx", "node3-2",
    "dvbs2-rx", "node8-14",
    "--ofdm-tx", "node18-2",
    "--ofdm-rx", "node13-7",
    "--fft", "node18-2", "node3-19", "node18-19", "node18-20",  # ✅ FIXED
    "--ofdm-gain", str(ofdm_gain),
    "--ofdm-cf", str(ofdm_cf)

], check=True)


    time.sleep(5)  # wait briefly for logs to flush

    # TODO: Replace with actual log parsing
    fft_sinr_node1 = parse_fft_file("fft_node18-20.log")
    fft_sinr_node2 = parse_fft_file("fft_node18-2.log")
    fft_sinr_node3 = parse_fft_file("fft_node3-19.log")
    fft_sinr_node4 = parse_fft_file("fft_node18-19.log")
    fft_sinr = (fft_sinr_node1 + fft_sinr_node2 + fft_sinr_node3 + fft_sinr_node4) / 4
    ofdm_snr = parse_ofdm_log("ofdm_rx.log")
    per = parse_dvb_log("dvbs2_rx_log.txt")
    return fft_sinr, ofdm_snr, per

import re

def parse_fft_file(filepath):
    """
    Parses an FFT log file and returns the average SINR in dB.
    Skips entries where SINR is -inf.
    """
    sinr_values = []
    
    with open(filepath, 'r') as f:
        for line in f:
            if "SINR:" in line:
                match = re.search(r'SINR:\s+(-?\d+(\.\d+)?) dB', line)
                if match:
                    sinr_values.append(float(match.group(1)))

    if not sinr_values:
        return 0.0
    return sum(sinr_values) / len(sinr_values)

def parse_ofdm_log(filepath):
    """
    Parses an OFDM RX log file and returns the average SNR in dB.
    Skips entries where SNR is -120.00 dB.
    """
    snr_values = []

    with open(filepath, 'r') as f:
        for line in f:
            if "SNR:" in line:
                match = re.search(r'SNR:\s+(-?\d+(\.\d+)?) dB', line)
                if match:
                    snr = float(match.group(1))
                    if snr > -120.0:  # ignore placeholder values
                        snr_values.append(snr)

    if not snr_values:
        return 0.0
    return sum(snr_values) / len(snr_values)

import re


def parse_dvb_log(filepath):
    """
    Parses the DVB-S2 RX log file, finds the last 'Lock = True' line,
    extracts the TS Packets count, and computes PER using:
    PER = max(0, 100 * (1 - TS_packets / 1012022))
    """
    last_lock_line = None
    with open(filepath, 'r') as f:
        for line in f:
            if 'Lock=True' in line:
                    last_lock_line = line

    if last_lock_line:
        match = re.search(r'TS Packets=(\d+)', last_lock_line)
        if match:
            ts_packets = int(match.group(1))
            per = max(0, 100 * (1 - ts_packets / 1012022))
            return per
    return 100.0  # Default PER if no valid packets found  # If no Lock=True found, assume PER is 100%
