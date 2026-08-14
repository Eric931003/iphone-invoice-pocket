# macOS `票夹月结-dev` Results

## Environment

- Test date: 2026-08-13 (Asia/Shanghai)
- macOS: 26.4 (25E246)
- Shortcuts: 7.0 (4528.0.4.2)
- Shortcut: `票夹月结-dev` (`682079BE-19DE-4943-BF23-9C7C0B609BE2`)
- Archive root: `work/archive`
- ZIP root: `work`

## Populated month: 2026/08

Observed runtime:

- month path diagnostic before cleanup: exact `2026/08`;
- filtered count: `37` non-ZIP files;
- native save permission preview: 38 text items, 10 images, and 49 PDFs from the recursive archive before the month filter; the final archive contains only the 37 filtered month members;
- saved path: `work/票夹_2026-08.zip`;
- archive size: about 45 KiB;
- Share Sheet opened for `saved_month_zip` and was cancelled without transmitting data.

Machine oracle:

```text
$ python3 tools/validate_monthly_zip.py --zip work/票夹_2026-08.zip --month-folder work/archive/2026/08
PASS monthly ZIP matches archive folder
```

`bsdtar -tf work/票夹_2026-08.zip` also renders the Chinese member names correctly.

## Second populated month: 2027/01

Because the planned `2026/07` upstream folder is absent, an existing independent populated month was used to prove the workflow is not hard-coded to August:

- runtime count: `2`;
- saved path: `work/票夹_2027-01.zip`;
- members: `2027-01-02_青禾商店2_22.00.pdf` and `票夹清单_2027-01.csv`;
- Share Sheet opened and was cancelled without transmitting data.

```text
$ python3 tools/validate_monthly_zip.py --zip work/票夹_2027-01.zip --month-folder work/archive/2027/01
PASS monthly ZIP matches archive folder
```

## Empty month: 2099/01

Observed exact message:

```text
没有找到这个月份的票据
```

The shortcut stopped at the empty guard and did not create `work/票夹_2099-01.zip`.

## Populated month: 2026/07

The original July gap was closed on 2026-08-14 with the real cases 16–19. The four archived files are byte-identical to their fixtures. The case-19 `_02` file was created by `票夹-dev`; its CSV row was added as explicitly documented Task 4 test-data recovery after macOS 26.4 repeatedly stalled the Append to Text File permission callback. That recovery is not counted as Task 3 CSV-append proof; see `macos-票夹-results.md`.

Observed monthly-close runtime:

- entered year `2026` and month `07`;
- native Save File permission returned after `始终允许`;
- saved path: `work/票夹_2026-07.zip`;
- ZIP size: `138552` bytes;
- archive SHA-256: `946378c67aed231542aee145363d8a35404bbfc9a2d980bd60f0647643c96a09`;
- Share Sheet opened for five members and was cancelled without transmitting data.

Cancelling the Share Sheet makes the command-line runner report `Running was cancelled`, but it occurs after the ZIP has been written. The file oracle below is therefore the completion criterion:

```text
$ python3 tools/validate_monthly_zip.py --zip work/票夹_2026-07.zip --month-folder work/archive/2026/07
PASS monthly ZIP matches archive folder

members: 5
testzip: None
```

The five members are the four July ticket files plus `票夹清单_2026-07.csv`. This completes the planned second populated-month check alongside 2026/08.

Before July was populated, the real shortcut was also run against both a missing `2026/07` directory and a subsequently created-but-empty directory. Both runs showed the exact message `没有找到这个月份的票据` and created no ZIP, independently confirming the empty guard.

## Validator RED → GREEN

The real native ZIP initially failed Python comparison because macOS wrote UTF-8 member-name bytes without the UTF-8 flag. A regression test recreated that archive shape and failed with mojibake member names. The minimal decoder fix made both focused tests pass and made the real August validator print PASS.

## Development artifact

```text
artifacts/dev/票夹月结-dev.shortcut
size: 29806 bytes
sha256: d7df749b5881aad9782fda272592a603ab89564c53dfef943393e21e44a6769b
header: AEA1
```

The export uses the native `认识我的人` personal-backup mode because this macOS export UI does not expose a separately labelled unsigned mode.
