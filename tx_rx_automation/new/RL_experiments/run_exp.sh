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
    dvbs2-tx) shift; dvbs2_tx_node=$1; shift;;
    dvbs2-rx) shift; dvbs2_rx_node=$1; shift;;
    --ofdm-tx) shift; ofdm_tx_node=$1; shift;;
    --ofdm-rx) shift; ofdm_rx_node=$1; shift;;
    --fft)
      shift; fft_nodes=()
      for i in {1..4}; do fft_nodes+=("$1"); shift; done;;
    --ofdm-gain) shift; ofdm_gain=$1; shift;;
    --ofdm-cf) shift; ofdm_cf=$1; shift;;
    *) echo "Unknown argument $1"; exit 1;;
  esac
done

# -------------------------- Commands --------------------------
echo "Starting experiment..."

ssh $dvbs2_rx_node "cd ~/gr-dvbs2rx/apps && stdbuf -oL -eL timeout 195s ./dvbs2-rx --usrp-args=type=b200 --source=usrp --freq=3.5e9 --sym-rate=5e6 --sps=2 --modcod=8PSK3/5 --frame-size=normal --log --sink file --out-file /dev/null --mon-server --usrp-gain=40 > dvbs2_rx_log.txt" &

ssh $ofdm_tx_node "cd ~/ofdmnw1 && stdbuf -oL -eL timeout 190s python3 tx_ofdm_headless.py --cf $ofdm_cf --samp-rate 10e6 --packet-len 96 --tx-gain $ofdm_gain" &

stdbuf -oL -eL timeout 180s ./dvb_test.py &

for node in "${fft_nodes[@]}"; do
  ssh "$node" "stdbuf -oL -eL timeout 170s python3 FFT_final.py --cf $ofdm_cf > fft_${node}.log 2>&1" &
done

ssh $ofdm_rx_node "cd ~/ofdmnw1 && stdbuf -oL -eL timeout 170s python3 ofdm_rx.py --cf $ofdm_cf > ofdm_rx.log 2>&1" &

wait

# -------------------------- Copy Logs --------------------------
echo "Transferring logs..."

scp $dvbs2_rx_node:~/gr-dvbs2rx/apps/dvbs2_rx_log.txt dvbs2_rx_log.txt
for node in "${fft_nodes[@]}"; do
  scp "$node:~/fft_${node}.log" fft_${node}.log
  ssh "$node" "rm -f ~/fft_${node}.log"
done
scp $ofdm_rx_node:~/ofdmnw1/ofdm_rx.log .

# Clean remote logs
ssh $dvbs2_rx_node "rm -f ~/gr-dvbs2rx/apps/dvbs2_rx_log.txt"
ssh $ofdm_rx_node "rm -f ~/ofdmnw1/ofdm_rx.log"

# Done
echo "Experiment completed successfully."
