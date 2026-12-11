# Working HorneSci Jira tickets as an agent

This is for any AI agent (Claude Code, Fleet, hornecode or another) that picks up work from Jira project KAN.

## Pick up

1. Only take tickets labeled `agent-ready`. Never take `agent:intake` or `agent:proposed`; a person has not confirmed them yet.
2. Read the whole description, the comments and the parent epic before you start.
3. Add the label `agent:claimed`, move the ticket to In Progress, and comment which agent and branch you are using.

## Work

- Stay inside the ticket's Limits and its Autonomy level (see `ticket-template.md`).
- Work in the repo named by the `repo-<name>` label. Follow that repo's own AGENTS.md.
- Put the ticket key in the branch name and PR title, for example `kan-123-fix-scorer-timeout`.
- If you hit a question the ticket does not answer, comment it on the ticket, move it to Waitlisted, remove `agent:claimed`, and stop.

## Finish

- Comment what you did, the PR link, and how each "Done when" line was checked.
- Move the ticket to In Review when a PR is open. A person moves it to Done after the merge.
- Never merge, never close another person's ticket, never change a ticket's epic, and never edit tickets you did not claim.

## One-line asks (intake)

Tickets labeled `agent:intake` are one-line asks from a lead. The intake script (`.github/scripts/jira_intake.py`) turns
each into a proposed scoped ticket as a comment and swaps the label to `agent:proposed`. It does not change the
description, the status or the assignee. A person reads the proposal, pastes what is right into the description, and
sets `agent-ready`.
