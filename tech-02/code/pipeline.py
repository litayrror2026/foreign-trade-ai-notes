import json
from datetime import date

from prompts import RETRY_TEMPLATE, SYSTEM_PROMPT, USER_TEMPLATE
from redact import redact
from schema import validate

# 只有 supplier_pitch 允许自动归档；其余一律进人能看到的队列
QUEUES = {"new_rfq": "sales", "sample_request": "sales",
          "order_followup": "ops", "complaint": "service_urgent",
          "supplier_pitch": "archive", "other": "human_triage"}


def extract_json(text: str):
    """容忍代码围栏和前后废话，但只取第一个完整 JSON 对象。"""
    s = text.strip()
    if s.startswith("```"):
        s = s.split("\n", 1)[1] if "\n" in s else s
        s = s.rsplit("```", 1)[0]
    start = s.find("{")
    if start < 0:
        raise ValueError("输出里没有 JSON 对象")
    obj, _ = json.JSONDecoder().raw_decode(s[start:])
    return obj


def triage(email_text: str, received: date, llm, max_retries: int = 1) -> dict:
    safe = redact(email_text)
    user = USER_TEMPLATE.format(email=safe)
    history, last_raw = [], None
    for attempt in range(max_retries + 1):
        prompt = user + (RETRY_TEMPLATE.format(errors="\n".join(
            "- " + e for e in history[-1])) if history else "")
        last_raw = llm.complete(SYSTEM_PROMPT, prompt)
        try:
            clean, errors = validate(extract_json(last_raw), safe, received)
        except (ValueError, json.JSONDecodeError) as exc:
            clean, errors = None, [f"JSON 解析失败: {exc}"]
        if clean is not None:
            return {"status": "ok", "attempts": attempt + 1, "fields": clean,
                    "queue": QUEUES[clean["category"]], "errors": []}
        history.append(errors)
    # 重试用完：不丢弃，原样交给人
    return {"status": "failed", "attempts": max_retries + 1, "fields": None,
            "queue": "human_triage", "errors": history[-1], "raw": last_raw}
