# TrapRoom: start here

**In one line:** run a suspicious interview "assignment" against fake secrets and see what it touches.

![Mind map](Mind_Map.png)

| File | Branch |
|---|---|
| [01_Problem.md](01_Problem.md) | Why this matters |
| [02_How_It_Works.md](02_How_It_Works.md) | The full flow |
| [03_Sandbox.md](03_Sandbox.md) | Isolation |
| [04_Decoys_and_Detection.md](04_Decoys_and_Detection.md) | Traps and monitoring |
| [05_Report_Screen.md](05_Report_Screen.md) | What the user sees |
| [06_Safety_and_Limits.md](06_Safety_and_Limits.md) | Rules and weak points |
| [07_Build_Plan.md](07_Build_Plan.md) | Steps in order |
| [08_Demo_and_Viva.md](08_Demo_and_Viva.md) | Presentation and questions |
| [09_Existing_Work.md](09_Existing_Work.md) | Similar tools and your angle |
| [10_Dark_Sample.md](10_Dark_Sample.md) | A realistic bad sample, step by step |

Other files:

| File | What it holds |
|---|---|
| [README.md](../README.md) | How to build and run it |
| [REPORT.md](REPORT.md) | Report draft with real results |
| [SLIDES_AND_DEMO.md](SLIDES_AND_DEMO.md) | 8 slides and a 3-minute demo |
| [CODE_WALKTHROUGH.md](CODE_WALKTHROUGH.md) | How the two main files work, and viva answers |
| [results/](../results/) | What each stage run showed |

## What is built

- `prototype/traproom.py`: runs one sample in a container and prints one JSON object.
- `prototype/Dockerfile`: the sandbox image `traproom:v1` (node:22-slim, strace, user `dev`).
- `prototype/sample/`: 23 harmless samples, including npm projects. The
  `interview_task` sample is the demo: a small to-do API with a hidden,
  harmless postinstall script. The `interview_task_dark` sample copies a real
  campaign step by step: see [10_Dark_Sample.md](10_Dark_Sample.md).
- `ui/app.py`: the Streamlit page that starts the container and shows the report.

Status: tested on Windows 11 with Docker Desktop 4.103.0 (engine 29.10.2),
image built from `prototype/Dockerfile`. The latest full retest ran 23 samples
with the expected verdicts, and the page passed 65 checks plus 24 checks in a
real Chrome window. Details are in `results/stage1.md` to `results/stage6.md`
and `REPORT.md`.

## The three verdicts to remember

- **HIGH RISK**: a decoy file was opened and a connection was tried.
- **REVIEW**: one of the two signs was seen.
- **INCOMPLETE**: the run stopped early, a step failed, or part of the run was
  not traced. This is never called clean.
