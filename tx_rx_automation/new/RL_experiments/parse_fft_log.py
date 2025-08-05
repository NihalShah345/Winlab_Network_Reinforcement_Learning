
import re
import sys

class FFTLogParser:
    @staticmethod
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

# ---------------------- Move main outside the class ----------------------
if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python parse_fft_log.py <log_file.txt>")
        sys.exit(1)

    sinr = FFTLogParser.parse_fft_file(sys.argv[1])
    print(f"FFT SINR: {sinr:.6f} dB")
