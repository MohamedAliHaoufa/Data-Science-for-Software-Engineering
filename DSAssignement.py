import re
from statistics import mean
from pydriller import Repository

REPO_URL = "https://github.com/apache/lucene.git"
ISSUE_IDS = ["LUCENE-12", "LUCENE-17", "LUCENE-701", "LUCENE-1200", "LUCENE-1799"]

# Match any of the target issue IDs as a whole token, case-insensitive
issue_pattern = re.compile(
    r"\b(" + "|".join(re.escape(x) for x in ISSUE_IDS) + r")\b",
    re.IGNORECASE
)

def commit_dmm_score(commit) -> float:
    """
    Average of the 3 DMM metrics for one commit.
    If some metrics are None, average only the available ones.
    If all are None, return 0.0.
    """
    values = [
        commit.dmm_unit_size,
        commit.dmm_unit_complexity,
        commit.dmm_unit_interfacing,
    ]
    valid = [v for v in values if v is not None]
    return sum(valid) / len(valid) if valid else 0.0

def main():
    matched_commits = []
    seen_hashes = set()

    unique_files = set()
    dmm_scores = []

    for commit in Repository(REPO_URL).traverse_commits():
        msg = commit.msg or ""
        if not issue_pattern.search(msg):
            continue

        # Keep only unique commits
        if commit.hash in seen_hashes:
            continue
        seen_hashes.add(commit.hash)
        matched_commits.append(commit)

        # Count unique files changed across all matched commits
        # Only consider added / modified / deleted files
        for m in commit.modified_files:
            ct = m.change_type.name.upper()  # ADD, DELETE, MODIFY, RENAME
            if ct not in {"ADD", "DELETE", "MODIFY"}:
                continue

            path = m.new_path if ct != "DELETE" else m.old_path
            if path:
                unique_files.add(path)

        # DMM score for this commit
        dmm_scores.append(commit_dmm_score(commit))

    total_commits = len(matched_commits)
    avg_files_changed = (len(unique_files) / total_commits) if total_commits else 0.0
    avg_dmm = mean(dmm_scores) if dmm_scores else 0.0

    print(f"Total commits analayzed: {total_commits}")
    print(f"Average number of files changed: {avg_files_changed:.6f}")
    print(f"Average DMM metrics: {avg_dmm:.6f}")

if __name__ == "__main__":
    main()