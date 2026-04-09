# 国际媒体民族种族新闻爬虫

收集国际主流媒体关于**民族、种族、土著、少数群体**的新闻报道，输出标准化 Excel 表格，供《人权法概论》课程研究使用。

---

## 快速开始

### 1. 安装依赖

```bash
pip install requests beautifulsoup4 pandas openpyxl feedparser lxml playwright
playwright install chromium
```

如需翻译功能，额外安装：

```bash
pip install deep-translator
```

### 2. 运行

```bash
# 默认：tier1 六大媒体，近3年
python scraper.py

# 扩展到全部约60个媒体，近3年
python scraper.py --tier 2
```

输出文件保存在 `output/` 目录，文件名格式：`国际媒体_民族种族新闻_YYYYMMDD.xlsx`

---

## 命令行参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--tier` | 媒体分级，`1` 或 `2` | `1` |
| `--years` | 抓取近 N 年 | `3` |
| `--start` | 开始日期，格式 `YYYY-MM-DD` | — |
| `--end` | 结束日期，格式 `YYYY-MM-DD` | — |
| `--source` | 只跑指定媒体（按名称匹配） | — |
| `--debug` | 调试模式：每个媒体只跑第一个关键词 | — |
| `--output` | 输出目录 | `output` |
| `--translate` | 翻译英文标题为中文（需安装 deep-translator） | — |
| `--no-check` | 跳过启动时的数据源预检查 | — |

### 常用示例

```bash
# 只跑 tier1，近1年（调试快速验证）
python scraper.py --years 1 --debug

# 指定日期区间
python scraper.py --start 2022-01-01 --end 2024-12-31

# 只抓取某一个媒体
python scraper.py --source "Al Jazeera" --years 1

# 全量抓取 + 翻译标题
python scraper.py --tier 2 --translate

# 跳过预检查（网络稳定时可加快启动）
python scraper.py --tier 2 --no-check
```

---

## 数据源

### Tier 1 — 原有六大媒体（默认运行）

| 媒体 | 国家 | 抓取方式 |
|------|------|----------|
| Reuters | 英国 | Google News RSS |
| AP（美联社） | 美国 | Google News RSS |
| AFP（法新社） | 法国 | Google News RSS |
| BBC | 英国 | Google News RSS + 中文 RSS |
| DW（德国之声） | 德国 | 直接 HTML 抓取（含中文版） |
| CNN | 美国 | Google News RSS |

### Tier 2 — 扩展媒体（`--tier 2` 时运行，约56家）

**通讯社**：Bloomberg、TASS、共同社、EFE、UPI

**美国**：纽约时报、华尔街日报、华盛顿邮报、洛杉矶时报、USA Today、Fox News、MSNBC、NPR、NBC News、ABC News、CBS News、Time、The New Yorker、The Atlantic、Newsweek

**加拿大/拉美**：CBC、The Globe and Mail、Folha de S.Paulo、Clarín

**英国**：Sky News、The Guardian、The Times、Financial Times、The Telegraph、The Economist

**欧洲**：Le Monde、Le Figaro、France 24、Der Spiegel、Süddeutsche Zeitung、FAZ、El País、Corriere della Sera、RT

**亚太**：NHK World、朝日新闻、读卖新闻、日经新闻、韩联社、KBS、朝鲜日报、ABC Australia、悉尼晨报、海峡时报、联合早报（含中文）、印度时报、NDTV

**中东/非洲**：Al Jazeera、Haaretz

---

## 输出格式

Excel 文件，固定列名：

| 列名 | 说明 |
|------|------|
| 标题 | 原文标题（英文或中文） |
| 媒体来源 | 媒体名称 |
| 发布时间 | 格式 `YYYY/M/D` |
| 报道摘要 | 文章摘要，无则留空 |
| 原文链接 | 完整 URL |
| 标题翻译 | 仅在使用 `--translate` 时出现 |

---

## 关键词

**英文（主要）**：ethnicity、ethnic、racial、race、indigenous、minority、minorities、indigenous peoples、ethnic minority、racial discrimination

**中文（仅适用于有中文版的媒体：BBC、DW、联合早报）**：民族、种族、土著、少数者、少数群体

---

## 数据源预检查

默认启动时会对每个数据源发送一条测试请求，输出检查结果：

```
[预检] 正在检查 62 个数据源...
  ✓ Reuters
  ✓ AP
  ✗ TASS: Connection timeout
  ...
[预检] 跳过 1 个失败源: TASS
[预检] 通过 61 个数据源，开始抓取。
```

失败的数据源会被自动跳过，不影响其他媒体的抓取。使用 `--no-check` 可跳过预检查。

---

## 翻译说明

使用 `--translate` 时，调用 `deep-translator` 库并发翻译（10线程），比旧版串行方案快约 10 倍以上。

- 已包含中文的标题不重复翻译
- 翻译失败的条目保留原文

---

## 项目结构

```
news-pachong/
├── scraper.py              # 主入口
├── requirements.txt
├── news-websites.txt       # 媒体网站参考列表
├── sources/
│   ├── base.py             # 基类（BaseMediaScraper、RssBaseScraper）
│   ├── tier1/
│   │   ├── reuters.py
│   │   ├── ap.py
│   │   ├── afp.py
│   │   ├── bbc.py
│   │   ├── dw.py
│   │   └── cnn.py
│   └── tier2/
│       ├── wire_services.py      # 通讯社
│       ├── us_media.py           # 美国媒体
│       ├── americas_media.py     # 加拿大/拉美
│       ├── uk_media.py           # 英国媒体
│       ├── europe_media.py       # 欧洲媒体
│       ├── asia_pacific_media.py # 亚太媒体
│       └── mideast_africa_media.py # 中东/非洲
└── output/                 # Excel 输出目录
```

---

## 注意事项

1. **请求频率**：每次请求间隔 2~4 秒随机延迟，避免被封锁
2. **付费墙**：NYT、WSJ、FT、Bloomberg 等有付费墙，只能取到搜索结果摘要
3. **网络环境**：Google News RSS 需要能访问 Google，建议在境外或配置代理
4. **编码**：输出 Excel 使用 UTF-8，支持中文、阿拉伯语等多语言字符
