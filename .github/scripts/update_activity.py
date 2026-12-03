"""Render the five latest public GitHub activities in the profile owner's time zone."""
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


def describe(event):
    kind = event["type"]
    payload = event["payload"]
    action = payload.get("action", "")
    repo = event["repo"]["name"]
    base = f"https://github.com/{repo}"
    repository = f"[{repo}]({base})"
    pr = payload.get("pull_request", {})
    issue = payload.get("issue", {})
    number = pr.get("number") or payload.get("number") or issue.get("number")

    if kind in {"IssuesEvent", "PullRequestEvent"} and number:
        is_pr = kind == "PullRequestEvent"
        noun, route = ("PR", "pull") if is_pr else ("issue", "issues")
        verb = "Merged" if pr.get("merged") else action.capitalize()
        return f"{verb} {noun} [#{number}]({base}/{route}/{number}) in {repository}"
    if kind in {"IssueCommentEvent", "PullRequestReviewCommentEvent", "PullRequestReviewEvent"} and number:
        review = kind == "PullRequestReviewEvent"
        route = "pull" if pr or "pull_request" in issue else "issues"
        url = (payload.get("review") or payload.get("comment") or {}).get("html_url") or f"{base}/{route}/{number}"
        return f"{'Reviewed' if review else 'Commented on'} [#{number}]({url}) in {repository}"
    if kind == "PushEvent":
        sha = payload.get("head")
        label = f"[{sha[:7]}]({base}/commit/{sha}) " if sha else ""
        return f"Pushed {label}to {repository}"
    descriptions = {
        "WatchEvent": "Starred", "ForkEvent": "Forked", "ReleaseEvent": "Published a release in",
        "CreateEvent": f"Created {payload.get('ref_type', 'a ref')} in",
        "CommitCommentEvent": "Commented on a commit in", "GollumEvent": "Updated the wiki in",
        "MemberEvent": "Updated collaborators in",
    }
    if kind in descriptions:
        return f"{descriptions[kind]} {repository}"


def main():
    events = sorted(json.load(sys.stdin), key=lambda event: event["created_at"], reverse=True)
    rows = []
    for event in events:
        description = describe(event)
        if description:
            event_time = datetime.fromisoformat(event["created_at"].replace("Z", "+00:00"))
            local = event_time.astimezone(ZoneInfo("Asia/Shanghai"))
            rows.append(f"{len(rows) + 1}. `{local:%Y-%m-%d %H:%M}` · {description}")
        if len(rows) == 5:
            break
    if not rows:
        return

    readme = Path("README.md")
    start, end = "<!--RECENT_ACTIVITY:start-->", "<!--RECENT_ACTIVITY:end-->"
    original = readme.read_text()
    if original.count(start) != 1 or original.count(end) != 1 or original.index(end) < original.index(start):
        raise ValueError("Expected one recent activity section in README.md")
    before, rest = original.split(start)
    _, after = rest.split(end)
    block = "\n\nBeijing time (UTC+8)\n\n" + "\n".join(rows) + "\n"
    readme.write_text(before + start + block + end + after)


if __name__ == "__main__":
    main()
