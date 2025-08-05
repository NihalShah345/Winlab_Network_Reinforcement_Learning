#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from gnuradio import blocks
from gnuradio import fft
from gnuradio.fft import window
from gnuradio import filter
from gnuradio.filter import firdes
from gnuradio import gr
import sys
import signal
from argparse import ArgumentParser
from gnuradio.eng_arg import eng_float, intx
from gnuradio import eng_notation
from gnuradio import uhd
import time
import threading
import functools  # ✅ Required for threading logic
from gnuradio.filter import dc_blocker_cc  # ✅ DC blocker import


class Final20_20(gr.top_block):

    def __init__(self):
        gr.top_block.__init__(self, "Final20 20", catch_exceptions=True)

        ##################################################
        # Variables
        ##################################################
        self.samp_rate = samp_rate = 20e6
        self.intSize = intSize = 200000
        self.Signal_Cut = Signal_Cut = 1e6
        self.Noise_LowCut = Noise_LowCut = -5e6
        self.Noise_HighCut = Noise_HighCut = -4.5e6
        self.variable_function_probe_signal = variable_function_probe_signal = 0
        self.variable_function_probe_noise = variable_function_probe_noise = 0
        self.center_freq = center_freq = 3.5e9
        self.Divisor_Signal = Divisor_Signal = intSize*(2*Signal_Cut)/samp_rate
        self.Divisor = Divisor = intSize*(Noise_HighCut-Noise_LowCut)/samp_rate

        ##################################################
        # Blocks
        ##################################################
        self.probeSignalPowerNoise = blocks.probe_signal_f()
        self.probeSignalPower = blocks.probe_signal_f()

        def _variable_function_probe_signal_probe():
            while True:
                val = self.probeSignalPower.level()
                print(f"Signal Power: {val:.2f} dB")
                try:
                    try:
                        self.doc.add_next_tick_callback(functools.partial(self.set_variable_function_probe_signal,val))
                    except AttributeError:
                        self.set_variable_function_probe_signal(val)
                except AttributeError:
                    pass
                time.sleep(1.0)

        _variable_function_probe_signal_thread = threading.Thread(target=_variable_function_probe_signal_probe)
        _variable_function_probe_signal_thread.daemon = True
        _variable_function_probe_signal_thread.start()

        def _variable_function_probe_noise_probe():
            while True:
                val = self.probeSignalPowerNoise.level()
                print(f"Noise Power:  {val:.2f} dB")
                try:
                    try:
                        self.doc.add_next_tick_callback(functools.partial(self.set_variable_function_probe_noise,val))
                    except AttributeError:
                        self.set_variable_function_probe_noise(val)
                except AttributeError:
                    pass
                time.sleep(1.0)

        _variable_function_probe_noise_thread = threading.Thread(target=_variable_function_probe_noise_probe)
        _variable_function_probe_noise_thread.daemon = True
        _variable_function_probe_noise_thread.start()

        self.uhd_usrp_source_1 = uhd.usrp_source(
            ",".join(('type=x300', 'addr=10.10.23.15')),
            uhd.stream_args(cpu_format="fc32", args='', channels=list(range(0,1))),
        )
        self.uhd_usrp_source_1.set_samp_rate(samp_rate)
        self.uhd_usrp_source_1.set_center_freq(center_freq, 0)
        self.uhd_usrp_source_1.set_antenna("RX2", 0)
        self.uhd_usrp_source_1.set_gain(0, 0)

        self.dc_blocker = dc_blocker_cc(32, True)  # ✅ DC blocker added

        self.filter_fft_low_pass_filter_0 = filter.fft_filter_ccc(1, firdes.low_pass(1, samp_rate, 1.5e6, 5e3, window.WIN_BLACKMAN, 6.76), 1)
        self.fft_vxx_1 = fft.fft_vcc(128, True, window.blackmanharris(128), True, 1)
        self.blocks_stream_to_vector_0 = blocks.stream_to_vector(gr.sizeof_gr_complex*1, 128)
        self.blocks_nlog10_ff_0_0_0 = blocks.nlog10_ff(10, 1, 0)
        self.blocks_nlog10_ff_0_0 = blocks.nlog10_ff(10, 1, 0)
        self.blocks_nlog10_ff_0 = blocks.nlog10_ff(10, 128, 0)
        self.blocks_multiply_const_xx_0 = blocks.multiply_const_cc(1, 128)
        self.blocks_multiply_const_vxx_0 = blocks.multiply_const_cc(2)
        self.blocks_moving_average_xx_0_0 = blocks.moving_average_ff(intSize, 1/Divisor, intSize, 1)
        self.blocks_moving_average_xx_0 = blocks.moving_average_ff(intSize, 1/Divisor_Signal, intSize, 1)
        self.blocks_file_sink_1 = blocks.file_sink(gr.sizeof_float*128, 'fft1.txt', False)
        self.blocks_file_sink_1.set_unbuffered(True)
        self.blocks_complex_to_mag_squared_0_1 = blocks.complex_to_mag_squared(1)
        self.blocks_complex_to_mag_squared_0_0 = blocks.complex_to_mag_squared(1)
        self.blocks_complex_to_mag_squared_0 = blocks.complex_to_mag_squared(128)
        self.band_pass_filter_0 = filter.fir_filter_ccc(
            1, firdes.complex_band_pass(1, samp_rate, Noise_LowCut, Noise_HighCut, 20e3, window.WIN_BLACKMAN, 6.76)
        )

        ##################################################
        # Connections (with DC blocker inserted)
        ##################################################
        self.connect((self.uhd_usrp_source_1, 0), (self.dc_blocker, 0))
        self.connect((self.dc_blocker, 0), (self.blocks_multiply_const_vxx_0, 0))
        self.connect((self.dc_blocker, 0), (self.blocks_stream_to_vector_0, 0))

        self.connect((self.band_pass_filter_0, 0), (self.blocks_complex_to_mag_squared_0_0, 0))
        self.connect((self.blocks_complex_to_mag_squared_0, 0), (self.blocks_nlog10_ff_0, 0))
        self.connect((self.blocks_complex_to_mag_squared_0_0, 0), (self.blocks_moving_average_xx_0_0, 0))
        self.connect((self.blocks_complex_to_mag_squared_0_1, 0), (self.blocks_moving_average_xx_0, 0))
        self.connect((self.blocks_moving_average_xx_0, 0), (self.blocks_nlog10_ff_0_0, 0))
        self.connect((self.blocks_moving_average_xx_0_0, 0), (self.blocks_nlog10_ff_0_0_0, 0))
        self.connect((self.blocks_multiply_const_vxx_0, 0), (self.band_pass_filter_0, 0))
        self.connect((self.blocks_multiply_const_vxx_0, 0), (self.filter_fft_low_pass_filter_0, 0))
        self.connect((self.blocks_multiply_const_xx_0, 0), (self.blocks_complex_to_mag_squared_0, 0))
        self.connect((self.blocks_nlog10_ff_0, 0), (self.blocks_file_sink_1, 0))
        self.connect((self.blocks_nlog10_ff_0_0, 0), (self.probeSignalPower, 0))
        self.connect((self.blocks_nlog10_ff_0_0_0, 0), (self.probeSignalPowerNoise, 0))
        self.connect((self.blocks_stream_to_vector_0, 0), (self.fft_vxx_1, 0))
        self.connect((self.fft_vxx_1, 0), (self.blocks_multiply_const_xx_0, 0))
        self.connect((self.filter_fft_low_pass_filter_0, 0), (self.blocks_complex_to_mag_squared_0_1, 0))

    # [getters and setters remain unchanged]

def main(top_block_cls=Final20_20, options=None):
    tb = top_block_cls()

    def sig_handler(sig=None, frame=None):
        tb.stop()
        tb.wait()
        sys.exit(0)

    signal.signal(signal.SIGINT, sig_handler)
    signal.signal(signal.SIGTERM, sig_handler)

    tb.start()

    try:
        input('Press Enter to quit: ')
    except EOFError:
        pass
    tb.stop()
    tb.wait()

if __name__ == '__main__':
    main()