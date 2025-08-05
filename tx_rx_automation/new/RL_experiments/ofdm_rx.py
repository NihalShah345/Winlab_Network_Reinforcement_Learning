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


class SNRMeasurement(gr.top_block):
    def __init__(self, cf):
        gr.top_block.__init__(self, "SNRMeasurement")

        ##################################################
        # Variables
        ##################################################
        self.samp_rate = samp_rate = 20e6
        self.intSize = intSize = 200000
        self.center_freq = center_freq = 3.5e9
        self.ofdm_cf = cf

        # OFDM Band
        if cf > 3.5e9:
            self.OFDM_LowCut = 3.505e9 - center_freq
            self.OFDM_HighCut = 3.506e9 - center_freq
            self.Noise_LowCut = 3.492e9 - center_freq
            self.Noise_HighCut = 3.496e9 - center_freq
        else:
            self.OFDM_LowCut = 3.495e9 - center_freq
            self.OFDM_HighCut = 3.497e9 - center_freq
            self.Noise_LowCut = 3.505e9 - center_freq
            self.Noise_HighCut = 3.509e9 - center_freq

        ##################################################
        # Probes
        ##################################################
        self.probeOFDM = blocks.probe_signal_f()
        self.probeNoise = blocks.probe_signal_f()

        def _probe_thread():
            while True:
                sig_db = self.probeOFDM.level()
                noise_db = self.probeNoise.level()

                P_sig = 10 ** (sig_db / 10)
                P_noise = 10 ** (noise_db / 10)

                snr_linear = P_sig / P_noise if P_noise > 0 else float('inf')
                snr_db = 10 * np.log10(snr_linear) if snr_linear > 0 else float('-inf')

                print(f"OFDM Band Power ({self.OFDM_LowCut + center_freq:.0f}–{self.OFDM_HighCut + center_freq:.0f} Hz): {sig_db:.2f} dB")
                print(f"Noise Band Power ({self.Noise_LowCut + center_freq:.0f}–{self.Noise_HighCut + center_freq:.0f} Hz): {noise_db:.2f} dB")
                print(f"SNR:                                 {snr_db:.2f} dB\n")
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
        self.ofdm_filter = filter.fir_filter_ccc(
            1, firdes.complex_band_pass(1, samp_rate, self.OFDM_LowCut, self.OFDM_HighCut, 20e3, window.WIN_BLACKMAN)
        )
        self.noise_filter = filter.fir_filter_ccc(
            1, firdes.complex_band_pass(1, samp_rate, self.Noise_LowCut, self.Noise_HighCut, 20e3, window.WIN_BLACKMAN)
        )

        # Power chains
        def make_mag_chain():
            mag2 = blocks.complex_to_mag_squared(1)
            avg = blocks.moving_average_ff(intSize, 1.0 / intSize, intSize, 1)
            log = blocks.nlog10_ff(10, 1, 0)
            return mag2, avg, log

        self.mag2_ofdm, self.avg_ofdm, self.log_ofdm = make_mag_chain()
        self.mag2_noise, self.avg_noise, self.log_noise = make_mag_chain()

        ##################################################
        # Connections
        ##################################################
        self.connect(self.uhd_usrp_source_1, self.dc_blocker)
        self.connect(self.dc_blocker, self.ofdm_filter)
        self.connect(self.dc_blocker, self.noise_filter)

        self.connect(self.ofdm_filter, self.mag2_ofdm, self.avg_ofdm, self.log_ofdm, self.probeOFDM)
        self.connect(self.noise_filter, self.mag2_noise, self.avg_noise, self.log_noise, self.probeNoise)


def main():
    parser = ArgumentParser()
    parser.add_argument("--cf", type=float, required=True, help="OFDM center frequency in Hz")
    args = parser.parse_args()

    tb = SNRMeasurement(cf=args.cf)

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
    tb.stop()
    tb.wait()



if __name__ == '__main__':
    main()
