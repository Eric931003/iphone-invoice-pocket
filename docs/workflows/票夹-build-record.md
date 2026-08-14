# `票夹-dev` macOS Shortcuts Build Record

## Build identity

- Shortcut: `票夹-dev`
- Shortcut ID: `731856D5-C4ED-4996-8F5F-C36CC3D12CD6`
- Observed action count: `136`
- Input surfaces: Share Sheet and Quick Actions; when no input is supplied, request files
- Development archive root: the worktree `work/archive` directory selected as the `archive` folder bookmark
- Export: `artifacts/dev/票夹-dev.shortcut`
- Export SHA-256: `722e89b0ac5c0c58dcd20b41007a67c6d2e958d908df80caf8325790f15f90ad`

macOS 26.4 exposes only `任何人` and `认识我的人` in the Shortcuts export sheet. The development artifact was exported with `认识我的人`, the personal-backup option. It is therefore an Apple-signed development backup, not an unsigned plist export.

## Contract-to-native-action mapping

| Contract ID | Observed macOS action labels and configuration | Runtime evidence |
| --- | --- | --- |
| `resolve-input` | Shortcut input header: `从 共享表单, 快速操作 接收 …`; no input: `请求 文件` | CLI and file-prompt runs accept PDF, JPG, and PNG fixtures |
| `repeat-files` | `重复 输入快捷指令的信息 中的每一项` | Each supplied item is processed inside the outer Repeat |
| metadata | `设定变量 original_file`; `从 original_file 获取 名称`; `从 original_file 获取 文件扩展名` | CSV original filename and preserved output extensions match all 19 processable fixtures |
| `extract-text` | `获取 original_file`; `从PDF original_file 中获取 文本`; `设定变量 extracted_text` | Explicit `original_file` binding is required. Fixture 20 exits with `PDF已损坏或无法读取。`; scanned fixture 06 remains processable |
| `propose-date` | `匹配 extracted_text 中的 20\d{2}[-/.年]\d{1,2}[-/.月]\d{1,2}日?` | Candidate feeds the confirmation prompt |
| `confirm-date` | `通过 确认日期（YYYY-MM-DD） 请求 文本`; `设定变量 confirmed_date`; `格式化日期` custom `yyyy-MM-dd`; `设定变量 normalized_date` | Output filenames and CSV dates are normalized |
| `propose-merchant` | `匹配 extracted_text 中的 商家[:：]\s*([^\r\n]+)` | Candidate feeds the merchant confirmation prompt |
| `confirm-merchant` | `通过 确认商家 请求 文本`; `设定变量 confirmed_merchant` | Fixture 16 accepts the required manual merchant value |
| `sanitize-merchant` | `替换文本`, pattern `[\\/:*?"<>|]`, replacement `-`, regular expression enabled; `设定变量 safe_merchant` | Fixture 17 produces `=A-B-C-D-` in the filename |
| `propose-amount` | `匹配 extracted_text 中的 (?:金额|合计|价税合计)[:：]?\s*(?:¥|￥|人民币)?\s*(\d+(?:\.\d{1,2})?)` | Candidate feeds the amount confirmation prompt |
| `confirm-amount` | `通过 确认金额（CNY） 请求 文本`; `设定变量 confirmed_amount`; `格式化数字` with `2位小数`; `设定变量 normalized_amount` | All matrix amounts are stored with two decimals |
| `format-filename` | Named-variable `列表` / `添加到变量` chains; `合并文本` custom `_` for `archive_stem`; custom `.` for `archive_name`; `设定变量 archive_name` | All 19 expected filenames match the deterministic template |
| month folder | `格式化日期` custom `yyyy/MM`; `设定变量 relative_month_path`; native Files `创建文件夹` under `archive`; `设定变量 month_folder` | Isolated year/month directories are created |
| existing names | `获取 month_folder 的内容`; `设定变量 existing_files`; `从 文件 获取 名称`; `设定变量 existing_names` | Used before exact-name filtering |
| `deduplicate-name` | `过滤文件` condition `名称 是 archive_name`; `计数`; numeric `如果 … 是 0`; otherwise Text list `02` through `99`, `拆分文本` by `新行`, `重复 suffixes 中的每一项`, exact-name filter/count, `available_names`, `从列表中获取第一项`, `设定变量 selected_name` | December duplicate and fixture pair 18/19 both produce `_02` without overwrite |
| `save-copy` | `获取 original_file`; `设定名称` with `selected_name`; `保存文件` to `archive`, subpath `relative_month_path`, ask-location off, overwrite off; `设定变量 saved_file` | 19/19 archived files are byte-identical to their input fixtures |
| CSV month name | `格式化日期` custom `yyyy-MM`; `设定变量 month_key`; Text `票夹清单_[month_key].csv`; `设定变量 csv_name` | All isolated CSV paths have the expected month name |
| `escape-csv` | Merchant formula-prefix replacement produces an apostrophe for leading `=`, `+`, `-`, or `@`; six-value `列表`; `合并文本` with private sentinel `__CSV_FIELD_8F6A0B49__`; literal replacement `"` → `""`; sentinel replacement → `","`; final regular-expression replacement `(?s)^(.*)$` → `"$1"`; `设定变量 csv_row` from the final updated text | The `A,"B"` runtime probe parses back to exactly six fields with merchant `A,"B"`; fixture 17 regression still parses merchant as `'=A/B:C*D?` |
| `append-csv` | Existing-file filter/count; first-row branch prepends the exact six-column header to `csv_row`; one native `追加到文本文件` writes `csv_row` to `archive` / `relative_month_path/csv_name`, `另起一行` on | Every isolated month has one exact header and the expected unique row(s) |
| `batch-summary` | Current tail is `显示 重复结果 通知` | A structured success/skipped/failed count has not yet been independently verified |

## Explicit binding lesson

The macOS editor often displays a plausible generic token even when the serialized input still points elsewhere or remains a fixed picker. Adjacency is not accepted as binding evidence. The final PDF extraction fix used the parameter context menu and selected the named variable `original_file`; AX and screenshot then changed from `从PDF 文稿 中获取文本` to `从PDF original_file 中获取文本`. That single correction made the native action reject fixture 20 while preserving valid PDF processing.

## Known contract gaps after the 20-case matrix

- Embedded comma and double-quote escaping is proven by the isolated `2028-09` runtime probe. The row is fully quoted, internal quotes are doubled, and the same quoting also preserves embedded newlines in a field; a dedicated newline-valued runtime prompt was not separately exercised.
- CSV append success is proven, but an induced CSV-write failure followed by CSV-only retry has not been exercised.
- The shortcut accepts a list and uses an outer Repeat, but a real multi-selection order run and an exact success/skipped/failed count notification have not been independently verified.
- Unsupported-extension filtering and an unavailable archive root were not exercised by the 20 committed fixtures.

## Production-name candidate

Created on 2026-08-14 by duplicating the validated development shortcut and changing only the storage bookmarks:

- Shortcut: `票夹`
- Shortcut ID: `7B564B7D-755A-4054-AD75-7428B12E9064`
- Observed action count: `136`
- Accepts input: `true`
- Production root: `iCloud Drive/Shortcuts/票夹`
- `创建文件夹` parent: `票夹`
- native `保存文件` destination: `票夹`
- native `追加到文本文件` destination: `票夹`
- Candidate export: `artifacts/unsigned/票夹.shortcut`
- Export bytes: `35,882`
- Export SHA-256: `9d612cc91102d96790679f4b70a5789e865f59ce3b4859fdb00b29ded8009451`
- Envelope header: `AEA1`

The macOS export UI still exposes no unsigned option. The file under the contractual `artifacts/unsigned/` path was exported with `认识我的人`; it is an Apple personal-backup envelope, not an unsigned plist. It must not be described as the final `任何人` release candidate.

An isolated production-root smoke used fixture 01 with date `2098-01-01`. All three confirmation prompts completed and the workflow created the empty `2098/01` directory under the iCloud root. On the first native Save File privacy sheet, selecting `始终允许` disabled all buttons without returning the permission callback. The run was cancelled; no PDF or CSV was created. The empty `2098` test directory was moved to the user's Trash as `票夹-smoke-2098-20260814-1512`, so the production iCloud root remains empty. JPG, PNG, and duplicate production smokes were intentionally not started after this stop condition.

This is a macOS 26.4 Shortcuts permission-callback blocker for production-root smoke, not a failure of the already validated development data path. Final iPhone 17 Pro / iOS 26.4.1 verification remains required before release.
