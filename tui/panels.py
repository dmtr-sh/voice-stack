from textual.containers import Horizontal
from textual.widgets import Button, Input, Select

class TopControlPanel(Horizontal):
    def compose(self):
        yield Button("Interrupt", id="btn_interrupt", variant="error")
        yield Button("Pause", id="btn_pause", variant="warning")
        yield Button("Resume", id="btn_resume", variant="success")
        yield Select([("In: Voice", "voice"), ("In: ASR_RAW", "asr_raw"), ("In: ASR_TEXT", "asr_text")], id="sel_in_mode", allow_blank=False)
        yield Select([("Rate: 16kHz", "true"), ("Rate: Native", "false")], id="sel_asr_rate", allow_blank=False)
        yield Select([("Auto-voice: Off", "false"), ("Auto-voice: On", "true")], id="sel_auto_ret", allow_blank=False)
        yield Select([("Monitor: On", "true"), ("Monitor: Off", "false")], id="sel_mon", allow_blank=False)
        yield Button("Reset Prof", id="btn_reset_prof")

class StageControlPanel(Horizontal):
    def compose(self):
        yield Select([("ASR Prov", "lfm3_omni")], id="sel_asr_prov", allow_blank=False)
        yield Select([("ASR Mod", "lfm3-omni")], id="sel_asr_mod", allow_blank=False)
        yield Select([("Lang: Auto", "auto"), ("Lang: RU", "ru"), ("Lang: EN", "en")], id="sel_lang", allow_blank=False)
        yield Select([("3-Stage", "false"), ("Omni", "true")], id="sel_omni", allow_blank=False)
        yield Button("↻ASR", id="btn_rep_asr")
        yield Button("✕", id="btn_abt_asr", variant="error")
        yield Button("↻Dict", id="btn_rep_dict")
        yield Select([("LLM Host", "local_llamacpp")], id="sel_brain", allow_blank=False)
        yield Select([("LLM Mod", "qwen")], id="sel_llm", allow_blank=False)
        yield Button("↻", id="btn_discover")
        yield Button("↻LLM", id="btn_rep_llm")
        yield Button("✕", id="btn_abt_llm", variant="error")
        yield Select([("Search: On", "true"), ("Search: Off", "false")], id="sel_search", allow_blank=False)
        yield Select([("TTS Prov", "lfm3_omni")], id="sel_tts_prov", allow_blank=False)
        yield Select([("TTS Mod", "lfm3-omni")], id="sel_tts_mod", allow_blank=False)
        yield Select([("TTS: Auto", "auto"), ("TTS: RU", "ru"), ("TTS: EN", "en")], id="sel_tts_lang", allow_blank=False)
        yield Button("↻TTS", id="btn_rep_tts")
        yield Button("✕", id="btn_abt_tts", variant="error")

class BottomSendBar(Horizontal):
    def compose(self):
        yield Input(value="in_llm", placeholder="Tag...", id="send_tag")
        yield Select([("replace", "replace"), ("append", "append")], value="replace", id="send_mode", allow_blank=False)
        yield Input(placeholder="Message or command...", id="send_text")
        yield Button("Send", id="btn_send", variant="primary")
