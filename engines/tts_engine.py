import base64
import json
import threading
import websockets

def speak_piper(
    text: str,
    voice,
    audio_buffer: bytearray,
    buffer_lock: threading.Lock,
    set_playback,
    stop_event: threading.Event,
):
    for chunk in voice.synthesize(text):
        if stop_event.is_set():
            with buffer_lock:
                audio_buffer.clear()
            return
        with buffer_lock:
            audio_buffer.extend(chunk.audio_int16_bytes)
    if not stop_event.is_set():
        set_playback(True)

async def speak_lfm(
    text: str,
    cfg: dict,
    audio_buffer: bytearray,
    buffer_lock: threading.Lock,
    set_playback,
    stop_event: threading.Event,
    abort_mgr=None,
):
    asr_cfg = cfg["asr_tts"]
    tts_lang = cfg["active"].get("tts_lang", "auto")
    tts_instr = asr_cfg["prompts"]["lfm_tts"]
    if tts_lang == "ru":
        tts_instr = "Perform TTS in Russian using a natural female voice."
    elif tts_lang == "en":
        tts_instr = "Perform TTS in American English using a female voice."

    try:
        async with websockets.connect(asr_cfg["lfm_uri"]) as ws:
            if abort_mgr:
                abort_mgr.register_ws(ws)
            try:
                await ws.send(json.dumps({
                    "type": "session.update",
                    "session": {"instructions": tts_instr, "modalities": ["text", "audio"], "temperature": 0.0},
                }))
                await ws.send(json.dumps({
                    "type": "conversation.item.create",
                    "item": {"type": "message", "role": "user", "content": [{"type": "input_text", "text": text}]},
                }))
                await ws.send(json.dumps({"type": "response.create"}))

                async for message in ws:
                    if stop_event.is_set():
                        with buffer_lock:
                            audio_buffer.clear()
                        break
                    event = json.loads(message)
                    etype = event.get("type", "")
                    if etype in ("response.audio.delta", "response.output_audio.delta"):
                        raw_pcm = base64.b64decode(event["delta"])
                        with buffer_lock:
                            audio_buffer.extend(raw_pcm)
                    elif etype == "response.done":
                        if not stop_event.is_set():
                            set_playback(True)
                        break
            finally:
                if abort_mgr:
                    abort_mgr.unregister_ws(ws)
    except Exception:
        if stop_event.is_set():
            with buffer_lock:
                audio_buffer.clear()
            return
        raise
