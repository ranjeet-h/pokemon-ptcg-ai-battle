"""Run a built package in the public simulator, in an environment without this repository.

Needs ``kaggle-environments``. Plays the validation game (the agent against itself) and
then a few games against the simulator's random agent.

    python check_package.py submission.tar.gz --games 20
"""

from __future__ import annotations

import argparse
import tarfile
import tempfile
import time

from kaggle_environments import make


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("package")
    p.add_argument("--games", type=int, default=20)
    args = p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        with tarfile.open(args.package) as tar:
            tar.extractall(tmp, filter="data")
        entry = f"{tmp}/main.py"
        score, slowest_left = 0.0, 600.0
        for game in range(args.games + 1):
            env = make("cabt")
            start = time.time()
            env.run([entry, entry] if game == 0 else [entry, "random"])
            last = env.steps[-1]
            statuses = [s.status for s in last]
            if statuses != ["DONE", "DONE"]:
                print(f"game {game} failed: {statuses}; agent logs: {env.logs[:2]}")
                print("FAIL")
                raise SystemExit(1)
            # main.py answers legally even when the bot raises, so look for that in the logs
            complaints = [a["stderr"] for step in env.logs for a in step if "agent error" in a.get("stderr", "")]
            if complaints:
                print(f"game {game}: the bot raised {len(complaints)} times, e.g. {complaints[0].strip()}")
                print("FAIL")
                raise SystemExit(1)
            left = last[0].observation.remainingOverageTime
            slowest_left = min(slowest_left, left)
            if game == 0:
                print(f"validation game (self-play): {statuses}, {time.time() - start:.1f}s")
            else:
                score += (last[0].reward + 1) / 2
        print(f"against random: {score}/{args.games} matches, lowest time left {slowest_left:.1f}s")
        print("PASS")


if __name__ == "__main__":
    main()
