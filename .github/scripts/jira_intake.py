#!/usr/bin/env python3
"""Turn one-line Jira asks into proposed, agent-ready scopes.

Finds KAN tickets labeled agent:intake, asks Claude to scope each one using the
HorneSci ticket template, posts the proposal as a comment, and swaps the label
to agent:proposed. It never edits a description, status or assignee: a person
reads the proposal, fixes it, and sets agent-ready.

Dry run is the default: it prints the proposals and changes nothing.

Env (plus the JIRA_* variables in jira_common.py):
  ANTHROPIC_API_KEY  API key for the Claude API
  INTAKE_MODEL       Claude model ID to use (required; set it as a repo variable)
  INTAKE_LIMIT       most tickets per run, default 10
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jira_common import PROJECT, adf_doc, adf_text, browse, jira, search  # noqa: E402

LIMIT = int(os.environ.get("INTAKE_LIMIT", "10"))

SCHEMA = {
    "type": "object",
    "properties": {
        "intent": {"type": "string"},
        "done_when": {"type": "array", "items": {"type": "string"}},
        "context": {"type": "array", "items": {"type": "string"}},
        "limits": {"type": "array", "items": {"type": "string"}},
        "autonomy": {"type": "string", "enum": ["research", "draft-pr", "pr"]},
        "questions": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["intent", "done_when", "context", "limits", "autonomy", "questions"],
    "additionalProperties": False,
}

SYSTEM = """You scope engineering tickets for HorneSci, a small software company.
A lead wrote a short ask. Turn it into a ticket an engineer or an AI coding agent can pick up.

Rules:
- Use only what the ticket, its labels and its parent epic say. Do not invent file paths, people, numbers or links.
  Put anything you would need to know in questions.
- intent: one or two plain sentences on what should be true when done and why.
- done_when: checks a reviewer can run or read.
- context: repo names from repo-<name> labels, the epic, and anything the ask mentions.
- limits: what the work must not touch. Always include "A person merges; the agent does not."
- autonomy: the lowest level that gets the work done. Anything touching customers, money, credentials,
  security settings or production is research.
- Keep each line short. Write plainly."""


def candidates():
    jql = (f'project = {PROJECT} AND labels = "agent:intake" AND labels != "agent:proposed" '
           f'AND statusCategory != Done ORDER BY created ASC')
    return search(jql, ["summary", "description", "labels", "parent", "reporter"], limit=LIMIT)


def ticket_text(issue):
    f = issue["fields"]
    parent = f.get("parent") or {}
    parent_line = ""
    if parent:
        parent_line = f"Epic: {parent.get('key')} {parent.get('fields', {}).get('summary', '')}\n"
    return (f"Ticket: {issue['key']}\nTitle: {f.get('summary', '')}\n{parent_line}"
            f"Labels: {', '.join(f.get('labels') or [])}\n\nDescription:\n{adf_text(f.get('description')).strip()}")


def propose(client, model, issue):
    resp = client.messages.create(
        model=model,
        max_tokens=4000,
        system=SYSTEM,
        messages=[{"role": "user", "content": ticket_text(issue)}],
        output_config={"format": {"type": "json_schema", "schema": SCHEMA}},
    )
    if resp.stop_reason == "refusal":
        print(f"{issue['key']}: the model declined; leaving the ticket as it is", file=sys.stderr)
        return None
    if resp.stop_reason == "max_tokens":
        print(f"{issue['key']}: response was cut off; leaving the ticket as it is", file=sys.stderr)
        return None
    text = "".join(b.text for b in resp.content if b.type == "text")
    return json.loads(text)


def comment_lines(p):
    lines = ["Proposed scope (from the intake script, needs a person to confirm)",
             "Fix anything wrong, paste it into the description, then swap the label agent:proposed for agent-ready.",
             "## Intent", p["intent"], "## Done when"]
    lines += [f"- {x}" for x in p["done_when"]]
    lines += ["## Context"] + [f"- {x}" for x in p["context"]]
    lines += ["## Limits"] + [f"- {x}" for x in p["limits"]]
    lines += ["## Autonomy", p["autonomy"]]
    if p["questions"]:
        lines += ["## Questions for the requester"] + [f"- {x}" for x in p["questions"]]
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="post comments and swap labels (default: dry run)")
    args = ap.parse_args()

    model = os.environ.get("INTAKE_MODEL")
    if not model:
        raise SystemExit("Set INTAKE_MODEL to the Claude model ID to use")
    import anthropic  # imported here so --help works without the SDK

    client = anthropic.Anthropic()
    issues = candidates()
    print(f"{len(issues)} ticket(s) waiting for intake")
    for issue in issues:
        p = propose(client, model, issue)
        if p is None:
            continue
        lines = comment_lines(p)
        print(f"\n=== {issue['key']} {browse(issue['key'])}\n" + "\n".join(lines))
        if not args.apply:
            continue
        jira("POST", f"/rest/api/3/issue/{issue['key']}/comment", {"body": adf_doc(lines)})
        jira("PUT", f"/rest/api/3/issue/{issue['key']}", {"update": {"labels": [
            {"remove": "agent:intake"}, {"add": "agent:proposed"},
            {"add": f"autonomy-{p['autonomy']}"}]}})
        print(f"{issue['key']}: comment posted, label set to agent:proposed")


if __name__ == "__main__":
    main()
