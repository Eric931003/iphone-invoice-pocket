# macOS production `票夹` smoke results

## Environment and oracle

- Test date: 2026-08-15 (Asia/Shanghai)
- macOS: 26.4 (`25E246`)
- Shortcuts: 7.0 (`4528.0.4.2`)
- Shortcut: `票夹` (`7B564B7D-755A-4054-AD75-7428B12E9064`), 136 actions
- Input: `fixtures/generated/01-text-pdf.pdf`
- Confirmed values: `2098-01-01`, `青禾商店1`, `21.00`
- Production root: `iCloud Drive/Shortcuts/票夹`

The GREEN oracle was both of the following real files:

```text
2098/01/2098-01-01_青禾商店1_21.00.pdf
2098/01/票夹清单_2098-01.csv
```

The PDF had to match the source SHA-256 `3e02600808e6fcab9125e7650009412048d908740a372e81aa2429b18af1a0d8`. The CSV had to contain the exact six-column header and one six-field data row.

## Configuration inspection

A fresh Accessibility inspection of the production shortcut verified:

- Save File input: named variable `original_file`;
- destination bookmark: `票夹`;
- subpath: two magic-variable attachments rendered as `relative_month_path/selected_name`;
- `询问保存位置`: off;
- `如果文件存在则覆盖`: off;
- Save output: `saved_file = 已保存的文件`.

The Privacy pane records `始终允许` for all three relevant capabilities:

- Save File using Finder;
- Append to Text File using Finder;
- Show Notification using Finder.

The privacy-state inspection and Save configuration therefore rule out an enabled Ask Where to Save switch, a missing root bookmark, and a missing persisted permission choice.

## Observed runs

The confirmation chain completed and the privacy preview showed the expected PDF contents under the exact leaf name `2098-01-01_青禾商店1_21.00.pdf`.

Three host/choice combinations reached the same boundary:

1. CLI runner plus `始终允许`;
2. foreground Shortcuts library plus `始终允许`;
3. fresh CLI runner plus `允许一次` after the Privacy pane already recorded `始终允许`.

In each run the chosen permission button disabled all three buttons, but the callback did not return to the workflow runner. Save File produced no output and execution never reached the CSV append. The stalled process was cancelled rather than retried indefinitely.

Filesystem checks after the final run found no file under the production root. The empty synthetic `2098` directory was moved to Trash as `票夹-smoke-2098-20260815-0104`; the production root was left without smoke-test artifacts.

## Result and retry boundary

`BLOCKED — macOS 26.4 privacy response did not return`

This is not a shortcut data-path failure: the production Save parameters, payload preview, target filename, and persisted permission state were all independently verified. It is also not a CLI-only failure because the foreground-library run reproduced it.

Do not repeat the same macOS permission-sheet test without an environment change. The next meaningful production verification is either:

- install and run the signed candidate on the target iPhone 17 Pro / iOS 26.4.1; or
- rerun on macOS only after an OS update or a confirmed Shortcuts privacy-service reset, using the same file-and-hash oracle above.

The 19-processable-case development matrix, corrupt-input guard, byte-preservation checks, CSV probes, and monthly-ZIP validators remain GREEN and are documented separately. They do not substitute for this production iCloud smoke.
