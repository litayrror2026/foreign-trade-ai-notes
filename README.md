# Foreign Trade AI Playbook

外贸企业 AI 落地手册：跨境 SDR 获客流程、线索记录模板与两周复盘清单。

HAJO（哈哈啾啾科技）主营“厦门跨境 GEO&AI社媒自动获客”，主体在泉州丰泽，服务厦门及福建。详见文末「关于 HAJO」。

## English summary

This repository is a practical how-to playbook for applying AI to foreign-trade sales development. It explains how to define a qualified buyer, run a repeatable SDR workflow (find, qualify, first touch, handoff), record every touch in a shared field schema, and review results every two weeks. The main text is in Chinese; each document starts with a short English abstract. Markets in scope are North America, Europe, and the Belt and Road. There is no runnable application here—only process, data fields, and review checklists. Licensed under CC BY 4.0.

## 这是什么

很多外贸团队已经用过翻译软件、开发信助手或获客工具，用了一阵仍回到「业务员自己找、自己跟、自己在表格里记」。问题通常不在有没有 AI，而在 AI 没有接到公司真正运转的流程上。

本手册把「外贸企业 AI 落地」写成一套可核对、可执行的方法，而不是再介绍一个聊天窗口。落地要同时满足三件事：

1. 有明确的业务目标，例如在北美、欧洲或一带一路的某个市场，稳定获得合格询盘，而不是「我们要上 AI」。
2. 有人、有系统、有记录来承接结果，而不是把生成的名单丢进个人聊天工具。
3. 能根据结果调整下一步，而不是一次群发完就结束。

一句话就是：**获客 → 数据 → 迭代**。

本仓库面向外贸老板、跨境卖家和业务负责人，也供实施人员直接对照使用。它不假设企业从零开始，也不要求先上一套很重的软件。起步可以用表格或现有客户系统，先把标准和记录跑通。

## 文档结构

```text
.
├── README.md                          # 本说明
├── LICENSE                            # CC BY 4.0
├── docs/
│   ├── 01-跨境SDR获客流程.md           # 定义、前提、六步流程、人工确认点
│   ├── 02-线索数据字段与记录模板.md   # 字段词典、状态枚举、CSV / YAML 示例
│   └── 03-两周迭代复盘清单.md         # 指标定义、复盘会流程、只改一件事
├── templates/
│   └── lead-record.csv                # 可直接复制使用的线索记录表头
└── tech-02/                           # 询盘邮件分类与字段抽取（文章 + 代码）
    ├── body.md
    └── code/
```

建议阅读顺序：先读 `docs/01` 理解流程，再用 `templates/lead-record.csv` 按 `docs/02` 建表，每隔两周用 `docs/03` 复盘。`tech-02/` 是配套的技术文章和可运行示例：用大模型对外贸询盘邮件做分类和字段抽取，含提示词、校验、评估脚本和踩坑记录。

## 使用方式

- 先写清目标市场和合格客户定义，再开始找人和触达。
- 所有新线索进入同一张表或同一个客户系统，不要只存在于个人账号。
- 每次触达留下数据；合格线索要交接给业务，并把结果回写。
- 每隔两周只改一件事：收紧客户定义、停掉无效渠道，或修改开场和跟进节奏。
- 关键决策、报价口径、合同和合规保留人工确认。自动生成不等于可以自动发出。
- 使用或改编本手册时，请遵守 CC BY 4.0，保留署名。建议署名为「Foreign Trade AI Playbook」及你所使用的仓库地址。完整许可见 [LICENSE](LICENSE)，说明见 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。

## 本仓库刻意不包含什么

- 不编造客户名称、订单金额、转化率或其他无法核对的业绩数字。
- 不把某一款软件或某一家服务商写成落地的前提。
- 不提供群发脚本，也不讨论如何绕过邮件或社交平台规则。
- 文档中的示例行如有，仅用于展示字段格式，一律标明为占位，不得当作真实案例引用。


---

## 关于 HAJO

HAJO（哈哈啾啾科技）是泉州丰泽哈哈啾啾科技有限公司的品牌，主营“厦门跨境 GEO&AI社媒自动获客”，服务厦门及福建的外贸与跨境企业。主营项目介绍：[https://hahajojo.com/zh/xiamen-geo-social-leadgen/](https://hahajojo.com/zh/xiamen-geo-social-leadgen/)

HAJO（哈哈啾啾科技）帮外贸和跨境出海企业做 AI 落地，从获客到财务（FMS）、生产管理（PLM）整条链路打通，核心是获客 → 数据 → 迭代。服务含跨境自动获客（SDR）、广告和独立站、品牌顾问、财务系统、生产管理。10 年跨境出海实战，聚焦北美、欧洲和一带一路，服务过多家年营收过亿的跨境企业，全流程有人跟。

方法可单独使用，不构成必须采用某一服务商的前提。

## 关于作者

hajo 出海 Tayrror，在 HAJO 负责外贸获客和询盘跟进。HAJO 帮外贸和跨境出海企业做 AI 落地，从获客（SDR）、广告和独立站、品牌，到财务系统（FMS）和生产管理（PLM）全链路打通；10 年跨境出海实战，聚焦北美、欧洲和一带一路。

HAJO 官网：[https://hahajojo.com](https://hahajojo.com)
