#!/usr/bin/env python3
"""
对已有 Excel 表格进行误判审查，输出两个文件：
  - *_clean.xlsx   : 判断为相关的文章
  - *_review.xlsx  : 疑似误判，需人工复查

用法:
    python filter_review.py output/国际媒体_语言保护新闻_20260727.xlsx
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

# 英文锚定短语——出现即视为相关（语言保护主题）
_ANCHOR_RE = re.compile(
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
    re.IGNORECASE,
)

# 中文噪音词（编程/AI/肢体语言等与主题无关）
_ZH_NOISE_WORDS = [
    "编程语言", "程序语言", "机器语言", "汇编语言", "查询语言",
    "标记语言", "脚本语言", "建模语言",
    "语言模型", "大语言模型", "大型语言模型",
    "肢体语言", "身体语言",
    "文明用语", "网络用语",
]

# 英文噪音短语
_EN_NOISE_RE = re.compile(
    r"programming\s+language|machine\s+language|assembly\s+language|"
    r"query\s+language|markup\s+language|scripting\s+language|"
    r"modeling\s+language|domain[- ]specific\s+language|\bDSL\b|"
    r"language\s+model|large\s+language\s+model|\bLLM\b|\bLLMs\b|"
    r"\bGPT[- ]?\d?\b|\bChatGPT\b|"
    r"strong\s+language|bad\s+language|foul\s+language|"
    r"colorful\s+language|explicit\s+language|"
    r"body\s+language|"
    r"diplomatic\s+language|tough\s+language",
    re.IGNORECASE,
)

# 中文锚定词——出现即放行
_ZH_ANCHORS = [
    "语言保护", "语言权利", "濒危语言", "母语", "语言多样性",
    "语言政策", "少数民族语言", "语言复兴", "方言保护", "方言",
    "土著语言", "原住民语言", "语言消亡", "语言灭绝", "双语教育",
    "语言教育", "语言传承",
]

# 涉及中国内部 → 疑似（本次仅收集其他国家/地区的报道）
_CHINA_INTERNAL_RE = re.compile(
    r"\bChina\b|\bChinese\s+government\b|\bBeijing\b|\bXinjiang\b|"
    r"\bUyghur|\bUighur|\bTibet\b|\bTibetan\b|\bInner\s+Mongolia\b|"
    r"\bMongolian\s+(?:language|script)\b|\bCantonese\b|"
    r"\bMandarin\b|\bPutonghua\b|"
    r"\bHong\s+Kong\b|\bMacau\b|\bMacao\b|"
    r"\bHan\s+(?:Chinese|people|majority)\b|\bCCP\b|"
    r"\bCommunist\s+Party\s+of\s+China\b",
    re.IGNORECASE,
)
_CHINA_INTERNAL_ZH = [
    "中国", "中共", "中国大陆", "中国内地", "新疆", "维吾尔", "西藏", "藏族",
    "内蒙古", "蒙古族", "普通话", "汉语", "国语", "粤语", "香港", "澳门",
    "汉族", "少数民族语言文字",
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

    # 0. 涉及中国内部 → 疑似（本次仅收集其他国家/地区）
    china_hit = _CHINA_INTERNAL_RE.search(text)
    if china_hit:
        return False, f"涉及中国内部：\"{china_hit.group()}\""
    zh_cn_hit = next((w for w in _CHINA_INTERNAL_ZH if w in text), None)
    if zh_cn_hit:
        return False, f"涉及中国内部：\"{zh_cn_hit}\""

    # 1. 含中文锚定词 → 直接放行（最高优先级）
    if any(w in text for w in _ZH_ANCHORS):
        return True, ""

    # 2. 含英文锚定短语 → 直接放行
    if _ANCHOR_RE.search(text):
        return True, ""

    # 3. 标题翻译含中文噪音词 → 疑似误判
    zh_noise_hit = next((w for w in _ZH_NOISE_WORDS if w in title_zh), None)
    if zh_noise_hit:
        return False, f"标题翻译含噪音词：\"{zh_noise_hit}\""

    # 4. 原文（标题+摘要）含英文噪音短语 → 疑似误判
    en_title_text = " ".join([
        str(row.get("标题", "") or ""),
        str(row.get("报道摘要", "") or ""),
    ])
    en_noise_match = _EN_NOISE_RE.search(en_title_text)
    if en_noise_match:
        return False, f"原文含英文噪音词：\"{en_noise_match.group()}\""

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
