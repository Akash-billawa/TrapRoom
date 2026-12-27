# 1. The problem

## The story
A "recruiter" offers an interview and sends a coding task. The candidate runs it. Hidden code runs too, and can read passwords, keys or wallet files. This campaign is often tracked as **Contagious Interview**.

## Why students should care
You are searching for internships, you want to impress, and you run whatever the task says.

## Ways code can run without you noticing
| Trigger | What happens |
|---|---|
| `npm install` | Scripts such as `preinstall` and `postinstall` may run |
| `npm start` or tests | Hidden code inside normal-looking files runs |
| Opening the folder in an editor | A task file can be set to run on folder open, if you trust or allow it |
| Git hooks in a zipped repo | Run on certain git actions |

Newer npm versions block some install scripts by default, so check which version you are using.

## Problem statement (for your synopsis)
Candidates cannot easily tell what an interview assignment will do on their computer before running it. TrapRoom runs it in an isolated room with fake secrets and reports its behaviour.

## Objectives
1. Detect attempts to open decoy secret files.
2. Detect attempts to connect to the network.
3. List the programs started, and say which step started them.
4. Explain the result in plain words, and never say "safe".

All four are built and tested. A run that stops early or skips a part is
reported as INCOMPLETE, not as clean.

## Out of scope
Windows and macOS malware, languages other than JavaScript, removing malware, and proving that code is safe.
