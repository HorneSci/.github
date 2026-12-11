# Agent-ready ticket template

The same text lives in Jira as KAN-74. Copy it into a new ticket's description.

```
## Intent
What should be true when this is done, and why it matters. One or two sentences.

## Done when
- A check a reviewer can run or read, for example "the repo's CI passes with the new test"
- Another check

## Context
- Repo and paths: repo-<name>, the files or folders that matter
- Links: PRs, Slack threads, docs, earlier tickets
- Who to ask: the person who knows this area

## Limits
- What not to touch, for example "no schema changes", "no new dependencies"
- Anything that needs a person, for example "talk to the area's owner before changing the scorer"

## Autonomy
One of: research | draft-pr | pr
(also set the matching label: autonomy-research, autonomy-draft-pr, autonomy-pr)

## Questions for the requester
Anything the agent could not settle. Empty when the ticket is ready.
```

## What each autonomy level allows

| Level | The agent may | The agent may not |
|---|---|---|
| research | Read code, docs and tickets; comment findings on the ticket | Push code |
| draft-pr | Push a branch and open a draft PR; comment on the ticket | Mark the PR ready, merge |
| pr | Open a ready PR and respond to review | Merge. A person always merges |
