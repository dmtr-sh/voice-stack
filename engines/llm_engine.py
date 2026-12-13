import threading
import requests
from engines.search_engine import web_search

def _extract_model_ids(payload) -> list[str]:
    items = []
    if isinstance(payload, dict):
        items = payload.get("data") or payload.get("models") or []
    elif isinstance(payload, list):
        items = payload

    found: list[str] = []
    for item in items:
        if isinstance(item, str) and item.strip():
            found.append(item.strip())
        elif isinstance(item, dict):
            mid = item.get("id") or item.get("model") or item.get("name")
            if isinstance(mid, str) and mid.strip():
                found.append(mid.strip())
    return found

def fetch_brain_models(brain_cfg: dict) -> list[str]:
    static_models = list(brain_cfg.get("models", []))
    if not brain_cfg.get("auto_discover", True):
        return static_models

    base_url = brain_cfg.get("base_url", "").rstrip("/")
    if not base_url:
        return static_models

    api_key = brain_cfg.get("api_key", "none")
    headers = {"Authorization": f"Bearer {api_key}"} if api_key and api_key != "none" else {}

    candidates = [f"{base_url}/models"]
    if not base_url.endswith("/v1"):
        candidates.append(f"{base_url}/v1/models")

    for url in candidates:
        try:
            resp = requests.get(url, headers=headers, timeout=5.0)
            resp.raise_for_status()
            discovered = _extract_model_ids(resp.json())
            if discovered:
                return list(dict.fromkeys(discovered + static_models))
        except Exception:
            continue
    return static_models

def ask_qwen(
    user_text: str,
    history: list,
    cfg: dict,
    effective_lang: str = "ru",
    precomputed_ctx: str | None = None,
    stop_event: threading.Event | None = None,
    abort_mgr=None,
) -> str:
    brains_root = cfg.get("brains_cfg", {})
    brains_dict = brains_root.get("brains", {})
    if not brains_dict:
        raise RuntimeError("LLM provider list is empty — check configs/providers.json")

    brain_id = cfg["active"].get("brain_id", "local_llamacpp")
    brain = brains_dict.get(brain_id) or next(iter(brains_dict.values()))

    sys_prompt = brains_root["prompts"]["brain_ru" if effective_lang == "ru" else "brain_en"]
    prompt_content = user_text

    if cfg["active"].get("search", True):
        ctx = precomputed_ctx if precomputed_ctx is not None else web_search(
            user_text, cfg["search"]["max_results"], "ru-ru" if effective_lang == "ru" else "wt-wt"
        )
        if ctx:
            if effective_lang == "ru":
                prompt_content = (
                    f"Вопрос пользователя: {user_text}\n\n"
                    f"Справка из интернета:\n{ctx}\n\n"
                    f"Ответь на вопрос, используя справку выше."
                )
            else:
                prompt_content = (
                    f"User question: {user_text}\n\n"
                    f"Web search context:\n{ctx}\n\n"
                    f"Answer the question using the context above."
                )

    messages = [{"role": "system", "content": sys_prompt}] + history[-6:] + [{"role": "user", "content": prompt_content}]
    api_key = brain.get("api_key", "none")
    headers = {"Authorization": f"Bearer {api_key}"} if api_key and api_key != "none" else {}
    url = brain["base_url"].rstrip("/") + "/chat/completions"

    sess = requests.Session()
    if abort_mgr:
        abort_mgr.register_session(sess)
    try:
        resp = sess.post(
            url,
            headers=headers,
            json={"model": cfg["active"].get("llm", "qwen"), "messages": messages, "temperature": 0.2, "max_tokens": 180},
            timeout=(5, 60),
        )
        if stop_event and stop_event.is_set():
            return ""
        data = resp.json()
        if not resp.ok or "choices" not in data:
            err_msg = data.get("error", data) if isinstance(data, dict) else resp.text
            raise RuntimeError(f"LLM HTTP {resp.status_code}: {err_msg}")
        return data["choices"][0]["message"]["content"].strip()
    except Exception:
        if stop_event and stop_event.is_set():
            return ""
        raise
    finally:
        if abort_mgr:
            abort_mgr.unregister_session(sess)
        sess.close()
