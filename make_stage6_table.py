"""Build the stage 6 table from two run folders and list any difference."""
import json
import os
import sys

RUN1 = "results/stage6_run1"
RUN2 = "results/stage6_run2"

SAMPLES = [
    ("clean", "prints one line, then stops",
     "no bad behaviour seen"),
    ("read_decoy", "opens the .env decoy, no network",
     "Review"),
    ("connect_only", "tries one connection, opens no decoy",
     "Review"),
    ("steal", "opens the .env decoy and tries a connection",
     "High risk"),
    ("npm_bad_postinstall", "npm project with a bad postinstall script",
     "High risk, step postinstall"),
    ("slow", "waits 70 seconds",
     "Incomplete"),
]


def load(folder, name):
    with open(os.path.join(folder, name + ".json"), encoding="utf-8") as f:
        return json.load(f)


def evidence(report):
    parts = []
    for event in report["events"]:
        if event["type"] in ("file", "network"):
            parts.append(f"{event['target']} ({event['step']})")
    return ", ".join(parts) if parts else "no sign"


def shape(report):
    keys = {(e["step"], e["type"], e["target"], e.get("source", ""))
            for e in report["events"]}
    return (
        report["verdict"], report["incomplete"],
        tuple(sorted(keys)),
    )


rows = []
diffs = []
for name, what, expected in SAMPLES:
    one, two = load(RUN1, name), load(RUN2, name)
    once = evidence(one)
    rows.append((
        name.replace("npm_bad_postinstall", "bad postinstall"),
        what, expected,
        one["verdict"].replace("VERDICT: ", "") + "; " + once,
        f"{one['duration_seconds']} s / {two['duration_seconds']} s",
    ))
    if shape(one) != shape(two):
        diffs.append(name)
    for run, report in (("run1", one), ("run2", two)):
        if report["incomplete"] != (expected == "Incomplete") and name == "slow":
            print(f"NOTE {name} {run}: incomplete={report['incomplete']}")

print("| sample | what it does | expected | actual | time |")
print("|---|---|---|---|---|")
for row in rows:
    print("| " + " | ".join(str(x) for x in row) + " |")
print()
print("Differences between the two runs (verdict, incomplete, event list):",
      diffs if diffs else "none")
print()
for name, _what, _expected in SAMPLES:
    one, two = load(RUN1, name), load(RUN2, name)
    print(f"{name}: run1 {one['duration_seconds']} s, run2 {two['duration_seconds']} s,"
          f" events {len(one['events'])} / {len(two['events'])}")
sys.exit(1 if diffs else 0)
