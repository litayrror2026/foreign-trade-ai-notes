import json
import sys
from collections import Counter, defaultdict
from datetime import date

from llm import MockLLM
from pipeline import triage
from schema import CATEGORIES

FIELDS = ("product", "quantity", "target_price", "currency", "incoterm",
          "destination_country", "order_ref", "deadline_iso")
# 误归档的代价最高：这些类别绝不能被送进 archive
MUST_NOT_ARCHIVE = {"new_rfq", "sample_request", "order_followup", "complaint"}


def load(path="data/samples.jsonl"):
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f]


def run(llm, rows):
    preds = {}
    for r in rows:
        preds[r["id"]] = triage(r["email"], date.fromisoformat(r["received"]), llm)
    return preds


def _norm(v):
    return v.strip().lower() if isinstance(v, str) else v


def report(rows, preds, title=""):
    print(f"===== {title} =====")
    cat_pred = {}
    for r in rows:
        p = preds[r["id"]]
        cat_pred[r["id"]] = p["fields"]["category"] if p["fields"] else "FAILED"
    st = Counter(p["status"] for p in preds.values())
    retried = sum(1 for p in preds.values() if p["attempts"] > 1)
    print(f"解析/校验: ok={st['ok']} failed={st['failed']}  触发重试={retried}")

    print("\n分类（按类）:")
    print(f"{'category':16s}{'n':>3s}{'P':>6s}{'R':>6s}{'F1':>6s}")
    for c in CATEGORIES:
        tp = sum(1 for r in rows if r["gold"]["category"] == c and cat_pred[r["id"]] == c)
        fp = sum(1 for r in rows if r["gold"]["category"] != c and cat_pred[r["id"]] == c)
        fn = sum(1 for r in rows if r["gold"]["category"] == c and cat_pred[r["id"]] != c)
        n = tp + fn
        p_ = tp / (tp + fp) if tp + fp else 0.0
        r_ = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * p_ * r_ / (p_ + r_) if p_ + r_ else 0.0
        print(f"{c:16s}{n:3d}{p_:6.2f}{r_:6.2f}{f1:6.2f}")

    conf = defaultdict(Counter)
    for r in rows:
        conf[r["gold"]["category"]][cat_pred[r["id"]]] += 1
    print("\n混淆（只列分错的）:")
    for g, cnt in conf.items():
        for p, n in cnt.items():
            if p != g:
                print(f"  gold={g} -> pred={p}: {n}")

    bad = [r["id"] for r in rows
           if r["gold"]["category"] in MUST_NOT_ARCHIVE
           and preds[r["id"]]["queue"] == "archive"]
    print(f"\n危险误归档（该处理的邮件进了 archive）: {len(bad)} {bad}")

    print("\n字段（有标注值时的命中率 / 标注为空时的误填数）:")
    for f in FIELDS:
        hit = tot = halluc = 0
        for r in rows:
            fl = preds[r["id"]]["fields"]
            if not fl:
                continue
            g, p = _norm(r["gold"][f]), _norm(fl.get(f))
            if g is not None:
                tot += 1
                hit += g == p
            elif p is not None:
                halluc += 1
        extra = ""
        if f == "product":  # 宽松口径：互相包含即算对，避免把"多抄了几个词"和"抽错了"混在一起
            lax = sum(1 for r in rows if preds[r["id"]]["fields"]
                      and r["gold"][f] and preds[r["id"]]["fields"].get(f)
                      and (r["gold"][f] in _norm(preds[r["id"]]["fields"][f])
                           or _norm(preds[r["id"]]["fields"][f]) in r["gold"][f]))
            extra = f"   宽松口径 {lax}/{tot}"
        print(f"  {f:20s} {hit}/{tot}   误填 {halluc}{extra}")


def diff(rows, a, b):
    print("\n===== 两个版本之间发生变化的样本 =====")
    for r in rows:
        ca = a[r["id"]]["fields"]["category"]
        cb = b[r["id"]]["fields"]["category"]
        if ca != cb:
            ok = lambda c: "对" if c == r["gold"]["category"] else "错"
            print(f"  {r['id']}: {ca}({ok(ca)}) -> {cb}({ok(cb)})  | {r['email'][:60]}")


if __name__ == "__main__":
    rows = load()
    v1 = run(MockLLM("v1"), rows)
    v2 = run(MockLLM("v2"), rows)
    report(rows, v1, "提示词 v1（mock）")
    print()
    report(rows, v2, "提示词 v2（mock）")
    diff(rows, v1, v2)
    if "--dump" in sys.argv:
        json.dump(v2, open("preds_v2.json", "w"), ensure_ascii=False, indent=1)
