#!/usr/bin/env python3
# =============================================================================
#  SKNY LABS - Microwave SAR (Synthetic Aperture Radar) Scanner
#  skny_sar_scanner.py  -  capture + 2D backprojection reconstruction (sectioned)
# =============================================================================
#
#  TROUBLESHOOTING MAP  (find the part that broke, edit only that section)
#  ---------------------------------------------------------------------
#  Needs:  pip install numpy scipy matplotlib          (simulation + reconstruction)
#          pip install pylibiio                         (only for --live on sknyRF, v2)
#
#  Quick start (no hardware):   python3 skny_sar_scanner.py --sim
#  10 GHz simulation:           python3 skny_sar_scanner.py --sim --freq 10.0
#  Live scan on sknyRF (v2):    python3 skny_sar_scanner.py --live --uri ip:192.168.2.1
#  Rebuild image from a saved scan:
#                               python3 skny_sar_scanner.py --reconstruct scan.npz
#
#  Section 1  Imports + constants ............... script won't start / missing library
#  Section 2  Rail geometry + scan settings ..... wrong positions / frequency
#  Section 3  Simulator (hidden objects) ........ simulated echoes look wrong
#  Section 4  Backprojection reconstruction ..... image blank / smeared / mirrored
#  Section 5  Heatmap PNG output ................ plot labels / colors
#  Section 6  sknyRF (AD9363) connection ........ cannot connect, pylibiio missing
#  Section 7  Live capture workflow ............. Enter-step prompts, saving .npz
#  Section 8  Command line + main ............... wrong mode selected
#
#  ACRONYMS (spelled out on first use):
#    SAR   = Synthetic Aperture Radar (moving one antenna along a line to act like a big antenna)
#    I/Q   = In-phase / Quadrature (the two halves of a complex radio sample: amplitude + phase)
#    TX/RX = transmit / receive
#    SDR   = Software Defined Radio
#    AD9363 = the radio transceiver chip on the Hamgeek 7010 sknyRF board
#    FFT   = Fast Fourier Transform
#    SFCW  = Stepped-Frequency Continuous Wave (measure many single tones one after another)
#    URI   = Uniform Resource Identifier (here the network address of the board, e.g. ip:192.168.2.1)
#    GHz / MHz = gigahertz / megahertz
#
#  COORDINATES: x = position along the rail (mm, 0 at scan position 1),
#               y = distance in front of the rail toward the box (mm).
#  The sled holds TX and RX antennas 32 mm apart along the rail.
# =============================================================================

# ======================= SECTION 1: IMPORTS + CONSTANTS ======================
import argparse
import os
import sys
import numpy as np

C_MM_PER_S = 299792458000.0      # speed of light in mm/s
HERE = os.path.dirname(os.path.abspath(__file__))

# ======================= SECTION 2: RAIL + SCAN SETTINGS =====================
N_POS = 30               # 30 click-detent scan positions on the printed rail
STEP_MM = 10.0           # notch pitch
SMA_PITCH_MM = 32.0      # TX to RX antenna spacing on the sled
N_FREQ = 61              # stepped tones per position (SFCW sweep), 25 MHz steps
BANDWIDTH_HZ = 1500e6    # sweep width (+/-750 MHz); path resolution c/B = 200 mm
DEFAULT_STANDOFF_MM = 120.0   # rail front face to the box front (only shifts the y axis)


def positions_mm():
    return np.arange(N_POS) * STEP_MM


def freq_list(center_ghz):
    return center_ghz * 1e9 + np.linspace(-BANDWIDTH_HZ / 2, BANDWIDTH_HZ / 2, N_FREQ)


# ======================= SECTION 3: SIMULATOR ================================
# Two hidden metal objects inside a cardboard box. Cardboard is almost
# transparent to microwaves; metal reflects strongly.
SIM_TARGETS = [
    # (x_mm, y_mm, reflectivity)
    (90.0, 250.0, 1.0),     # e.g. a foil square
    (215.0, 290.0, 1.0),    # e.g. a metal washer / key
]


def simulate(center_ghz, noise=0.03, seed=7):
    """Return complex data[position, frequency] for the hidden targets."""
    rng = np.random.default_rng(seed)
    xs = positions_mm()
    fs = freq_list(center_ghz)
    data = np.zeros((len(xs), len(fs)), dtype=complex)
    for i, x in enumerate(xs):
        tx = np.array([x - SMA_PITCH_MM / 2, 0.0])
        rx = np.array([x + SMA_PITCH_MM / 2, 0.0])
        for (xt, yt, amp) in SIM_TARGETS:
            t = np.array([xt, yt])
            path = np.linalg.norm(tx - t) + np.linalg.norm(rx - t)   # TX -> target -> RX
            spread = 1.0 / max(path, 1.0) ** 2                         # simple 1/R^2 loss
            data[i] += amp * spread * np.exp(-1j * 2 * np.pi * fs * path / C_MM_PER_S) * 1e4
    data += noise * (rng.standard_normal(data.shape) + 1j * rng.standard_normal(data.shape)) * np.abs(data).max()
    return data


# ======================= SECTION 4: BACKPROJECTION ===========================
def backproject(data, center_ghz, x_grid=None, y_grid=None, bg=None):
    """2D backprojection SAR.
    Step A: convert the frequency sweep at each position into a range profile (IFFT).
    Step B: for every image pixel, look up the range profile at the TX->pixel->RX
            path length for every sled position and add them up with the phase undone.
    Pixels where a real reflector sits add up in phase and become bright."""
    if bg is not None:
        data = data - bg                       # background subtraction
    xs = positions_mm()
    fs = freq_list(center_ghz)
    nf = len(fs)
    # zero-pad for a smooth range profile
    nfft = 1024
    df = fs[1] - fs[0]
    window = np.hanning(nf)
    # range profile vs one-way-equivalent path length (path = c * time)
    profiles = np.fft.ifft(data * window[None, :], n=nfft, axis=1)
    path_axis = np.arange(nfft) * C_MM_PER_S / (nfft * df)
    f0 = fs[0]   # IFFT phase reference is the first tone of the sweep

    if x_grid is None:
        x_grid = np.linspace(-20, (N_POS - 1) * STEP_MM + 20, 165)
    if y_grid is None:
        y_grid = np.linspace(60, 520, 185)
    X, Y = np.meshgrid(x_grid, y_grid)
    img = np.zeros(X.shape, dtype=complex)
    for i, x in enumerate(xs):
        tx = np.array([x - SMA_PITCH_MM / 2, 0.0])
        rx = np.array([x + SMA_PITCH_MM / 2, 0.0])
        path = np.hypot(X - tx[0], Y - tx[1]) + np.hypot(X - rx[0], Y - rx[1])
        # linear interpolation of the complex range profile at this path length
        idx = path / (path_axis[1] - path_axis[0])
        i0 = np.clip(np.floor(idx).astype(int), 0, nfft - 2)
        frac = np.clip(idx - i0, 0, 1)
        val = profiles[i][i0] * (1 - frac) + profiles[i][i0 + 1] * frac
        # undo the propagation phase so contributions add up coherently
        img += val * np.exp(1j * 2 * np.pi * f0 * path / C_MM_PER_S)
    return x_grid, y_grid, np.abs(img)


# ======================= SECTION 5: HEATMAP PNG ==============================
def save_heatmap(x_grid, y_grid, img, out_png, title, truth=None, marks=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    db = 20 * np.log10(img / img.max() + 1e-12)
    fig, ax = plt.subplots(figsize=(9, 7), facecolor="#111114")
    ax.set_facecolor("#111114")
    im = ax.pcolormesh(x_grid, y_grid, db, cmap="inferno", vmin=-20, vmax=0, shading="auto")
    cb = fig.colorbar(im, ax=ax)
    cb.set_label("Normalised reflection (dB, decibels)", color="white")
    cb.ax.yaxis.set_tick_params(color="white")
    plt.setp(cb.ax.get_yticklabels(), color="white")
    if truth:
        for (xt, yt, _) in truth:
            ax.plot(xt, yt, "o", mfc="none", mec="#39ff88", ms=22, mew=2)
        ax.plot([], [], "o", mfc="none", mec="#39ff88", ms=10, mew=2, label="true hidden object")
        ax.legend(loc="upper right", facecolor="#222", labelcolor="white")
    if marks:
        for (xm, ym, lab) in marks:
            ax.annotate(lab, (xm, ym), color="#39ff88", xytext=(8, 8), textcoords="offset points")
    ax.set_xlabel("Position along rail  x (mm)", color="white")
    ax.set_ylabel("Distance in front of rail  y (mm)", color="white")
    ax.tick_params(colors="white")
    ax.set_title(title, color="white", fontsize=13)
    for s in ax.spines.values():
        s.set_color("#666")
    fig.tight_layout()
    fig.savefig(out_png, dpi=130)
    plt.close(fig)


def find_peaks(x_grid, y_grid, img, n=2, min_sep_mm=60):
    """Strongest n local maxima (each brighter than its neighbours), kept apart by min_sep_mm."""
    from scipy.ndimage import maximum_filter
    X, Y = np.meshgrid(x_grid, y_grid)
    loc = img == maximum_filter(img, size=7)
    order = np.argsort(img[loc])[::-1]
    cx, cy = X[loc][order], Y[loc][order]
    peaks = []
    for px, py in zip(cx, cy):
        if all(np.hypot(px - qx, py - qy) >= min_sep_mm for qx, qy in peaks):
            peaks.append((float(px), float(py)))
        if len(peaks) == n:
            break
    return peaks


# ======================= SECTION 6: sknyRF (AD9363) CONNECTION ================
# Talks to the sknyRF AD9363 radio straight through libiio (the Linux IIO library)
# using its Python bindings (pylibiio).  Install:  pip install pylibiio
# NOTE: live capture is a v2 work-in-progress and has not yet been run on a real board.
#       The simulation (--sim) and reconstruction (--reconstruct) modes are verified.
LIBIIO_PHY = "ad9361-phy"               # AD9363 control device name in libiio
LIBIIO_RX = "cf-ad9361-lpc"             # receive sample device
LIBIIO_TX = "cf-ad9361-dds-core-lpc"    # transmit sample device


class SknyRF:
    """Minimal libiio wrapper around the sknyRF AD9363 transceiver."""

    def __init__(self, uri, sample_rate, buffer_size=4096):
        import iio
        self._iio = iio
        self.ctx = iio.Context(uri)
        self.phy = self.ctx.find_device(LIBIIO_PHY)
        self.rxdev = self.ctx.find_device(LIBIIO_RX)
        self.txdev = self.ctx.find_device(LIBIIO_TX)
        if self.phy is None or self.rxdev is None or self.txdev is None:
            sys.exit("sknyRF AD9363 devices not found at " + uri)
        self.buffer_size = buffer_size
        self._rx_buf = None
        self._tx_buf = None
        self.sample_rate = sample_rate

    # --- helpers ---
    def _ch(self, dev, name, output):
        return dev.find_channel(name, output)

    @staticmethod
    def _set(ch, attr, value):
        ch.attrs[attr].value = str(value)

    # --- settings used by the scan ---
    @property
    def sample_rate(self):
        return self._sample_rate

    @sample_rate.setter
    def sample_rate(self, hz):
        self._sample_rate = int(hz)
        self._set(self._ch(self.phy, "voltage0", False), "sampling_frequency", int(hz))

    def set_bandwidth(self, hz):
        self._set(self._ch(self.phy, "voltage0", False), "rf_bandwidth", int(hz))
        self._set(self._ch(self.phy, "voltage0", True), "rf_bandwidth", int(hz))

    @property
    def rx_lo(self):
        return int(self._ch(self.phy, "altvoltage0", True).attrs["frequency"].value)

    @rx_lo.setter
    def rx_lo(self, hz):
        self._set(self._ch(self.phy, "altvoltage0", True), "frequency", int(hz))

    @property
    def tx_lo(self):
        return int(self._ch(self.phy, "altvoltage1", True).attrs["frequency"].value)

    @tx_lo.setter
    def tx_lo(self, hz):
        self._set(self._ch(self.phy, "altvoltage1", True), "frequency", int(hz))

    def set_manual_rx_gain(self, db):
        rx0 = self._ch(self.phy, "voltage0", False)
        self._set(rx0, "gain_control_mode", "manual")
        self._set(rx0, "hardwaregain", db)

    def set_tx_gain(self, db):
        self._set(self._ch(self.phy, "voltage0", True), "hardwaregain", db)

    def _enable_samples(self, dev, output):
        for name in ("voltage0", "voltage1"):
            self._ch(dev, name, output).enabled = True

    def tx_cyclic(self, tone):
        """Continuously transmit a complex tone (I/Q int16 pairs)."""
        # silence the built-in DDS tone generators so only our buffer is sent
        for ch in self.txdev.channels:
            if ch.output and ch.id.startswith("altvoltage"):
                for attr in ("raw", "scale"):
                    if attr in ch.attrs:
                        try:
                            ch.attrs[attr].value = "0"
                        except OSError:
                            pass
        self._enable_samples(self.txdev, True)
        iq = np.empty(2 * len(tone), dtype="<i2")
        iq[0::2] = np.real(tone).astype(np.int16)
        iq[1::2] = np.imag(tone).astype(np.int16)
        self._tx_buf = self._iio.Buffer(self.txdev, len(tone), True)
        self._tx_buf.write(bytearray(iq.tobytes()))
        self._tx_buf.push()

    def rx(self):
        """Return one buffer of received complex I/Q samples."""
        if self._rx_buf is None:
            self._enable_samples(self.rxdev, False)
            self._rx_buf = self._iio.Buffer(self.rxdev, self.buffer_size, False)
        self._rx_buf.refill()
        raw = np.frombuffer(self._rx_buf.read(), dtype="<i2")
        return raw[0::2].astype(np.float64) + 1j * raw[1::2].astype(np.float64)


def connect_sknyrf(uri, center_ghz, sample_rate=3e6):
    try:
        import iio  # noqa: F401  (pylibiio)
    except ImportError:
        sys.exit("pylibiio is not installed. Run:  pip install pylibiio")
    sdr = SknyRF(uri, sample_rate)
    sdr.set_bandwidth(sample_rate)
    sdr.rx_lo = int(center_ghz * 1e9)
    sdr.tx_lo = int(center_ghz * 1e9)
    sdr.set_manual_rx_gain(30)
    sdr.set_tx_gain(-40)                     # LOW power for a safe bench test
    # transmit a constant tone offset by 500 kHz from the LO (local oscillator)
    n = 4096
    t = np.arange(n) / sample_rate
    tone = 0.5 * np.exp(1j * 2 * np.pi * 500e3 * t) * (2 ** 14)
    sdr.tx_cyclic(tone)
    return sdr, 500e3


def measure_tone(sdr, tone_hz, sample_rate=3e6, averages=8):
    """Complex amplitude of the received tone = one I/Q point (amplitude + phase)."""
    acc = 0j
    for _ in range(averages):
        rx = sdr.rx()
        k = np.arange(len(rx))
        acc += np.sum(rx * np.exp(-1j * 2 * np.pi * tone_hz * k / sample_rate)) / len(rx)
    return acc / averages


def sweep_position(sdr, tone_hz, center_ghz):
    row = np.zeros(N_FREQ, dtype=complex)
    for j, f in enumerate(freq_list(center_ghz)):
        sdr.rx_lo = int(f)
        sdr.tx_lo = int(f)
        for _ in range(2):
            sdr.rx()                          # flush stale buffers after retune
        row[j] = measure_tone(sdr, tone_hz)
    return row


def scan_all_positions(sdr, tone_hz, center_ghz, label):
    data = np.zeros((N_POS, N_FREQ), dtype=complex)
    print(f"\n=== {label}: {N_POS} positions, {STEP_MM:.0f} mm per click ===")
    for i, x in enumerate(positions_mm()):
        input(f"  Move sled to notch {i + 1}/{N_POS} (x = {x:.0f} mm), then press Enter...")
        data[i] = sweep_position(sdr, tone_hz, center_ghz)
        print(f"    captured, mean |I/Q| = {np.abs(data[i]).mean():.1f}")
    return data


# ======================= SECTION 7: LIVE WORKFLOW ============================
def run_live(args):
    sdr, tone = connect_sknyrf(args.uri, args.freq)
    print("Connected to sknyRF at", args.uri)
    print("Step 1/2: EMPTY BENCH baseline (rail in place, no box).")
    bg = scan_all_positions(sdr, tone, args.freq, "Background")
    print("Step 2/2: put the cardboard box with the hidden object in front of the rail.")
    scan = scan_all_positions(sdr, tone, args.freq, "Box scan")
    np.savez(args.out_npz, background=bg, scan=scan, center_ghz=args.freq)
    print("Saved raw data to", args.out_npz)
    xg, yg, img = backproject(scan, args.freq, bg=bg)
    save_heatmap(xg, yg, img, args.out_png, f"SKNY LABS Microwave SAR - live scan {args.freq:.2f} GHz")
    print("Saved image to", args.out_png)


def run_reconstruct(args):
    z = np.load(args.reconstruct)
    center = float(z["center_ghz"]) if "center_ghz" in z else args.freq
    bg = z["background"] if "background" in z else None
    xg, yg, img = backproject(z["scan"], center, bg=bg)
    save_heatmap(xg, yg, img, args.out_png, f"SKNY LABS Microwave SAR - reconstructed {center:.2f} GHz")
    print("Saved image to", args.out_png)


# ======================= SECTION 8: COMMAND LINE + MAIN ======================
def run_sim(args):
    data = simulate(args.freq)
    xg, yg, img = backproject(data, args.freq)
    peaks = find_peaks(xg, yg, img, n=len(SIM_TARGETS))
    marks = [(x, y, f"({x:.0f}, {y:.0f})") for (x, y) in peaks]
    save_heatmap(xg, yg, img, args.out_png,
                 f"SKNY LABS Microwave SAR - simulated {args.freq:.2f} GHz, 30 positions x 10 mm",
                 truth=SIM_TARGETS, marks=marks)
    print(f"Simulation at {args.freq:.2f} GHz")
    for (xt, yt, _) in SIM_TARGETS:
        d = min(np.hypot(px - xt, py - yt) for px, py in peaks)
        print(f"  true target ({xt:.0f}, {yt:.0f}) mm  -> nearest reconstructed peak {d:.1f} mm away")
    print("Saved", args.out_png)
    return peaks


def main():
    ap = argparse.ArgumentParser(description="SKNY LABS microwave SAR scanner")
    ap.add_argument("--sim", action="store_true", help="run the built-in simulator")
    ap.add_argument("--live", action="store_true", help="capture from sknyRF (AD9363)")
    ap.add_argument("--reconstruct", metavar="NPZ", help="rebuild image from saved .npz")
    ap.add_argument("--freq", type=float, default=5.8, help="center frequency in GHz (default 5.8)")
    ap.add_argument("--uri", default="ip:192.168.2.1", help="sknyRF URI")
    ap.add_argument("--out-png", default=None)
    ap.add_argument("--out-npz", default="sar_live_scan.npz")
    args = ap.parse_args()
    if args.out_png is None:
        args.out_png = "sar_sim_demo_output.png" if args.sim or not (args.live or args.reconstruct) else "sar_live_output.png"
    if args.live:
        run_live(args)
    elif args.reconstruct:
        run_reconstruct(args)
    else:
        run_sim(args)


if __name__ == "__main__":
    main()
