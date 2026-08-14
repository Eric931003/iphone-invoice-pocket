# `票夹月结-dev` macOS Shortcuts Build Record

## Build identity

- Shortcut: `票夹月结-dev`
- Shortcut ID: `682079BE-19DE-4943-BF23-9C7C0B609BE2`
- Development archive root: the worktree `work/archive` folder bookmark
- ZIP output root: the worktree `work` folder bookmark
- Export: `artifacts/dev/票夹月结-dev.shortcut`
- Export size: `29,806` bytes
- Export SHA-256: `d7df749b5881aad9782fda272592a603ab89564c53dfef943393e21e44a6769b`

macOS 26.4 exposes only `任何人` and `认识我的人` in the export sheet. The development artifact uses `认识我的人`, the personal-backup option, and has the native `AEA1` envelope. It is not claimed to be an observable unsigned plist export.

## Contract-to-native-action mapping

| Contract step | Observed macOS action labels and configuration |
| --- | --- |
| choose year/month | Two `请求输入` actions with prompts `输入年份（YYYY）` and `输入月份（MM）`; explicit `year` and `month` variables |
| resolve month path | `month_path_parts` initialized from `year`; explicit `month` add; `合并文本` custom `/`; `month_path`; `替换文本` `/` → `-`; `month_key` |
| list archive | Native Files `获取 archive 的内容`, `递归` on; output named `all_archive_files` |
| find month files | `过滤文件` explicitly consumes `all_archive_files`; conditions `文件路径 包含 month_path` and `文件扩展名 不是 zip`; output `month_files` |
| guard empty | `计数 month_files`; `如果 month_file_count 是 0`; exact message `没有找到这个月份的票据`; `停止执行此快捷指令` |
| create ZIP | `从 month_files 制作 .zip 归档`; output `raw_month_zip` |
| name ZIP | List `票夹_`, explicit `month_key`, `.zip`; custom empty-separator `合并文本`; `设定名称`; `不包括文件扩展名` on |
| save ZIP | Native `保存文件` to `work`; ask-location off; subpath empty; overwrite off; output `saved_month_zip` |
| result/share | `显示 month_file_count`; `共享 saved_month_zip` |

## Binding corrections from runtime evidence

The initial visual adjacency was not sufficient. Runtime first produced an empty month even for `2026/08`. The final build explicitly binds:

- `year` and `month` to their respective `请求输入` outputs;
- `month_path_parts` initialization to `year` and its add operation to `month`;
- the `/` combine input to `month_path_parts`;
- month-key replacement input to `month_path`;
- Filter Files input to `all_archive_files`;
- ZIP-name month component to `month_key`.

A temporary `显示 month_path` action proved the runtime value `2026/08`; it was removed after diagnosis.

## Native ZIP filename encoding

The Files archive action stores UTF-8 filename bytes but does not set ZIP general-purpose bit 11 on this macOS build. `bsdtar` and Finder decode the names correctly; Python's default `zipfile` reader interprets them as CP437. The validator contains a focused compatibility decoder backed by a RED→GREEN regression test.

## Production-name candidate

Created on 2026-08-14 by duplicating the validated development shortcut:

- Shortcut: `票夹月结`
- Shortcut ID: `6E17F513-C21E-43B1-A151-6F1640949E2E`
- Observed action count: `49`
- Accepts input: `false`
- Archive-read root: `iCloud Drive/Shortcuts/票夹`
- ZIP-save root: `iCloud Drive/Shortcuts/票夹`
- Candidate export: `artifacts/unsigned/票夹月结.shortcut`
- Export bytes: `29,935`
- Export SHA-256: `64ec01fb08c2eb1c4179735f0f4ca92a4b15db8108cfc15349d904ab4d01e47e`
- Envelope header: `AEA1`

The ZIP-save root was changed from the development-only worktree `work` bookmark to the same production iCloud root; leaving the worktree bookmark would be unusable on iPhone. As with the main candidate, the native export is a `认识我的人` personal-backup envelope placed at the contractual candidate path, not a true unsigned plist.

The production-root month-close smoke was not run after the main production candidate hit the macOS 26.4 Save File permission-callback stop condition before writing any upstream file. The development `票夹月结-dev` remains fully validated for populated July, populated August, an independent second populated month, and empty-month behavior. Final production verification must be performed on the target iPhone after installing `任何人`-signed release candidates.
