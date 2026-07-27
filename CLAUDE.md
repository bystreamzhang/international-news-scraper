# 新闻报道收集项目（国际媒体版 · 语言保护主题）

## 任务说明

收集**国际主流媒体**关于**语言保护**（语言权利、濒危语言、母语教育、
少数民族语言、语言多样性、语言政策）的新闻报道，输出标准化 Excel 表格，
供《人权法概论》课程研究使用。

不要管国内的媒体。

---

## 输出格式

Excel 文件，列名固定如下：

| 列名     | 说明                                  |
| -------- | ------------------------------------- |
| 标题     | 报道原标题，完整保留（英文/中文均可） |
| 媒体来源 | 媒体名称（如：Reuters、BBC）          |
| 发布时间 | 格式 YYYY/M/D                         |
| 报道摘要 | 文章摘要，无则留空                    |
| 原文链接 | 完整 URL                              |

文件命名：`国际媒体_语言保护新闻_YYYYMMDD.xlsx`

---

## 关键词

### 英文关键词（主要）

```
language protection, language preservation, language rights,
endangered language, linguistic minority, indigenous language,
mother tongue, language revitalization, linguistic diversity,
language policy, minority language, language extinction
```

### 中文关键词（适用于有中文版的媒体）

```
语言保护, 语言权利, 濒危语言, 母语, 语言多样性,
语言政策, 少数民族语言, 语言复兴, 方言保护
```

规则：标题或摘要中出现任一关键词即纳入收集，
再由 `is_relevant()` 二次过滤剔除编程语言/语言模型/肢体语言等无关命中。

---

## 时间范围

默认抓取近5年（从今天往前推5年）。

```bash
python scraper.py --years 5          # 默认
python scraper.py --years 3          # 近3年
python scraper.py --start 2020-01-01 --end 2025-12-31  # 指定区间
```

---

## 媒体分级

默认只跑第1类，后续加 --tier 2 参数扩展。

---

### 第1类 — 国际顶级通讯社 + 广播媒体（6家）

优先级最高，有规范搜索接口、内容权威、覆盖全球。

| 媒体           | 国家 | 网站        | 搜索接口                                                  | 备注                   |
| -------------- | ---- | ----------- | --------------------------------------------------------- | ---------------------- |
| Reuters        | 英国 | reuters.com | https://www.reuters.com/search/news?blob={keyword}        | 结构化搜索，最易爬     |
| AP（美联社）   | 美国 | apnews.com  | https://apnews.com/search?q={keyword}                     | 支持日期过滤           |
| AFP（法新社）  | 法国 | afp.com     | 通过 Google News RSS                                      | 官网限制多             |
| BBC            | 英国 | bbc.com     | https://www.bbc.co.uk/search?q={keyword}                  | 有中文版               |
| DW（德国之声） | 德国 | dw.com      | https://www.dw.com/search/?languageCode=en&item={keyword} | 有中文版               |
| CNN            | 美国 | cnn.com     | https://edition.cnn.com/search?q={keyword}                | 反爬较严，用Playwright |

---

### 第2类 — 重要区域性媒体（8家）

| 媒体                | 国家   | 网站            |
| ------------------- | ------ | --------------- |
| ITAR-TASS（塔斯社） | 俄罗斯 | tass.com        |
| Kyodo（共同通讯社） | 日本   | kyodonews.net   |
| Yonhap（韩联社）    | 韩国   | yna.co.kr       |
| Al Jazeera          | 卡塔尔 | aljazeera.com   |
| The Guardian        | 英国   | theguardian.com |
| NYT（纽约时报）     | 美国   | nytimes.com     |
| Bloomberg           | 美国   | bloomberg.com   |
| ABC News            | 美国   | abcnews.go.com  |

---

### 第3类 — 亚洲媒体（按需添加）

| 媒体                      | 国家       | 网站         |
| ------------------------- | ---------- | ------------ |
| Asahi Shimbun（朝日新闻） | 日本       | asahi.com    |
| Nikkei（日经新闻）        | 日本       | nikkei.com   |
| ANTARA                    | 印度尼西亚 | antara.co.id |
| PTI（印度报业托拉斯）     | 印度       | ptinews.com  |
| BERNAMA（马新社）         | 马来西亚   | bernama.com  |

---

### 第4类 — 中东 + 非洲媒体（按需添加）

IRNA（伊朗）、SPA（沙特）、MENA（埃及）、WAFA（巴勒斯坦）、MAP（摩洛哥）等

---

### 第5类 — 其余媒体（按需添加）

NBC、CBS、FOX、加拿大CP社、澳大利亚AAP等

---

## 与国内版的关键差异

| 项目       | 国内媒体           | 国际媒体                    |
| ---------- | ------------------ | --------------------------- |
| 关键词语言 | 中文               | 英文为主，部分中文          |
| 反爬强度   | 中等               | CNN/NYT 较强，需 Playwright |
| 日期过滤   | URL参数或表单      | 大部分支持 dateRange 参数   |
| 摘要获取   | 搜索结果直接含摘要 | 部分需访问正文页            |
| 付费墙     | 无                 | NYT/Bloomberg 有，只取摘要  |

---

## 各媒体搜索接口详情

### Reuters（最易爬，优先实现）

```python
url = "https://www.reuters.com/search/news"
params = {
    "blob": keyword,
    "dateRange": "Custom",
    "startDate": "YYYY-MM-DD",
    "endDate": "YYYY-MM-DD",
}
# 返回 JSON，字段：headline, date, url, description
```

### AP（美联社）

```python
url = "https://apnews.com/search"
params = {"q": keyword, "f:contentType": "article"}
# HTML页面，BeautifulSoup解析
# 文章在 .PageList-items-item 选择器下
```

### BBC

```python
# 英文版
url = "https://www.bbc.co.uk/search"
params = {"q": keyword, "page": page}

# 中文版（同时用中文关键词）
url = "https://www.bbc.com/zhongwen/simp/search"
params = {"q": keyword}
```

### DW（德国之声）

```python
# 英文版
url = "https://www.dw.com/search/"
params = {"languageCode": "en", "item": keyword, "searchNavigationId": "9097"}

# 中文版
url = "https://www.dw.com/search/"
params = {"languageCode": "zh", "item": keyword}
```

### CNN（反爬较严）

```python
from playwright.sync_api import sync_playwright
url = f"https://edition.cnn.com/search?q={keyword}"
# 等待 .search-result-article 加载
```

### AFP（法新社）——通过 RSS

```python
import feedparser
url = f"https://news.google.com/rss/search?q={keyword}+site:afp.com&hl=en"
feed = feedparser.parse(url)
```

---

## 依赖安装

```bash
pip install requests beautifulsoup4 pandas openpyxl feedparser lxml playwright
playwright install chromium   # 仅 CNN 等需要
```

---

## 项目结构

```
project/
├── CLAUDE.md
├── scraper.py              # 主入口
├── sources/
│   ├── __init__.py
│   ├── base.py             # 基类
│   ├── tier1/
│   │   ├── reuters.py
│   │   ├── ap.py
│   │   ├── afp.py
│   │   ├── bbc.py          # 含英文版和中文版
│   │   ├── dw.py           # 含英文版和中文版
│   │   └── cnn.py          # Playwright版
│   └── tier2/
├── output/
└── requirements.txt
```

---

## 基类接口规范

```python
from datetime import date

class BaseMediaScraper:
    name: str           # 媒体名称，如 "Reuters"
    base_url: str       # 如 "https://www.reuters.com"
    language: str       # "en" 或 "zh"
    has_chinese: bool   # 是否有中文版（BBC、DW为True）

    def search(
        self,
        keyword: str,
        start_date: date,
        end_date: date,
        page: int = 1,
    ) -> list[dict]:
        """
        返回格式：
        {
            "标题": str,
            "媒体来源": str,
            "发布时间": str,   # YYYY/M/D
            "报道摘要": str,
            "原文链接": str,
        }
        """
        raise NotImplementedError
```

---

## 主程序逻辑

```python
EN_KEYWORDS = [
    "ethnicity", "ethnic", "racial", "race",
    "indigenous", "minority", "minorities",
    "indigenous peoples", "ethnic minority",
]
ZH_KEYWORDS = ["民族", "种族", "土著", "少数者", "少数群体"]

results = []
for scraper in get_scrapers(tier=TIER):
    kws = EN_KEYWORDS
    if scraper.has_chinese:
        kws = EN_KEYWORDS + ZH_KEYWORDS  # BBC/DW 同时跑中英文
    for keyword in kws:
        articles = scraper.search(keyword, start_date, end_date)
        results.extend(articles)
        time.sleep(random.uniform(2, 4))

df = deduplicate(results)   # 按"标题+媒体来源"去重
df = sort_by_date(df)
export_excel(df)
```

---

## 运行示例

```bash
python scraper.py                             # 默认：第1类，近5年
python scraper.py --tier 2 --years 3          # 第1+2类，近3年
python scraper.py --source reuters --years 1  # 只跑Reuters，调试用
python scraper.py --source bbc --debug        # 调试BBC
```

---

## 注意事项

1. 请求频率：每次请求间隔 2~4 秒随机延迟
2. 去重规则：按「标题 + 媒体来源」去重
3. NYT / Bloomberg：有付费墙，只取搜索结果摘要，不访问正文页
4. AFP：官网限制多，通过 Google News RSS 获取
5. CNN：优先 Playwright，requests 方案成功率低
6. 编码：输出 Excel 使用 UTF-8，注意阿拉伯语等特殊字符测试

---

## 当前进度

- [X] CLAUDE.md 完成
- [X] base.py 基类
- [X] tier1/reuters.py
- [X] tier1/ap.py
- [X] tier1/bbc.py（英文 + 中文版）
- [X] tier1/dw.py（英文 + 中文版）
- [X] tier1/afp.py（RSS方案）
- [X] tier1/cnn.py（Playwright）
- [X] scraper.py 主程序
- [X] 测试与输出验证
- [X] 主题切换为「语言保护」（`language-protection` 分支）
