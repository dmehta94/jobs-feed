'''Decide whether a collection run can be skipped because a recent one already landed.

Runs start from three places: Cloud Scheduler (9:43 p.m. and 1:13 a.m. New York), GitHub's own cron
(kept as a fallback, often hours late), and manual dispatch. When the newest "data: collection" commit
is younger than FRESH_HOURS, the run skips collecting so the same night isn't collected twice.

Writes skip=true or skip=false to $GITHUB_OUTPUT. FORCE=true never skips.
'''
import os
import subprocess
import time

SUBJECT = "data: collection"


def last_collection_time(repo_dir="."):
    '''Unix time of the newest commit whose subject starts with "data: collection", or None.'''
    out = subprocess.run(
        ["git", "log", "-1", "--format=%ct", f"--grep=^{SUBJECT}"],
        cwd=repo_dir, capture_output=True, text=True, check=True,
    ).stdout.strip()
    return int(out) if out else None


def should_skip(last_ts, now_ts, hours, force=False):
    '''True when the last collection is younger than `hours` and the run isn't forced.'''
    if force or last_ts is None:
        return False
    return 0 <= now_ts - last_ts < hours * 3600


def main():
    hours = float(os.environ.get("FRESH_HOURS") or 4)
    force = os.environ.get("FORCE", "").lower() == "true"
    last = last_collection_time()
    now = int(time.time())
    skip = should_skip(last, now, hours, force)
    if last is None:
        print(f"No '{SUBJECT}' commit in the fetched history; collecting.")
    else:
        age = (now - last) / 3600
        verdict = "skipping" if skip else ("forced, collecting" if force else "collecting")
        print(f"Last collection {age:.1f} h ago (window {hours:g} h): {verdict}.")
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a") as f:
            f.write(f"skip={'true' if skip else 'false'}\n")


if __name__ == "__main__":
    main()
