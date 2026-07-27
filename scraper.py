#!/usr/bin/env python3
"""
国际媒体语言保护新闻爬虫主程序
用法:
    python scraper.py                              # 默认：第1类，近3年
    python scraper.py --tier 2 --years 3           # 第1+2类，近3年
    python scraper.py --source reuters --years 1   # 只跑Reuters，调试用
    python scraper.py --start 2020-01-01 --end 2025-12-31
"""

import argparse
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------------------
# 关键词
# ---------------------------------------------------------------------------
EN_KEYWORDS = [
    # 核心保护/权利
    "language protection",
    "language preservation",
    "language rights",
    "linguistic rights",
    "linguistic human rights",
    # 濒危/消亡
    "endangered language",
    "dying language",
    "language extinction",
    "language death",
    "language loss",
    # 复兴/教育
    "language revitalization",
    "language revival",
    "bilingual education",
    "multilingual education",
    "mother tongue education",
    # 少数群体/土著
    "linguistic minority",
    "minority language",
    "indigenous language",
    "native language",
    "heritage language",
    "mother tongue",
    "native tongue",
    "linguistic heritage",
    "linguistic diversity",
    "language policy",
    # 具体濒危/少数语言（覆盖高信噪比长尾）
    "Welsh language",
    "Irish language",
    "Gaelic language",
    "Cornish language",
    "Māori language",
    "Maori language",
    "Sami language",
    "Basque language",
    "Catalan language",
    "Occitan language",
    "Aboriginal language",
    "First Nations language",
]

ZH_KEYWORDS = [
    "语言保护",
    "语言权利",
    "濒危语言",
    "母语",
    "母语教育",
    "语言多样性",
    "语言政策",
    "少数民族语言",
    "少数语言",
    "语言复兴",
    "语言消亡",
    "语言灭绝",
    "方言保护",
    "土著语言",
    "原住民语言",
    "双语教育",
    "语言权",
]

# ---------------------------------------------------------------------------
# 后置过滤规则（与 filter_review.py 保持一致）
# ---------------------------------------------------------------------------
import re as _re

_ZH_ANCHORS = [
    "语言保护", "语言权利", "濒危语言", "母语", "语言多样性",
    "语言政策", "少数民族语言", "语言复兴", "方言保护", "方言",
    "土著语言", "原住民语言", "语言消亡", "语言灭绝", "双语教育",
    "语言教育", "语言传承",
]

_ZH_NOISE_WORDS = [
    # 编程/技术语言
    "编程语言", "程序语言", "机器语言", "汇编语言", "查询语言",
    "标记语言", "脚本语言", "建模语言",
    # AI/LLM
    "语言模型", "大语言模型", "大型语言模型",
    # 肢体/表达
    "肢体语言", "身体语言",
    # 语言风格（与保护无关）
    "文明用语", "网络用语",
]

_EN_NOISE_RE = _re.compile(
    # 编程/技术语言
    r"programming\s+language|machine\s+language|assembly\s+language|"
    r"query\s+language|markup\s+language|scripting\s+language|"
    r"modeling\s+language|domain[- ]specific\s+language|\bDSL\b|"
    # AI/LLM
    r"language\s+model|large\s+language\s+model|\bLLM\b|\bLLMs\b|"
    r"\bGPT[- ]?\d?\b|\bChatGPT\b|"
    # 语言风格（粗口/强硬措辞）
    r"strong\s+language|bad\s+language|foul\s+language|"
    r"colorful\s+language|explicit\s+language|"
    # 肢体
    r"body\s+language|"
    # 外交辞令
    r"diplomatic\s+language|tough\s+language",
    _re.IGNORECASE,
)

_ANCHOR_RE = _re.compile(
    r"language\s+rights|language\s+protection|language\s+preservation|"
    r"language\s+policy|language\s+revitali[sz]ation|language\s+extinction|"
    r"language\s+death|language\s+endangerment|endangered\s+language|"
    r"dying\s+language|"
    r"minority\s+language|indigenous\s+language|native\s+language|"
    r"mother\s+tongue|heritage\s+language|"
    r"linguistic\s+minority|linguistic\s+diversity|linguistic\s+rights|"
    r"linguistic\s+human\s+rights|linguistic\s+heritage|"
    r"bilingual\s+education|multilingual\s+education|"
    r"language\s+revival|language\s+loss",
    _re.IGNORECASE,
)

_LANGUAGE_TOKEN_RE = _re.compile(r"\blanguages?\b", _re.IGNORECASE)

# 涉及中国内部（大陆/新疆/西藏/内蒙古/普通话/汉语推广等）→ 丢弃，仅保留其他国家的报道
_CHINA_INTERNAL_RE = _re.compile(
    r"\bChina\b|\bChinese\s+government\b|\bBeijing\b|\bXinjiang\b|"
    r"\bUyghur|\bUighur|\bTibet\b|\bTibetan\b|\bInner\s+Mongolia\b|"
    r"\bMongolian\s+(?:language|script)\b|\bCantonese\b|"
    r"\bMandarin\b|\bPutonghua\b|"
    r"\bHong\s+Kong\b|\bMacau\b|\bMacao\b|"
    r"\bHan\s+(?:Chinese|people|majority)\b|\bCCP\b|"
    r"\bCommunist\s+Party\s+of\s+China\b",
    _re.IGNORECASE,
)
_CHINA_INTERNAL_ZH = [
    "中国", "中共", "中国大陆", "中国内地", "新疆", "维吾尔", "西藏", "藏族",
    "内蒙古", "蒙古族", "普通话", "汉语", "国语", "粤语", "香港", "澳门",
    "汉族", "少数民族语言文字",
]

_WEAK_COOCCUR_RE = _re.compile(
    r"indigenous|native|minority|ethnic|tribal|aboriginal|"
    r"culture|cultural|heritage|preserve|preservation|protect|"
    r"revive|revitali[sz]e|endanger|extinct|dying|save|rescue|"
    r"education|school|policy|rights?|community|tradition",
    _re.IGNORECASE,
)


def is_relevant(record: dict) -> bool:
    """
    二次过滤：判断文章是否真正与"语言保护"议题相关。
    爬虫阶段无标题翻译，仅用原文标题+摘要判断。
    """
    text = " ".join([
        record.get("标题", "") or "",
        record.get("报道摘要", "") or "",
    ])

    # 0. 涉及中国内部 → 丢弃（本次仅收集其他国家/地区的报道）
    if _CHINA_INTERNAL_RE.search(text):
        return False
    if any(w in text for w in _CHINA_INTERNAL_ZH):
        return False

    # 1. 含中文锚定词 → 直接放行
    if any(w in text for w in _ZH_ANCHORS):
        return True

    # 2. 含英文锚定短语 → 直接放行
    if _ANCHOR_RE.search(text):
        return True

    # 3. 含中文噪音词 → 丢弃（编程语言/语言模型/肢体语言等）
    if any(w in text for w in _ZH_NOISE_WORDS):
        return False

    # 4. 含英文噪音短语 → 丢弃
    if _EN_NOISE_RE.search(text):
        return False

    # 5. 弱信号：仅出现独立 "language" 单词，须有共现词才算相关
    if _LANGUAGE_TOKEN_RE.search(text):
        return bool(_WEAK_COOCCUR_RE.search(text))

    # 6. 无锚定词、无独立 language 单词 → 丢弃（Google News RSS 常返回无关热门新闻）
    return False


# ---------------------------------------------------------------------------
# 爬虫工厂
# ---------------------------------------------------------------------------
def get_scrapers(tier: int = 1, source: str = None):
    from sources.tier1.reuters import ReutersScraper
    from sources.tier1.ap import APScraper
    from sources.tier1.bbc import BBCScraper
    from sources.tier1.dw import DWScraper
    from sources.tier1.afp import AFPScraper
    from sources.tier1.cnn import CNNScraper
    from sources.tier2 import TIER2_SCRAPERS

    tier1 = [
        ReutersScraper(),
        APScraper(),
        AFPScraper(),
        BBCScraper(),
        DWScraper(),
        CNNScraper(),
    ]

    tier2 = list(TIER2_SCRAPERS)

    if source:
        all_scrapers = tier1 + tier2
        matched = [s for s in all_scrapers if s.name.lower() == source.lower()]
        if not matched:
            print(f"[错误] 未找到名为 '{source}' 的爬虫。可用: {[s.name for s in all_scrapers]}")
            sys.exit(1)
        return matched

    scrapers = list(tier1)
    if tier >= 2:
        scrapers += tier2
    return scrapers


# ---------------------------------------------------------------------------
# 数据源预检查
# ---------------------------------------------------------------------------
def check_scrapers(scrapers, start_date: date, end_date: date) -> list:
    print(f"\n[预检] 正在检查 {len(scrapers)} 个数据源...")
    ok = []
    failed = []
    for s in scrapers:
        try:
            s.search("ethnic", start_date, end_date, page=1)
            print(f"  ✓ {s.name}")
            ok.append(s)
        except Exception as e:
            print(f"  ✗ {s.name}: {e}")
            failed.append(s.name)

    if failed:
        print(f"\n[预检] 跳过 {len(failed)} 个失败源: {', '.join(failed)}")
    print(f"[预检] 通过 {len(ok)} 个数据源，开始抓取。\n")
    return ok


# ---------------------------------------------------------------------------
# 去重 & 排序
# ---------------------------------------------------------------------------
def deduplicate(records: list[dict]) -> list[dict]:
    seen = set()
    unique = []
    for r in records:
        key = (r.get("标题", "").strip(), r.get("媒体来源", "").strip())
        if key not in seen:
            seen.add(key)
            unique.append(r)
    return unique


def sort_by_date(records: list[dict]) -> list[dict]:
    def _key(r):
        raw = r.get("发布时间", "")
        try:
            parts = raw.split("/")
            return date(int(parts[0]), int(parts[1]), int(parts[2]))
        except Exception:
            return date.min

    return sorted(records, key=_key, reverse=True)


# ---------------------------------------------------------------------------
# 标题翻译（并发版，默认关闭）
# ---------------------------------------------------------------------------
def translate_titles(records: list[dict]) -> list[dict]:
    try:
        from deep_translator import GoogleTranslator
    except ImportError:
        print("[警告] 未安装 deep_translator，跳过翻译。请运行: pip install deep-translator")
        for r in records:
            r["标题翻译"] = ""
        return records

    to_translate = [
        (i, r["标题"])
        for i, r in enumerate(records)
        if r.get("标题") and not any("\u4e00" <= ch <= "\u9fff" for ch in r["标题"])
    ]

    print(f"\n[翻译] 开始并发翻译 {len(to_translate)} 条标题（跳过已有中文的）...")

    for r in records:
        r["标题翻译"] = r.get("标题", "")  # 默认值

    def _translate_one(idx_title):
        idx, title = idx_title
        try:
            translated = GoogleTranslator(source="auto", target="zh-CN").translate(title)
            return idx, translated or ""
        except Exception:
            return idx, ""

    done = 0
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = {executor.submit(_translate_one, item): item for item in to_translate}
        for future in as_completed(futures):
            idx, translated = future.result()
            records[idx]["标题翻译"] = translated
            done += 1
            if done % 100 == 0:
                print(f"  已翻译 {done}/{len(to_translate)} 条...")

    print(f"[翻译] 完成，共翻译 {len(to_translate)} 条")
    return records


# ---------------------------------------------------------------------------
# 导出 Excel
# ---------------------------------------------------------------------------
def export_excel(records: list[dict], output_dir: str = "output", translate: bool = False) -> str:
    if translate:
        records = translate_titles(records)

    Path(output_dir).mkdir(parents=True, exist_ok=True)
    today = date.today().strftime("%Y%m%d")
    filename = f"国际媒体_语言保护新闻_{today}.xlsx"
    filepath = str(Path(output_dir) / filename)

    if translate:
        columns = ["标题", "标题翻译", "媒体来源", "发布时间", "报道摘要", "原文链接"]
        for r in records:
            r.setdefault("标题翻译", "")
    else:
        columns = ["标题", "媒体来源", "发布时间", "报道摘要", "原文链接"]

    df = pd.DataFrame(records, columns=columns)

    with pd.ExcelWriter(filepath, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="语言保护新闻")

        ws = writer.sheets["语言保护新闻"]
        col_widths = {"标题": 50, "标题翻译": 50, "媒体来源": 15, "发布时间": 15, "报道摘要": 60, "原文链接": 60}
        for i, col in enumerate(columns, start=1):
            ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = col_widths.get(col, 20)

    print(f"\n[完成] 共 {len(records)} 条记录，已保存至: {filepath}")
    return filepath


# ---------------------------------------------------------------------------
# 主逻辑
# ---------------------------------------------------------------------------
def parse_args():
    parser = argparse.ArgumentParser(description="国际媒体语言保护新闻爬虫")
    parser.add_argument("--tier", type=int, default=1, choices=[1, 2], help="媒体分级（1或2，默认1）")
    parser.add_argument("--years", type=int, default=3, help="抓取近N年（默认3）")
    parser.add_argument("--start", type=str, default=None, help="开始日期 YYYY-MM-DD")
    parser.add_argument("--end", type=str, default=None, help="结束日期 YYYY-MM-DD")
    parser.add_argument("--source", type=str, default=None, help="只跑指定媒体（如 reuters）")
    parser.add_argument("--debug", action="store_true", help="调试模式：只跑第一个关键词")
    parser.add_argument("--output", type=str, default="output", help="输出目录（默认 output）")
    parser.add_argument("--translate", action=argparse.BooleanOptionalAction, default=True, help="翻译英文标题为中文（默认开启，--no-translate 关闭）")
    parser.add_argument("--no-check", action="store_true", help="跳过数据源预检查")
    return parser.parse_args()


def main():
    args = parse_args()

    # 确定时间范围
    today = date.today()
    if args.start and args.end:
        start_date = date.fromisoformat(args.start)
        end_date = date.fromisoformat(args.end)
    else:
        end_date = today
        start_date = date(today.year - args.years, today.month, today.day)

    print(f"[配置] 时间范围: {start_date} ~ {end_date}")
    print(f"[配置] 媒体分级: tier{args.tier}")

    scrapers = get_scrapers(tier=args.tier, source=args.source)
    print(f"[配置] 爬虫列表 ({len(scrapers)} 个): {[s.name for s in scrapers]}")

    # 预检查
    if not args.no_check:
        scrapers = check_scrapers(scrapers, start_date, end_date)
        if not scrapers:
            print("[错误] 所有数据源均不可用，请检查网络连接。")
            sys.exit(1)

    all_results = []

    for scraper in scrapers:
        keywords = list(EN_KEYWORDS)
        if scraper.has_chinese:
            keywords = EN_KEYWORDS + ZH_KEYWORDS

        if args.debug:
            keywords = keywords[:1]
            print(f"\n[调试] {scraper.name} — 只跑关键词: {keywords[0]}")

        print(f"\n[开始] 抓取 {scraper.name} ...")

        for keyword in keywords:
            print(f"  关键词: {keyword}", end="", flush=True)
            try:
                results = scraper.search(keyword, start_date, end_date)
                all_results.extend(results)
                print(f" → {len(results)} 条")
            except Exception as e:
                print(f" → 错误: {e}")

            if not args.debug:
                sleep_sec = random.uniform(2, 4)
                time.sleep(sleep_sec)

    # 后置过滤（排除编程语言/语言模型/肢体语言等噪音）
    filtered = [r for r in all_results if is_relevant(r)]
    noise_count = len(all_results) - len(filtered)
    if noise_count:
        print(f"\n[过滤] 丢弃 {noise_count} 条噪音（编程语言/语言模型/肢体语言等无关内容）")

    # 去重 & 排序
    deduped = deduplicate(filtered)
    sorted_results = sort_by_date(deduped)

    print(f"\n[汇总] 原始: {len(all_results)} 条 → 过滤后: {len(filtered)} 条 → 去重后: {len(deduped)} 条")

    if not sorted_results:
        print("[警告] 未抓取到任何数据，请检查网络或调整参数。")
        return

    export_excel(sorted_results, output_dir=args.output, translate=args.translate)


if __name__ == "__main__":
    main()
