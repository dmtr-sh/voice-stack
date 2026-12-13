function updateFrame(tag, content) {
  if (tag === "profiling_table") return;
  if (tag === "profiling_table_html") {
    const pre = document.getElementById("fr_profiling_table");
    if (pre) {
      pre.innerHTML = content;
      pre.scrollTop = pre.scrollHeight;
    }
    return;
  }
  const el = document.getElementById(`fr_${tag}`);
  if (!el) return;
  if (!el.readOnly && document.activeElement === el) return;
  el.value = content;
  el.scrollTop = el.scrollHeight;
}

function updateTelemetry(telemetry) {
  for (const [id, data] of Object.entries(telemetry)) {
    const el = document.getElementById(`sb_${id}`);
    if (!el) continue;
    if (id === "api_stats") {
      el.textContent = `Requests: ${data.total_requests} | Errors: ${data.errors} | WS: ${data.ws_clients} | ${data.last_endpoint} (${data.last_latency_ms} ms)`;
    } else if (id === "audio_in") {
      const pct = Math.min(100, Math.round((data.level / Math.max(1, data.threshold)) * 50));
      const ok = data.approved ? "YES" : "no";
      const rateKhz = data.rate ? `${(data.rate / 1000).toFixed(data.rate % 1000 === 0 ? 0 : 1)}kHz` : "16kHz";
      el.innerHTML = `[${String(data.state).toUpperCase()} | ${rateKhz}] ${data.level}/${data.threshold} <span class="meter-wrap"><span class="meter-fill" style="width:${pct}%"></span></span> Approved: ${ok} | ${data.chunk_bytes} B`;
    } else if (id === "session_metrics") {
      el.textContent = `Uptime: ${data.uptime_sec} s | Turns: ${data.turns} | Audio: in=${data.in_dev} / out=${data.out_dev}`;
    } else if (id === "sys_resources") {
      el.textContent = data.summary || "Collecting metrics...";
    } else {
      el.textContent = `State: ${data.state} | Model: ${data.model} | ${data.speed} | ${data.elapsed_ms} ms`;
    }
  }
}

function setFrameEditable(tag, editable) {
  const el = document.getElementById(`fr_${tag}`);
  if (!el) return;
  el.readOnly = !editable;
  el.placeholder = editable ? "Type text and press Enter to submit..." : "";
  el.onkeydown = editable
    ? async (e) => {
        if (e.key === "Enter" && !e.shiftKey) {
          e.preventDefault();
          const txt = el.value.trim();
          if (!txt) return;
          const target = tag === "asr_raw" ? "in_asr" : "in_llm";
          await fetch(`/api/v1/frames/${target}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ text: txt, mode: "replace" }),
          });
        }
      }
    : null;
  if (editable) el.focus();
}

function _togglePill(id, active, textOn, textOff, cls = "on") {
  const el = document.getElementById(id);
  if (!el) return;
  el.classList.toggle(cls, active);
  el.textContent = active ? textOn : textOff;
}

function _syncProviderPair(provSelId, modSelId, providers, role, act) {
  const selP = document.getElementById(provSelId);
  const selM = document.getElementById(modSelId);
  const ids = Object.keys(providers || {});
  if (!selP || !selM || ids.length === 0) return;

  const provKey = role === "llm" ? "brain_id" : `${role}_provider`;
  const modKey = role === "llm" ? "llm" : `${role}_model`;

  selP.innerHTML = ids.map((id) => `<option value="${id}">${providers[id].name || id}</option>`).join("");
  const curPid = providers[act[provKey]] ? act[provKey] : ids[0];
  selP.value = curPid;

  const pObj = providers[curPid];
  let models = (pObj.models_meta || []).filter((m) => (m.roles || []).includes(role)).map((m) => m.id);
  if (models.length === 0) models = pObj.models || ["default"];

  selM.innerHTML = models.map((m) => `<option value="${m}">${m}</option>`).join("");
  selM.value = act[modKey] && models.includes(act[modKey]) ? act[modKey] : models[0];
}

function syncSelectors(settings) {
  currentSettings = settings;
  const act = settings.active || {};

  _syncProviderPair("sel_asr_prov", "sel_asr_mod", settings.asr_providers, "asr", act);
  _syncProviderPair("sel_brain", "sel_llm", settings.llm_providers || settings.brains, "llm", act);
  _syncProviderPair("sel_tts_prov", "sel_tts_mod", settings.tts_providers, "tts", act);

  ["lang", "tts_lang"].forEach((k) => {
    const el = document.getElementById(`sel_${k}`);
    if (act[k] && el) el.value = act[k];
  });

  const audio = settings.audio || {};
  const isPreset16k = audio.asr_preset_16k !== undefined ? Boolean(audio.asr_preset_16k) : true;
  _togglePill("chk_preset_16k", isPreset16k, "[✔] 16kHz", "[ ] Native");

  _togglePill("chk_omni", Boolean(act.omni_passthrough), "[Omni]", "[3-Stage]", "omni");
  _togglePill("chk_search", Boolean(act.search), "[✔] Search", "[ ] Search");
  _togglePill("chk_auto_ret", Boolean(act.auto_return_voice), "[✔] Auto-voice", "[ ] Auto-voice");
  if (settings.monitoring) {
    _togglePill("chk_mon", Boolean(settings.monitoring.enabled), "[✔] Monitor", "[ ] Monitor");
  }

  const imode = act.input_mode || "voice";
  [["voice", "box_sb_audio_in"], ["asr_raw", "box_fr_asr_raw"], ["asr_text", "box_fr_asr_text"]].forEach(([m, boxId]) => {
    const active = imode === m;
    const box = document.getElementById(boxId);
    if (box) box.classList.toggle("active-input", active);
    _togglePill(`chk_in_${m}`, active, "[✔]", "[ ]");
  });

  setFrameEditable("asr_raw", imode === "asr_raw");
  setFrameEditable("asr_text", imode === "asr_text");
}
