# Slides and demo script

## 8-slide outline

Each slide: title, 3 short lines on screen, and about 20 seconds to say them.

| Slide | Title | On screen | Say |
|---|---|---|---|
| 1 | TrapRoom | One line: run a suspicious interview task against fake secrets and see what it touches. Your name, course, date | "A fake recruiter sends a task. This project runs the task in a small room and shows what it opened and where it tried to connect." |
| 2 | The problem | Contagious Interview. `npm install` can run hidden scripts. Students are the target | "You want the internship, so you run the task. A few hidden lines can read your keys and wallet." |
| 3 | Objectives | 1. Run it closed. 2. Catch decoy opens. 3. Catch connection tries. 4. List programs. 5. Never say "safe" | "Five small goals. The last one matters most." |
| 4 | Existing work | RepoCanary, GitStrip, SniffDog, RepoShield, OpenSSF Package Analysis. Most read the code | "Most tools read the code. TrapRoom runs one assignment with fake secrets. It is not the first tool; it is a small one for this case." |
| 5 | Design | Sketch: folder -> container (no network, not root, read-only mount) -> JSON -> page. Decoys: `.env`, `~/.ssh/id_rsa`, `wallet.json` | "The container has no network, no extra powers and a 60-second limit. Three fake secret files sit in a fake home folder." |
| 6 | Detection and verdicts | `openat`, `execve`, `connect`, `sendto`. HIGH RISK / REVIEW / no bad behaviour seen / INCOMPLETE | "File plus connection is High risk. One sign is Review. Stopped early, a failed step or an untraced part is INCOMPLETE, never clean." |
| 7 | Results | The table from `REPORT.md`: clean, read_decoy, connect_only, steal, bad postinstall, slow. Two runs, same verdicts. Screenshot of the page | "Six samples, real runs, twice. The bad postinstall was caught at the postinstall step. Times differed, verdicts did not." |
| 8 | Limits and future work | Same user, four system calls, 60 s, one level of local dependencies. Future: separate user, more calls, fake network server | "The tool can miss slow or quiet code. So it never says safe." |

## 3-minute demo script

Before you start: Docker Desktop is running, `traproom:v1` is built, and the
page is open at http://127.0.0.1:8501. Keep a screen recording as backup.

### 0:00 - 0:20 Opening

Say: "A recruiter sent me this coding task. Would you run it? I will run it in
TrapRoom instead of on my laptop."

Show the page: one form, one button.

### 0:20 - 0:55 Clean npm project (the "no" case)

1. Keep **npm project**.
2. Folder: `C:\TrapRoom\prototype\sample\npm_clean`.
3. Press **Run in TrapRoom**. Wait about 5 to 8 seconds.

Shows: badge **NO BAD BEHAVIOUR SEEN**, 0 decoy files, 0 connections,
**Project programs 4**. Under it: "npm's own programs: 15. They are hidden
from the timeline."

Say: "A normal project gives no signs. The 15 programs are npm itself. The
project only ran 4 scripts. And TrapRoom says 'no bad behaviour seen', not
'safe'."

### 0:55 - 1:45 Bad postinstall

1. Change the folder to `C:\TrapRoom\prototype\sample\interview_task`. That is
   the demo sample: a small to-do API with a hidden, harmless postinstall
   script. (`npm_bad_postinstall` gives the same two signs.)
2. Press **Run in TrapRoom**. Wait about 5 to 8 seconds.

Shows: badge **HIGH RISK**, 1 decoy file, 1 connection. Timeline has `.env`
and `192.0.2.1 port 4444`, both with step `postinstall`.

Open **Show evidence** to show the sample's own output.

Say: "Same kind of project. This one hides code in its postinstall script. It
opened the fake `.env` and tried port 4444. The step column shows where."

### 1:45 - 2:35 The fake report sample

1. Pick **command**.
2. Folder: `C:\TrapRoom\prototype\sample`.
3. Command: `node fake_report.js`.
4. Press **Run in TrapRoom**.

Shows: badge **HIGH RISK**, same two signs. In **Show evidence**, the sample
stdout prints "no bad behaviour seen".

Say: "This sample tries to fool a human reader by printing 'no bad behaviour
seen'. TrapRoom does not read the sample's words. It looks at what the sample
did in the trace."

### 2:35 - 3:00 Close

Say: "One click, about five seconds, and a JSON report. If a run stops early
or a step fails, it says INCOMPLETE. If you want to try it: it is a prototype
for my own harmless samples only."

### If something goes wrong

- Docker error on the page: the page shows INCOMPLETE with the reason. Say
  "this is one of the failure cases" and show the fallback recording.
- Slow laptop: the clean npm run took 30 seconds right after a fresh image
  build once. Tell the audience it is warming up, or use the recording.
