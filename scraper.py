#!/usr/bin/env python3
"""
国际媒体民族种族新闻爬虫主程序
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
    "ethnicity",
    "ethnic",
    "racial",
    "race",
    "indigenous",
    "minority",
    "minorities",
    "indigenous peoples",
    "ethnic minority",
    "racial discrimination",
]

ZH_KEYWORDS = ["民族", "种族", "土著", "少数者", "少数群体"]

# ---------------------------------------------------------------------------
# 后置过滤规则（与 filter_review.py 保持一致）
# ---------------------------------------------------------------------------
import re as _re

_ZH_ANCHORS = [
    "民族", "种族", "土著", "少数群体", "少数者",
    "歧视", "难民", "移民", "族裔", "原住民",
]

_ZH_NOISE_WORDS = [
    # 体育赛事
    "比赛", "赛车", "锦标赛", "竞赛", "联赛", "马拉松", "赛马",
    "季后赛", "决赛", "预选赛", "大师赛", "公开赛", "邀请赛",
    "世界杯", "奥运", "全运会", "杯赛", "冠军赛", "半决赛",
    "超级碗", "总决赛", "积分赛", "排位赛", "资格赛",
    # 赛车/马术
    "一级方程式", "F1", "纳斯卡", "越野赛", "拉力赛",
    # 商业/金融
    "少数股东", "少数股权", "小股东",
    # 军事/科技竞争
    "军备竞赛", "太空竞赛", "技术竞赛",
]

_EN_NOISE_RE = _re.compile(
    # 马术/赛马
    r"\bhorse\b|thoroughbred|jockey|derby|steeplechase|"
    # 赛车
    r"\bF1\b|Formula\s+\w+|Grand\s+Prix|NASCAR|IndyCar|"
    r"stock\s*car|rally\s+race|drag\s+race|"
    # 田径/自行车/铁人
    r"marathon|triathlon|cycling\s+race|road\s+race|"
    r"\d+[\s\-]?(?:km|mile|meter|lap)s?\s+race|"
    # 体育联赛/赛事
    r"\bNFL\b|\bNBA\b|\bMLB\b|\bNHL\b|\bMLS\b|"
    r"championship\s+race|tournament\s+final|league\s+title|"
    # 非民族语境的"竞争"
    r"space\s+race|arms\s+race|nuclear\s+race|"
    r"technology\s+race|AI\s+race|chip\s+race|"
    r"race\s+to\s+(?:the\s+)?(?:finish|top|bottom|moon|market)|"
    r"winning\s+the\s+race",
    _re.IGNORECASE,
)

_MINORITY_NOISE_RE = _re.compile(
    r"minority\s+(?:shareholder|stake|investor|interest|owner|partner|"
    r"bloc|opinion|view|vote|position|report|dissent)|"
    r"(?:shareholder|stake|investor|interest)\s+minority",
    _re.IGNORECASE,
)

_ANCHOR_RE = _re.compile(
    r"\b(ethnic|ethnicity|racial|racism|racist|race|indigenous|"
    r"minority|minorities|discrimination|segregation|apartheid|"
    r"prejudice|refugee|asylum|immigrant|tribal|tribe|"
    r"indigenous peoples|ethnic minority|ethnic group)\b",
    _re.IGNORECASE,
)


def is_relevant(record: dict) -> bool:
    """
    二次过滤：判断文章是否真正与民族/种族议题相关。
    爬虫阶段无标题翻译，仅用原文标题+摘要判断。
    """
    text = " ".join([
        record.get("标题", "") or "",
        record.get("报道摘要", "") or "",
    ])

    # 1. 含中文锚定词 → 直接放行
    if any(w in text for w in _ZH_ANCHORS):
        return True

    # 2. 原文含中文噪音词（适用于中文版媒体如 BBC/DW 中文）
    if any(w in text for w in _ZH_NOISE_WORDS):
        return False

    # 3. 原文含英文噪音短语 → 丢弃
    if _EN_NOISE_RE.search(text):
        return False

    # 4. 唯一命中词是 "minority" + 含"股东/商业"搭配 → 丢弃
    anchor_hits = set(m.group(1).lower() for m in _ANCHOR_RE.finditer(text))
    if anchor_hits == {"minority"} and _MINORITY_NOISE_RE.search(text):
        return False

    return True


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
    filename = f"国际媒体_民族种族新闻_{today}.xlsx"
    filepath = str(Path(output_dir) / filename)

    if translate:
        columns = ["标题", "标题翻译", "媒体来源", "发布时间", "报道摘要", "原文链接"]
        for r in records:
            r.setdefault("标题翻译", "")
    else:
        columns = ["标题", "媒体来源", "发布时间", "报道摘要", "原文链接"]

    df = pd.DataFrame(records, columns=columns)

    with pd.ExcelWriter(filepath, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="新闻报道")

        ws = writer.sheets["新闻报道"]
        col_widths = {"标题": 50, "标题翻译": 50, "媒体来源": 15, "发布时间": 15, "报道摘要": 60, "原文链接": 60}
        for i, col in enumerate(columns, start=1):
            ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = col_widths.get(col, 20)

    print(f"\n[完成] 共 {len(records)} 条记录，已保存至: {filepath}")
    return filepath


# ---------------------------------------------------------------------------
# 主逻辑
# ---------------------------------------------------------------------------
def parse_args():
    parser = argparse.ArgumentParser(description="国际媒体民族种族新闻爬虫")
    parser.add_argument("--tier", type=int, default=1, choices=[1, 2], help="媒体分级（1或2，默认1）")
    parser.add_argument("--years", type=int, default=3, help="抓取近N年（默认3）")
    parser.add_argument("--start", type=str, default=None, help="开始日期 YYYY-MM-DD")
    parser.add_argument("--end", type=str, default=None, help="结束日期 YYYY-MM-DD")
    parser.add_argument("--source", type=str, default=None, help="只跑指定媒体（如 reuters）")
    parser.add_argument("--debug", action="store_true", help="调试模式：只跑第一个关键词")
    parser.add_argument("--output", type=str, default="output", help="输出目录（默认 output）")
    parser.add_argument("--translate", action="store_true", help="翻译英文标题为中文（并发版，需安装 deep-translator）")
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

    # 后置过滤（排除 race=比赛 等噪音）
    filtered = [r for r in all_results if is_relevant(r)]
    noise_count = len(all_results) - len(filtered)
    if noise_count:
        print(f"\n[过滤] 丢弃 {noise_count} 条噪音（race=比赛/竞选等无关内容）")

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
