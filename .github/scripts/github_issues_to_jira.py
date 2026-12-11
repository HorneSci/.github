#!/usr/bin/env python3
"""Keep GitHub issues across the HorneSci org tracked in Jira.

For every open issue (not pull requests) in the org's active repos:
  - if no KAN ticket tracks it yet, create one labeled github, repo-<name>,
    gh-<repo>-<number> and agent:intake, so the intake step scopes it and the
    hourly digest shows it;
  - if its GitHub issue was closed, move the KAN ticket to Done with a comment.

It skips issues that already started life in Jira (the Jira-to-GitHub mirror
marker `<!-- hornesci-jira-mirror: KEY -->`), issues labeled no-jira, and
archived repos. It never edits a ticket's description, assignee or priority
after creation, and never reopens anything.

Dry run is the default: it prints what it would do and changes nothing.

Env (plus the JIRA_* variables in jira_common.py):
  GH_TOKEN          token that can read issues on the org's repos
                    (the workflow's own GITHUB_TOKEN only sees this repo)
  GH_ORG            default HorneSci
  GH_REPOS          optional comma-separated repo names; default is every
                    non-archived repo in the org
  SYNC_DAYS         only look at issues updated in the last N days, default 14
  SYNC_LIMIT        most tickets created per run, default 25
  GH_COMMENT        set to 1 to comment the Jira link back on the GitHub issue
                    (needs a token that can write issues)
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jira_common import PROJECT, adf_doc, browse, jira, search  # noqa: E402

ORG = os.environ.get("GH_ORG", "HorneSci")
DAYS = int(os.environ.get("SYNC_DAYS", "14"))
LIMIT = int(os.environ.get("SYNC_LIMIT", "25"))
MIRROR = re.compile(r"<!--\s*hornesci-jira-mirror:\s*([A-Z]+-\d+)\s*-->")
BODY_CHARS = 1500


def gh(path, params=None, method="GET", body=None):
    token = os.environ.get("GH_TOKEN")
    if not token:
        raise SystemExit("GH_TOKEN must be set")
    url = "https://api.github.com" + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "hornesci-jira-scripts",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read()
        return json.loads(raw) if raw else None


def gh_pages(path, params):
    page = 1
    while True:
        batch = gh(path, dict(params, per_page=100, page=page))
        if not batch:
            return
        yield from batch
        if len(batch) < 100:
            return
        page += 1


def repos():
    names = [r.strip() for r in os.environ.get("GH_REPOS", "").split(",") if r.strip()]
    if names:
        return names
    return [r["name"] for r in gh_pages(f"/orgs/{ORG}/repos", {"type": "all"})
            if not r.get("archived") and not r.get("disabled")]


def slug(name):
    return re.sub(r"[^a-z0-9-]+", "-", name.lower()).strip("-")


def track_label(repo, number):
    return f"gh-{slug(repo)}-{number}"


def find_ticket(repo, number):
    hits = search(f'project = {PROJECT} AND labels = "{track_label(repo, number)}"',
                  ["status", "summary"], limit=2)
    return hits[0] if hits else None


def create_ticket(repo, issue, apply):
    body = (issue.get("body") or "").strip()
    if len(body) > BODY_CHARS:
        body = body[:BODY_CHARS] + " ..."
    lines = [
        f"From GitHub: {issue['html_url']}",
        f"Opened by {issue['user']['login']} on {issue['created_at'][:10]}.",
        "",
        "## What the issue says",
        *(body.splitlines() or ["(no description)"]),
        "",
        "## How this ticket is kept",
        "- The GitHub issue is the source. Discuss and edit there.",
        "- This ticket moves to Done when the GitHub issue closes.",
        "- agent:intake asks the intake step to propose a scope; a person confirms it.",
    ]
    labels = ["github", f"repo-{slug(repo)}", track_label(repo, issue["number"]), "agent:intake"]
    fields = {
        "project": {"key": PROJECT},
        "issuetype": {"name": "Task"},
        "summary": f"[{repo}] {issue['title']}"[:250],
        "description": adf_doc(lines),
        "labels": labels,
    }
    if not apply:
        print(f"  would create: {fields['summary']}  labels={labels}")
        return None
    made = jira("POST", "/rest/api/3/issue", {"fields": fields})
    key = made["key"]
    print(f"  created {key}: {fields['summary']}")
    if os.environ.get("GH_COMMENT") == "1":
        gh(f"/repos/{ORG}/{repo}/issues/{issue['number']}/comments", method="POST",
           body={"body": f"Tracked in Jira as {key}: {browse(key)}"})
    return key


def close_ticket(ticket, issue, apply):
    key = ticket["key"]
    if ticket["fields"]["status"]["statusCategory"]["key"] == "done":
        return
    reason = issue.get("state_reason") or "closed"
    if not apply:
        print(f"  would move {key} to Done (GitHub issue {reason})")
        return
    moves = jira("GET", f"/rest/api/3/issue/{key}/transitions")["transitions"]
    done = next((t for t in moves if t["to"]["statusCategory"]["key"] == "done"), None)
    if not done:
        print(f"  {key}: no transition to Done, left as is")
        return
    jira("POST", f"/rest/api/3/issue/{key}/transitions", {"transition": {"id": done["id"]}})
    jira("POST", f"/rest/api/3/issue/{key}/comment", {"body": adf_doc([
        f"The GitHub issue was closed ({reason}) on {(issue.get('closed_at') or '')[:10]}: {issue['html_url']}"])})
    print(f"  moved {key} to Done")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apply", action="store_true", help="create and close tickets (default is a dry run)")
    args = ap.parse_args()

    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    created = 0
    for repo in repos():
        try:
            issues = list(gh_pages(f"/repos/{ORG}/{repo}/issues",
                                   {"state": "all", "since": since, "sort": "updated"}))
        except urllib.error.HTTPError as e:
            print(f"{repo}: skipped ({e.code})")
            continue
        issues = [i for i in issues if "pull_request" not in i]
        if not issues:
            continue
        print(f"{repo}: {len(issues)} issue(s) updated since {since[:10]}")
        for issue in issues:
            names = {lb["name"] for lb in issue.get("labels", [])}
            if "no-jira" in names or MIRROR.search(issue.get("body") or ""):
                continue
            ticket = find_ticket(repo, issue["number"])
            if issue["state"] == "closed":
                if ticket:
                    close_ticket(ticket, issue, args.apply)
                continue
            if ticket or created >= LIMIT:
                continue
            create_ticket(repo, issue, args.apply)
            created += 1
    if created >= LIMIT:
        print(f"Stopped creating at SYNC_LIMIT={LIMIT}; the next run picks up the rest.")


if __name__ == "__main__":
    main()
