# discretizer.py

def discretize_fft_sinr(sinr):
    if sinr < 5:
        return 0
    elif sinr < 7:
        return 1
    elif sinr < 8:
        return 2
    elif sinr < 9:
        return 3
    elif sinr < 10:
        return 4
    elif sinr < 11:
        return 5
    elif sinr < 12:
        return 6
    else:
        return 7

def discretize_ofdm_snr(snr):
    if snr < -5:
        return 0
    elif snr < -3:
        return 1
    elif snr < -1:
        return 2
    elif snr < 1:
        return 3
    elif snr < 2:
        return 3
    else:
        return 4

def discretize_dvb_per(per):
    if per < 1:
        return 0
    elif per < 3:
        return 1
    elif per < 5:
        return 2
    elif per < 10:
        return 3
    elif per < 15:
        return 4
    elif per < 30:
        return 5
    else:
        return 6

def discretize_cf(cf_mhz):
    return int(cf_mhz - 3492)
