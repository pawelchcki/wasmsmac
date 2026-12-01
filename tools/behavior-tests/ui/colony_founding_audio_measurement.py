"""Asset-free analysis for a bounded fresh-game original Colony Pod PCM capture."""

from array import array
import sys

from protocol import ProtocolError
from ui.original_audio_monitor import CHANNELS, RATE


WINDOW_MS = 3000
ACTION_DELAY_MS = 700
LEAD_MS = 600
TAIL_MS = 150
MIN_CAPTURE_MS = 2700
MAX_CAPTURE_MS = 3200
QUALIFY_AMPLITUDE = 32
MIN_PEAK = 128
MIN_QUALIFIED_SAMPLES = 2205


def measure_pcm(raw, *, require_quiet_edges=True):
    """Measure software-monitor PCM. This function never infers an asset or event cause."""
    if len(raw) % (2 * CHANNELS):
        raise ProtocolError("Incomplete stereo s16le sample frame")
    pcm = array("h", raw)
    if sys.byteorder != "little":
        pcm.byteswap()
    frames = len(pcm) // CHANNELS
    if not MIN_CAPTURE_MS * RATE <= frames * 1000 <= MAX_CAPTURE_MS * RATE:
        raise ProtocolError("PCM capture duration is outside the planned window")

    peak = 0
    first_nonzero = last_nonzero = first_qualified = last_qualified = None
    qualified = 0
    for index, value in enumerate(pcm):
        amplitude = abs(value)
        if not amplitude:
            continue
        peak = max(peak, amplitude)
        frame = index // CHANNELS
        if first_nonzero is None:
            first_nonzero = frame
        last_nonzero = frame
        if amplitude >= QUALIFY_AMPLITUDE:
            if first_qualified is None:
                first_qualified = frame
            last_qualified = frame
            qualified += 1

    quiet_lead = frames if first_nonzero is None else first_nonzero
    quiet_tail = frames if last_nonzero is None else frames - last_nonzero - 1
    edges = {"lead": quiet_lead * 1000 >= LEAD_MS * RATE, "tail": quiet_tail * 1000 >= TAIL_MS * RATE}
    if require_quiet_edges and not all(edges.values()):
        raise ProtocolError("PCM signal touches a required quiet boundary")
    status = "silence" if peak == 0 else "subthreshold"
    if peak >= MIN_PEAK and qualified >= MIN_QUALIFIED_SAMPLES:
        status = "qualified-signal"
    return {
        "classification": status,
        "frames": frames,
        "peak": peak,
        "qualified_channel_samples": qualified,
        "first_qualified_frame": first_qualified,
        "last_qualified_frame": last_qualified,
        "first_nonzero_frame": first_nonzero,
        "last_nonzero_frame": last_nonzero,
        "leading_zero_frames": quiet_lead,
        "trailing_zero_frames": quiet_tail,
        "quiet_edges": edges,
    }


def verify_quiet(measured):
    """Validate a no-input control without folding nonzero PCM into silence."""
    if measured["classification"] != "silence":
        raise ProtocolError("Original no-input control contains nonzero PCM")
