# 7. Build plan

| Stage | Do this | Done when | Status |
|---|---|---|---|
| 1 | Run the tool in a Docker container | Bad sample flagged, clean sample passes | Done, `2bc5d46`, `results/stage1.md` |
| 2 | Time limit and kill | A slow sample is INCOMPLETE, never clean | Done, `ba98f69`, `results/stage2.md` |
| 3 | Run the npm script steps | A `postinstall` sample is caught | Done, `d7ac23f`, `results/stage3.md` |
| 4 | Print JSON and keep event order | A file another program can read | Done, `897a0da`, `results/stage4.md` |
| 4b | Close two false-clean gaps | Bad command exit and nested `file:` dependency are INCOMPLETE | Done, `b0862c2`, `results/stage4b.md` |
| 5 | Add the Streamlit page | One click gives a report | Done, `b0862c2`, `results/stage5.md` |
| 6 | Results table from real runs | Two runs, no verdict change | Done, `0dc5f5d`, `results/stage6.md` |
| 7 | Report, slides and demo | Demo works twice in a row | This stage: `REPORT.md`, `SLIDES_AND_DEMO.md`, `CODE_WALKTHROUGH.md`, `README.md` |

## Test samples (21, all harmless)

| Sample | Expected |
|---|---|
| `clean.js` | no bad behaviour seen |
| `read_decoy.js` | Review (decoy only) |
| `connect_only.js` | Review (connection only) |
| `steal.js` | High risk |
| `fake_report.js` | High risk, even though it prints "no bad behaviour seen" |
| `fail.js` | Incomplete (exit code 3) |
| `slow.js` / `slow_decoy.js` / `slow_both.js` | Incomplete / Review (incomplete) / High risk (incomplete) |
| `npm_clean` | no bad behaviour seen, 0 connections |
| `npm_bad_postinstall` | High risk, step `postinstall` |
| `npm_bad_start` | High risk, step `start` |
| `npm_install_script` | High risk, step `install` |
| `npm_fake_report` | High risk |
| `npm_file_dep` | High risk, step `install (dependency evil-local)` |
| `npm_nested_file_dep` | Incomplete: nested `file:` dependency not traced |
| `npm_tarball_dep` | Incomplete: tarball dependency not traced |
| `npm_server_only` | High risk, step `start (server.js)` |
| `npm_no_project_code` | Incomplete: no project script ran |
| `npm_crash` | Incomplete: `preinstall` failed |
| `npm_missing_dep` | Incomplete: `install` failed |

## How to check it again

```
bash retest_all.sh results/retest_new
python check_retest.py results/retest_new
.venv/Scripts/python.exe test_ui.py
```
