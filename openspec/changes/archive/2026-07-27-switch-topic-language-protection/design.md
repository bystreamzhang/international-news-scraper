## Context

本仓库已实现"民族/种族"主题的国际新闻爬虫（6 家 tier1 媒体 + 若干 tier2），架构上已把"搜什么"（关键词、噪音过滤）与"怎么搜"（各媒体的 search 方法）解耦。现在需要把主题切换为"语言保护"，其余能力（去重、排序、翻译、Excel 导出）继续复用。

用户是法学同学，用途为课程作业检索，非生产系统；对完整性 > 精确性有宽容度（宁可多召回让人工筛选）。

## Goals / Non-Goals

**Goals:**
- 用一组语言保护相关的中英文关键词跑现有 6 家 tier1 媒体
- 过滤明显噪音（编程语言、机器语言、身体语言、语言模型/LLM 等），保住语言权利/濒危语言/母语教育等有效命中
- 保持输出 Excel schema 不变，只改文件名前缀
- 现有 CLI 参数 (`--tier / --years / --start / --end / --source / --debug / --translate`) 全部保留

**Non-Goals:**
- 不改任何 `sources/*.py` 爬虫实现
- 不新增媒体源
- 不改 `filter_review.py` 之外的辅助脚本（若有 output/* 旧数据，保持原样）
- 不做主题切换的动态化（本次直接改常量，不引入配置文件）

## Decisions

### 决策 1：关键词组成
选定 12 个英文 + 9 个中文关键词。英文覆盖 "language protection / preservation / rights / policy"、"endangered / minority / indigenous language"、"mother tongue / linguistic diversity / revitalization"；中文覆盖"语言保护、语言权利、濒危语言、母语、语言多样性、语言政策、少数民族语言、语言复兴、方言保护"。

**为什么不用更宽泛的"language"单词**：Google News RSS 会返回海量与主题无关的结果（编程语言、外交辞令、"strong language"等），召回过高反而稀释信噪比。

### 决策 2：噪音过滤策略——从头重写而不是打补丁
`is_relevant()` 原来针对 race/minority/tribal 语义，硬删旧规则、加新规则。新规则分三层：
1. **锚定词命中**（中英）→ 放行：`language rights / mother tongue / endangered language / linguistic minority / 语言权利 / 濒危语言` 等
2. **强噪音短语命中**→ 丢弃：`programming language / machine language / assembly language / query language / body language / sign language 之外的手语无关内容 / language model / large language model / LLM / strong language / bad language / foul language / 编程语言 / 机器语言 / 汇编语言 / 查询语言 / 肢体语言 / 语言模型 / 大语言模型`
3. **弱信号"language"单独出现**→ 需同时含教育/文化/民族/权利/保护类共现词才放行，否则丢弃

**权衡**：sign language（手语）本身是语言少数群体的重要议题，规则设计要放行"sign language rights / deaf community"这类，但丢弃与主题无关的手语教学广告。做法：sign language 只在同时缺锚定词时才视为噪音。

### 决策 3：文件名与 CLAUDE.md
- Excel 文件名：`国际媒体_语言保护新闻_YYYYMMDD.xlsx`
- Sheet 名：`语言保护新闻`
- `CLAUDE.md` 保留原有媒体列表和接口文档（这些是稳定资产），只替换任务说明、关键词、示例命令、进度清单

### 决策 4：filter_review.py 的处置
该脚本是"后置人工复审"工具，其规则表针对旧主题。本次同步更新其常量与 scraper.py 保持一致，但不做深度重构。

## Risks / Trade-offs

- **[风险] 召回过低**：语言保护是相对小众主题，某些关键词在英文媒体命中可能极少 → **缓解**：先跑 `--debug --source reuters` 抽检 3 个关键词的返回量，若普遍 <5 条则加宽关键词列表
- **[风险] 中文关键词返回大量国内政策/教材类结果**：Google News RSS 会混入非目标媒体 → **缓解**：BBC/DW 中文版本身即国际媒体，其他中文关键词命中经媒体白名单过滤（爬虫层 `site:` 限定）
- **[权衡] 过滤严格度**：宁松勿严——多召回让人工筛，比漏掉重要文献更符合课程作业场景

## Migration Plan

无迁移：一次性主题切换，`main` 分支保留旧主题版本；本次改动在 `language-protection` 分支完成，用户可随时对比。output/ 目录下旧文件不动。

## Open Questions

- 是否需要为课程作业加一个"报道类型"列（新闻/评论/分析）？—— 默认不加，保持 schema 稳定
