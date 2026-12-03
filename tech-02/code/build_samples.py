"""生成示例数据（全部为虚构、已脱敏的示意邮件，标注由人工给出）。"""
import json

R = "2026-12-01"
N = None


def g(cat, product=N, quantity=N, price=N, cur=N, inco=N, country=N, ref=N,
      dl=N, tag="typical"):
    return {"category": cat, "product": product, "quantity": quantity,
            "target_price": price, "currency": cur, "incoterm": inco,
            "destination_country": country, "order_ref": ref,
            "deadline_iso": dl, "tag": tag}


S = [
 ("Hi, we are a distributor in Germany. Please quote for 5,000 pcs stainless steel water bottles, FOB Ningbo, target price USD 2.10. We need delivery before 30 June 2027. Regards, [NAME], [COMPANY]",
  g("new_rfq", "stainless steel water bottles", 5000, 2.10, "USD", "FOB", "DE", dl="2027-06-30")),
 ("Looking for LED street lights, 200 units, CIF Jeddah, Saudi Arabia. What is your best price? Need the quote this week.",
  g("new_rfq", "led street lights", 200, inco="CIF", country="SA")),
 ("We need 12,000 meters of cotton webbing tape for our factory in Poland. Please send price EXW.",
  g("new_rfq", "cotton webbing tape", 12000, inco="EXW", country="PL")),
 ("Interested in silicone phone cases, around 3000 pcs per model, 5 models. Price DDP to United States, target $0.85 per piece.",
  g("new_rfq", "silicone phone cases", N, 0.85, "USD", "DDP", "US", tag="ambiguous")),
 ("Dear sir, we would like a quotation for five thousand pieces of ceramic mugs, FOB Shenzhen, Brazil market.",
  g("new_rfq", "ceramic mugs", 5000, inco="FOB", country="BR")),
 ("Please quote for 800 sets of garden furniture to Mexico, CIF Veracruz. Target price is EUR 45 per set.",
  g("new_rfq", "garden furniture", 800, 45.0, "EUR", "CIF", "MX")),
 ("Need 20 tons of recycled PET pellets, CFR Vietnam port. Need delivery within 6 weeks. Payment by LC.",
  g("new_rfq", "recycled pet pellets", 20, inco="CFR", country="VN", dl="2027-01-12")),
 ("Looking for a supplier of CNC machined aluminum parts. Drawings attached. Quantity 1,000 pcs for first order. Destination Canada, DAP.",
  g("new_rfq", "cnc machined aluminum parts", 1000, inco="DAP", country="CA")),
 ("Hello, price for 2 x 40HQ of ceramic floor tiles to Kazakhstan? FCA?",
  g("new_rfq", "ceramic floor tiles", N, inco="FCA", country="KZ", tag="ambiguous")),
 ("Quote for 500 pcs wireless earbuds, FOB Shenzhen, to United Kingdom, target price £6.5",
  g("new_rfq", "wireless earbuds", 500, 6.5, "GBP", "FOB", "GB")),
 ("Can you send 3 samples of your bamboo cutting boards? We will pay courier cost. Address in Canada.",
  g("sample_request", "bamboo cutting boards", 3, country="CA")),
 ("Before ordering, we want 2 sample sets of the yoga mat series, color grey. Ship to Poland.",
  g("sample_request", "yoga mat series", 2, country="PL")),
 ("Please quote 10 pcs sample of LED strip lights and sample lead time.",
  g("sample_request", "led strip lights", 10, tag="ambiguous")),
 ("Do you offer free samples? We are importing in Germany.",
  g("sample_request", country="DE")),
 ("Sample request: 5 pcs of safety gloves, size L, DAP Warsaw",
  g("sample_request", "safety gloves", 5, inco="DAP", country="PL")),
 ("Hi, any update on PO-48213? The shipment was supposed to leave on Friday.",
  g("order_followup", ref="PO-48213")),
 ("Please find the payment slip for INV-20931. Kindly confirm and send the BL copy.",
  g("order_followup", ref="INV-20931")),
 ("Can we change the packing for order SO-7712 from cartons to pallets?",
  g("order_followup", ref="SO-7712")),
 ("Where is my container? Order PO-50007, vessel name unknown, ETA was last week.",
  g("order_followup", ref="PO-50007")),
 ("We want to reorder the same items as PO-47001 with quantity doubled.",
  g("order_followup", ref="PO-47001", tag="ambiguous")),
 ("The goods in PO-49120 arrived damaged, 30 cartons are crushed. We need a refund or replacement.",
  g("complaint", ref="PO-49120")),
 ("Quality is not what you promised. The zipper breaks after one week. Very disappointed.",
  g("complaint")),
 ("We found the color is different from the sample on order SO-7801. Please explain.",
  g("complaint", ref="SO-7801")),
 ("Wrong quantity shipped for INV-20555: we ordered 1000 pcs but received 800 pcs.",
  g("complaint", quantity=N, ref="INV-20555", tag="ambiguous")),
 ("We are a professional SEO company. We can bring your website to the first page in 7 days. Reply for a free report.",
  g("supplier_pitch")),
 ("Dear manager, we provide online store decoration and operation services. Special discount this month.",
  g("supplier_pitch")),
 ("Hello, our factory offers cheap LED screens. Please find our catalog.",
  g("supplier_pitch")),
 ("Congratulations! You have been selected for a business award. Pay a registration fee to receive it.",
  g("supplier_pitch")),
 ("Out of office until 5 January. I will reply on my return.", g("other")),
 ("Thanks! Received.", g("other")),
]
with open("data/samples.jsonl", "w") as f:
    for i, (email, gold) in enumerate(S, 1):
        f.write(json.dumps({"id": f"e{i:02d}", "received": R, "email": email,
                            "gold": gold}, ensure_ascii=False) + "\n")
print(len(S), "samples")
