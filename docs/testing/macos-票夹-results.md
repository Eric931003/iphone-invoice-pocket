# macOS `票夹-dev` Fixture Results

## Environment

- Test date: 2026-08-13 (Asia/Shanghai)
- macOS: 26.4 (25E246)
- Shortcuts: 7.0 (4528.0.4.2)
- Shortcut: `票夹-dev` (`731856D5-C4ED-4996-8F5F-C36CC3D12CD6`)
- Archive root: `work/archive`

The original `2026/07` and `2026/08` development folders contain earlier diagnostic output, so the full matrix used isolated future months. `.superpowers/sdd/full-isolated-manifest.json` keeps every original source, merchant, amount, expected status, CSV merchant, and SHA-256 while changing only the confirmed date. This prevents old diagnostics from making a new run appear GREEN.

## 20-case matrix

| Case | Confirmed date | Result | Key oracle |
| --- | --- | --- | --- |
| 01 text PDF | 2026-12-01 | PASS | Base file and second identical run with `_02`; both SHA match source |
| 02 text PDF | 2027-01-02 | PASS | Exact PDF path, CSV row, source SHA |
| 03 text PDF | 2027-02-03 | PASS | Exact PDF path, CSV row, source SHA |
| 04 text PDF | 2027-03-04 | PASS | Exact PDF path, CSV row, source SHA |
| 05 text PDF | 2027-04-05 | PASS | Exact PDF path, CSV row, source SHA |
| 06 scanned PDF | 2027-05-06 | PASS | Manual confirmation path; byte-identical PDF |
| 07 scanned PDF | 2027-06-07 | PASS | Manual confirmation path; byte-identical PDF |
| 08 scanned PDF | 2027-07-08 | PASS | Manual confirmation path; byte-identical PDF |
| 09 scanned PDF | 2027-08-09 | PASS | Manual confirmation path; byte-identical PDF |
| 10 scanned PDF | 2027-09-10 | PASS | Manual confirmation path; byte-identical PDF |
| 11 JPG | 2027-10-11 | PASS | `.jpg` preserved; byte-identical output |
| 12 PNG | 2027-11-12 | PASS | `.png` preserved; byte-identical output |
| 13 JPG | 2027-12-13 | PASS | `.jpg` preserved; byte-identical output |
| 14 PNG | 2028-01-14 | PASS | `.png` preserved; byte-identical output |
| 15 JPG | 2028-02-15 | PASS | `.jpg` preserved; byte-identical output |
| 16 low-quality / missing merchant | 2028-03-16 | PASS | Merchant prompt was empty; manually entered `南风书店` |
| 17 illegal/formula merchant | 2028-04-17 | PASS | Filename `=A-B-C-D-`; CSV merchant `'=A/B:C*D?` |
| 18 duplicate A | 2028-05-18 | PASS | Base filename and correct first CSV row |
| 19 duplicate B | 2028-05-18 | PASS | `_02` filename and correct second CSV row |
| 20 corrupt PDF | none | PASS (expected failure) | Exit 1, exact message `PDF已损坏或无法读取。`, no prompt, no output |

An additional post-fix regression used case 01 at `2028-06-01` and case 06 at `2028-07-06`; both archived files again matched their source SHA and their monthly CSV rows were correct.

## CSV escaping RED → GREEN

An isolated `2028-08-01` run used merchant `A,"B"`. Before the fix, the raw row was:

```text
2028-08-01,A,"B",21.00,01-text-pdf.pdf,2028-08-01_A,-B-_21.00.pdf,...
```

Python's standard `csv` reader parsed that data row as eight columns, reproducing the contract failure while the archived PDF still matched the input SHA.

The final native action chain now joins the six fields with private sentinel `__CSV_FIELD_8F6A0B49__`, doubles every embedded `"`, replaces each sentinel with `","`, then applies regular expression `(?s)^(.*)$` → `"$1"`. The isolated `2028-09-01` rerun produced:

```text
"2028-09-01","A,""B""","21.00","01-text-pdf.pdf","2028-09-01_A,-B-_21.00.pdf","<non-empty archive time>"
```

Fresh machine evidence:

```text
WIDTHS [6, 6]
MERCHANT 'A,"B"'
PDF_SHA 3e02600808e6fcab9125e7650009412048d908740a372e81aa2429b18af1a0d8
CSV_GREEN True
```

A second isolated `2028-10-17` run regressed the formula-protection case after the quoting change. It parsed as six fields, retained merchant `'=A/B:C*D?`, and its PNG SHA remained `fc8e132b2a58c373b32a8f7d797b5e91acdb3caf00362afd523a8cf9257e77e5`.

## Machine checks

Full isolated archive/CSV validation:

```text
$ python3 tools/validate_archive.py --archive work/archive --manifest .superpowers/sdd/full-isolated-manifest.json
PASS archive matches 19 processable fixtures
```

Byte preservation:

```text
archive_sha_pass=19/19
input_fixture_sha_pass=20/20
```

Corrupt-input zero-write proof:

```text
exit=1
message=Error: PDF已损坏或无法读取。
before=bed8179e35f4395e09dfa8c94bcab90af5cc37c8786b227aaf7ae9e9e2bbf8ac
after=bed8179e35f4395e09dfa8c94bcab90af5cc37c8786b227aaf7ae9e9e2bbf8ac
unchanged=yes
```

Focused repository tests and workflow contracts:

```text
Ran 5 tests in 1.055s
OK
PASS workflow-specs/invoice-pocket.json
PASS workflow-specs/monthly-close.json
```

`git diff --check` also exited 0.

## Development artifact

```text
artifacts/dev/票夹-dev.shortcut
size: 35670 bytes
sha256: 722e89b0ac5c0c58dcd20b41007a67c6d2e958d908df80caf8325790f15f90ad
```

The macOS 26.4 export UI did not offer an unsigned option; this artifact uses the personal-backup `认识我的人` mode. It is not the later production `任何人` release artifact.

## Remaining verification boundary

The committed matrix plus isolated probes now prove embedded comma/double-quote CSV escaping and formula-prefix protection. A dedicated newline-valued prompt, induced CSV failure with CSV-only retry, real multi-file selection order, and exact batch summary counts remain contract gaps even though the 20 committed fixture outcomes are GREEN.

## 2026/07 Task 4 fixture recovery

On 2026-08-14, cases 16–19 were replayed against the development `2026/07` folder so the monthly-close shortcut could be checked against the exact planned populated month. Case 19 reached both native file-writing permission sheets:

1. `允许票夹-dev将1个文件夹、1个文本项目和4张图像保存到文件中吗？`
2. `允许票夹-dev将1个文件夹、1个文本项目和4张图像附加到文本文件中吗？之前，此快捷指令允许与访达共享1个访达项目。`

Choosing `始终允许` on the first sheet returned normally and created:

```text
work/archive/2026/07/2026-07-18_微光咖啡_36.00_02.png
sha256: dd7666e71528e1f209bcd4ecc78b4a379d9064936bc0a29dbeb634be5863bded
```

That hash exactly matches `fixtures/generated/19-duplicate-b.png`. On the second sheet, however, `始终允许` disabled all three buttons without returning a callback to the running shortcut. The behavior reproduced on one clean retry after the `_02` file was moved aside: the Save File callback returned and recreated the byte-identical `_02` file, while Append to Text File stalled again. The run was stopped without another retry.

To unblock the separate Task 4 monthly-ZIP oracle, the missing case-19 CSV row was then added to the development archive as explicit test-data recovery. This recovered row is valid Task 4 input, but it is not counted as observed Task 3 CSV-append success. The independent full isolated 20-case matrix above remains the authoritative Task 3 workflow proof.
