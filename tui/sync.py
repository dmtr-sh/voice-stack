from textual.widgets import Select

SELECT_MAP = {
    "sel_asr_prov": ("asr_provider", str),
    "sel_asr_mod": ("asr_model", str),
    "sel_brain": ("brain_id", str),
    "sel_llm": ("llm", str),
    "sel_tts_prov": ("tts_provider", str),
    "sel_tts_mod": ("tts_model", str),
    "sel_tts_lang": ("tts_lang", str),
    "sel_lang": ("lang", str),
    "sel_omni": ("omni_passthrough", lambda v: v == "true"),
    "sel_search": ("search", lambda v: v == "true"),
    "sel_in_mode": ("input_mode", str),
    "sel_auto_ret": ("auto_return_voice", lambda v: v == "true"),
}

def _sync_provider_pair(app, prov_sel_id: str, mod_sel_id: str, providers: dict, role: str, act: dict):
    if not providers:
        return
    prov_key = "brain_id" if role == "llm" else f"{role}_provider"
    mod_key = "llm" if role == "llm" else f"{role}_model"

    sel_p = app.query_one(f"#{prov_sel_id}", Select)
    sel_p.set_options([(p.get("name", pid), pid) for pid, p in providers.items()])
    cur_pid = act.get(prov_key) if act.get(prov_key) in providers else next(iter(providers))
    app._last_applied[prov_key] = cur_pid
    sel_p.value = cur_pid

    p_obj = providers[cur_pid]
    models = [m["id"] for m in p_obj.get("models_meta", []) if role in m.get("roles", [])]
    if not models:
        models = list(p_obj.get("models", [])) or ["default"]

    sel_m = app.query_one(f"#{mod_sel_id}", Select)
    sel_m.set_options([(m, m) for m in models])
    cur_mod = act.get(mod_key) if act.get(mod_key) in models else models[0]
    app._last_applied[mod_key] = cur_mod
    sel_m.value = cur_mod

def apply_settings_to_ui(app, settings: dict):
    act = settings.get("active", {})
    app._last_applied = dict(act)

    _sync_provider_pair(app, "sel_asr_prov", "sel_asr_mod", settings.get("asr_providers", {}), "asr", act)
    _sync_provider_pair(app, "sel_brain", "sel_llm", settings.get("llm_providers") or settings.get("brains", {}), "llm", act)
    _sync_provider_pair(app, "sel_tts_prov", "sel_tts_mod", settings.get("tts_providers", {}), "tts", act)

    for sel_id, key in (("sel_tts_lang", "tts_lang"), ("sel_lang", "lang")):
        if key in act:
            app.query_one(f"#{sel_id}", Select).value = act[key]

    app.query_one("#sel_omni", Select).value = "true" if act.get("omni_passthrough") else "false"
    app.query_one("#sel_search", Select).value = "true" if act.get("search") else "false"
    app.query_one("#sel_auto_ret", Select).value = "true" if act.get("auto_return_voice") else "false"

    imode = act.get("input_mode", "voice")
    app.query_one("#sel_in_mode", Select).value = imode
    if "audio_in" in app.status_bars:
        app.status_bars["audio_in"].set_source_active(imode == "voice")
    if "asr_raw" in app.frame_widgets:
        app.frame_widgets["asr_raw"].set_editable(imode == "asr_raw")
    if "asr_text" in app.frame_widgets:
        app.frame_widgets["asr_text"].set_editable(imode == "asr_text")
    if imode in ("asr_raw", "asr_text") and imode in app.frame_widgets:
        app.frame_widgets[imode].focus()

    is_16k = settings.get("audio", {}).get("asr_preset_16k", True)
    app._last_applied["asr_preset_16k"] = bool(is_16k)
    app.query_one("#sel_asr_rate", Select).value = "true" if is_16k else "false"

    mon_on = settings.get("monitoring", {}).get("enabled", True)
    app._last_applied["mon_enabled"] = mon_on
    app.query_one("#sel_mon", Select).value = "true" if mon_on else "false"
