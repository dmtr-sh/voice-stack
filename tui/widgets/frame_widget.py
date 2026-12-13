from textual import events
from textual.message import Message
from textual.widgets import TextArea

class TaggedFrameWidget(TextArea):
    class FrameSubmitted(Message):
        def __init__(self, tag: str, text: str):
            super().__init__()
            self.tag = tag
            self.text = text

    def __init__(self, tag: str, title: str, height: int = 6):
        super().__init__(id=f"fr_{tag}", read_only=True)
        self.tag = tag
        self.base_title = title
        self.border_title = f"[ ] {title} [{tag}]" if tag in ("asr_raw", "asr_text") else f"{title} [{tag}]"
        self.styles.height = height

    def set_editable(self, editable: bool):
        self.read_only = not editable
        if self.tag in ("asr_raw", "asr_text"):
            mark = "✔" if editable else " "
            hint = " (Enter to send)" if editable else ""
            self.border_title = f"[{mark}] {self.base_title} [{self.tag}]{hint}"
        self.styles.border = ("double", "green") if editable else ("solid", "dodgerblue")

    def set_content(self, text: str):
        if not self.read_only and self.has_focus:
            return
        self.text = text
        self.scroll_end(animate=False)

    async def _on_key(self, event: events.Key) -> None:
        if not self.read_only and event.key == "enter":
            event.prevent_default()
            event.stop()
            payload = self.text.strip()
            if payload:
                self.post_message(self.FrameSubmitted(self.tag, payload))
            return
        await super()._on_key(event)
