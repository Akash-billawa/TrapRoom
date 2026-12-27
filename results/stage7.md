# Stage 7: docs, report, slides, README proof

Date: 2026-12-28. Commit: `87b7338`.

## What changed

| File | Change |
|---|---|
| `README.md` | New: requirements, build, one command run, one npm run, full check, page, page check, JSON keys, safety |
| `requirements.txt` | New: `streamlit==1.69.0` |
| `REPORT.md` | New: problem, objectives, existing work, design, implementation, results, limitations, future work |
| `SLIDES_AND_DEMO.md` | New: 8-slide outline and a 3-minute demo script |
| `CODE_WALKTHROUGH.md` | New: how `traproom.py` and `app.py` work, with 20 viva questions |
| `00_Start_Here.md` | Now lists the real files and the real test status |
| `01_Problem.md` | Objectives match the build; INCOMPLETE noted |
| `02_How_It_Works.md` | Real modes, steps, verdict rules and JSON keys |
| `03_Sandbox.md` | Real image, real flags, real commands, same-user limit |
| `04_Decoys_and_Detection.md` | Old prototype code replaced; real trace command and steps |
| `05_Report_Screen.md` | Real page layout, real rules, real screenshots |
| `06_Safety_and_Limits.md` | All limits found in stages 1 to 6 |
| `07_Build_Plan.md` | Stage table with status and commit ids, 21 samples |
| `08_Demo_and_Viva.md` | Points to the demo script; honest lines to say |
| `09_Existing_Work.md` | Only links checked on 28 December 2026 |
| `retest_all.sh` | Finds its own folder, so a clone in any path works |

Links checked with a web search and opened on 28 December 2026:
RepoCanary (`github.com/chriszemmel/repocanary`, `repocanary.com`), GitStrip
(`github.com/GitStrip/gitstrip`, release 2.1.0), SniffDog (dev.to article),
RepoShield (`repo-shield.vercel.app`), OpenSSF Package Analysis
(`github.com/ossf/package-analysis`), and the Atlassian article on Contagious
Interview. The old "Contagious Interview Shield" link could not be confirmed,
so it was dropped.

## README followed from a fresh clone

```
git clone /c/TrapRoom /c/TrapRoom_fresh
```

Step 2, build:

```
#10 naming to docker.io/library/traproom:v1 done
#10 DONE 0.1s
```

Step 3, command sample (`steal.js`):

```
"verdict": "VERDICT: HIGH RISK - opened decoy files and tried to connect out",
"incomplete": false,
```

Step 4, npm sample (`npm_bad_postinstall`):

```
"verdict": "VERDICT: HIGH RISK - opened decoy files and tried to connect out",
"incomplete": false,
```

Step 5, every sample (`bash retest_all.sh results/retest_new`, then
`python check_retest.py results/retest_new`):

```
npm_tarball_dep exit=0
ALL_DONE
RETEST_EXIT=0
...
FAILURES: 0
```

Step 6, the page: `python -m venv .venv`, `pip install -r requirements.txt`
(finished with `PIP_EXIT=0`), then `streamlit run app.py` from the fresh clone:

```
2026-12-28 00:56:40.219 Uvicorn server started on 127.0.0.1:8501
HTTP=200
```

Step 7, page checks from the fresh clone:

```
PASS bad run: ... VERDICT: HIGH RISK ...
PASS docker error: Docker stopped with code 125. | INCOMPLETE ...
PASS host timeout: The container did not answer in time. ...
PASS invalid json: TrapRoom did not print valid JSON. | INCOMPLETE ...

FAILURES: 0
```

The fresh clone is at `C:\TrapRoom_fresh`. It can be deleted with
`rm -rf /c/TrapRoom_fresh`.

## Found by the README test

`retest_all.sh` had `C:/TrapRoom` written into it, so a clone in another folder
would mount the wrong sample folder. It now works out its own folder and turns
it into a Windows path for Docker. The run above proves it: all 21 samples ran
from `C:\TrapRoom_fresh`.

## Not verified

- The Word or PDF export of the report is not made. The Markdown is the draft.
- The slides are an outline in Markdown, not a `.pptx` file.
- The demo was not run in front of an audience or recorded.
- The fresh clone was tested on Windows only, not on Linux.
- The page still uses headless Chrome for screenshots; no visible-browser run.
