#!/usr/bin/env bash
set -euo pipefail

####################  USER SETTINGS  ####################
log_dir="logs"
fft_app_dir="~/fft"
rx_app_dir="~/gr-dvbs2rx/apps"
ofdm_app_dir="~/ofdmnw1"

rx_cmd='stdbuf -oL -eL sudo chrt -f 50 timeout 190 ./dvbs2-rx \
  --usrp-args="type=b200" --source=usrp \
  --freq=3.5e9 --sym-rate=5e6 --sps=2 \
  --modcod=8PSK3/5 --frame-size=normal --log \
  --sink file --out-file /dev/null --mon-server --usrp-gain=40'

local_tx_cmd='stdbuf -oL -eL sudo chrt -f 50 timeout 180 ./dvb_test.py --log'
##########################################################

usage() {
  echo "Usage: $0 --dvbs2-tx NODE --dvbs2-rx NODE --ofdm-tx NODE --ofdm-rx NODE --fft NODE1 NODE2 NODE3 NODE4 --ofdm-gain FLOAT --ofdm-cf MHz" >&2
  exit 1
}

# ---------- CLI parsing ----------
fft_nodes=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --dvbs2-tx) dvbs2_tx_host="$2"; shift 2 ;;
    --dvbs2-rx) dvbs2_rx_host="$2"; shift 2 ;;
    --ofdm-tx)  ofdm_tx_host="$2";  shift 2 ;;
    --ofdm-rx)  ofdm_rx_host="$2"; shift 2 ;;
    --fft)
      shift
      while [[ $# -gt 0 && "$1" != --* ]]; do
        fft_nodes+=("$1")
        shift
      done
      ;;
    --ofdm-gain) ofdm_gain="$2"; shift 2 ;;
    --ofdm-cf)   ofdm_cf="$2";   shift 2 ;;
    -h|--help)   usage ;;
    *) usage ;;
  esac
done

[[ -z "${dvbs2_rx_host:-}" || -z "${ofdm_tx_host:-}" || -z "${dvbs2_tx_host:-}" || -z "${ofdm_rx_host:-}" || -z "${ofdm_gain:-}" || -z "${ofdm_cf:-}" ]] && usage

mkdir -p "$log_dir" "$log_dir/fft"
run_id="$(date +%s)"
gain_str=$(printf "%03d" "$(echo "$ofdm_gain*100" | bc | cut -d'.' -f1)")
cf_str=$(printf "%04d" "$ofdm_cf")

cleanup() {
  [[ -n ${pid_rx:-} ]] && kill -INT "$pid_rx" 2>/dev/null || true
  [[ -n ${pid_ofdm:-} ]] && kill -INT "$pid_ofdm" 2>/dev/null || true
  [[ -n ${pid_tx:-} ]] && kill -INT "$pid_tx" 2>/dev/null || true
  [[ -n ${pid_ofdm_rx:-} ]] && kill -INT "$pid_ofdm_rx" 2>/dev/null || true
  for pid in "${fft_pids[@]:-}"; do
    kill -INT "$pid" 2>/dev/null || true
  done
}
trap cleanup SIGINT SIGTERM EXIT

echo -e "\n[run_exp] === Gain $ofdm_gain, CF $ofdm_cf ===" >&2

# ---------- 0) Start FFT loggers ----------
fft_pids=()
for node in "${fft_nodes[@]}"; do
  ssh -n -T "$node" "
    cd $fft_app_dir
    fname=\"fftlog_${cf_str}_${gain_str}_\$(hostname).txt\"
    echo RUN_START=\\$(date +%s.%N) > \$fname
    timeout 320s python3 Final20_20)SN_1.py --cf ${ofdm_cf}e6 >> \$fname 2>&1
  " &
  fft_pids+=($!)
  sleep 1
done

# ---------- 1) Start remote DVB-S2 RX ----------
ssh -n -T "$dvbs2_rx_host" "
  cd $rx_app_dir
  echo RUN_START=\$(date +%s.%N) > rxlog_${cf_str}_${gain_str}.txt
  $rx_cmd >> rxlog_${cf_str}_${gain_str}.txt 2>&1
" &
pid_rx=$!

# ---------- 1.5) Start OFDM RX ----------
ofdm_rx_cmd="stdbuf -oL -eL sudo chrt -f 30 timeout 315 \
  python3 ofdm_sinr.py \
  --cf ${ofdm_cf}M --rx-gain 35"

ssh -n -T "$ofdm_rx_host" "
  cd $ofdm_app_dir
  echo RUN_START=\$(date +%s.%N) > ofdmlogrx_${cf_str}_${gain_str}.txt
  $ofdm_rx_cmd >> ofdmlogrx_${cf_str}_${gain_str}.txt 2>&1
" &
pid_ofdm_rx=$!

# ---------- warm‑up ----------
echo "[run_exp]    Waiting 10 s for RX to stabilise…" >&2
sleep 10

# ---------- 2) Start remote OFDM TX ----------
ofdm_cmd="stdbuf -oL -eL sudo chrt -f 40 timeout 315 \
  python3 tx_ofdm_headless.py \
  --cf ${ofdm_cf}M --samp-rate 10.0M \
  --packet-len 96 --tx-gain $ofdm_gain"

ssh -n -T "$ofdm_tx_host" "
  cd $ofdm_app_dir
  echo RUN_START=\$(date +%s.%N) > ofdmlog_${cf_str}_${gain_str}.txt
  $ofdm_cmd >> ofdmlog_${cf_str}_${gain_str}.txt 2>&1
" &
pid_ofdm=$!

# ---------- 3) Start local DVB-S2 TX ----------
(
  echo "RUN_START=$(date +%s.%N)" > "$log_dir/txlog_${cf_str}_${gain_str}.txt"
  $local_tx_cmd >> "$log_dir/txlog_${cf_str}_${gain_str}.txt" 2>&1
) &
pid_tx=$!

# ---------- wait for all services ----------
wait "$pid_rx" || true
wait "$pid_ofdm" || true
wait "$pid_tx" || true
wait "$pid_ofdm_rx" || true
for pid in "${fft_pids[@]}"; do
  wait "$pid" || true
done

# ---------- copy remote logs ----------
scp -q "$dvbs2_rx_host":"$rx_app_dir/rxlog_${cf_str}_${gain_str}.txt" "$log_dir/" || true
scp -q "$ofdm_tx_host":"$ofdm_app_dir/ofdmlog_${cf_str}_${gain_str}.txt" "$log_dir/" || true
scp -q "$ofdm_rx_host":"$ofdm_app_dir/ofdmlogrx_${cf_str}_${gain_str}.txt" "$log_dir/" || true

# ---------- copy FFT logs ----------
for node in "${fft_nodes[@]}"; do
  fname="fftlog_${cf_str}_${gain_str}_${node}.txt"
  scp -q "$node":"$fft_app_dir/$fname" "$log_dir/fft/" || true
  sleep 1
done

echo "[run_exp]    Done. All logs copied to $log_dir/" >&2
