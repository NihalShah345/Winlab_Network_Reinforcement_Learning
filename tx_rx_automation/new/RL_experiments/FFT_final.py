#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from gnuradio import blocks, fft, filter, gr, uhd
from gnuradio.fft import window
from gnuradio.filter import firdes, dc_blocker_cc
import numpy as np
import sys
import signal
import time
import threading
from argparse import ArgumentParser

class Final20_20(gr.top_block):
    def __init__(self, cf):
        gr.top_block.__init__(self, "Final20_20")

        ##################################################
        # Variables
        ##################################################
        self.samp_rate = samp_rate = 20e6
        self.intSize = intSize = 200000
        self.center_freq = center_freq = 3.5e9
        self.ofdm_cf = cf

        # Define fixed signal band: 3.497–3.503 GHz → relative to center
        self.Signal_LowCut = -3e6
        self.Signal_HighCut = +3e6

        # Define conditional band based on cf
        if cf > 3.5e9:
            self.Cond_LowCut = +3e6   # 3.503 GHz
            self.Cond_HighCut = +5e6  # 3.505 GHz
        else:
            self.Cond_LowCut = -5e6   # 3.495 GHz
            self.Cond_HighCut = -3e6  # 3.497 GHz

        ##################################################
        # Probes
        ##################################################
        self.probeSignalPower = blocks.probe_signal_f()
        self.probeCondPower = blocks.probe_signal_f()

        def _probe_thread():
            while True:
                sig_db = self.probeSignalPower.level()
                cond_db = self.probeCondPower.level()

                P_sig = 10 ** (sig_db / 10)
                P_cond = 10 ** (cond_db / 10)

                sinr_linear = P_sig / P_cond if P_cond > 0 else float('inf')
                sinr_db = 10 * np.log10(sinr_linear) if sinr_linear > 0 else float('-inf')

                print(f"Signal Power (3.497–3.503 GHz): {sig_db:.2f} dB")
                print(f"Cond. Power (based on cf):      {cond_db:.2f} dB")
                print(f"SINR:                           {sinr_db:.2f} dB\n")
                time.sleep(1)

        threading.Thread(target=_probe_thread, daemon=True).start()

        ##################################################
        # Blocks
        ##################################################
        self.uhd_usrp_source_1 = uhd.usrp_source(
            ",".join(('type=b200', '')),
            uhd.stream_args(cpu_format="fc32", args='', channels=[0]),
        )
        self.uhd_usrp_source_1.set_samp_rate(samp_rate)
        self.uhd_usrp_source_1.set_center_freq(center_freq, 0)
        self.uhd_usrp_source_1.set_antenna("RX2", 0)
        self.uhd_usrp_source_1.set_gain(0, 0)

        self.dc_blocker = dc_blocker_cc(32, True)

        # Filters
        self.signal_filter = filter.fir_filter_ccc(
            1, firdes.complex_band_pass(1, samp_rate, self.Signal_LowCut, self.Signal_HighCut, 20e3, window.WIN_BLACKMAN)
        )
        self.cond_filter = filter.fir_filter_ccc(
            1, firdes.complex_band_pass(1, samp_rate, self.Cond_LowCut, self.Cond_HighCut, 20e3, window.WIN_BLACKMAN)
        )

        # Mag^2 and average
        def make_mag_chain():
            mag2 = blocks.complex_to_mag_squared(1)
            avg = blocks.moving_average_ff(intSize, 1.0 / intSize, intSize, 1)
            log = blocks.nlog10_ff(10, 1, 0)
            return mag2, avg, log

        self.mag2_sig, self.avg_sig, self.log_sig = make_mag_chain()
        self.mag2_cond, self.avg_cond, self.log_cond = make_mag_chain()

        ##################################################
        # Connections
        ##################################################
        self.connect((self.uhd_usrp_source_1, 0), (self.dc_blocker, 0))
        self.connect((self.dc_blocker, 0), (self.signal_filter, 0))
        self.connect((self.dc_blocker, 0), (self.cond_filter, 0))

        self.connect(self.signal_filter, self.mag2_sig, self.avg_sig, self.log_sig, self.probeSignalPower)
        self.connect(self.cond_filter, self.mag2_cond, self.avg_cond, self.log_cond, self.probeCondPower)


def main():
    parser = ArgumentParser()
    parser.add_argument("--cf", type=float, required=True, help="OFDM center frequency in Hz")
    args = parser.parse_args()

    tb = Final20_20(cf=args.cf)

    def sig_handler(sig=None, frame=None):
        tb.stop()
        tb.wait()
        sys.exit(0)

    signal.signal(signal.SIGINT, sig_handler)
    signal.signal(signal.SIGTERM, sig_handler)

    tb.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        tb.stop()
        tb.wait()

if __name__ == '__main__':
    main()
