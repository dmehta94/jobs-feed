'''Tests for the freshness guard that keeps a night from being collected twice.'''
import subprocess

from collector import freshness

H = 3600
NOW = 1_764_600_000


def test_skips_inside_window():
    # 9:55 p.m. commit, 1:13 a.m. run: 3 h 18 min later, inside a 4 h window
    assert freshness.should_skip(NOW - (3 * H + 18 * 60), NOW, 4)


def test_collects_outside_window():
    assert not freshness.should_skip(NOW - 5 * H, NOW, 4)
    assert not freshness.should_skip(NOW - 4 * H, NOW, 4)  # boundary collects


def test_force_and_missing_history_collect():
    assert not freshness.should_skip(NOW - 60, NOW, 4, force=True)
    assert not freshness.should_skip(None, NOW, 4)


def test_future_timestamp_collects():
    # clock skew should never block a collection
    assert not freshness.should_skip(NOW + 600, NOW, 4)


def _commit(repo, subject, ts):
    env = {"GIT_AUTHOR_DATE": f"@{ts} +0000", "GIT_COMMITTER_DATE": f"@{ts} +0000",
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@t", "PATH": "/usr/bin:/bin:/usr/local/bin"}
    subprocess.run(["git", "commit", "--allow-empty", "-q", "-m", subject], cwd=repo, env=env, check=True)


def test_last_collection_time_ignores_other_commits(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    _commit(tmp_path, "feat: x", 100)
    assert freshness.last_collection_time(tmp_path) is None
    _commit(tmp_path, "data: collection 2026-12-01T02:55Z", 200)
    _commit(tmp_path, "Merge PR #7: something mentioning data: collection", 300)
    assert freshness.last_collection_time(tmp_path) == 200
