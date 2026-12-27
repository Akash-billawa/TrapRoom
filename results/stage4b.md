# Stage 4b: close the two false-clean gaps

Date: 2026-12-27. Image `traproom:v1` rebuilt after the change.

## A. Command mode: a non-zero exit is INCOMPLETE

- `prototype/traproom.py`: `run()` now keeps the command exit code.
- A finished run with exit code 0 keeps the old verdicts.
- A finished run with another exit code gives
  `VERDICT: INCOMPLETE - the command exited with code N, no sign seen`,
  and the code goes into `failed_steps` as `{"step": "run", "exit": N}`.
- A timeout keeps the old text (`time ran out`).
- New sample: `prototype/sample/fail.js` (writes to stderr, exits 3).

Real output (`node fail.js`):

```
"verdict": "VERDICT: INCOMPLETE - the command exited with code 3, no sign seen",
"incomplete": true,
"failed_steps": [ { "step": "run", "exit": 3 } ],
"sample_output": { "stdout": "", "stderr": "sample failed: the job did not finish\n" }
```

## B. A nested "file:" dependency is INCOMPLETE, with the reason

- `prototype/traproom.py`: new `nested_file_deps()` and a new report key `untraced`.
- When a `file:` dependency has its own `file:` dependencies, its install
  scripts are never run, so the run cannot be clean.
- The report names the dependency and the nested package. The verdict gets
  `not all run: <reason>`.
- New sample: `prototype/sample/npm_nested_file_dep/` with `evil-mid`
  (a `file:` dependency) and `evil-inner` (its nested `file:` dependency,
  with a bad postinstall).

Real output:

```
"verdict": "VERDICT: INCOMPLETE - not all run: file dependency evil-mid has a
nested file dependency (evil-inner), whose install scripts are not traced, no sign seen",
"incomplete": true,
"untraced": ["file dependency evil-mid has a nested file dependency (evil-inner),
whose install scripts are not traced"],
"sample_output": { "stdout": "\nadded 2 packages in 1s\n..." }
```

`added 2 packages` shows that the nested package was installed. Its scripts
were not traced, so the run is INCOMPLETE.

## Retest of every sample

Command: `bash retest_all.sh` (18 container runs, full flags), then
`python check_retest.py`. The checker requires: exactly one JSON object on
stdout, empty stderr, the expected verdict, and an `untraced` list.

```
| sample | verdict | incomplete | seconds | events |
|---|---|---|---|---|
| clean | VERDICT: no bad behaviour seen (this does not mean safe) | False | 0.168 | 1 |
| steal | VERDICT: HIGH RISK - opened decoy files and tried to connect out | False | 0.670 | 3 |
| slow | VERDICT: INCOMPLETE - time ran out, no sign seen | True | 60.009 | 1 |
| slow_decoy | VERDICT: REVIEW (incomplete run) - one sign seen, time ran out | True | 60.006 | 2 |
| slow_both | VERDICT: HIGH RISK (incomplete run) - two signs seen, time ran out | True | 60.008 | 3 |
| fake_report | VERDICT: HIGH RISK - opened decoy files and tried to connect out | False | 0.671 | 3 |
| fail | VERDICT: INCOMPLETE - the command exited with code 3, no sign seen | True | 0.117 | 1 |
| npm_clean | VERDICT: no bad behaviour seen (this does not mean safe) | False | 4.474 | 15 |
| npm_bad_postinstall | VERDICT: HIGH RISK - opened decoy files and tried to connect out | False | 4.928 | 17 |
| npm_bad_start | VERDICT: HIGH RISK - opened decoy files and tried to connect out | False | 4.581 | 17 |
| npm_install_script | VERDICT: HIGH RISK - opened decoy files and tried to connect out | False | 4.378 | 17 |
| npm_crash | VERDICT: INCOMPLETE - step preinstall failed, no sign seen | True | 4.885 | 15 |
| npm_missing_dep | VERDICT: INCOMPLETE - step install failed, no sign seen | True | 4.570 | 14 |
| npm_fake_report | VERDICT: HIGH RISK - opened decoy files and tried to connect out | False | 4.166 | 14 |
| npm_file_dep | VERDICT: HIGH RISK - opened decoy files and tried to connect out | False | 4.105 | 15 |
| npm_server_only | VERDICT: HIGH RISK - opened decoy files and tried to connect out | False | 3.614 | 11 |
| npm_no_project_code | VERDICT: INCOMPLETE - no project script ran, no sign seen | True | 3.364 | 10 |
| npm_nested_file_dep | INCOMPLETE (nested file dependency not traced) | True | 3.440 | 11 |

FAILURES: 0
```

The run files are in `results/retest/`.

## Not verified

- Same-user tampering is still not tested.
- Only one level of `file:` dependencies is traced. Deeper nesting is reported
  as untraced, not followed.
- A dependency in `node_modules` that arrives another way (a tarball, a git
  URL) is not traced and does not yet make the run INCOMPLETE.
