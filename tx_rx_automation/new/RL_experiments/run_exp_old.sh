#!/usr/bin/env bash
set -euo pipefail

####################  USER SETTINGS  ####################
log_dir="logs"

# --- Directories on the remote hosts ---
rx_app_dir="~/gr-dvbs2rx/apps"
ofdm_app_dir="~/ofdmnw1"

# --- Commands (unchanged from your manual run) ---
rx_cmd='stdbuf -oL -eL sudo chrt -f 50 timeout 320 ./dvbs2-rx \
  --usrp-args="type=b200" --source=usrp \
  --freq=3.5e9 --sym-rate=5e6 --sps=2 \
  --modcod=8PSK3/5 --frame-size=normal --log \
  --sink file --out-file /dev/null --mon-server --usrp-gain=40'

ofdm_cmd_base='stdbuf -oL -eL sudo chrt -f 40 timeout 315 \
  python3 tx_ofdm_headless.py --cf 3.501G --samp-rate 10.0M \
  --packet-len 96 --tx-gain'

local_tx_cmd='stdbuf -oL -eL sudo chrt -f 50 timeout 300 ./dvb_test.py --log'

# Gains to sweep
gains=(0.85 0.90 0.95)
##########################################################

usage() {
  echo "Usage: $0 --dvbs2-rx HOST --ofdm-tx HOST" >&2
  exit 1
}

# ---------- CLI parsing ----------
while [[ $# -gt 0 ]]; do
  case "$1" in
    --dvbs2-rx) dvbs2_rx_host="$2"; shift 2 ;;
    --ofdm-tx)  ofdm_tx_host="$2";  shift 2 ;;
    -h|--help)  usage ;;
    *) usage ;;
  esac
done
[[ -z "${dvbs2_rx_host:-}" || -z "${ofdm_tx_host:-}" ]] && usage

mkdir -p "$log_dir"

cleanup() {
  [[ -n ${pid_rx:-}   ]] && kill -INT "$pid_rx"   2>/dev/null || true
  [[ -n ${pid_ofdm:-} ]] && kill -INT "$pid_ofdm" 2>/dev/null || true
  [[ -n ${pid_tx:-}   ]] && kill -INT "$pid_tx"   2>/dev/null || true
}
trap cleanup SIGINT SIGTERM EXIT

for g in "${gains[@]}"; do
  gain_str=$(printf "%02d" "$(echo "$g*100" | bc | cut -d'.' -f1)")
  echo -e "\n[run_exp] === Gain $g ===" >&2

  # ---------- 1) Start remote RX ----------
  ssh -n -T "$dvbs2_rx_host" "
    cd $rx_app_dir
    echo RUN_START=\$(date +%s.%N) > rxgain${gain_str}.txt
    $rx_cmd >> rxgain${gain_str}.txt 2>&1
  " &
  pid_rx=$!

  # ---------- warm‑up ----------
  echo "[run_exp]    Waiting 10 s for RX to stabilise…" >&2
  sleep 10

  # ---------- 2) Start remote OFDM TX ----------
  ssh -n -T "$ofdm_tx_host" "
    cd $ofdm_app_dir
    echo RUN_START=\$(date +%s.%N) > ofdmgain${gain_str}.txt
    $ofdm_cmd_base $g >> ofdmgain${gain_str}.txt 2>&1
  " &
  pid_ofdm=$!

  # ---------- small gap before DVB‑S2 TX ----------
  sleep 2

  # ---------- 3) Start local DVB‑S2 TX ----------
  (
    echo "RUN_START=$(date +%s.%N)" > "$log_dir/txgain${gain_str}.txt"
    $local_tx_cmd >> "$log_dir/txgain${gain_str}.txt" 2>&1
  ) &
  pid_tx=$!

  # ---------- wait for all three ----------
  wait "$pid_rx"   || true
  wait "$pid_ofdm" || true
  wait "$pid_tx"   || true

  # ---------- copy remote logs ----------
  scp -q "$dvbs2_rx_host":"$rx_app_dir/rxgain${gain_str}.txt"  "$log_dir/" || true
  scp -q "$ofdm_tx_host":"$ofdm_app_dir/ofdmgain${gain_str}.txt" "$log_dir/" || true

  echo "[run_exp]    Gain $g complete. Logs copied." >&2
  sleep 3
done

echo -e "\n[run_exp] Sweep finished. All logs in $log_dir/"