# 8. Demo and viva

## Demo script
1. "A recruiter sent me this coding task. Would you run it?"
2. Show the folder. It looks normal.
3. Run it in TrapRoom.
4. Show the decoy opened and the connection attempt.
5. Run the clean sample to show it is not always shouting.

Keep a screen recording as backup.

## Likely questions
**Why not use antivirus?** Antivirus is useful, but it may not flag a new script. TrapRoom shows behaviour.

**Why not only read the code?** Hidden or scrambled code is hard to read. Running it shows what it does. Running has its own blind spots, so both together are better.

**Why decoys?** Opening a fake wallet file is a clear warning sign, and nothing real is at risk.

**What is strace?** A Linux tool that records system calls.

**Can malware escape Docker?** It is possible. That is why samples are your own and a VM is advised.

**Is this new?** Sandbox analysis is not new. My contribution is a small decoy-based check built for interview assignments.

**What would you improve?** Windows support, more languages, fake network server, environment variable traps.
