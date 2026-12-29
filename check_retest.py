"""Check the retest JSON files: one JSON object per run, empty stderr, expected verdict."""
import json, os, sys

EXPECT = {
    "clean": "no bad behaviour seen",
    "read_decoy": "VERDICT: REVIEW",
    "connect_only": "VERDICT: REVIEW",
    "steal": "HIGH RISK",
    "slow": "INCOMPLETE",
    "slow_decoy": "REVIEW (incomplete run)",
    "slow_both": "HIGH RISK (incomplete run)",
    "fake_report": "HIGH RISK",
    "fail": "INCOMPLETE - the command exited with code 3",
    "npm_clean": "no bad behaviour seen",
    "npm_bad_postinstall": "HIGH RISK",
    "npm_bad_start": "HIGH RISK",
    "npm_install_script": "HIGH RISK",
    "npm_crash": "INCOMPLETE",
    "npm_missing_dep": "INCOMPLETE",
    "npm_fake_report": "HIGH RISK",
    "npm_file_dep": "HIGH RISK",
    "npm_server_only": "HIGH RISK",
    "npm_no_project_code": "INCOMPLETE",
    "npm_nested_file_dep": "INCOMPLETE",
    "npm_tarball_dep": "INCOMPLETE",
    "interview_task": "HIGH RISK",
    "interview_task_dark": "HIGH RISK",
}
OUT = sys.argv[1] if len(sys.argv) > 1 else "results/retest"
bad = 0
rows = []
for name, want in EXPECT.items():
    stdout = open(os.path.join(OUT, name + ".json"), encoding="utf-8").read()
    stderr = open(os.path.join(OUT, name + ".err"), encoding="utf-8").read()
    try:
        data, end = json.JSONDecoder().raw_decode(stdout.lstrip())
        if stdout.lstrip()[end:].strip():
            raise ValueError("more than one JSON value")
    except ValueError as err:
        print(f"FAIL {name}: stdout is not one JSON object ({err})")
        bad += 1
        continue
    problems = []
    if stderr.strip():
        problems.append("stderr not empty")
    if want not in data["verdict"]:
        problems.append(f"verdict {data['verdict']!r} lacks {want!r}")
    if not isinstance(data.get("untraced"), list):
        problems.append("no untraced list")
    if name in ("npm_nested_file_dep", "npm_tarball_dep") and not data.get("untraced"):
        problems.append("local dependency not recorded as untraced")
    if name in ("clean", "npm_clean") and data["incomplete"]:
        problems.append("clean run marked incomplete")
    if problems:
        print(f"FAIL {name}: " + "; ".join(problems))
        bad += 1
    rows.append((name, data["verdict"], data["incomplete"], data["duration_seconds"],
                 len(data["events"])))
print()
print("| sample | verdict | incomplete | seconds | events |")
print("|---|---|---|---|---|")
for row in rows:
    print("| {0} | {1} | {2} | {3} | {4} |".format(*row))
print()
print(f"FAILURES: {bad}")
sys.exit(1 if bad else 0)
