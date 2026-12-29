# 8. Demo and viva

The full 8-slide outline and the 3-minute demo script are in
[SLIDES_AND_DEMO.md](SLIDES_AND_DEMO.md). Likely questions with short answers
are in [CODE_WALKTHROUGH.md](CODE_WALKTHROUGH.md).

## Demo in one line each

1. "A recruiter sent me this coding task. Would you run it?"
2. Start on the clean npm project: it shows no bad behaviour, and the page
   separates npm's own 15 programs from the project's 4.
3. Switch to the bad postinstall project: HIGH RISK, both signs at step
   `postinstall`.
4. Open `interview_task_dark` in npm mode: a full fake interview task. It reads
   three fake files and tries two servers in about 5 seconds. The API still
   starts and the tests still pass, so only the verdict shows the danger.
5. Finish with `fake_report.js`: it prints "no bad behaviour seen" itself, and
   TrapRoom still says HIGH RISK.

## Before the demo

- Docker Desktop is running. Check with `docker info`.
- The image is built: `docker images traproom:v1`.
- The page is started and shows `127.0.0.1:8501`.
- Keep one screen recording as a backup.
- The npm samples take about 4 to 5 seconds. The bad postinstall run was 4.4 s
  in the second stage 6 run.

## Honest lines to use

- "This is a prototype for one case, not a product."
- "It does not say safe. It says no bad behaviour seen."
- "If a step fails or time runs out, it says INCOMPLETE, not clean."
- "Other tools in this area mostly read the code. This one runs it in a small
  sandbox with fake secrets."
