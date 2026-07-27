# language-protection-scraping Specification

## Purpose
TBD - created by archiving change switch-topic-language-protection. Update Purpose after archive.
## Requirements
### Requirement: 关键词覆盖语言保护主题
系统 SHALL 使用一组语言保护主题的中英文关键词进行检索，英文关键词 MUST 至少包含 "language protection", "language preservation", "language rights", "endangered language", "linguistic minority", "indigenous language", "mother tongue", "language revitalization", "linguistic diversity", "language policy"；中文关键词 MUST 至少包含 "语言保护", "语言权利", "濒危语言", "母语", "语言多样性", "语言政策", "少数民族语言", "语言复兴"。

#### Scenario: 英文关键词组用于所有 tier1 媒体
- **WHEN** 用户运行 `python scraper.py --tier 1`
- **THEN** 每个 tier1 爬虫收到上述英文关键词逐个搜索

#### Scenario: 中文关键词仅用于 has_chinese=True 媒体
- **WHEN** 抓取 BBC 或 DW（其 `has_chinese=True`）
- **THEN** 除英文关键词外，中文关键词也用于该媒体的搜索

### Requirement: 噪音过滤保留语言保护语义
系统 SHALL 通过 `is_relevant()` 过滤明显与语言保护无关的命中。含以下噪音短语的记录 MUST 被丢弃：programming/machine/assembly/query language、language model / large language model / LLM、strong/bad/foul language、编程/机器/汇编/查询语言、语言模型 / 大语言模型、肢体语言。含以下锚定词的记录 MUST 被保留：language rights, mother tongue, endangered language, linguistic minority, language preservation, indigenous language, 语言权利, 濒危语言, 母语, 少数民族语言, 语言保护, 语言复兴, 语言多样性。

#### Scenario: 命中噪音短语即丢弃
- **WHEN** 记录标题为 "New programming language released"
- **THEN** `is_relevant()` 返回 False，记录不出现在最终 Excel

#### Scenario: 命中锚定词即放行
- **WHEN** 记录标题含 "endangered language" 或 "语言权利"
- **THEN** `is_relevant()` 返回 True

#### Scenario: 弱信号需共现词
- **WHEN** 记录仅含 "language" 单词且无锚定词也无噪音短语
- **THEN** `is_relevant()` 返回 False（宁可漏也不引入无关噪音）

### Requirement: 输出文件命名反映新主题
系统 SHALL 将 Excel 输出文件命名为 `国际媒体_语言保护新闻_YYYYMMDD.xlsx`，sheet 名 SHALL 为 `语言保护新闻`，日期为运行当日。

#### Scenario: 默认命名
- **WHEN** 用户在 2026-07-27 运行 `python scraper.py`
- **THEN** 生成 `output/国际媒体_语言保护新闻_20260727.xlsx`，含 sheet `语言保护新闻`

### Requirement: 复用现有 schema 与 CLI
系统 SHALL 保留 Excel 列 `["标题", "媒体来源", "发布时间", "报道摘要", "原文链接"]`（`--translate` 时插入 `标题翻译` 列于第二列）。所有现有 CLI 参数 `--tier / --years / --start / --end / --source / --debug / --output / --translate / --no-check` MUST 继续生效。

#### Scenario: 单媒体调试
- **WHEN** 用户运行 `python scraper.py --source reuters --debug`
- **THEN** 只跑 Reuters 的第一个关键词，行为与主题切换前一致

