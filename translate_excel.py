#!/usr/bin/env python3
"""
对已生成的 Excel 文件新增"标题翻译"列。

用法:
    python translate_excel.py output/国际媒体_民族种族新闻_20260409.xlsx
    python translate_excel.py output/国际媒体_民族种族新闻_20260409.xlsx --batch-size 100 --workers 8
    python translate_excel.py output/国际媒体_民族种族新闻_20260409.xlsx --overwrite

默认在原文件名基础上加 _translated 后缀保存，使用 --overwrite 则直接覆盖原文件。
"""

import argparse
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd
import requests


# ---------------------------------------------------------------------------
# 批量翻译（Google Translate 非官方接口，一次 HTTP 请求翻译多条）
# ---------------------------------------------------------------------------

def _translate_batch(texts: list[str], target: str = "zh-CN") -> list[str]:
    """单次批量翻译请求，返回与输入等长的列表，失败项返回空字符串。"""
    url = "https://translate.googleapis.com/translate_a/t"
    params = {"client": "gtx", "sl": "auto", "tl": target, "dt": "t"}
    data = [("q", t) for t in texts]
    try:
        resp = requests.post(url, params=params, data=data, timeout=30)
        resp.raise_for_status()
        results = resp.json()
        return [r[0] if isinstance(r, list) else (r or "") for r in results]
    except Exception as e:
        print(f"  [警告] 批次翻译失败: {e}，该批次返回空值")
        return [""] * len(texts)


def translate_titles(titles: list[str], batch_size: int = 100, workers: int = 8) -> list[str]:
    """
    并发批量翻译标题列表。
    - 已是中文的直接保留原文
    - 空标题保留空字符串
    """
    translated = [""] * len(titles)

    # 找出需要翻译的条目（非中文、非空）
    to_do = []
    for i, t in enumerate(titles):
        if not t:
            translated[i] = ""
        elif any("\u4e00" <= ch <= "\u9fff" for ch in t):
            translated[i] = t  # 已是中文，保留原文
        else:
            to_do.append((i, t))

    if not to_do:
        print("  所有标题已是中文，无需翻译。")
        return translated

    # 按 batch_size 分组
    batches = []
    for start in range(0, len(to_do), batch_size):
        chunk = to_do[start: start + batch_size]
        batches.append(chunk)

    print(f"  共 {len(to_do)} 条需翻译，分 {len(batches)} 批，{workers} 线程并发...")

    done_count = 0
    total = len(to_do)

    def _process_batch(batch):
        indices = [item[0] for item in batch]
        texts = [item[1] for item in batch]
        results = _translate_batch(texts)
        return indices, results

    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(_process_batch, b): b for b in batches}
        for future in as_completed(futures):
            indices, results = future.result()
            for idx, result in zip(indices, results):
                translated[idx] = result
            done_count += len(indices)
            pct = done_count / total * 100
            print(f"  进度: {done_count}/{total} ({pct:.0f}%)", end="\r", flush=True)

    print()  # 换行
    return translated


# ---------------------------------------------------------------------------
# 主逻辑
# ---------------------------------------------------------------------------

def parse_args():
    parser = argparse.ArgumentParser(description="对已有 Excel 新增标题翻译列")
    parser.add_argument("file", help="要翻译的 Excel 文件路径")
    parser.add_argument("--batch-size", type=int, default=100, help="每批翻译条数（默认100）")
    parser.add_argument("--workers", type=int, default=8, help="并发线程数（默认8）")
    parser.add_argument("--overwrite", action="store_true", help="直接覆盖原文件（默认另存为 _translated）")
    return parser.parse_args()


def main():
    args = parse_args()

    src = Path(args.file)
    if not src.exists():
        print(f"[错误] 文件不存在: {src}")
        sys.exit(1)

    print(f"[读取] {src}")
    df = pd.read_excel(src, engine="openpyxl")
    print(f"  共 {len(df)} 行，列: {list(df.columns)}")

    if "标题" not in df.columns:
        print("[错误] 未找到\"标题\"列")
        sys.exit(1)

    if "标题翻译" in df.columns:
        print("  检测到已有\"标题翻译\"列，将重新翻译覆盖。")

    titles = df["标题"].fillna("").tolist()

    print(f"\n[翻译] 开始翻译 {len(titles)} 条标题...")
    t0 = time.time()
    translated = translate_titles(titles, batch_size=args.batch_size, workers=args.workers)
    elapsed = time.time() - t0
    print(f"[翻译] 完成，耗时 {elapsed:.1f}s")

    # 插入"标题翻译"列到"标题"右侧
    title_idx = df.columns.get_loc("标题")
    df.insert(title_idx + 1, "标题翻译", translated)

    # 确定输出路径
    if args.overwrite:
        out_path = src
    else:
        out_path = src.with_stem(src.stem + "_translated")

    print(f"\n[保存] {out_path}")
    with pd.ExcelWriter(str(out_path), engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="新闻报道")

        ws = writer.sheets["新闻报道"]
        col_widths = {
            "标题": 50, "标题翻译": 50, "媒体来源": 15,
            "发布时间": 15, "报道摘要": 60, "原文链接": 60,
        }
        for i, col in enumerate(df.columns, start=1):
            ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = col_widths.get(col, 20)

    print(f"[完成] 已保存至: {out_path}")


if __name__ == "__main__":
    main()
