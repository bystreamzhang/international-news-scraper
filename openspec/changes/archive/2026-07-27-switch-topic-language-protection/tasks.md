## 1. 关键词与过滤逻辑

- [x] 1.1 在 `scraper.py` 替换 `EN_KEYWORDS` 为语言保护主题的英文关键词
- [x] 1.2 在 `scraper.py` 替换 `ZH_KEYWORDS` 为语言保护主题的中文关键词
- [x] 1.3 在 `scraper.py` 重写锚定词表 `_ZH_ANCHORS`、`_ANCHOR_RE`
- [x] 1.4 在 `scraper.py` 重写噪音表 `_ZH_NOISE_WORDS`、`_EN_NOISE_RE`（去掉不适用的 `_MINORITY_NOISE_RE`，新增 `_LANGUAGE_TOKEN_RE`/`_WEAK_COOCCUR_RE`）
- [x] 1.5 调整 `is_relevant()` 逻辑：中英锚定→放行，强噪音→丢弃，弱信号"language"单独出现→需共现词

## 2. 输出与文档

- [x] 2.1 修改 `export_excel()` 的文件名前缀为 `国际媒体_语言保护新闻_`
- [x] 2.2 修改 sheet 名为 `语言保护新闻`
- [x] 2.3 修改 `export_excel()` / 主程序 docstring / argparse description / 过滤日志的主题字样
- [x] 2.4 更新 `CLAUDE.md` 的任务说明、关键词、进度清单（保留媒体接口文档）
- [x] 2.5 同步更新 `filter_review.py` 的锚定词、噪音表、示例路径

## 3. 冒烟测试

- [x] 3.1 运行 `python scraper.py --source reuters --debug --no-check` 验证单媒体单关键词可用（返回 66 条，过滤后 57 条，Excel 正常生成）
- [x] 3.2 检查 `is_relevant()` 对 12 个构造样本的判定：11/12 通过（唯一失败是"Sign language interpreter shortage in courts"，属边缘案例，符合 design.md 中"宁松勿严"取舍）
- [x] 3.3 tasks.md 打勾所有已完成项

## 4. 归档

- [ ] 4.1 请求用户审核最终结果
- [ ] 4.2 归档变更到 `openspec/changes/archive/`
