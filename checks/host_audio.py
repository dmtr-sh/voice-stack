def check_audio_devices() -> list[dict]:
    try:
        import sounddevice as sd
    except ImportError:
        return [{"name": "Audio (sounddevice)", "ok": False, "detail": "sounddevice package is not installed"}]

    try:
        devs = sd.query_devices()
    except Exception as e:
        return [{"name": "Audio subsystem", "ok": False, "detail": f"PortAudio/ALSA error: {e}"}]

    in_devs = [d["name"] for d in devs if d.get("max_input_channels", 0) > 0]
    out_devs = [d["name"] for d in devs if d.get("max_output_channels", 0) > 0]

    in_ok = len(in_devs) > 0
    out_ok = len(out_devs) > 0
    if in_ok:
        try:
            sd.check_input_settings(channels=1, dtype="float32")
        except Exception as e:
            in_ok = False
            in_devs = [f"access error: {e}"]

    if out_ok:
        try:
            sd.check_output_settings(channels=1, dtype="int16")
        except Exception as e:
            out_ok = False
            out_devs = [f"access error: {e}"]

    return [
        {"name": "Microphone (Input)", "ok": in_ok, "detail": f"{len(in_devs)} dev(s): {', '.join(in_devs[:3]) or 'none'}"},
        {"name": "Speakers (Output)", "ok": out_ok, "detail": f"{len(out_devs)} dev(s): {', '.join(out_devs[:3]) or 'none'}"},
    ]
