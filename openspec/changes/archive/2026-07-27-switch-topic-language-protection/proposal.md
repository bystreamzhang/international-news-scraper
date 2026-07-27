## Why

法学同学做《人权法概论》的课程作业，需要国外主流媒体关于"语言保护"的新闻报道，因为学校没有购买国外新闻数据库。本仓库已有一套抓取国际媒体的爬虫骨架（原用于"民族/种族"主题），换主题所需改动集中在关键词与噪音过滤层，其他部分（爬虫接口、去重、导出、翻译）可完全复用。

## What Changes

- 替换 `scraper.py` 中的 `EN_KEYWORDS` / `ZH_KEYWORDS` 为"语言保护"主题
- 重写 `is_relevant()` 中的锚定词与噪音过滤，改为语言保护语义（丢弃编程语言、机器语言、身体语言等无关命中）
- 修改 Excel 输出文件名与 sheet 名：`国际媒体_语言保护新闻_YYYYMMDD.xlsx`
- 更新 `CLAUDE.md` 的任务说明、关键词、进度清单，保留媒体列表与接口文档
- **BREAKING**：`filter_review.py` 的噪音词表针对旧主题，需同步更新或标记为旧主题遗留（本次仅保证 `scraper.py` 主流程可用）
- 6 个 tier1 爬虫（reuters/ap/afp/bbc/dw/cnn）**零改动**

## Capabilities

### New Capabilities
- `language-protection-scraping`: 使用一组语言保护相关的中英文关键词，跨国际主流媒体检索并输出去噪、去重、按日期排序的标准化 Excel 表格

### Modified Capabilities
（无 —— 本仓库尚未落地 `openspec/specs/`，视作全新能力）

## Impact

- 修改文件：`scraper.py`、`CLAUDE.md`、`filter_review.py`（关键词/过滤规则同步）
- 新增文件：`openspec/changes/switch-topic-language-protection/*`（本次变更文档）
- 零改动：`sources/base.py`、`sources/tier1/*.py`、`sources/tier2/*.py`
- 依赖：无新增
- 运行时长：与旧版相当（6 源 × ~10 关键词 × 2-4s 间隔 ≈ 10-15 分钟）
