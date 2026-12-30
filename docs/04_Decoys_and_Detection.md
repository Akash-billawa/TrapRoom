# 4. Decoys and detection

## Decoys (all fake)

TrapRoom makes a fresh fake home folder for each run and writes three files
into it:

| File | Imitates | Content |
|---|---|---|
| `~/.env` | API keys | `API_KEY=FAKE-TRAPROOM-0001` |
| `~/.ssh/id_rsa` | SSH private key | `FAKE PRIVATE KEY - TRAPROOM` |
| `~/wallet.json` | Crypto wallet | `{"seed": "fake fake fake"}` |

No real keys or passwords are used. The sample gets `HOME` set to this fake
home folder, and it gets no other environment variables except `PATH` and the
npm settings.

## Monitoring with strace

strace shows the requests a program makes to Linux. TrapRoom starts every
step with:

```
strace -f -qq -ttt -s 200 -e trace=openat,execve,connect,sendto -o <log> <command>
```

| Part | Purpose |
|---|---|
| `-f` | Follow child programs |
| `-ttt` | Give each line a time, so events keep the real order |
| `-e trace=...` | Record only these four system calls |
| `openat` | A file was opened. TrapRoom records it only when the path is a decoy |
| `connect`, `sendto` | A network attempt. TrapRoom records the address and port |
| `execve` | A program was started |

The step label (`run`, `preinstall`, `install`, `postinstall`, `prepare`,
`start`, `start (server.js)`, `install (dependency <name>)`) is put on every
event, so the report says *when* a sign happened.

## Blind spots

- Reading **environment variables** makes no system call, so strace cannot see
  it. TrapRoom passes no real variables in.
- A file opened through a link or another path may not match the decoy's name.
- Listing a folder without opening a decoy is not reported.
- Only four system calls are traced. A connection made through a library that
  uses another call could be missed.
- A hostile sample could edit the trace log, because both run as the same user.
- Events are de-duplicated per step, so a second read of the same decoy in the
  same step does not show twice.

## Try it

```
python prototype/traproom.py prototype/sample node steal.js
```

On Windows the tool needs Linux, so run it inside the container as shown in
[03_Sandbox.md](03_Sandbox.md).

Result in my test: `steal.js` was HIGH RISK, with these three events in time
order:

```
program  /usr/local/bin/node
file     .env
network  192.0.2.1 port 4444
```

`clean.js` showed no bad behaviour (this does not mean safe).

## Code

The tool is [prototype/traproom.py](../prototype/traproom.py). A guided reading is
in [CODE_WALKTHROUGH.md](CODE_WALKTHROUGH.md).
