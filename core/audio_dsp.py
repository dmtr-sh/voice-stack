import numpy as np
import sounddevice as sd

def select_capture_rates(in_dev: int | None, acfg: dict) -> tuple[int, int]:
    """Return (native_capture_rate, target_api_rate)."""
    dev_info = sd.query_devices(in_dev, kind="input") if in_dev is not None else sd.query_devices(kind="input")
    dev_default = int(dev_info.get("default_samplerate", 48000))

    if not acfg.get("asr_preset_16k", True):
        return dev_default, dev_default

    for candidate in (16000, 32000, 48000, dev_default):
        try:
            sd.check_input_settings(device=in_dev, samplerate=candidate, channels=1, dtype="float32")
            return candidate, 16000
        except Exception:
            continue
    return dev_default, 16000

def downsample_to_pcm16(samples: np.ndarray, src_rate: int, dst_rate: int, gain: float) -> np.ndarray:
    if src_rate != dst_rate:
        if src_rate > dst_rate and src_rate % dst_rate == 0:
            step = src_rate // dst_rate
            samples = np.convolve(samples, np.ones(step) / step, mode="same")[::step]
        else:
            ratio = max(1, int(src_rate / dst_rate))
            if ratio > 1:
                samples = np.convolve(samples, np.ones(ratio) / ratio, mode="same")
            idx = np.linspace(0, len(samples) - 1, int(len(samples) * dst_rate / src_rate))
            samples = np.interp(idx, np.arange(len(samples)), samples)
    return (np.clip(samples * gain, -1.0, 1.0) * 32767).astype(np.int16)

def trim_trailing_silence(raw_audio: bytes, sample_rate: int, silence_sec: float, keep_sec: float = 0.25) -> bytes:
    """Trim excess trailing silence after speech ends to reduce ASR input size."""
    excess_sec = max(0.0, silence_sec - keep_sec)
    if excess_sec <= 0.05:
        return raw_audio
    bytes_per_sec = sample_rate * 2
    trim_bytes = int(excess_sec * bytes_per_sec)
    trim_bytes -= trim_bytes % 2
    min_keep_bytes = int(0.3 * bytes_per_sec)
    if len(raw_audio) - trim_bytes >= min_keep_bytes:
        return raw_audio[:-trim_bytes]
    return raw_audio
