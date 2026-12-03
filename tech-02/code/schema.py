"""字段定义与校验：模型输出一律当作不可信输入。"""
import re
from datetime import date, datetime, timedelta

CATEGORIES = ("new_rfq", "sample_request", "order_followup", "complaint",
              "supplier_pitch", "other")
INCOTERMS = ("EXW", "FCA", "FOB", "CFR", "CIF", "DAP", "DDP")
CURRENCIES = ("USD", "EUR", "GBP", "CNY")
COUNTRIES = ("US", "CA", "MX", "BR", "GB", "DE", "PL", "SA", "KZ", "VN")
# 必须能在原文里找到出处的字段
EVIDENCE_FIELDS = ("product", "quantity", "target_price", "incoterm",
                   "order_ref", "deadline_text")
ALL_FIELDS = ("category", "product", "quantity", "unit", "target_price",
              "currency", "incoterm", "destination_country", "order_ref",
              "deadline_text", "deadline_iso")


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


def parse_deadline(text, received: date):
    """相对日期由代码算，不让模型算。解析不了就返回 None，而不是猜。"""
    if not text:
        return None
    t = _norm(text)
    for fmt in ("%d %B %Y", "%B %d, %Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(text.strip(), fmt).date().isoformat()
        except ValueError:
            pass
    m = re.fullmatch(r"(?:within|in) (\d+) (day|days|week|weeks)", t)
    if m:
        n = int(m.group(1)) * (7 if m.group(2).startswith("week") else 1)
        return (received + timedelta(days=n)).isoformat()
    return None


def validate(raw, email_text: str, received: date):
    """返回 (clean_dict | None, errors)。errors 会原样回灌给模型做重试。"""
    errors = []
    if not isinstance(raw, dict):
        return None, ["顶层必须是 JSON 对象"]
    extra = set(raw) - set(ALL_FIELDS) - {"evidence"}
    if extra:
        errors.append(f"出现未定义字段: {sorted(extra)}")
    out = {k: raw.get(k) for k in ALL_FIELDS if k != "deadline_iso"}

    if out["category"] not in CATEGORIES:
        errors.append(f"category={out['category']!r} 不在枚举 {CATEGORIES} 内")

    q = out["quantity"]
    if q is not None:
        if isinstance(q, bool):
            errors.append("quantity 不能是布尔值")
        elif isinstance(q, str) and re.fullmatch(r"\d[\d,]*", q.strip()):
            out["quantity"] = int(q.replace(",", ""))
        elif isinstance(q, float) and q.is_integer():
            out["quantity"] = int(q)
        elif not isinstance(q, int):
            errors.append(f"quantity={q!r} 必须是正整数或 null")
        if isinstance(out["quantity"], int) and out["quantity"] <= 0:
            errors.append("quantity 必须大于 0")

    p = out["target_price"]
    if p is not None:
        if isinstance(p, str) and re.fullmatch(r"\d+(\.\d+)?", p.strip()):
            out["target_price"] = float(p)
        elif not isinstance(p, (int, float)) or isinstance(p, bool) or p <= 0:
            errors.append(f"target_price={p!r} 必须是正数或 null")
    if out["target_price"] is not None and out["currency"] not in CURRENCIES:
        errors.append("给了 target_price 就必须给 currency（USD/EUR/GBP/CNY）")
    if out["currency"] is not None and out["currency"] not in CURRENCIES:
        errors.append(f"currency={out['currency']!r} 不合法")
    if out["incoterm"] is not None and out["incoterm"] not in INCOTERMS:
        errors.append(f"incoterm={out['incoterm']!r} 不合法")
    if (out["destination_country"] is not None
            and out["destination_country"] not in COUNTRIES):
        errors.append("destination_country 必须是两位国家代码或 null")

    # 出处校验：模型给出的值，必须能在原文里找到对应原话
    ev = raw.get("evidence") or {}
    text = _norm(email_text)
    for f in EVIDENCE_FIELDS:
        if out.get(f) is None:
            continue
        snippet = ev.get(f)
        if not isinstance(snippet, str) or not snippet.strip():
            errors.append(f"{f} 有值但 evidence.{f} 为空")
        elif _norm(snippet) not in text:
            errors.append(f"evidence.{f}={snippet!r} 在原文中找不到")

    # 一致性规则
    if out["category"] == "supplier_pitch" and any(
            out[f] is not None for f in ("quantity", "target_price", "order_ref")):
        errors.append("supplier_pitch 不应抽取询价字段")

    out["deadline_iso"] = parse_deadline(out.get("deadline_text"), received)
    if errors:
        return None, errors
    return out, []
