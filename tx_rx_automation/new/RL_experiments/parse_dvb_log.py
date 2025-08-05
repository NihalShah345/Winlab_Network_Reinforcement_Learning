import re
import sys

class parse_dvb_log:
    def __init__(self, filepath):
        self.filepath = filepath

    def parse(self):
        last_lock_line = None
        with open(self.filepath, 'r') as f:
            for line in f:
                if 'Lock=True' in line:
                    last_lock_line = line

        if last_lock_line:
            match = re.search(r'TS Packets=(\d+)', last_lock_line)
            if match:
                ts_packets = int(match.group(1))
                per = max(0, 100 * (1 - ts_packets / 1012022))
                return per
        return 100.0  # Default PER if no valid packets found

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python parse_dvb_log.py <log_file.txt>")
        sys.exit(1)

    parser = parse_dvb_log(sys.argv[1])
    per = parser.parse()
    print(f"Packet Error Rate (PER): {per:.6f}%")
