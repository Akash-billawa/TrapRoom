"""Compare all sample results from the two stage 6 runs."""
import json
import os

RUN1 = "results/stage6_run1"
RUN2 = "results/stage6_run2"


def load(folder, name):
    with open(os.path.join(folder, name + ".json"), encoding="utf-8") as f:
        return json.load(f)


names = sorted(f[:-5] for f in os.listdir(RUN1) if f.endswith(".json"))
print("| sample | verdict same | events same | run1 s | run2 s |")
print("|---|---|---|---|---|")
diffs = []
for name in names:
    one, two = load(RUN1, name), load(RUN2, name)
    same_v = one["verdict"] == two["verdict"] and one["incomplete"] == two["incomplete"]
    one_ev = {(e["step"], e["type"], e["target"], e.get("source")) for e in one["events"]}
    two_ev = {(e["step"], e["type"], e["target"], e.get("source")) for e in two["events"]}
    same_e = one_ev == two_ev
    if not (same_v and same_e):
        diffs.append((name, two_ev ^ one_ev))
    print(f"| {name} | {same_v} | {same_e} | {one['duration_seconds']} |"
          f" {two['duration_seconds']} |")
print()
print("Verdict or event differences:", diffs if diffs else "none")
