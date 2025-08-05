#!/usr/bin/env bash
set -euo pipefail

# -------------------------- Parse Args --------------------------
if [[ "$#" -lt 12 ]]; then
  echo "Usage: $0 dvbs2-tx <node> dvbs2-rx <node> --ofdm-tx <node> --ofdm-rx <node> --fft <node1> <node2> <node3> <node4> --ofdm-gain <gain> --ofdm-cf <freq>"
  exit 1
fi

# Argument parsing
while [[ $# -gt 0 ]]; do
  case $1 in
    dvbs2-tx) shift; dvbs2_tx_node=$1;;
    dvbs2-rx) shift; dvbs2_rx_node=$1;;
    --ofdm-tx) shift; ofdm_tx_node=$1;;
    --ofdm-rx) shift; ofdm_rx_node=$1;;
    --fft)
      shift; fft_nodes=()
      for i in {1..4}; do fft_nodes+=("$1"); shift; done;;
    --ofdm-gain) shift; ofdm_gain=$1;;
    --ofdm-cf) shift; ofdm_cf=$1;;
    *) echo "Unknown argument $1"; exit 1;;
  esac
  shift
done

# -------------------------- Commands --------------------------
echo "Starting experiment..."

ssh $dvbs2_rx_node "cd ~/gr-dvbs2rx/apps && stdbuf -oL -eL timeout 195s ./dvbs2-rx --usrp-args=type=b200 --source=usrp --freq=3.5e9 --sym-rate=5e6 --sps=2 --modcod=8PSK3/5 --frame-size=normal --log --sink file --out-file /dev/null --mon-server --usrp-gain=40" &

ssh $ofdm_tx_node "cd ~/ofdmnw1 && stdbuf -oL -eL timeout 190s ./ofdm_tx.py --gain $ofdm_gain --cf $ofdm_cf" &

stdbuf -oL -eL timeout 180s ./dvbs2-tx --freq 3.5e9 --gain 40 --modcod 8PSK3/5 --frame-size normal --sps 2 --rate 5e6 &

for node in "${fft_nodes[@]}"; do
  ssh "$node" "cd ~/fft-scripts && stdbuf -oL -eL timeout 170s ./fft_sinr.py --cf $ofdm_cf > fft_${node}.log 2>&1" &
done

ssh $ofdm_rx_node "cd ~/ofdmnw1 && stdbuf -oL -eL timeout 170s ./ofdm_rx_snr.py --cf $ofdm_cf > ofdmrx_${ofdm_rx_node}.log 2>&1" &

wait

# -------------------------- Copy Logs --------------------------
echo "Transferring logs..."

scp $dvbs2_rx_node:~/gr-dvbs2rx/apps/dvbs2_rx_log.txt dvbs2rx_${dvbs2_rx_node}.log
for node in "${fft_nodes[@]}"; do
  scp "$node:~/fft-scripts/fft_${node}.log" fft_${node}.log
  ssh "$node" "rm -f ~/fft-scripts/fft_${node}.log"
done
scp $ofdm_rx_node:~/ofdmnw1/ofdmrx_${ofdm_rx_node}.log .

# Clean remote logs
ssh $dvbs2_rx_node "rm -f ~/gr-dvbs2rx/apps/dvbs2_rx_log.txt"
ssh $ofdm_rx_node "rm -f ~/ofdmnw1/ofdmrx_${ofdm_rx_node}.log"

# Done
echo "Experiment completed successfully."
