# Security Policy

TrapRoom is a college prototype for running harmless, self-written demo samples
inside a Docker container. It is not hardened for hostile code or real malware.

## Safe use rules

- Run only harmless samples you wrote yourself.
- Never download or run real malware in TrapRoom.
- Never place real keys, tokens, passwords, or browser profiles in the sandbox.
- Never turn on Docker networking (`--network none` must stay enabled).
- Remember that Docker is not a complete security boundary.
- A verdict of `no bad behaviour seen` does not mean a project is safe.

## Known design limits

The following limits are known and documented rather than hidden:

- Inside the container, TrapRoom and the sample run as the same user (`dev`), so
  a hostile sample could tamper with trace logs or temporary files.
- Only four Linux system calls are traced: `openat`, `execve`, `connect`, and
  `sendto`.
- Only one level of `file:` local dependencies is traced. Deeper nesting and
  local tarballs are marked `INCOMPLETE` instead of traced.
- The local Streamlit page accepts folders inside `prototype/sample` only and
  binds to `127.0.0.1`. Do not expose it to a network.

See [docs/06_Safety_and_Limits.md](docs/06_Safety_and_Limits.md) and
[docs/REPORT.md](docs/REPORT.md) for the full list of limits.

## Reporting a vulnerability

If you find a security issue in the sandbox flags, path checks, or report page
(for example, a way to escape `prototype/sample` in the UI or inject HTML into
the report view):

- Please use GitHub's private vulnerability reporting on the repository's
  **Security** tab if enabled, or open a minimal issue describing the problem
  without attaching real malware or secrets.
- Include the TrapRoom commit hash, OS, Docker version, and minimal harmless
  steps to reproduce.

This is a small student project maintained on a best-effort basis, so there is
no formal SLA or bug bounty.
