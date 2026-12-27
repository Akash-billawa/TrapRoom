# 6. Safety and limits

## Rules

1. Run only harmless samples you wrote.
2. Never download or run real malware for this project.
3. Never put real keys or passwords in the sandbox.
4. Never turn the network on while running a sample.
5. Do not use TrapRoom outside a sandbox on any code you did not write.

## What the build does to stay safe

| Protection | Where |
|---|---|
| No network | `--network none` |
| Extra Linux powers removed | `--cap-drop ALL` |
| Cannot gain more rights | `--security-opt no-new-privileges` |
| Memory and process limits | `--memory 512m --pids-limit 200` |
| Not root | user `dev`, uid 1001 |
| Sample folder read-only | `:ro` mount |
| No home folder, no Docker socket | never mounted |
| Deleted after each run | `--rm` |
| 60-second limit | the tool kills the whole process group |
| Page only inside the sample folder | `ui/app.py` |

## What TrapRoom can miss

| Trick | Why it slips past |
|---|---|
| Waits a long time before acting | The run stops after 60 seconds, and the verdict says INCOMPLETE |
| Acts only on Windows or macOS | The sandbox is Linux |
| Detects a sandbox and stays quiet | No bad behaviour appears |
| Waits for a second download | The network is off |
| Runs only on a certain click or input | That path is never triggered |
| Reads secrets from a link or another path | Only the decoy paths are matched |
| Connects with a system call TrapRoom does not trace | Only `openat`, `execve`, `connect` and `sendto` are recorded |

**So the tool must never say "safe". It says "no bad behaviour seen".**

## Limits found while building

| Limit | What happens now |
|---|---|
| Same user for sample and tool | The sample could change the trace log. Recorded in every report; not tested |
| Events de-duplicated | A second read of the same decoy in one step shows once |
| One level of `file:` dependencies | A nested `file:` dependency is not traced, so the run is INCOMPLETE |
| Local tarball dependency | Its scripts are not traced, so the run is INCOMPLETE |
| Command mode exit code | Now INCOMPLETE when it is not zero (stage 4b fix) |
| npm's own programs | Marked `source: npm` by order in the trace. The split can be wrong if the project starts npm itself |
| Time varies between runs | Events and verdicts did not change across two runs; time did (run 1 was cold) |
| Deep folder trees, big output | Output is cut at 4000 characters per stream |

## False alarms

A normal project may read its own `.env` or call an API. That is why one signal
alone means "Review".

## False clean

A run that stopped early, a failed step, or a part that was not traced is
INCOMPLETE. Stage 4, 4b and 6 added these rules after finding gaps.
