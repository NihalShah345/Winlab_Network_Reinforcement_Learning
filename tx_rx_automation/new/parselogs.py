#!/usr/bin/env python3
"""
parse_ofdm_log.py  –  Extract SNR + TS‑packet counts per OFDM‑gain section.

Usage
-----
$ python parse_ofdm_log.py  automated3500.txt   # produces automated3500.csv

What it does
------------
1. Scans the log for a line that *starts* with “OFDM gain” (case‑insensitive) and
   contains one of   0, 0.2, 0.4, 0.6, 0.8, 1.0   (in any format like
   `OFDM gain : 0.4` or `OFDM_GAIN=0.4`).
2. Reads the lines that follow until the *next* “OFDM gain” line (or end‑of‑file).
   From those lines it extracts:
      • SNR   – first floating‑point number after the literal “SNR”
      • TS    – first integer after the literal “TS” or “TSpackets” (case‑insensitive)
3. Writes one CSV with columns:  gain,  snr,  ts_packets
"""

import re
import sys
import pandas as pd
from pathlib import Path

# ---------- Regex patterns ----------
GAIN_RE   = re.compile(r'^\s*OFDM\s*gain[^0-9]*([01](?:\.0|\.8|\.6|\.4|\.2)?)',
                       re.IGNORECASE)
SNR_RE    = re.compile(r'\bSNR\b[^0-9+-.]*([+-]?[0-9]*\.?[0-9]+)', re.IGNORECASE)
TS_RE     = re.compile(r'\bTS(?:Packets?)?\b[^0-9]*([0-9]+)',     re.IGNORECASE)

def parse_log(path: Path):
    rows, current_gain = [], None

    with path.open('r', encoding='utf-8', errors='ignore') as fh:
        for line in fh:
            g_match = GAIN_RE.search(line)
            if g_match:                         # ---- new gain section ----
                current_gain = float(g_match.group(1))
                continue

            if current_gain is None:
                continue                        # haven’t seen a gain yet

            snr_m = SNR_RE.search(line)
            ts_m  = TS_RE.search(line)
            if snr_m and ts_m:
                rows.append({
                    "gain":       current_gain,
                    "snr":        float(snr_m.group(1)),
                    "ts_packets": int(ts_m.group(1))
                })

    if not rows:
        raise ValueError("No matching lines found – check regex patterns/log file")

    return pd.DataFrame(rows)

def main():
    if len(sys.argv) != 2:
        print("Usage: python parse_ofdm_log.py  <logfile.txt>")
        sys.exit(1)

    infile = Path(sys.argv[1]).expanduser()
    if not infile.exists():
        print(f"File not found: {infile}")
        sys.exit(1)

    df = parse_log(infile)
    out_csv = infile.with_suffix('.csv')
    df.to_csv(out_csv, index=False)
    print(f"✓ Parsed {len(df)} rows  →  {out_csv}")

if __name__ == "__main__":
    main()
