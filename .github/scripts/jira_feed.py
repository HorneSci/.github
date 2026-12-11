#!/usr/bin/env python3
"""Post a roadmap-level Jira digest to the team's Slack engineering feed.

Each run covers the minutes since the last successful run and posts one Slack
message with: epics that changed status, tickets moved to Done (grouped by epic),
new one-line asks (agent:intake), and tickets waiting for a person to confirm a
proposal (agent:proposed). Posts nothing when nothing changed.

Dry run is the default: it prints the message and posts nothing.

Env (plus the JIRA_* variables in jira_common.py):
  SLACK_WEBHOOK_URL  incoming webhook for the feed channel (not needed for a dry run)
  GITHUB_TOKEN, GITHUB_REPOSITORY, GITHUB_RUN_ID  set by Actions, used to find the last successful run
  FEED_WORKFLOW      default jira-feed.yml
"""
import argparse
import datetime as dt
import json
import os
import sys
import urllib.request
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jira_common import PROJECT, browse, search  # noqa: E402

FIELDS = ["summary", "status", "issuetype", "parent", "labels", "assignee"]


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def link(issue):
    return f"<{browse(issue['key'])}|{issue['key']}> {esc(issue['fields']['summary'][:90])}"


def minutes_since_last_run(default=65):
    repo, tok = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GITHUB_TOKEN")
    if not (repo and tok):
        return default
    wf = os.environ.get("FEED_WORKFLOW", "jira-feed.yml")
    req = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/actions/workflows/{wf}/runs?status=success&per_page=5",
        headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json",
                 "User-Agent": "jira-feed"})
    with urllib.request.urlopen(req, timeout=30) as r:
        runs = [x for x in json.load(r)["workflow_runs"] if str(x["id"]) != os.environ.get("GITHUB_RUN_ID")]
    if not runs:
        return default
    start = dt.datetime.fromisoformat(runs[0]["run_started_at"].replace("Z", "+00:00"))
    mins = int((dt.datetime.now(dt.timezone.utc) - start).total_seconds() // 60) + 5
    return max(10, min(mins, 7 * 24 * 60))


def build(mins):
    since = f'"-{mins}m"'
    p = f"project = {PROJECT}"
    epics = search(f"{p} AND issuetype = Epic AND status CHANGED AFTER {since}", FIELDS)
    done = search(f"{p} AND issuetype != Epic AND status CHANGED TO Done AFTER {since}", FIELDS)
    asks = search(f'{p} AND labels = "agent:intake" AND created >= {since}', FIELDS)
    proposed = search(f'{p} AND labels = "agent:proposed" AND updated >= {since}', FIELDS)

    blocks = []
    if epics:
        blocks.append("*Roadmap*\n" + "\n".join(
            f"• {link(e)} is now *{esc(e['fields']['status']['name'])}*" for e in epics))
    if done:
        by_epic = defaultdict(list)
        for i in done:
            par = i["fields"].get("parent")
            by_epic[par["fields"]["summary"] if par else "No epic"].append(i)
        lines = []
        for name, items in sorted(by_epic.items()):
            lines.append(f"_{esc(name)}_")
            lines += [f"• {link(i)}" for i in items]
        blocks.append("*Done*\n" + "\n".join(lines))
    if asks:
        blocks.append("*New asks for an agent to scope*\n" + "\n".join(f"• {link(i)}" for i in asks))
    if proposed:
        blocks.append("*Waiting for a person to confirm the proposed scope*\n" + "\n".join(
            f"• {link(i)}" for i in proposed))
    return "\n\n".join(blocks)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=int, help="window length; default is since the last successful run")
    ap.add_argument("--post", action="store_true", help="post to Slack (default: dry run)")
    args = ap.parse_args()

    mins = args.minutes or minutes_since_last_run()
    text = build(mins)
    if not text:
        print(f"Nothing changed in the last {mins} minutes; nothing to post")
        return
    print(text)
    if not args.post:
        return
    hook = os.environ.get("SLACK_WEBHOOK_URL")
    if not hook:
        raise SystemExit("SLACK_WEBHOOK_URL is not set")
    req = urllib.request.Request(hook, data=json.dumps({"text": text}).encode(),
                                 headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=30).read()
    print("Posted")


if __name__ == "__main__":
    main()
