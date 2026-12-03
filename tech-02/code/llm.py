"""模型调用层。MockLLM 是教学用的规则模型，不代表任何真实模型的效果。

MockLLM 有两个 profile，用来模拟"提示词改版前后"的差异；
并按邮件内容哈希注入几类常见的格式事故，用来测试解析与重试逻辑。
"""
import json
import os
import re
import zlib

from prompts import RETRY_TEMPLATE  # noqa: F401  (给调用方参考)

_UNITS = r"(pcs|pieces|units|sets|pairs|kg|tons?|meters|samples)"
_COUNTRY = {"germany": "DE", "united states": "US", "poland": "PL",
            "brazil": "BR", "mexico": "MX", "saudi arabia": "SA",
            "kazakhstan": "KZ", "vietnam": "VN", "canada": "CA",
            "united kingdom": "GB"}
_CUR = {"usd": "USD", "$": "USD", "us$": "USD", "eur": "EUR", "€": "EUR"}

_PITCH = ("seo", "we provide", "we offer", "special discount", "free report",
          "registration fee", "factory offers", "our catalog")
_COMPLAINT = ("damaged", "refund", "replacement", "crushed", "disappointed",
              "different from", "wrong quantity", "not what you promised",
              "breaks")


def _extract(email: str) -> dict:
    t = email
    low = t.lower()
    ev = {}
    r = {k: None for k in ("product", "quantity", "unit", "target_price",
                           "currency", "incoterm", "destination_country",
                           "order_ref", "deadline_text")}
    m = re.search(r"(\d[\d,]*)\s*" + _UNITS + r"\b", t, re.I)
    if m:
        r["quantity"] = int(m.group(1).replace(",", ""))
        r["unit"] = m.group(2).lower()
        ev["quantity"] = m.group(0)
    m = re.search(r"(USD|US\$|EUR|€|\$)\s?(\d+(?:\.\d+)?)", t, re.I)
    if m:
        r["currency"] = _CUR[m.group(1).lower()]
        r["target_price"] = float(m.group(2))
        ev["target_price"] = m.group(0)
    m = re.search(r"\b(FOB|CIF|EXW|DDP|CFR|DAP)\b", t)
    if m:
        r["incoterm"] = m.group(1)
        ev["incoterm"] = m.group(1)
    for name, code in _COUNTRY.items():
        if name in low:
            r["destination_country"] = code
            break
    m = re.search(r"\b[A-Z]{2,3}-\d{4,}\b", t)
    if m:
        r["order_ref"] = m.group(0)
        ev["order_ref"] = m.group(0)
    m = re.search(r"(?:before|by) (\d{1,2} [A-Z][a-z]+ \d{4})|(within \d+ (?:weeks|days))", t)
    if m:
        r["deadline_text"] = m.group(1) or m.group(2)
        ev["deadline_text"] = r["deadline_text"]
    m = re.search(
        r"(?:quote for|quotation for|looking for|need|interested in|samples? of|"
        r"want)\s+(?:a supplier of\s+)?(?:about\s+)?(?:\d[\d,]*\s*\w+\s+of\s+)?"
        r"([a-zA-Z0-9][a-zA-Z0-9 \-]*?)(?=,|\.| for | to | with | in |$)", t, re.I)
    if m and m.group(1).strip().lower() not in ("a", "the"):
        r["product"] = m.group(1).strip()
        ev["product"] = r["product"]
    r["_evidence"] = ev
    return r


def _classify(email: str, profile: str) -> str:
    low = email.lower()
    has_ref = re.search(r"\b[A-Z]{2,3}-\d{4,}\b", email) is not None
    pitch = any(k in low for k in _PITCH)
    complaint = any(k in low for k in _COMPLAINT)
    sample = "sample" in low
    rfq = any(k in low for k in ("quote", "quotation", "price", "looking for",
                                 "need", "interested"))
    if profile == "v1":      # 旧版：先看订单号
        order = [("supplier_pitch", pitch), ("order_followup", has_ref),
                 ("complaint", complaint), ("sample_request", sample),
                 ("new_rfq", rfq)]
    else:                    # 改版：投诉意图优先于订单号
        order = [("complaint", complaint), ("supplier_pitch", pitch),
                 ("order_followup", has_ref), ("sample_request", sample),
                 ("new_rfq", rfq)]
    for cat, hit in order:
        if hit:
            return cat
    return "other"


class MockLLM:
    def __init__(self, profile="v2", inject_faults=True):
        self.profile = profile
        self.inject_faults = inject_faults
        self.calls = 0

    def complete(self, system: str, user: str) -> str:
        self.calls += 1
        m = re.search(r"<email>\n(.*?)\n</email>", user, re.S)
        email = m.group(1)
        retrying = "上一次输出有以下问题" in user
        f = _extract(email)
        ev = f.pop("_evidence")
        out = {"category": _classify(email, self.profile), **f,
               "evidence": ev}
        if out["category"] in ("supplier_pitch", "other"):
            out = {**out, "quantity": None, "unit": None,
                   "target_price": None, "currency": None, "order_ref": None,
                   "evidence": {}}
        fault = zlib.crc32(email.encode()) % 8
        if self.inject_faults and not retrying:
            if fault == 2 and out["quantity"] is not None:
                out["quantity"] = f"about {out['quantity']:,}"
            elif fault == 3:
                out["category"] = out["category"].upper()
            elif fault == 4 and out["product"] is not None:
                out["evidence"] = {**out["evidence"],
                                   "product": "premium export grade " + out["product"]}
            body = json.dumps(out, ensure_ascii=False)
            if fault == 0:
                return "```json\n" + body + "\n```"
            if fault == 1:
                return "Sure, here is the result:\n" + body + "\nHope this helps."
            return body
        return json.dumps(out, ensure_ascii=False)


class OpenAICompatibleClient:
    """真实调用的最小适配（本文未运行，仅作接口示意）。
    地址、密钥、模型名从环境变量读取。"""

    def __init__(self):
        self.base = os.environ["LLM_BASE_URL"].rstrip("/")
        self.key = os.environ["LLM_API_KEY"]
        self.model = os.environ["LLM_MODEL"]

    def complete(self, system: str, user: str) -> str:
        import urllib.request
        payload = {"model": self.model, "temperature": 0,
                   "messages": [{"role": "system", "content": system},
                                {"role": "user", "content": user}]}
        req = urllib.request.Request(
            self.base + "/chat/completions", json.dumps(payload).encode(),
            {"Content-Type": "application/json",
             "Authorization": "Bearer " + self.key})
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.load(resp)["choices"][0]["message"]["content"]
