#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#
# SPDX-License-Identifier: GPL-3.0
#
# GNU Radio Python Flow Graph
# Title: DVB-S2 Tx/Rx Simulation
# Description: DVB-S2 Loopback Tx/Rx Simulation
# GNU Radio version: 3.10.9.2

from PyQt5 import Qt
from gnuradio import qtgui
from PyQt5 import QtCore
from gnuradio import analog
from gnuradio import blocks
import pmt
from gnuradio import dtv
from gnuradio import dvbs2rx
from gnuradio import filter
from gnuradio.filter import firdes
from gnuradio import gr
from gnuradio.fft import window
import sys
import signal
from PyQt5 import Qt
from gnuradio.eng_arg import eng_float, intx
from gnuradio import eng_notation
from gnuradio import uhd
import time
from math import pi, sqrt
import sip
import json
from argparse import ArgumentDefaultsHelpFormatter, ArgumentParser
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread



class dvbs2_tx_rx(gr.top_block, Qt.QWidget):

    def __init__(self, agc_gain=1, agc_rate=(1e-5), agc_ref=1, debug=0, frame_size='normal', freq_offset=1000, gold_code=0, in_file='../data/example.ts', modcod='8PSK3/5', pl_freq_est_period=20, rolloff=0.2, rrc_delay=25, rrc_nfilts=128, snr=10, sps=2, sym_rate=5000000, sym_sync_damping=1.0, sym_sync_loop_bw=0.0045):
        gr.top_block.__init__(self, "DVB-S2 Tx/Rx Simulation", catch_exceptions=True)
        Qt.QWidget.__init__(self)
        self.setWindowTitle("DVB-S2 Tx/Rx Simulation")
        qtgui.util.check_set_qss()
        try:
            self.setWindowIcon(Qt.QIcon.fromTheme('gnuradio-grc'))
        except BaseException as exc:
            print(f"Qt GUI: Could not set Icon: {str(exc)}", file=sys.stderr)
        self.top_scroll_layout = Qt.QVBoxLayout()
        self.setLayout(self.top_scroll_layout)
        self.top_scroll = Qt.QScrollArea()
        self.top_scroll.setFrameStyle(Qt.QFrame.NoFrame)
        self.top_scroll_layout.addWidget(self.top_scroll)
        self.top_scroll.setWidgetResizable(True)
        self.top_widget = Qt.QWidget()
        self.top_scroll.setWidget(self.top_widget)
        self.top_layout = Qt.QVBoxLayout(self.top_widget)
        self.top_grid_layout = Qt.QGridLayout()
        self.top_layout.addLayout(self.top_grid_layout)

        self.settings = Qt.QSettings("GNU Radio", "dvbs2_tx_rx")

        try:
            geometry = self.settings.value("geometry")
            if geometry:
                self.restoreGeometry(geometry)
        except BaseException as exc:
            print(f"Qt GUI: Could not restore geometry: {str(exc)}", file=sys.stderr)

        ##################################################
        # Parameters
        ##################################################
        self.agc_gain = agc_gain
        self.agc_rate = agc_rate
        self.agc_ref = agc_ref
        self.debug = debug
        self.frame_size = frame_size
        self.freq_offset = freq_offset
        self.gold_code = gold_code
        self.in_file = in_file
        self.modcod = modcod
        self.pl_freq_est_period = pl_freq_est_period
        self.rolloff = rolloff
        self.rrc_delay = rrc_delay
        self.rrc_nfilts = rrc_nfilts
        self.snr = snr
        self.sps = sps
        self.sym_rate = sym_rate
        self.sym_sync_damping = sym_sync_damping
        self.sym_sync_loop_bw = sym_sync_loop_bw

        ##################################################
        # Variables
        ##################################################
        self.esn0_db = esn0_db = snr
        self.code_rate = code_rate = modcod.upper().replace("8PSK", "").replace("QPSK", "")
        self.EsN0 = EsN0 = 10 ** (esn0_db / 10)
        self.Es = Es = 1
        self.samp_rate = samp_rate = sym_rate * sps
        self.qtgui_freq_offset = qtgui_freq_offset = freq_offset
        self.plheader_len = plheader_len = 90
        self.plframe_len = plframe_len = 33282
        self.pilot_len = pilot_len = int((360-1)/16)*36
        self.n_rrc_taps = n_rrc_taps = int(2*rrc_delay*sps) + 1
        self.constellation = constellation = modcod.replace(code_rate, "")
        self.N0 = N0 = Es / EsN0

        ##################################################
        # Blocks
        ##################################################

        self.tabs = Qt.QTabWidget()
        self.tabs_widget_0 = Qt.QWidget()
        self.tabs_layout_0 = Qt.QBoxLayout(Qt.QBoxLayout.TopToBottom, self.tabs_widget_0)
        self.tabs_grid_layout_0 = Qt.QGridLayout()
        self.tabs_layout_0.addLayout(self.tabs_grid_layout_0)
        self.tabs.addTab(self.tabs_widget_0, 'Simulation')
        self.tabs_widget_1 = Qt.QWidget()
        self.tabs_layout_1 = Qt.QBoxLayout(Qt.QBoxLayout.TopToBottom, self.tabs_widget_1)
        self.tabs_grid_layout_1 = Qt.QGridLayout()
        self.tabs_layout_1.addLayout(self.tabs_grid_layout_1)
        self.tabs.addTab(self.tabs_widget_1, 'Frequency Correction')
        self.tabs_widget_2 = Qt.QWidget()
        self.tabs_layout_2 = Qt.QBoxLayout(Qt.QBoxLayout.TopToBottom, self.tabs_widget_2)
        self.tabs_grid_layout_2 = Qt.QGridLayout()
        self.tabs_layout_2.addLayout(self.tabs_grid_layout_2)
        self.tabs.addTab(self.tabs_widget_2, 'Symbol Sync')
        self.tabs_widget_3 = Qt.QWidget()
        self.tabs_layout_3 = Qt.QBoxLayout(Qt.QBoxLayout.TopToBottom, self.tabs_widget_3)
        self.tabs_grid_layout_3 = Qt.QGridLayout()
        self.tabs_layout_3.addLayout(self.tabs_grid_layout_3)
        self.tabs.addTab(self.tabs_widget_3, 'Frame Recovery')
        self.tabs_widget_4 = Qt.QWidget()
        self.tabs_layout_4 = Qt.QBoxLayout(Qt.QBoxLayout.TopToBottom, self.tabs_widget_4)
        self.tabs_grid_layout_4 = Qt.QGridLayout()
        self.tabs_layout_4.addLayout(self.tabs_grid_layout_4)
        self.tabs.addTab(self.tabs_widget_4, 'Phase Recovery')
        self.top_grid_layout.addWidget(self.tabs, 0, 0, 1, 1)
        for r in range(0, 1):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(0, 1):
            self.top_grid_layout.setColumnStretch(c, 1)
        self.uhd_usrp_sink_0 = uhd.usrp_sink(
            ",".join(("type=x300,addr=10.10.23.5", '')),
            uhd.stream_args(
                cpu_format="fc32",
                args='',
                channels=list(range(0,1)),
            ),
            "",
        )
        self.uhd_usrp_sink_0.set_samp_rate(samp_rate)
        self.uhd_usrp_sink_0.set_time_unknown_pps(uhd.time_spec(0))

        self.uhd_usrp_sink_0.set_center_freq(3.5e9, 0)
        self.uhd_usrp_sink_0.set_antenna("TX/RX", 0)
        self.uhd_usrp_sink_0.set_gain(15, 0)
        self.qtgui_time_sink_x_1 = qtgui.time_sink_c(
            (plframe_len - pilot_len - plheader_len), #size
            sym_rate, #samp_rate
            "", #name
            1, #number of inputs
            None # parent
        )
        self.qtgui_time_sink_x_1.set_update_time(0.10)
        self.qtgui_time_sink_x_1.set_y_axis(-1, 1)

        self.qtgui_time_sink_x_1.set_y_label('PLFRAME Symbols', "")

        self.qtgui_time_sink_x_1.enable_tags(True)
        self.qtgui_time_sink_x_1.set_trigger_mode(qtgui.TRIG_MODE_FREE, qtgui.TRIG_SLOPE_POS, 0.0, 0, 0, "")
        self.qtgui_time_sink_x_1.enable_autoscale(True)
        self.qtgui_time_sink_x_1.enable_grid(True)
        self.qtgui_time_sink_x_1.enable_axis_labels(True)
        self.qtgui_time_sink_x_1.enable_control_panel(False)
        self.qtgui_time_sink_x_1.enable_stem_plot(False)


        labels = ['I', 'Q', 'Signal 3', 'Signal 4', 'Signal 5',
            'Signal 6', 'Signal 7', 'Signal 8', 'Signal 9', 'Signal 10']
        widths = [1, 1, 1, 1, 1,
            1, 1, 1, 1, 1]
        colors = ['blue', 'red', 'green', 'black', 'cyan',
            'magenta', 'yellow', 'dark red', 'dark green', 'dark blue']
        alphas = [1.0, 1.0, 1.0, 1.0, 1.0,
            1.0, 1.0, 1.0, 1.0, 1.0]
        styles = [1, 1, 1, 1, 1,
            1, 1, 1, 1, 1]
        markers = [-1, -1, -1, -1, -1,
            -1, -1, -1, -1, -1]


        for i in range(2):
            if len(labels[i]) == 0:
                if (i % 2 == 0):
                    self.qtgui_time_sink_x_1.set_line_label(i, "Re{{Data {0}}}".format(i/2))
                else:
                    self.qtgui_time_sink_x_1.set_line_label(i, "Im{{Data {0}}}".format(i/2))
            else:
                self.qtgui_time_sink_x_1.set_line_label(i, labels[i])
            self.qtgui_time_sink_x_1.set_line_width(i, widths[i])
            self.qtgui_time_sink_x_1.set_line_color(i, colors[i])
            self.qtgui_time_sink_x_1.set_line_style(i, styles[i])
            self.qtgui_time_sink_x_1.set_line_marker(i, markers[i])
            self.qtgui_time_sink_x_1.set_line_alpha(i, alphas[i])

        self._qtgui_time_sink_x_1_win = sip.wrapinstance(self.qtgui_time_sink_x_1.qwidget(), Qt.QWidget)
        self.tabs_layout_3.addWidget(self._qtgui_time_sink_x_1_win)
        self.qtgui_freq_sink_x_0 = qtgui.freq_sink_c(
            1024, #size
            window.WIN_BLACKMAN_hARRIS, #wintype
            0, #fc
            samp_rate, #bw
            "Frequency Correction", #name
            2,
            None # parent
        )
        self.qtgui_freq_sink_x_0.set_update_time(0.10)
        self.qtgui_freq_sink_x_0.set_y_axis((-140), 10)
        self.qtgui_freq_sink_x_0.set_y_label('Relative Gain', 'dB')
        self.qtgui_freq_sink_x_0.set_trigger_mode(qtgui.TRIG_MODE_FREE, 0.0, 0, "")
        self.qtgui_freq_sink_x_0.enable_autoscale(False)
        self.qtgui_freq_sink_x_0.enable_grid(True)
        self.qtgui_freq_sink_x_0.set_fft_average(0.05)
        self.qtgui_freq_sink_x_0.enable_axis_labels(True)
        self.qtgui_freq_sink_x_0.enable_control_panel(False)
        self.qtgui_freq_sink_x_0.set_fft_window_normalized(False)



        labels = ['Before', 'After', '', '', '',
            '', '', '', '', '']
        widths = [1, 1, 1, 1, 1,
            1, 1, 1, 1, 1]
        colors = ["blue", "red", "green", "black", "cyan",
            "magenta", "yellow", "dark red", "dark green", "dark blue"]
        alphas = [1.0, 1.0, 1.0, 1.0, 1.0,
            1.0, 1.0, 1.0, 1.0, 1.0]

        for i in range(2):
            if len(labels[i]) == 0:
                self.qtgui_freq_sink_x_0.set_line_label(i, "Data {0}".format(i))
            else:
                self.qtgui_freq_sink_x_0.set_line_label(i, labels[i])
            self.qtgui_freq_sink_x_0.set_line_width(i, widths[i])
            self.qtgui_freq_sink_x_0.set_line_color(i, colors[i])
            self.qtgui_freq_sink_x_0.set_line_alpha(i, alphas[i])

        self._qtgui_freq_sink_x_0_win = sip.wrapinstance(self.qtgui_freq_sink_x_0.qwidget(), Qt.QWidget)
        self.tabs_layout_1.addWidget(self._qtgui_freq_sink_x_0_win)
        self._qtgui_freq_offset_range = qtgui.Range(-sym_rate/4, sym_rate/4, 1e3, freq_offset, 200)
        self._qtgui_freq_offset_win = qtgui.RangeWidget(self._qtgui_freq_offset_range, self.set_qtgui_freq_offset, "Frequency Offset (Hz)", "counter_slider", float, QtCore.Qt.Horizontal)
        self.tabs_layout_0.addWidget(self._qtgui_freq_offset_win)
        self.qtgui_const_sink_x_1_0 = qtgui.const_sink_c(
            1024, #size
            "Symbol Sync Output", #name
            1, #number of inputs
            None # parent
        )
        self.qtgui_const_sink_x_1_0.set_update_time(0.10)
        self.qtgui_const_sink_x_1_0.set_y_axis((-2), 2)
        self.qtgui_const_sink_x_1_0.set_x_axis((-2), 2)
        self.qtgui_const_sink_x_1_0.set_trigger_mode(qtgui.TRIG_MODE_FREE, qtgui.TRIG_SLOPE_POS, 0.0, 0, "")
        self.qtgui_const_sink_x_1_0.enable_autoscale(False)
        self.qtgui_const_sink_x_1_0.enable_grid(False)
        self.qtgui_const_sink_x_1_0.enable_axis_labels(True)

        self.qtgui_const_sink_x_1_0.disable_legend()

        labels = ['', '', '', '', '',
            '', '', '', '', '']
        widths = [1, 1, 1, 1, 1,
            1, 1, 1, 1, 1]
        colors = ["blue", "red", "red", "red", "red",
            "red", "red", "red", "red", "red"]
        styles = [0, 0, 0, 0, 0,
            0, 0, 0, 0, 0]
        markers = [0, 0, 0, 0, 0,
            0, 0, 0, 0, 0]
        alphas = [1.0, 1.0, 1.0, 1.0, 1.0,
            1.0, 1.0, 1.0, 1.0, 1.0]

        for i in range(1):
            if len(labels[i]) == 0:
                self.qtgui_const_sink_x_1_0.set_line_label(i, "Data {0}".format(i))
            else:
                self.qtgui_const_sink_x_1_0.set_line_label(i, labels[i])
            self.qtgui_const_sink_x_1_0.set_line_width(i, widths[i])
            self.qtgui_const_sink_x_1_0.set_line_color(i, colors[i])
            self.qtgui_const_sink_x_1_0.set_line_style(i, styles[i])
            self.qtgui_const_sink_x_1_0.set_line_marker(i, markers[i])
            self.qtgui_const_sink_x_1_0.set_line_alpha(i, alphas[i])

        self._qtgui_const_sink_x_1_0_win = sip.wrapinstance(self.qtgui_const_sink_x_1_0.qwidget(), Qt.QWidget)
        self.tabs_layout_2.addWidget(self._qtgui_const_sink_x_1_0_win)
        self.qtgui_const_sink_x_1 = qtgui.const_sink_c(
            1024, #size
            "PL Sync Output", #name
            1, #number of inputs
            None # parent
        )
        self.qtgui_const_sink_x_1.set_update_time(0.10)
        self.qtgui_const_sink_x_1.set_y_axis((-2), 2)
        self.qtgui_const_sink_x_1.set_x_axis((-2), 2)
        self.qtgui_const_sink_x_1.set_trigger_mode(qtgui.TRIG_MODE_FREE, qtgui.TRIG_SLOPE_POS, 0.0, 0, "")
        self.qtgui_const_sink_x_1.enable_autoscale(False)
        self.qtgui_const_sink_x_1.enable_grid(False)
        self.qtgui_const_sink_x_1.enable_axis_labels(True)

        self.qtgui_const_sink_x_1.disable_legend()

        labels = ['', '', '', '', '',
            '', '', '', '', '']
        widths = [1, 1, 1, 1, 1,
            1, 1, 1, 1, 1]
        colors = ["blue", "red", "red", "red", "red",
            "red", "red", "red", "red", "red"]
        styles = [0, 0, 0, 0, 0,
            0, 0, 0, 0, 0]
        markers = [0, 0, 0, 0, 0,
            0, 0, 0, 0, 0]
        alphas = [1.0, 1.0, 1.0, 1.0, 1.0,
            1.0, 1.0, 1.0, 1.0, 1.0]

        for i in range(1):
            if len(labels[i]) == 0:
                self.qtgui_const_sink_x_1.set_line_label(i, "Data {0}".format(i))
            else:
                self.qtgui_const_sink_x_1.set_line_label(i, labels[i])
            self.qtgui_const_sink_x_1.set_line_width(i, widths[i])
            self.qtgui_const_sink_x_1.set_line_color(i, colors[i])
            self.qtgui_const_sink_x_1.set_line_style(i, styles[i])
            self.qtgui_const_sink_x_1.set_line_marker(i, markers[i])
            self.qtgui_const_sink_x_1.set_line_alpha(i, alphas[i])

        self._qtgui_const_sink_x_1_win = sip.wrapinstance(self.qtgui_const_sink_x_1.qwidget(), Qt.QWidget)
        self.tabs_layout_4.addWidget(self._qtgui_const_sink_x_1_win)
        self.interp_fir_filter_xxx_0 = filter.interp_fir_filter_ccf((int(sps / 2)), firdes.root_raised_cosine(sps, samp_rate, sym_rate, rolloff, n_rrc_taps))
        self.interp_fir_filter_xxx_0.declare_sample_delay(0)
        self._esn0_db_range = qtgui.Range(0, 20, 0.1, snr, 200)
        self._esn0_db_win = qtgui.RangeWidget(self._esn0_db_range, self.set_esn0_db, "Es/N0 (dB)", "counter_slider", float, QtCore.Qt.Horizontal)
        self.tabs_layout_0.addWidget(self._esn0_db_win)
        self.dvbs2rx_xfecframe_demapper_cb_0 = dvbs2rx.xfecframe_demapper_cb(
          *dvbs2rx.params.translate("DVB-S2", frame_size, code_rate,
          constellation)[1:])
        self.dvbs2rx_symbol_sync_cc_0 = dvbs2rx.symbol_sync_cc(sps, sym_sync_loop_bw, sym_sync_damping, rolloff, rrc_delay, rrc_nfilts, 0)
        self.dvbs2rx_rotator_cc_0 = dvbs2rx.rotator_cc(0, True)
        self.dvbs2rx_plsync_cc_0 = dvbs2rx.plsync_cc(gold_code, pl_freq_est_period, sps, debug, True, True, 0xFFFFFFFFFFFFFFFF, 0xFFFFFFFFFFFFFFFF)
        self.dvbs2rx_ldpc_decoder_bb_0 = dvbs2rx.ldpc_decoder_bb(
            *dvbs2rx.params.translate('DVB-S2',
                frame_size,
                code_rate,
                constellation
            ),
            dvbs2rx.OM_MESSAGE,
            dvbs2rx.INFO_OFF,
            25,
            debug)
        self.dvbs2rx_bch_decoder_bb_0 = dvbs2rx.bch_decoder_bb(
            *dvbs2rx.params.translate('DVB-S2',
                frame_size,
                code_rate
            ),
            dvbs2rx.OM_MESSAGE,
            debug)
        self.dvbs2rx_bbdescrambler_bb_0 = dvbs2rx.bbdescrambler_bb(
            *dvbs2rx.params.translate('DVB-S2',
                frame_size,
                code_rate
            )
        )
        self.dvbs2rx_bbdeheader_bb_0 = dvbs2rx.bbdeheader_bb(
            *dvbs2rx.params.translate('DVB-S2',
                frame_size,
                code_rate
            ),
            debug
        )
        self.dtv_dvbs2_physical_cc_0 = dtv.dvbs2_physical_cc(
            dtv.FECFRAME_NORMAL,
            dtv.C3_5,
            dtv.MOD_8PSK,
            dtv.PILOTS_ON,
            0)
        self.dtv_dvbs2_modulator_bc_0 = dtv.dvbs2_modulator_bc(
            dtv.FECFRAME_NORMAL,
            dtv.C3_5,
            dtv.MOD_8PSK,
            dtv.INTERPOLATION_OFF)
        self.dtv_dvbs2_interleaver_bb_0 = dtv.dvbs2_interleaver_bb(
            dtv.FECFRAME_NORMAL,
            dtv.C3_5,
            dtv.MOD_8PSK)
        self.dtv_dvb_ldpc_bb_0 = dtv.dvb_ldpc_bb(
            dtv.STANDARD_DVBS2,
            dtv.FECFRAME_NORMAL,
            dtv.C3_5,
            dtv.MOD_OTHER)
        self.dtv_dvb_bch_bb_0 = dtv.dvb_bch_bb(
            dtv.STANDARD_DVBS2,
            dtv.FECFRAME_NORMAL,
            dtv.C3_5
            )
        self.dtv_dvb_bbscrambler_bb_0 = dtv.dvb_bbscrambler_bb(
            dtv.STANDARD_DVBS2,
            dtv.FECFRAME_NORMAL,
            dtv.C3_5
            )
        self.dtv_dvb_bbheader_bb_0 = dtv.dvb_bbheader_bb(
        dtv.STANDARD_DVBS2,
        dtv.FECFRAME_NORMAL,
        dtv.C3_5,
        dtv.RO_0_20,
        dtv.INPUTMODE_NORMAL,
        dtv.INBAND_OFF,
        168,
        4000000)
        self.blocks_throttle_0 = blocks.throttle(gr.sizeof_gr_complex*1, samp_rate,True)
        self.blocks_file_source_0_0 = blocks.file_source(gr.sizeof_char*1, '/root/thefuryclip.ts', True, 0, 0)
        self.blocks_file_source_0_0.set_begin_tag(pmt.PMT_NIL)
        self.blocks_file_sink_0 = blocks.file_sink(gr.sizeof_char*1, '/root/file.ts', False)
        self.blocks_file_sink_0.set_unbuffered(False)
        self.analog_agc_xx_0 = analog.agc_cc(agc_rate, agc_ref, agc_gain, 65536)


        ##################################################
        # Connections
        ##################################################
        self.msg_connect((self.dvbs2rx_ldpc_decoder_bb_0, 'llr_pdu'), (self.dvbs2rx_xfecframe_demapper_cb_0, 'llr_pdu'))
        self.msg_connect((self.dvbs2rx_plsync_cc_0, 'rotator_phase_inc'), (self.dvbs2rx_rotator_cc_0, 'cmd'))
        self.connect((self.analog_agc_xx_0, 0), (self.dvbs2rx_rotator_cc_0, 0))
        self.connect((self.analog_agc_xx_0, 0), (self.qtgui_freq_sink_x_0, 0))
        self.connect((self.blocks_file_source_0_0, 0), (self.dtv_dvb_bbheader_bb_0, 0))
        self.connect((self.blocks_throttle_0, 0), (self.analog_agc_xx_0, 0))
        self.connect((self.blocks_throttle_0, 0), (self.uhd_usrp_sink_0, 0))
        self.connect((self.dtv_dvb_bbheader_bb_0, 0), (self.dtv_dvb_bbscrambler_bb_0, 0))
        self.connect((self.dtv_dvb_bbscrambler_bb_0, 0), (self.dtv_dvb_bch_bb_0, 0))
        self.connect((self.dtv_dvb_bch_bb_0, 0), (self.dtv_dvb_ldpc_bb_0, 0))
        self.connect((self.dtv_dvb_ldpc_bb_0, 0), (self.dtv_dvbs2_interleaver_bb_0, 0))
        self.connect((self.dtv_dvbs2_interleaver_bb_0, 0), (self.dtv_dvbs2_modulator_bc_0, 0))
        self.connect((self.dtv_dvbs2_modulator_bc_0, 0), (self.dtv_dvbs2_physical_cc_0, 0))
        self.connect((self.dtv_dvbs2_physical_cc_0, 0), (self.interp_fir_filter_xxx_0, 0))
        self.connect((self.dvbs2rx_bbdeheader_bb_0, 0), (self.blocks_file_sink_0, 0))
        self.connect((self.dvbs2rx_bbdescrambler_bb_0, 0), (self.dvbs2rx_bbdeheader_bb_0, 0))
        self.connect((self.dvbs2rx_bch_decoder_bb_0, 0), (self.dvbs2rx_bbdescrambler_bb_0, 0))
        self.connect((self.dvbs2rx_ldpc_decoder_bb_0, 0), (self.dvbs2rx_bch_decoder_bb_0, 0))
        self.connect((self.dvbs2rx_plsync_cc_0, 0), (self.dvbs2rx_xfecframe_demapper_cb_0, 0))
        self.connect((self.dvbs2rx_plsync_cc_0, 0), (self.qtgui_const_sink_x_1, 0))
        self.connect((self.dvbs2rx_plsync_cc_0, 0), (self.qtgui_time_sink_x_1, 0))
        self.connect((self.dvbs2rx_rotator_cc_0, 0), (self.dvbs2rx_symbol_sync_cc_0, 0))
        self.connect((self.dvbs2rx_rotator_cc_0, 0), (self.qtgui_freq_sink_x_0, 1))
        self.connect((self.dvbs2rx_symbol_sync_cc_0, 0), (self.dvbs2rx_plsync_cc_0, 0))
        self.connect((self.dvbs2rx_symbol_sync_cc_0, 0), (self.qtgui_const_sink_x_1_0, 0))
        self.connect((self.dvbs2rx_xfecframe_demapper_cb_0, 0), (self.dvbs2rx_ldpc_decoder_bb_0, 0))
        self.connect((self.interp_fir_filter_xxx_0, 0), (self.blocks_throttle_0, 0))
        self.bbdeheader = self.dvbs2rx_bbdeheader_bb_0
        self.bch_decoder = self.dvbs2rx_bch_decoder_bb_0
        self.ldpc_decoder = self.dvbs2rx_ldpc_decoder_bb_0
        self.xfecframe_demapper = self.dvbs2rx_xfecframe_demapper_cb_0
        self.plsync = self.dvbs2rx_plsync_cc_0


    def closeEvent(self, event):
        self.settings = Qt.QSettings("GNU Radio", "dvbs2_tx_rx")
        self.settings.setValue("geometry", self.saveGeometry())
        self.stop()
        self.wait()

        event.accept()

    def get_agc_gain(self):
        return self.agc_gain

    def set_agc_gain(self, agc_gain):
        self.agc_gain = agc_gain
        self.analog_agc_xx_0.set_gain(self.agc_gain)

    def get_agc_rate(self):
        return self.agc_rate

    def set_agc_rate(self, agc_rate):
        self.agc_rate = agc_rate
        self.analog_agc_xx_0.set_rate(self.agc_rate)

    def get_agc_ref(self):
        return self.agc_ref

    def set_agc_ref(self, agc_ref):
        self.agc_ref = agc_ref
        self.analog_agc_xx_0.set_reference(self.agc_ref)

    def get_debug(self):
        return self.debug

    def set_debug(self, debug):
        self.debug = debug

    def get_frame_size(self):
        return self.frame_size

    def set_frame_size(self, frame_size):
        self.frame_size = frame_size

    def get_freq_offset(self):
        return self.freq_offset

    def set_freq_offset(self, freq_offset):
        self.freq_offset = freq_offset
        self.set_qtgui_freq_offset(self.freq_offset)

    def get_gold_code(self):
        return self.gold_code

    def set_gold_code(self, gold_code):
        self.gold_code = gold_code

    def get_in_file(self):
        return self.in_file

    def set_in_file(self, in_file):
        self.in_file = in_file

    def get_modcod(self):
        return self.modcod

    def set_modcod(self, modcod):
        self.modcod = modcod

    def get_pl_freq_est_period(self):
        return self.pl_freq_est_period

    def set_pl_freq_est_period(self, pl_freq_est_period):
        self.pl_freq_est_period = pl_freq_est_period

    def get_rolloff(self):
        return self.rolloff

    def set_rolloff(self, rolloff):
        self.rolloff = rolloff
        self.interp_fir_filter_xxx_0.set_taps(firdes.root_raised_cosine(self.sps, self.samp_rate, self.sym_rate, self.rolloff, self.n_rrc_taps))

    def get_rrc_delay(self):
        return self.rrc_delay

    def set_rrc_delay(self, rrc_delay):
        self.rrc_delay = rrc_delay
        self.set_n_rrc_taps(int(2*self.rrc_delay*self.sps) + 1)

    def get_rrc_nfilts(self):
        return self.rrc_nfilts

    def set_rrc_nfilts(self, rrc_nfilts):
        self.rrc_nfilts = rrc_nfilts

    def get_snr(self):
        return self.snr

    def set_snr(self, snr):
        self.snr = snr
        self.set_esn0_db(self.snr)

    def get_sps(self):
        return self.sps

    def set_sps(self, sps):
        self.sps = sps
        self.set_n_rrc_taps(int(2*self.rrc_delay*self.sps) + 1)
        self.set_samp_rate(self.sym_rate * self.sps)
        self.interp_fir_filter_xxx_0.set_taps(firdes.root_raised_cosine(self.sps, self.samp_rate, self.sym_rate, self.rolloff, self.n_rrc_taps))

    def get_sym_rate(self):
        return self.sym_rate

    def set_sym_rate(self, sym_rate):
        self.sym_rate = sym_rate
        self.set_samp_rate(self.sym_rate * self.sps)
        self.interp_fir_filter_xxx_0.set_taps(firdes.root_raised_cosine(self.sps, self.samp_rate, self.sym_rate, self.rolloff, self.n_rrc_taps))
        self.qtgui_time_sink_x_1.set_samp_rate(self.sym_rate)

    def get_sym_sync_damping(self):
        return self.sym_sync_damping

    def set_sym_sync_damping(self, sym_sync_damping):
        self.sym_sync_damping = sym_sync_damping

    def get_sym_sync_loop_bw(self):
        return self.sym_sync_loop_bw

    def set_sym_sync_loop_bw(self, sym_sync_loop_bw):
        self.sym_sync_loop_bw = sym_sync_loop_bw

    def get_esn0_db(self):
        return self.esn0_db

    def set_esn0_db(self, esn0_db):
        self.esn0_db = esn0_db
        self.set_EsN0(10 ** (self.esn0_db / 10))

    def get_code_rate(self):
        return self.code_rate

    def set_code_rate(self, code_rate):
        self.code_rate = code_rate
        self.set_constellation(modcod.replace(self.code_rate, ""))

    def get_EsN0(self):
        return self.EsN0

    def set_EsN0(self, EsN0):
        self.EsN0 = EsN0
        self.set_N0(self.Es / self.EsN0)

    def get_Es(self):
        return self.Es

    def set_Es(self, Es):
        self.Es = Es
        self.set_N0(self.Es / self.EsN0)

    def get_samp_rate(self):
        return self.samp_rate

    def set_samp_rate(self, samp_rate):
        self.samp_rate = samp_rate
        self.blocks_throttle_0.set_sample_rate(self.samp_rate)
        self.interp_fir_filter_xxx_0.set_taps(firdes.root_raised_cosine(self.sps, self.samp_rate, self.sym_rate, self.rolloff, self.n_rrc_taps))
        self.qtgui_freq_sink_x_0.set_frequency_range(0, self.samp_rate)
        self.uhd_usrp_sink_0.set_samp_rate(self.samp_rate)

    def get_qtgui_freq_offset(self):
        return self.qtgui_freq_offset

    def set_qtgui_freq_offset(self, qtgui_freq_offset):
        self.qtgui_freq_offset = qtgui_freq_offset

    def get_plheader_len(self):
        return self.plheader_len

    def set_plheader_len(self, plheader_len):
        self.plheader_len = plheader_len

    def get_plframe_len(self):
        return self.plframe_len

    def set_plframe_len(self, plframe_len):
        self.plframe_len = plframe_len

    def get_pilot_len(self):
        return self.pilot_len

    def set_pilot_len(self, pilot_len):
        self.pilot_len = pilot_len

    def get_n_rrc_taps(self):
        return self.n_rrc_taps

    def set_n_rrc_taps(self, n_rrc_taps):
        self.n_rrc_taps = n_rrc_taps
        self.interp_fir_filter_xxx_0.set_taps(firdes.root_raised_cosine(self.sps, self.samp_rate, self.sym_rate, self.rolloff, self.n_rrc_taps))

    def get_constellation(self):
        return self.constellation

    def set_constellation(self, constellation):
        self.constellation = constellation

    def get_N0(self):
        return self.N0

    def set_N0(self, N0):
        self.N0 = N0


    def setStyleSheetFromFile(self, theme):
        try:
            prefixes = [gr.prefix(), "/usr/local", "/usr"]
            found = False
            for prefix in prefixes:
                filename = os.path.join(prefix, "share", "gnuradio", "themes",
                                        theme)
                if os.path.exists(filename):
                    found = True
                    break
            if (not found):
                gr.log.error("Failed to locate theme {}".format(theme))
                return False
            with open(filename) as ss:
                self.setStyleSheet(ss.read())
        except Exception as e:
            gr.log.error(str(e))
            return False
        return True

    def get_stats(self):
        """Get relevant statistics from the receiver blocks"""

        # FEC stats
        fec_frames = self.bch_decoder.get_frame_count()
        fec_errors = self.bch_decoder.get_error_count()
        has_fec_frames = fec_frames > 0
        fec_fer = (fec_errors / fec_frames) if has_fec_frames else None

        post_decoder_snr = self.xfecframe_demapper.get_snr() \
            if has_fec_frames else None
        ldpc_avg_trials = self.ldpc_decoder.get_average_trials() \
            if has_fec_frames else None

        # BBFRAME stats
        processed_bbframes = self.bbdeheader.get_bbframe_count()
        dropped_bbframes = self.bbdeheader.get_bbframe_drop_count()
        bbframe_gaps = self.bbdeheader.get_bbframe_gap_count()

        # MPEG TS stats
        mpeg_ts_packets = self.bbdeheader.get_packet_count()
        mpeg_ts_errors = self.bbdeheader.get_error_count()
        mpeg_ts_per = (mpeg_ts_errors /
                       mpeg_ts_packets) if mpeg_ts_packets > 0 else None

        # PL Sync stats
        locked = self.plsync.get_locked()
        locked_since = self.plsync.get_lock_time().isoformat() \
            if locked else None
        freq_offset_hz = self.plsync.get_freq_offset() * self.sym_rate

        return {
            "lock": self.plsync.get_locked(),
            "snr": post_decoder_snr,
            "plsync": {
                "coarse_freq_corr": self.plsync.get_coarse_freq_corr_state(),
                "freq_offset_hz": freq_offset_hz,
                "sof_count": self.plsync.get_sof_count(),
                "frame_count": {
                    'processed': self.plsync.get_frame_count(),
                    'rejected': self.plsync.get_rejected_count(),
                    'dummy': self.plsync.get_dummy_count()
                },
                "locked_since": locked_since
            },
            "fec": {
                "frames": fec_frames,
                "errors": fec_errors,
                "fer": fec_fer,
                "avg_ldpc_trials": ldpc_avg_trials
            },
            "bbframes": {
                "processed": processed_bbframes,
                "dropped": dropped_bbframes,
                "gaps": bbframe_gaps
            },
            "mpeg-ts": {
                "packets": mpeg_ts_packets,
                "errors": mpeg_ts_errors,
                "per": mpeg_ts_per
            }
        }



class MonitoringServer(BaseHTTPRequestHandler):
    """HTTP server for remote monitoring"""
    top_block = None  # trick to access the top block object

    def log_message(self, format, *args):
        gr.log.info("%s - %s" % (self.address_string(), format % args))

    def _set_headers(self):
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()

    def do_HEAD(self):
        self._set_headers()

    def do_GET(self):
        self._set_headers()
        self.wfile.write(json.dumps(self.top_block.get_stats()).encode())


def monitoring_server(top_block, port):
    """Launch the HTTP server listening on the given port"""
    server_address = ('', port)
    MonitoringServer.top_block = top_block
    httpd = HTTPServer(server_address, MonitoringServer)
    httpd.serve_forever()


def _log_simple(in_dict):
    line = "Lock={}".format(in_dict['lock'])

    if in_dict['lock']:
        snr = in_dict['snr']
        fer = in_dict['fec']['fer']
        per = in_dict['mpeg-ts']['per']

        line += "; "

        if snr is not None:
            line += "SNR={:.2f}; ".format(snr)

        line += "FECFRAMEs={:d}; ".format(in_dict['fec']['frames'])

        if fer is not None:
            line += "FER={:.1e}; ".format(fer)

        line += "TS Packets={:d}; ".format(in_dict['mpeg-ts']['packets'])

        if per is not None:
            line += "PER={:.1e}".format(per)

    return line


def _log_all(in_dict):
    version = StrictVersion(gr.version())
    # GR versions 3.10.0 to 3.10.1.1 (inclusive) take braces ("{" and "}") as
    # special characters denoting the string format, in which case they need to
    # be escaped as "{{" or "}}" (see the fmtlib docs). More recent versions of
    # GNU Radio fix this and do not require escaping.
    if version <= StrictVersion('3.10.1.1') and \
            version >= StrictVersion('3.10.0'):
        return json.dumps(in_dict).replace("{", "{{").replace("}", "}}")
    else:
        return json.dumps(in_dict)


def monitoring_loop(top_block, period=1, log_all=False):
    """Log the receiver stats dictionary periodically"""
    _logger = _log_all if log_all else _log_simple
    while (True):
        gr.log.info(_logger(top_block.get_stats()))
        time.sleep(period)


def argument_parser():
    description = 'DVB-S2 Loopback Tx/Rx Simulation'
    parser = ArgumentParser(description=description)
    parser.add_argument(
        "--agc-gain", dest="agc_gain", type=eng_float, default=eng_notation.num_to_str(float(1)),
        help="Set AGC gain [default=%(default)r]")
    parser.add_argument(
        "--agc-rate", dest="agc_rate", type=eng_float, default=eng_notation.num_to_str(float((1e-5))),
        help="Set AGC update rate [default=%(default)r]")
    parser.add_argument(
        "--agc-ref", dest="agc_ref", type=eng_float, default=eng_notation.num_to_str(float(1)),
        help="Set AGC's reference value [default=%(default)r]")
    parser.add_argument(
        "-d", "--debug", dest="debug", type=intx, default=0,
        help="Set debugging level [default=%(default)r]")
    parser.add_argument(
        "-f", "--frame-size", dest="frame_size", type=str, default='normal',
        help="Set FECFRAME size [default=%(default)r]")
    parser.add_argument(
        "--freq-offset", dest="freq_offset", type=eng_float, default=eng_notation.num_to_str(float(1000)),
        help="Set simulated carrier frequency offset in Hz [default=%(default)r]")
    parser.add_argument(
        "--gold-code", dest="gold_code", type=intx, default=0,
        help="Set Gold code [default=%(default)r]")
    parser.add_argument(
        "--in-file", dest="in_file", type=str, default='../data/example.ts',
        help="Set path to input file containing an MPEG TS stream [default=%(default)r]")
    parser.add_argument(
        "-m", "--modcod", dest="modcod", type=str, default='8PSK3/5',
        help="Set MODCOD [default=%(default)r]")
    parser.add_argument(
        "--pl-freq-est-period", dest="pl_freq_est_period", type=intx, default=20,
        help="Set PL synchronizer's frequency estimation period in frames [default=%(default)r]")
    parser.add_argument(
        "-r", "--rolloff", dest="rolloff", type=eng_float, default=eng_notation.num_to_str(float(0.2)),
        help="Set rolloff factor [default=%(default)r]")
    parser.add_argument(
        "--rrc-delay", dest="rrc_delay", type=intx, default=25,
        help="Set RRC filter delay in symbol periods [default=%(default)r]")
    parser.add_argument(
        "--rrc-nfilts", dest="rrc_nfilts", type=intx, default=128,
        help="Set number of branches on the polyphase RRC filter [default=%(default)r]")
    parser.add_argument(
        "--snr", dest="snr", type=eng_float, default=eng_notation.num_to_str(float(10)),
        help="Set starting SNR in dB [default=%(default)r]")
    parser.add_argument(
        "-o", "--sps", dest="sps", type=eng_float, default=eng_notation.num_to_str(float(2)),
        help="Set oversampling ratio in samples per symbol [default=%(default)r]")
    parser.add_argument(
        "-s", "--sym-rate", dest="sym_rate", type=intx, default=5000000,
        help="Set symbol rate in bauds [default=%(default)r]")
    parser.add_argument(
        "--sym-sync-damping", dest="sym_sync_damping", type=eng_float, default=eng_notation.num_to_str(float(1.0)),
        help="Set symbol synchronizer's damping factor [default=%(default)r]")
    parser.add_argument(
        "--sym-sync-loop-bw", dest="sym_sync_loop_bw", type=eng_float, default=eng_notation.num_to_str(float(0.0045)),
        help="Set symbol synchronizer's loop bandwidth [default=%(default)r]")

    mon_group = parser.add_argument_group('Monitoring Options')
    mon_group.add_argument("--log",
                           "--log-stats",
                           action='store_true',
                           default=False,
                           help="Log receiver metrics periodically")
    mon_group.add_argument(
        "--log-all",
        action='store_true',
        default=False,
        help="Log all available receiver metrics in JSON format")
    mon_group.add_argument("--log-period",
                           type=int,
                           default=1,
                           help="Logging periodicity in seconds")
    mon_group.add_argument("--mon-server",
                           action='store_true',
                           default=False,
                           help="Launch HTTP server for receiver monitoring")
    mon_group.add_argument("--mon-port",
                           type=int,
                           default=9004,
                           help="Port served by the monitoring server")

    return parser


def main(top_block_cls=dvbs2_tx_rx, options=None):
    if options is None:
        options = argument_parser().parse_args()

    qapp = Qt.QApplication(sys.argv)

    tb = top_block_cls(agc_gain=options.agc_gain, agc_rate=options.agc_rate, agc_ref=options.agc_ref, debug=options.debug, frame_size=options.frame_size, freq_offset=options.freq_offset, gold_code=options.gold_code, in_file=options.in_file, modcod=options.modcod, pl_freq_est_period=options.pl_freq_est_period, rolloff=options.rolloff, rrc_delay=options.rrc_delay, rrc_nfilts=options.rrc_nfilts, snr=options.snr, sps=options.sps, sym_rate=options.sym_rate, sym_sync_damping=options.sym_sync_damping, sym_sync_loop_bw=options.sym_sync_loop_bw)

    tb.start()
    if (options.log or options.log_all):
        logging_thread = Thread(target=monitoring_loop,
                                args=(tb, options.log_period, options.log_all),
                                daemon=True)
        logging_thread.start()

    if (options.mon_server):
        server_thread = Thread(target=monitoring_server,
                               args=(tb, options.mon_port),
                               daemon=True)
        server_thread.start()

    tb.show()

    def sig_handler(sig=None, frame=None):
        tb.stop()
        tb.wait()

        Qt.QApplication.quit()

    signal.signal(signal.SIGINT, sig_handler)
    signal.signal(signal.SIGTERM, sig_handler)

    timer = Qt.QTimer()
    timer.start(500)
    timer.timeout.connect(lambda: None)

    qapp.exec_()

if __name__ == '__main__':
    main()