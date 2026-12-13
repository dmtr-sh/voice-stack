let layoutBuilt = false;

function renderLeftCheckbox(item) {
  if (item.type === "status_bar" && item.id === "audio_in") {
    return `<span id="chk_in_voice" class="chk-pill" onclick="selectInputSource('voice')" title="Use microphone as input source">[ ]</span>`;
  }
  if (item.type === "frame" && (item.tag === "asr_raw" || item.tag === "asr_text")) {
    return `<span id="chk_in_${item.tag}" class="chk-pill" onclick="selectInputSource('${item.tag}')" title="Use this frame as manual text input (Enter to send)">[ ]</span>`;
  }
  return "";
}

function renderRightControls(item) {
  if (item.type === "status_bar") {
    if (item.id === "audio_in") {
      return `
        <span id="chk_preset_16k" class="chk-pill on" onclick="toggleAsrPreset16k()" title="16 kHz ASR preset + trailing silence trim (off = native mic rate)">[✔] 16kHz</span>
        <span id="chk_auto_ret" class="chk-pill" onclick="toggleAutoReturn()" title="Automatically return to microphone after manual text input">[ ] Auto-voice</span>
      `;
    }
    if (item.id === "asr_status") {
      return `
        <select id="sel_asr_prov" class="inline-sel" onchange="patchSetting({active: {asr_provider: this.value}})" title="ASR Provider"></select>
        <select id="sel_asr_mod" class="inline-sel" onchange="patchSetting({active: {asr_model: this.value}})" title="ASR Model"></select>
        <select id="sel_lang" class="inline-sel" onchange="patchSetting({active: {lang: this.value}})" title="Recognition & reply language">
          <option value="auto">Auto</option>
          <option value="ru">RU</option>
          <option value="en">EN</option>
        </select>
        <span id="chk_omni" class="chk-pill" onclick="toggleOmni()" title="Switch pipeline mode: 3-Stage or Omni S2S">[3-Stage]</span>
        <button class="inline-btn" onclick="replayStage('asr')" title="Replay ASR / Omni using last captured audio">↻ ASR</button>
        <button class="inline-btn" style="color:#ff7b72;" onclick="abortStage('asr')" title="Abort current ASR / Omni request">✕</button>
      `;
    }
    if (item.id === "llm_status") {
      return `
        <select id="sel_brain" class="inline-sel" onchange="patchSetting({active: {brain_id: this.value}})" title="LLM Provider"></select>
        <select id="sel_llm" class="inline-sel" onchange="patchSetting({active: {llm: this.value}})" title="LLM Model"></select>
        <button class="inline-btn" onclick="discoverModels()" title="Refresh model list from endpoint">↻</button>
        <span id="chk_search" class="chk-pill" onclick="toggleSearch()" title="Enable web search before LLM response">[ ] Search</span>
        <button class="inline-btn" onclick="replayStage('llm')" title="Replay LLM & TTS from recognized text">↻ LLM</button>
        <button class="inline-btn" style="color:#ff7b72;" onclick="abortStage('llm')" title="Abort hung or erroneous LLM request">✕</button>
      `;
    }
    if (item.id === "tts_status") {
      return `
        <select id="sel_tts_prov" class="inline-sel" onchange="patchSetting({active: {tts_provider: this.value}})" title="TTS Provider"></select>
        <select id="sel_tts_mod" class="inline-sel" onchange="patchSetting({active: {tts_model: this.value}})" title="TTS Model / Voice"></select>
        <select id="sel_tts_lang" class="inline-sel" onchange="patchSetting({active: {tts_lang: this.value}})" title="Speech synthesis language">
          <option value="auto">Auto</option>
          <option value="ru">RU</option>
          <option value="en">EN</option>
        </select>
        <button class="inline-btn" onclick="replayStage('tts')" title="Replay TTS on last LLM reply">↻ TTS</button>
        <button class="inline-btn" style="color:#ff7b72;" onclick="abortStage('tts')" title="Stop and abort TTS playback">✕</button>
      `;
    }
    if (item.id === "sys_resources") {
      return `<span id="chk_mon" class="chk-pill" onclick="toggleMonitor()" title="Poll host CPU / RAM / Disk metrics">[ ] Monitor</span>`;
    }
  }
  if (item.type === "frame") {
    if (item.tag === "asr_text") {
      return `<button class="inline-btn" onclick="replayStage('dict')" title="Re-apply dictionary rules and run LLM + TTS">↻ Dict</button>`;
    }
    if (item.tag === "profiling_table") {
      return `<button class="inline-btn" onclick="resetProfiler()" title="Clear profiling history">Reset</button>`;
    }
  }
  return "";
}

function buildLayout(settings) {
  const layout = settings.ui_layout || {};
  const left = document.getElementById("left_col");
  const right = document.getElementById("right_col");
  left.style.width = (layout.left_width_pct || 68) + "%";
  right.style.width = (layout.right_width_pct || 32) + "%";

  if (layoutBuilt) return;
  layoutBuilt = true;

  [
    [left, layout.left_column || []],
    [right, layout.right_column || []],
  ].forEach(([container, items]) => {
    container.innerHTML = "";
    items.forEach((item) => {
      const box = document.createElement("div");
      box.className = "box";
      box.id = item.type === "status_bar" ? `box_sb_${item.id}` : `box_fr_${item.tag}`;
      const head = `
        <div class="box-head">
          <div style="display:flex;align-items:center;gap:6px;">${renderLeftCheckbox(item)}<span class="box-title">${item.title}</span></div>
          <div class="box-controls">${renderRightControls(item)}</div>
        </div>`;

      if (item.type === "status_bar") {
        box.innerHTML = `${head}<div class="status-line" id="sb_${item.id}">Waiting...</div>`;
      } else if (item.type === "frame") {
        if (item.tag === "profiling_table") {
          box.innerHTML = `${head}<div class="prof-wrap" id="fr_${item.tag}"><div style="color:#8b949e;padding:6px;">Waiting for first turn...</div></div>`;
        } else {
          const rows = Math.max(2, Math.round((item.height || 6) * 0.8));
          box.innerHTML = `${head}<textarea id="fr_${item.tag}" rows="${rows}" readonly></textarea>`;
        }
      }
      container.appendChild(box);
    });
  });
}
