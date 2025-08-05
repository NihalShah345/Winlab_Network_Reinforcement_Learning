#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#
# SPDX-License-Identifier: GPL-3.0
#
# GNU Radio Python Flow Graph
# Title: Final20 20
# GNU Radio version: 3.9.8.0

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




class Final20_20(gr.top_block):

    def __init__(self):
        gr.top_block.__init__(self, "Final20 20", catch_exceptions=True)

        ##################################################
        # Variables
        ##################################################
        self.samp_rate = samp_rate = 15e6
        self.intSize = intSize = 200000
        self.Signal_Cut = Signal_Cut = 1e6
        self.Noise_LowCut = Noise_LowCut = -5e6
        self.Noise_HighCut = Noise_HighCut = -4.5e6
        self.variable_function_probe_signal = variable_function_probe_signal = 0
        self.variable_function_probe_noise = variable_function_probe_noise = 0
        self.center_freq = center_freq = 3e9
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
            try:
              try:
                self.doc.add_next_tick_callback(functools.partial(self.set_variable_function_probe_signal,val))
              except AttributeError:
                self.set_variable_function_probe_signal(val)
            except AttributeError:
              pass
            time.sleep(1.0 / (10))
        _variable_function_probe_signal_thread = threading.Thread(target=_variable_function_probe_signal_probe)
        _variable_function_probe_signal_thread.daemon = True
        _variable_function_probe_signal_thread.start()
        def _variable_function_probe_noise_probe():
          while True:

            val = self.probeSignalPowerNoise.level()
            try:
              try:
                self.doc.add_next_tick_callback(functools.partial(self.set_variable_function_probe_noise,val))
              except AttributeError:
                self.set_variable_function_probe_noise(val)
            except AttributeError:
              pass
            time.sleep(1.0 / (10))
        _variable_function_probe_noise_thread = threading.Thread(target=_variable_function_probe_noise_probe)
        _variable_function_probe_noise_thread.daemon = True
        _variable_function_probe_noise_thread.start()
        self.uhd_usrp_source_1 = uhd.usrp_source(
            ",".join(('addr=10.10.24.18', '')),
            uhd.stream_args(
                cpu_format="fc32",
                args='',
                channels=list(range(0,1)),
            ),
        )
        self.uhd_usrp_source_1.set_samp_rate(samp_rate)
        # No synchronization enforced.

        self.uhd_usrp_source_1.set_center_freq(center_freq, 0)
        self.uhd_usrp_source_1.set_antenna("RX2", 0)
        self.uhd_usrp_source_1.set_gain(0, 0)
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
        self.blocks_file_sink_1 = blocks.file_sink(gr.sizeof_float*128, '/home/native/fft1.txt', False)
        self.blocks_file_sink_1.set_unbuffered(True)
        self.blocks_complex_to_mag_squared_0_1 = blocks.complex_to_mag_squared(1)
        self.blocks_complex_to_mag_squared_0_0 = blocks.complex_to_mag_squared(1)
        self.blocks_complex_to_mag_squared_0 = blocks.complex_to_mag_squared(128)
        self.band_pass_filter_0 = filter.fir_filter_ccc(
            1,
            firdes.complex_band_pass(
                1,
                samp_rate,
                Noise_LowCut,
                Noise_HighCut,
                20e3,
                window.WIN_BLACKMAN,
                6.76))


        ##################################################
        # Connections
        ##################################################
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
        self.connect((self.uhd_usrp_source_1, 0), (self.blocks_multiply_const_vxx_0, 0))
        self.connect((self.uhd_usrp_source_1, 0), (self.blocks_stream_to_vector_0, 0))


    def get_samp_rate(self):
        return self.samp_rate

    def set_samp_rate(self, samp_rate):
        self.samp_rate = samp_rate
        self.set_Divisor(self.intSize*(self.Noise_HighCut-self.Noise_LowCut)/self.samp_rate)
        self.set_Divisor_Signal(self.intSize*(2*self.Signal_Cut)/self.samp_rate)
        self.band_pass_filter_0.set_taps(firdes.complex_band_pass(1, self.samp_rate, self.Noise_LowCut, self.Noise_HighCut, 20e3, window.WIN_BLACKMAN, 6.76))
        self.filter_fft_low_pass_filter_0.set_taps(firdes.low_pass(1, self.samp_rate, 1.5e6, 5e3, window.WIN_BLACKMAN, 6.76))
        self.uhd_usrp_source_1.set_samp_rate(self.samp_rate)

    def get_intSize(self):
        return self.intSize

    def set_intSize(self, intSize):
        self.intSize = intSize
        self.set_Divisor(self.intSize*(self.Noise_HighCut-self.Noise_LowCut)/self.samp_rate)
        self.set_Divisor_Signal(self.intSize*(2*self.Signal_Cut)/self.samp_rate)
        self.blocks_moving_average_xx_0.set_length_and_scale(self.intSize, 1/self.Divisor_Signal)
        self.blocks_moving_average_xx_0_0.set_length_and_scale(self.intSize, 1/self.Divisor)

    def get_Signal_Cut(self):
        return self.Signal_Cut

    def set_Signal_Cut(self, Signal_Cut):
        self.Signal_Cut = Signal_Cut
        self.set_Divisor_Signal(self.intSize*(2*self.Signal_Cut)/self.samp_rate)

    def get_Noise_LowCut(self):
        return self.Noise_LowCut

    def set_Noise_LowCut(self, Noise_LowCut):
        self.Noise_LowCut = Noise_LowCut
        self.set_Divisor(self.intSize*(self.Noise_HighCut-self.Noise_LowCut)/self.samp_rate)
        self.band_pass_filter_0.set_taps(firdes.complex_band_pass(1, self.samp_rate, self.Noise_LowCut, self.Noise_HighCut, 20e3, window.WIN_BLACKMAN, 6.76))

    def get_Noise_HighCut(self):
        return self.Noise_HighCut

    def set_Noise_HighCut(self, Noise_HighCut):
        self.Noise_HighCut = Noise_HighCut
        self.set_Divisor(self.intSize*(self.Noise_HighCut-self.Noise_LowCut)/self.samp_rate)
        self.band_pass_filter_0.set_taps(firdes.complex_band_pass(1, self.samp_rate, self.Noise_LowCut, self.Noise_HighCut, 20e3, window.WIN_BLACKMAN, 6.76))

    def get_variable_function_probe_signal(self):
        return self.variable_function_probe_signal

    def set_variable_function_probe_signal(self, variable_function_probe_signal):
        self.variable_function_probe_signal = variable_function_probe_signal

    def get_variable_function_probe_noise(self):
        return self.variable_function_probe_noise

    def set_variable_function_probe_noise(self, variable_function_probe_noise):
        self.variable_function_probe_noise = variable_function_probe_noise

    def get_center_freq(self):
        return self.center_freq

    def set_center_freq(self, center_freq):
        self.center_freq = center_freq
        self.uhd_usrp_source_1.set_center_freq(self.center_freq, 0)

    def get_Divisor_Signal(self):
        return self.Divisor_Signal

    def set_Divisor_Signal(self, Divisor_Signal):
        self.Divisor_Signal = Divisor_Signal
        self.blocks_moving_average_xx_0.set_length_and_scale(self.intSize, 1/self.Divisor_Signal)

    def get_Divisor(self):
        return self.Divisor

    def set_Divisor(self, Divisor):
        self.Divisor = Divisor
        self.blocks_moving_average_xx_0_0.set_length_and_scale(self.intSize, 1/self.Divisor)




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