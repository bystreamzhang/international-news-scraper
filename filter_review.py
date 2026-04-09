#!/usr/bin/env python3
"""
对已有 Excel 表格进行误判审查，输出两个文件：
  - *_clean.xlsx   : 判断为相关的文章
  - *_review.xlsx  : 疑似误判，需人工复查

用法:
    python filter_review.py output/国际媒体_民族种族新闻_20260409_translated.xlsx
    python filter_review.py output/xxx.xlsx --out-dir review_output
"""

import argparse
import re
import sys
from pathlib import Path

import pandas as pd


# ---------------------------------------------------------------------------
# 判定规则
# ---------------------------------------------------------------------------

# 英文"锚定词"——出现任一个即视为相关
_ANCHOR_RE = re.compile(
    r"\b(ethnic|ethnicity|racial|racism|racist|race|indigenous|"
    r"minority|minorities|discrimination|segregation|apartheid|"
    r"prejudice|refugee|asylum|immigrant|tribal|tribe|"
    r"indigenous peoples|ethnic minority|ethnic group)\b",
    re.IGNORECASE,
)

# 标题翻译中的噪音词（体育/竞技/商业）
# 优先级低于中文锚定词，命中即标记为待复查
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
    # 军事/科技竞争（space race / arms race 类）
    "军备竞赛", "太空竞赛", "技术竞赛",
]

# 英文噪音词/短语（原文标题/摘要中匹配）
_EN_NOISE_RE = re.compile(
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
    re.IGNORECASE,
)

# "minority = 少数股东/少数派意见"的典型搭配
_MINORITY_NOISE_RE = re.compile(
    r"minority\s+(?:shareholder|stake|investor|interest|owner|partner|"
    r"bloc|opinion|view|vote|position|report|dissent)|"
    r"(?:shareholder|stake|investor|interest)\s+minority",
    re.IGNORECASE,
)

# 中文锚定词——出现即放行
_ZH_ANCHORS = [
    "民族", "种族", "土著", "少数群体", "少数者",
    "歧视", "难民", "移民", "族裔", "原住民",
]


def classify(row) -> tuple[bool, str]:
    """
    返回 (is_clean, reason)
    is_clean=True  → 放入 clean 表
    is_clean=False → 放入 review 表，reason 说明疑似原因
    """
    text = " ".join([
        str(row.get("标题", "") or ""),
        str(row.get("标题翻译", "") or ""),
        str(row.get("报道摘要", "") or ""),
    ])
    title_zh = str(row.get("标题翻译", "") or "")

    # 1. 含中文锚定词 → 直接放行（最高优先级）
    if any(w in text for w in _ZH_ANCHORS):
        return True, ""

    # 2. 标题翻译含体育/竞技噪音词 → 疑似误判
    zh_noise_hit = next((w for w in _ZH_NOISE_WORDS if w in title_zh), None)
    if zh_noise_hit:
        return False, f"标题翻译含噪音词：\"{zh_noise_hit}\""

    # 3. 原文（标题+摘要）含英文噪音短语 → 疑似误判
    en_title_text = " ".join([
        str(row.get("标题", "") or ""),
        str(row.get("报道摘要", "") or ""),
    ])
    en_noise_match = _EN_NOISE_RE.search(en_title_text)
    if en_noise_match:
        return False, f"原文含英文噪音词：\"{en_noise_match.group()}\""

    # 4. 唯一命中词是 "minority" + 含"股东/商业"搭配 → 疑似误判
    anchor_hits = set(
        m.group(1).lower() for m in _ANCHOR_RE.finditer(text)
    )
    if anchor_hits == {"minority"} and _MINORITY_NOISE_RE.search(text):
        noise_match = _MINORITY_NOISE_RE.search(text)
        return False, f"minority 疑似=\"少数股东/意见\"（含：{noise_match.group()!r}）"

    return True, ""


# ---------------------------------------------------------------------------
# 主逻辑
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Excel 误判审查工具")
    parser.add_argument("input", help="输入 Excel 文件路径")
    parser.add_argument("--out-dir", default=None, help="输出目录（默认与输入文件同目录）")
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"[错误] 文件不存在: {input_path}")
        sys.exit(1)

    out_dir = Path(args.out_dir) if args.out_dir else input_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"[读取] {input_path} ...")
    df = pd.read_excel(input_path, engine="openpyxl")
    total = len(df)
    print(f"[读取] 共 {total} 条记录")

    # 逐行分类
    clean_rows = []
    review_rows = []

    for _, row in df.iterrows():
        is_clean, reason = classify(row)
        if is_clean:
            clean_rows.append(row.to_dict())
        else:
            r = row.to_dict()
            r["疑似原因"] = reason
            review_rows.append(r)

    print(f"\n[结果] 保留: {len(clean_rows)} 条 | 待复查: {len(review_rows)} 条")

    stem = input_path.stem
    clean_path = out_dir / f"{stem}_clean.xlsx"
    review_path = out_dir / f"{stem}_review.xlsx"

    # 输出 clean 表
    clean_df = pd.DataFrame(clean_rows)
    with pd.ExcelWriter(clean_path, engine="openpyxl") as writer:
        clean_df.to_excel(writer, index=False, sheet_name="相关新闻")
        _set_col_widths(writer, clean_df, "相关新闻")
    print(f"[输出] 相关新闻 → {clean_path}")

    # 输出 review 表（多一列"疑似原因"）
    review_df = pd.DataFrame(review_rows)
    with pd.ExcelWriter(review_path, engine="openpyxl") as writer:
        review_df.to_excel(writer, index=False, sheet_name="待复查")
        _set_col_widths(writer, review_df, "待复查")
    print(f"[输出] 待复查   → {review_path}")

    pct = len(review_rows) / total * 100 if total else 0
    print(f"\n[统计] 疑似误判率: {pct:.1f}%")

    # 打印疑似原因分布
    if review_rows:
        from collections import Counter
        reasons = Counter(r["疑似原因"] for r in review_rows)
        print("\n[疑似原因分布]")
        for reason, cnt in reasons.most_common():
            print(f"  {cnt:4d} 条  {reason}")


def _set_col_widths(writer, df: pd.DataFrame, sheet_name: str):
    ws = writer.sheets[sheet_name]
    widths = {
        "标题": 50, "标题翻译": 50, "媒体来源": 15,
        "发布时间": 12, "报道摘要": 60, "原文链接": 55, "疑似原因": 40,
    }
    for i, col in enumerate(df.columns, start=1):
        letter = ws.cell(row=1, column=i).column_letter
        ws.column_dimensions[letter].width = widths.get(col, 20)


if __name__ == "__main__":
    main()
