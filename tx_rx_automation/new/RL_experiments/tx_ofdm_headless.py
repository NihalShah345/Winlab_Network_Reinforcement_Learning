#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# GNU Radio 3.8 OFDM transmitter – command‑line (no GUI)

import sys, time, signal, numpy
from argparse import ArgumentParser
from gnuradio import gr, blocks, digital, fft, uhd
from gnuradio.eng_arg import eng_float


class tx_ofdm(gr.top_block):
    def __init__(self, cf=3.5e9, packet_len=96, samp_rate=10e6, tx_gain=0.0):
        gr.top_block.__init__(self, "OFDM Tx (headless)")

        # ------------------------------------------------------------------
        # Parameters
        # ------------------------------------------------------------------
        self.cf         = cf
        self.samp_rate  = samp_rate
        self.packet_len = int(packet_len)
        self.tx_gain    = float(tx_gain)

        # ------------------------------------------------------------------
        # Constants
        # ------------------------------------------------------------------
        self.length_tag_key  = "packet_len"
        self.fft_len         = 64
        self.rolloff         = 0
        self.occupied_carriers = (list(range(-26, 0)) + list(range(1, 27)),)
        self.pilot_carriers  = ((-21, -7, 7, 21,),)
        self.pilot_symbols   = ((1, 1, 1, -1,),)
        self.sync_word1 = [0.,0.,0.,0.,0.,0.,0.,1.41421356,0.,-1.41421356,0.,1.41421356,
                           0.,-1.41421356,0.,-1.41421356,0.,-1.41421356,0.,1.41421356,0.,
                           -1.41421356,0.,1.41421356,0.,-1.41421356,0.,-1.41421356,0.,
                           -1.41421356,0.,-1.41421356,0.,1.41421356,0.,-1.41421356,0.,
                           1.41421356,0.,1.41421356,0.,1.41421356,0.,-1.41421356,0.,
                           1.41421356,0.,1.41421356,0.,1.41421356,0.,-1.41421356,0.,
                           1.41421356,0.,1.41421356,0.,1.41421356,0.,0.,0.,0.,0.,0.]
        self.sync_word2 = [0,0,0,0,0,0,-1,-1,-1,-1,1,1,-1,-1,-1,1,-1,1,1,1,1,1,-1,-1,
                           -1,-1,-1,1,-1,-1,1,-1,0,1,-1,1,1,1,-1,1,1,1,-1,1,1,1,1,-1,
                           1,-1,-1,-1,1,-1,1,-1,-1,-1,-1,0,0,0,0,0]

        # ------------------------------------------------------------------
        # Modems & header format
        # ------------------------------------------------------------------
        self.payload_mod = digital.constellation_bpsk()
        self.header_mod  = digital.constellation_bpsk()
        self.hdr_format  = digital.header_format_ofdm(
            self.occupied_carriers, 1, self.length_tag_key
        )

        # ------------------------------------------------------------------
        # Blocks
        # ------------------------------------------------------------------
        self.random_src = blocks.vector_source_b(
            list(map(int, numpy.random.randint(0, 255, 1000))), True
        )
        self.stream2tag = blocks.stream_to_tagged_stream(
            gr.sizeof_char, 1, self.packet_len, self.length_tag_key
        )

        # ** FIXED LINE **  — only two positional args: check=False, length_tag_key
        self.crc32_bb   = digital.crc32_bb(False, self.length_tag_key)

        self.repack_pay = blocks.repack_bits_bb(
            8, self.payload_mod.bits_per_symbol(), self.length_tag_key,
            False, gr.GR_LSB_FIRST
        )
        self.payload_map = digital.chunks_to_symbols_bc(
            self.payload_mod.points(), 1
        )

        self.proto_fmt = digital.protocol_formatter_bb(
            self.hdr_format, self.length_tag_key
        )
        self.repack_hdr = blocks.repack_bits_bb(
            8, 1, self.length_tag_key, False, gr.GR_LSB_FIRST
        )
        self.header_map = digital.chunks_to_symbols_bc(
            self.header_mod.points(), 1
        )

        self.ts_mux = blocks.tagged_stream_mux(
            gr.sizeof_gr_complex, self.length_tag_key, 0
        )
        self.carrier_alloc = digital.ofdm_carrier_allocator_cvc(
            self.fft_len, self.occupied_carriers, self.pilot_carriers,
            self.pilot_symbols, (self.sync_word1, self.sync_word2),
            self.length_tag_key, True
        )
        self.fft = fft.fft_vcc(self.fft_len, False, (), True, 1)
        self.cyclic_prefix = digital.ofdm_cyclic_prefixer(
            self.fft_len, self.fft_len + self.fft_len // 4,
            self.rolloff, self.length_tag_key
        )
        self.scale = blocks.multiply_const_cc(0.1)
        self.tag_gate = blocks.tag_gate(gr.sizeof_gr_complex, False)
        self.tag_gate.set_single_key("")

        # USRP
        self.usrp_sink = uhd.usrp_sink(
            ",".join(("type=b200", "")),
            uhd.stream_args(cpu_format="fc32", channels=[0]),
            ""
        )
        self.usrp_sink.set_center_freq(self.cf, 0)
        self.usrp_sink.set_samp_rate(self.samp_rate)
        self.usrp_sink.set_bandwidth(self.samp_rate, 0)
        self.usrp_sink.set_normalized_gain(self.tx_gain, 0)
        self.usrp_sink.set_antenna('TX/RX', 0)

        # ------------------------------------------------------------------
        # Connections
        # ------------------------------------------------------------------
        self.connect(self.random_src,      self.stream2tag)
        self.connect(self.stream2tag,      self.crc32_bb)
        self.connect(self.crc32_bb,        self.repack_pay)
        self.connect(self.crc32_bb,        self.proto_fmt)
        self.connect(self.repack_pay,      self.payload_map)
        self.connect(self.proto_fmt,       self.repack_hdr)
        self.connect(self.repack_hdr,      self.header_map)
        self.connect(self.header_map, (self.ts_mux, 0))
        self.connect(self.payload_map,(self.ts_mux, 1))
        self.connect(self.ts_mux,          self.carrier_alloc)
        self.connect(self.carrier_alloc,   self.fft)
        self.connect(self.fft,             self.cyclic_prefix)
        self.connect(self.cyclic_prefix,   self.scale)
        self.connect(self.scale,           self.tag_gate)
        self.connect(self.tag_gate,        self.usrp_sink)

    def set_tx_gain(self, g):
        self.tx_gain = float(g)
        self.usrp_sink.set_normalized_gain(self.tx_gain, 0)


# ----------------------------------------------------------------------
# CLI boilerplate
# ----------------------------------------------------------------------
def arg_parser():
    p = ArgumentParser(description="Headless OFDM transmitter")
    p.add_argument("--cf",        type=eng_float, default="3.5G",  help="Center frequency")
    p.add_argument("--samp-rate", type=eng_float, default="10.0M", help="Sample rate")
    p.add_argument("--packet-len",type=eng_float, default="96.0",  help="Payload bytes")
    p.add_argument("--tx-gain",   type=float,     default=0.0,     help="Normalized TX gain 0‑1")
    return p


def main():
    tb = None

    def quit_handler(sig=None, frame=None):
        nonlocal tb
        print("\nStopping…")
        if tb is not None:
            try:
                tb.stop()
                tb.wait()
                del tb
                time.sleep(1)
            except Exception as e:
                print(f"Error during shutdown: {e}")
        sys.exit(0)

    signal.signal(signal.SIGINT, quit_handler)
    signal.signal(signal.SIGTERM, quit_handler)

    try:
        opts = arg_parser().parse_args()
        tb = tx_ofdm(cf=opts.cf, samp_rate=opts.samp_rate,
                     packet_len=opts.packet_len, tx_gain=opts.tx_gain)

        print("OFDM TX running – Ctrl‑C to stop.")
        tb.start()
        while True:
            time.sleep(1)

    except Exception as e:
        print(f"Unhandled exception: {e}")
        quit_handler()


if __name__ == "__main__":
    main()

