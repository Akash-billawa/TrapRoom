# 6. Safety and limits

## Rules
1. Run only harmless samples you wrote.
2. Never download or run real malware for this project.
3. Never put real keys or passwords in the sandbox.
4. Never turn the network on while running a sample.
5. Do not use the prototype outside a sandbox on any code you did not write.

## What TrapRoom can miss
| Trick | Why it slips past |
|---|---|
| Waits a long time before acting | The run stops after 60 seconds |
| Acts only on Windows or macOS | The sandbox is Linux |
| Detects a sandbox and stays quiet | No bad behaviour appears |
| Waits for a second download | The network is off |
| Runs only on a certain click or input | That path is never triggered |

The code could also interfere with tracing, since both run in the same container.

**So the tool must never say "safe".** It says "no bad behaviour seen".

## False alarms
A normal project may read its own `.env` or call an API. That is why one signal alone means "Review".
