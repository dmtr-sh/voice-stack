let currentSettings = {};

async function sendCmd(action) {
  await fetch("/api/v1/command", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ action }),
  });
}

async function patchSetting(patch) {
  await fetch("/api/v1/setting", {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(patch),
  });
}

async function selectInputSource(mode) {
  await patchSetting({ active: { input_mode: mode } });
}

async function toggleAutoReturn() {
  const cur = Boolean((currentSettings.active || {}).auto_return_voice);
  await patchSetting({ active: { auto_return_voice: !cur } });
}

async function toggleAsrPreset16k() {
  const audio = currentSettings.audio || {};
  const cur = audio.asr_preset_16k !== undefined ? Boolean(audio.asr_preset_16k) : true;
  await patchSetting({ audio: { asr_preset_16k: !cur } });
}

async function toggleOmni() {
  const cur = Boolean((currentSettings.active || {}).omni_passthrough);
  await patchSetting({ active: { omni_passthrough: !cur } });
}

async function toggleSearch() {
  const cur = Boolean((currentSettings.active || {}).search);
  await patchSetting({ active: { search: !cur } });
}

async function toggleMonitor() {
  const cur = Boolean((currentSettings.monitoring || {}).enabled);
  await patchSetting({ monitoring: { enabled: !cur } });
}

async function discoverModels() {
  const bid = document.getElementById("sel_brain").value;
  await fetch(`/api/v1/brains/discover?brain_id=${encodeURIComponent(bid)}`, { method: "POST" });
}

async function resetProfiler() {
  await fetch("/api/v1/profiler/reset", { method: "POST" });
}

async function replayStage(stage) {
  const res = await fetch(`/api/v1/replay/${encodeURIComponent(stage)}`, { method: "POST" });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    console.warn("Replay error:", err.detail || res.statusText);
  }
}

async function abortStage(stage) {
  await fetch(`/api/v1/abort/${encodeURIComponent(stage)}`, { method: "POST" });
}

async function sendFrame() {
  const tag = document.getElementById("send_tag").value.trim() || "in_llm";
  const mode = document.getElementById("send_mode").value;
  const input = document.getElementById("send_text");
  if (!input.value.trim()) return;
  await fetch(`/api/v1/frames/${encodeURIComponent(tag)}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text: input.value, mode }),
  });
  input.value = "";
}
