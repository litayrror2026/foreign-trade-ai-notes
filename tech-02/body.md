用大模型自动分类外贸询盘邮件并抽取字段：Python 实现、评估方法与踩坑记录

共享询盘邮箱里什么都有：新询价、要样品、催货、投诉，还有一半是推销。人工分拣的问题是慢，更麻烦的是一封投诉混在询价里被晚看了两天。本文只做一件事：把一封邮件变成「类别 + 结构化字段 + 去向队列」，并且能自己评估、出错时不丢信。

完整代码是 8 个文件（含示例数据生成脚本），标准库即可运行。下文贴关键部分。模型调用部分用 mock 代替，所有数字都来自 30 封虚构的示例邮件，**只用来演示评估流程，不代表任何真实模型的效果**。

## 1. 先定类别和去向，再谈提示词

类别只有 6 个：new_rfq（新询价）、sample_request（要样品）、order_followup（已有订单的追踪、改单、付款）、complaint（投诉索赔）、supplier_pitch（对方向我方推销）、other（自动回复、致谢）。

去向有一条硬规则：**只有 supplier_pitch 允许自动归档**，other 和任何校验失败的邮件都进人工队列。因为漏掉一封推销只是多看一眼，漏掉一封询价或投诉才有成本。后面的评估也围绕这条规则设计。

## 2. 提示词：规则要写成可检验的

```
category 只能取：new_rfq / sample_request / order_followup / complaint / supplier_pitch / other
- complaint：只要有投诉意图，即使同时提到订单号，也归 complaint
- sample_request：含"报价+样品"的混合邮件，按样品处理
1. 只抽取邮件里明确写出的值；没写就填 null，禁止推测。
2. quantity 必须是整数。"每款3000件、共5款"这类需要计算的，填 null。
4. destination_country 只有明确说了收货国家才填；城市名不要推断国家。
5. deadline_text 原样抄写交期表述，不要换算成日期。
6. 每个非 null 的字段，必须在 evidence 里逐字复制邮件原话。
```

第 6 条是关键：要求模型给出处，代码再去原文里做子串比对，凭空编出来的值就露馅了。第 5 条同理，日期换算交给代码，模型不擅长也不该算。

## 3. 校验层：把模型输出当不可信输入

```python
def extract_json(text):            # 容忍代码围栏和前后废话
    s = text.strip()
    if s.startswith("```"):
        s = s.split("\n", 1)[1].rsplit("```", 1)[0]
    start = s.find("{")
    obj, _ = json.JSONDecoder().raw_decode(s[start:])
    return obj

# validate() 里的出处校验
for f in EVIDENCE_FIELDS:
    if out.get(f) is None: continue
    snippet = ev.get(f)
    if not snippet:
        errors.append(f"{f} 有值但 evidence.{f} 为空")
    elif _norm(snippet) not in _norm(email_text):
        errors.append(f"evidence.{f}={snippet!r} 在原文中找不到")
```

validate() 还检查：category/incoterm/币种/国家码在不在枚举里；quantity 是不是正整数（`"5,000"` 可以纠正，`"about 5,000"` 直接拒绝）；给了价格就必须给币种；supplier_pitch 不应出现询价字段。

## 4. 主流程：脱敏、重试、兜底

```python
def triage(email_text, received, llm, max_retries=1):
    safe = redact(email_text)            # 邮箱、电话先替换成占位符
    history = []
    for attempt in range(max_retries + 1):
        prompt = USER.format(email=safe) + (RETRY.format(errors=history[-1]) if history else "")
        raw = llm.complete(SYSTEM_PROMPT, prompt)
        try:
            clean, errors = validate(extract_json(raw), safe, received)
        except ValueError as exc:
            clean, errors = None, [f"JSON 解析失败: {exc}"]
        if clean:
            return {"status": "ok", "fields": clean, "queue": QUEUES[clean["category"]]}
        history.append(errors)
    return {"status": "failed", "queue": "human_triage", "raw": raw}   # 不丢，交给人
```

重试时把具体的校验错误原样回灌给模型，比只说"请重新输出"有效得多。重试用完仍失败，就连同原始输出进人工队列。

## 5. 评估：别只看一个准确率

数据是 30 封人工标注的示例邮件，其中 5 封标为 ambiguous（如"每款 3000 件、共 5 款"）。评估脚本输出四类指标：

1. **按类别的精确率、召回率**。垃圾邮件占比高时，把所有邮件判成推销也能拿到不低的总准确率，所以必须分开看。
2. **危险误归档数**：该处理的邮件被送进 archive 的个数，目标恒为 0。
3. **字段命中率**，以及**标注为空时模型误填了几个**。后者衡量"乱编"，比命中率更重要。
4. **两个提示词版本的差异清单**：只列分类发生变化的样本，每次改提示词都能看到修好了哪些、弄坏了哪些。

用 mock 模拟"提示词改版"后，v1 与 v2 的对比如下（示意数据，不是实测效果）：

| 版本 | complaint 召回 | order_followup 精确率 | 危险误归档 |
|---|---|---|---|
| v1：先看订单号 | 1/4 | 5/8 | 0 |
| v2：投诉意图优先 | 4/4 | 5/5 | 0 |

差异清单精确指出 e21、e23、e24 三封"带订单号的投诉"被 v1 当成了订单追踪，这是一类很典型的错误：提示词里没写优先级，规则冲突时输出就不稳定。

## 6. 踩坑记录

**格式事故比想象中多。** mock 按邮件哈希注入了五类故障：代码围栏、前后废话、数量写成 "about 3000"、枚举大小写错、出处是编造的。关闭重试时 30 封里 8 封校验失败，开启 1 次带错误信息的重试后降为 0。围栏和废话由 extract_json 直接吸收，不需要消耗重试。

**精确匹配会冤枉抽取。** 产品名字段精确匹配只有 6/14，改成"互相包含即算对"后是 10/14。两种口径要同时输出，才能区分"多抄了几个词"和"真抽错了"。

**需要计算的字段让模型留空。** e04 的"每款 3000 件、共 5 款"，模型输出了 3000；e24 的"订了 1000 收到 800"，输出了 1000。这类要么在提示词里明确"拿不准填 null"，要么在代码里加规则，否则会悄悄进数据库。

**不要让模型推断。** 城市名到国家（Warsaw → PL）、"FCA"这种你的枚举外的贸易术语，模型要么漏要么猜。先把枚举补全，评估集里保留这类样本。

**脱敏测试要写。** 邮箱和电话在进模型前替换成占位符，但订单号 PO-48213 不能被当电话抹掉，这条有单元测试。出处校验也必须基于脱敏后的文本，否则会拿模型没见过的原文去比对。

**附件看不到。** "图纸见附件"的询价，数量和规格都在附件里。目前做法是分类为 new_rfq，字段留空，并在队列里提示人去看附件。

**自报置信度别用。** 模型给的 0 到 1 置信度通常都偏高，不适合做分流依据；这里分流只看类别规则和校验是否通过。

## 7. 换成真实模型要做什么

把 MockLLM 换成真实调用，接口只有一个方法 complete(system, user)，示例适配器从环境变量读取地址、密钥和模型名。换完之后：

1. 把 30 封示例换成自己邮箱里脱敏后的真实样本，建议 100 封以上，并保证 complaint 和 order_followup 有足够数量。
2. 温度设为 0，先跑一遍看按类指标和危险误归档。
3. 每改一次提示词，保存预测结果并跑差异清单，只保留确实更好的改动。
4. 上线后，每一封被人改过类别的邮件都补进评估集。

单元测试共 11 个，覆盖 JSON 提取、脱敏、日期解析、出处校验、重试、兜底和"只有推销可归档"。
