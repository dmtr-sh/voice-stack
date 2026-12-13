from typing import Any

def build_quality_index(profiler) -> dict[str, dict[str, Any]]:
    """Aggregate average stage latencies per model from profiler history."""
    if profiler is None or not getattr(profiler, "table", None):
        return {}

    acc: dict[str, dict[str, list[int]]] = {}
    for row in profiler.table.rows:
        for stage, mod_key, w_key, c_key in (
            ("asr", "m_asr", "asr_w", "asr_c"),
            ("llm", "m_llm", "llm_w", "llm_c"),
            ("tts", "m_tts", "tts_w", "tts_c"),
        ):
            mod_name = str(row.get(mod_key, "")).strip()
            raw_w = str(row.get(w_key, "-")).strip()
            raw_c = str(row.get(c_key, "-")).strip()
            if not mod_name or mod_name in ("-", "lfm3 ->", "-> OMNI ->", "-> lfm3") or not raw_w.isdigit():
                continue
            bucket = acc.setdefault(mod_name, {"w": [], "c": []})
            bucket["w"].append(int(raw_w))
            if raw_c.isdigit():
                bucket["c"].append(int(raw_c))

    result: dict[str, dict[str, Any]] = {}
    for mod_name, vals in acc.items():
        w_list = vals["w"]
        c_list = vals["c"]
        if w_list:
            result[mod_name] = {
                "samples": len(w_list),
                "avg_ms": round(sum(w_list) / len(w_list), 1),
                "avg_cpu_ms": round(sum(c_list) / len(c_list), 1) if c_list else None,
            }
    return result

def resolve_model_quality(model_id: str, quality_idx: dict[str, dict[str, Any]]) -> dict[str, Any] | None:
    if model_id in quality_idx:
        return quality_idx[model_id]
    short = model_id.split("/")[-1][:14]
    for k, v in quality_idx.items():
        if k == short or short.startswith(k.rstrip(".")):
            return v
    return None
