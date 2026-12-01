#!/usr/bin/env python3
"""Antenna beam width at the MP-3000A channel frequencies.

Table 2-1 of the Operator's Manual (MCM-C, February 2018) gives the full
width at half power at the two edges of each band:

    22 GHz  6.3 deg     30 GHz  4.9 deg
    51 GHz  2.5 deg     59 GHz  2.4 deg

K band (22–30 GHz) and V band (51–59 GHz) are separate antennas (Appendix N),
so the width is interpolated inside each band and is left undefined between
them. The channel list below is the 35-channel set used with this instrument.
"""

import numpy as np


# Table 2-1, full width half power beam width (degrees).
K_BAND_GHZ = np.array([22.0, 30.0])
K_BAND_DEG = np.array([6.3, 4.9])
V_BAND_GHZ = np.array([51.0, 59.0])
V_BAND_DEG = np.array([2.5, 2.4])

# K-band and V-band channels, in GHz.
CHANNELS_GHZ = np.array([
    22.000, 22.234, 22.500, 23.000, 23.034, 23.500, 23.834, 24.000,
    24.500, 25.000, 25.500, 26.000, 26.234, 26.500, 27.000, 27.500,
    28.000, 28.500, 29.000, 29.500, 30.000,
    51.248, 51.760, 52.280, 52.804, 53.336, 53.848, 54.400,
    54.940, 55.500, 56.020, 56.660, 57.288, 57.964, 58.800,
])


def beamwidth_deg(frequency_ghz):
    """Linear beam width (degrees) inside K band or V band.

    A frequency outside 22–30 GHz and 51–59 GHz is NaN.
    """

    freq = np.asarray(frequency_ghz, dtype=float)
    scalar = freq.ndim == 0
    freq = np.atleast_1d(freq)
    width = np.full(freq.shape, np.nan, dtype=float)
    k_band = (freq >= K_BAND_GHZ[0]) & (freq <= K_BAND_GHZ[-1])
    v_band = (freq >= V_BAND_GHZ[0]) & (freq <= V_BAND_GHZ[-1])
    width[k_band] = np.interp(freq[k_band], K_BAND_GHZ, K_BAND_DEG)
    width[v_band] = np.interp(freq[v_band], V_BAND_GHZ, V_BAND_DEG)
    if scalar:
        return float(width[0])
    return width


def main():
    import matplotlib.pyplot as plt

    width = beamwidth_deg(CHANNELS_GHZ)
    for frequency, degrees in zip(CHANNELS_GHZ, width):
        print(f"{frequency:7.3f} GHz   {degrees:.3f} deg")

    plt.figure(figsize=(8, 4.5))
    plt.plot(K_BAND_GHZ, K_BAND_DEG, "o", label="Table 2-1")
    plt.plot(V_BAND_GHZ, V_BAND_DEG, "o")
    plt.plot(CHANNELS_GHZ, width, ".", label="Channel")
    plt.xlabel("Frequency (GHz)")
    plt.ylabel("Full width at half power (deg)")
    plt.title("MP-3000A antenna beam width")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    main()
