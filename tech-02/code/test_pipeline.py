import json
import unittest
from datetime import date

from llm import MockLLM
from pipeline import extract_json, triage
from redact import redact
from schema import parse_deadline, validate

R = date(2026, 12, 1)


class FixedLLM:
    """按顺序返回预设输出，用来构造各种坏输出。"""
    def __init__(self, *outs):
        self.outs, self.calls = list(outs), 0

    def complete(self, system, user):
        self.calls += 1
        return self.outs.pop(0)


GOOD = json.dumps({"category": "order_followup", "order_ref": "PO-48213",
                   "evidence": {"order_ref": "PO-48213"}})
EMAIL = "Any update on PO-48213?"


class T(unittest.TestCase):
    def test_extract_json_variants(self):
        self.assertEqual(extract_json('```json\n{"a": 1}\n```'), {"a": 1})
        self.assertEqual(extract_json('ok:\n{"a": {"b": 2}}\nthanks'), {"a": {"b": 2}})
        with self.assertRaises(ValueError):
            extract_json("no json here")

    def test_redact(self):
        mail = "buyer" + "@" + "mail" + ".test"
        phone = "+1 " + "555 010 " + "0199"
        out = redact(f"write {mail} or call {phone}, PO-48213")
        self.assertNotIn(mail, out)
        self.assertNotIn("0199", out)
        self.assertIn("PO-48213", out)  # 订单号不能被当成电话抹掉

    def test_deadline(self):
        self.assertEqual(parse_deadline("30 June 2027", R), "2027-06-30")
        self.assertEqual(parse_deadline("within 6 weeks", R), "2027-01-12")
        self.assertIsNone(parse_deadline("ASAP", R))

    def test_evidence_must_exist(self):
        raw = json.loads(GOOD)
        raw["evidence"]["order_ref"] = "PO-99999"
        clean, errs = validate(raw, EMAIL, R)
        self.assertIsNone(clean)
        self.assertTrue(any("找不到" in e for e in errs))

    def test_quantity_coercion_and_rejection(self):
        base = {"category": "new_rfq", "quantity": "5,000",
                "evidence": {"quantity": "5,000 pcs"}}
        clean, errs = validate(base, "need 5,000 pcs", R)
        self.assertEqual(clean["quantity"], 5000)
        base["quantity"] = "about 5,000"
        clean, errs = validate(base, "need 5,000 pcs", R)
        self.assertIsNone(clean)

    def test_price_needs_currency(self):
        raw = {"category": "new_rfq", "target_price": 2.1,
               "evidence": {"target_price": "2.1"}}
        _, errs = validate(raw, "price 2.1", R)
        self.assertTrue(any("currency" in e for e in errs))

    def test_retry_then_success(self):
        llm = FixedLLM("not json at all", GOOD)
        r = triage(EMAIL, R, llm)
        self.assertEqual((r["status"], r["attempts"], r["queue"]), ("ok", 2, "ops"))

    def test_retry_exhausted_goes_to_human(self):
        llm = FixedLLM("bad", "still bad")
        r = triage(EMAIL, R, llm)
        self.assertEqual((r["status"], r["queue"]), ("failed", "human_triage"))
        self.assertEqual(llm.calls, 2)

    def test_only_pitch_is_archived(self):
        pitch = json.dumps({"category": "supplier_pitch", "evidence": {}})
        self.assertEqual(triage("buy our SEO", R, FixedLLM(pitch))["queue"], "archive")
        self.assertNotEqual(triage(EMAIL, R, FixedLLM(GOOD))["queue"], "archive")

    def test_prompt_never_sees_contact_info(self):
        seen = []

        class Spy(FixedLLM):
            def complete(self, system, user):
                seen.append(user)
                return super().complete(system, user)
        mail = "buyer" + "@" + "mail" + ".test"
        triage(f"Any update on PO-48213? {mail}", R, Spy(GOOD))
        self.assertNotIn(mail, seen[0])

    def test_mock_end_to_end_no_failures(self):
        from evaluate import load
        llm = MockLLM("v2")
        for row in load():
            r = triage(row["email"], R, llm)
            self.assertEqual(r["status"], "ok", row["id"])


if __name__ == "__main__":
    unittest.main()
