class StageReplayer:
    """Re-run any pipeline stage using cached inputs."""

    def __init__(self, pipeline):
        self.pipe = pipeline

    async def replay(self, stage: str) -> dict:
        stage = stage.lower()
        st = self.pipe.state
        if st.paused:
            raise ValueError("Pipeline is paused. Press Resume first.")

        if stage in ("asr", "audio", "omni"):
            pcm = st.last_inputs.get("audio_pcm")
            if not pcm:
                raise ValueError("No cached audio available for ASR/Omni replay")
            st.log_system(f"Replay stage [{stage.upper()}] on cached audio ({len(pcm)} B)")
            await self.pipe.external_queue.put({"target": "replay_audio", "pcm": pcm})
            return {"status": "queued", "stage": stage, "bytes": len(pcm)}

        if stage == "dict":
            raw = st.last_inputs.get("asr_raw") or st.frames.get("asr_raw", "").strip()
            if not raw:
                raise ValueError("No cached raw ASR text (asr_raw)")
            st.log_system("Replay dictionary postprocessing + LLM + TTS")
            await self.pipe.external_queue.put({"target": "in_asr", "text": raw})
            return {"status": "queued", "stage": "dict"}

        if stage == "llm":
            txt = st.last_inputs.get("asr_text") or st.frames.get("asr_text", "").strip()
            if not txt:
                raise ValueError("No cached recognized text (asr_text) for LLM")
            st.log_system("Replay LLM reasoning + TTS")
            await self.pipe.external_queue.put({"target": "in_llm", "text": txt})
            return {"status": "queued", "stage": "llm"}

        if stage == "tts":
            ans = st.last_inputs.get("llm_text", "").strip()
            if not ans:
                raise ValueError("No cached LLM reply for TTS replay")
            st.log_system("Replay TTS synthesis")
            await self.pipe.external_queue.put({"target": "in_tts", "text": ans})
            return {"status": "queued", "stage": "tts"}

        raise ValueError(f"Unknown replay stage: {stage}")
