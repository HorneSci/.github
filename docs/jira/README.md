# How HorneSci uses Jira

HorneSci keeps one Jira project, **KAN (Technical Team)**, at hornesci.atlassian.net.
This page says how the team and AI agents use it, so a ticket means the same thing to everyone.

## The roadmap is the epics

Each epic is one piece of work the company is driving toward. Every task sits under an epic.

| Epic | What it covers | Horizon |
|---|---|---|
| KAN-64 | Sentinel | now |
| KAN-65 | hst-service performance and hardening | now |
| KAN-66 | Customer pilots | now |
| KAN-67 | SOC 2 readiness | next |
| KAN-68 | Enterprise delivery through Bruce Hart | next |
| KAN-69 | hst-range | now |
| KAN-70 | hst-telemetry | next |
| KAN-71 | AMD EPYC eval kit and compute | now |
| KAN-72 | NSF QuantumX | now |
| KAN-73 | Advantech WEDA | next |
| KAN-75 | Engineering operations: CI, review flow, access and dev machines | now |
| KAN-76 | DeltaRouting: benchmarks on new hardware | next |

Epics carry the labels `roadmap` and `horizon-now`, `horizon-next` or `horizon-later`.
The board's Timeline view shows them as the roadmap. Each epic should have one owner.

## Labels

| Label | Meaning |
|---|---|
| `roadmap` | An epic on the roadmap |
| `horizon-now` / `horizon-next` / `horizon-later` | When the epic matters |
| `repo-<name>` | The GitHub repo the work lives in, for example `repo-hst-sentinel` |
| `agent:intake` | A one-line ask from a lead, waiting for an agent to scope it |
| `agent:proposed` | An agent posted a scoped version as a comment; a person needs to confirm it |
| `agent-ready` | Scoped and confirmed. Any agent or person may pick it up |
| `agent:claimed` | An agent is working it |
| `autonomy-research` / `autonomy-draft-pr` / `autonomy-pr` | How far an agent may go on its own (see AGENTS.md) |
| `duet` | Eric is working it in Claude Duet; the ticket mirrors that task |

## Writing a ticket

Two ways, both fine:

1. **A full ticket.** Copy KAN-74 (the template). Fill in Intent, Done when, Context, Limits and Autonomy.
   Add `agent-ready` if an agent can take it.
2. **A one-line ask.** Write the title and a sentence about what you want, add `agent:intake`, and stop.
   The intake script reads it, writes a scoped version as a comment, and swaps the label to `agent:proposed`.
   Read the comment, fix what is wrong, paste it into the description, and swap the label to `agent-ready`.
   Nothing gets worked until a person has done that.

See `ticket-template.md` for the template and `intake-prompt.md` for what the intake script asks.

## Statuses

To Do, In Progress, Waitlisted, In Review, Done.
"In Progress" means someone touched it this week. If it has sat for two weeks, move it back to To Do or Waitlisted.

## Slack

See `slack-sync.md`. In short: one hourly digest in #engineering-feed with roadmap-level changes only.

## GitHub issues

See `github-sync.md`. In short: every open GitHub issue in the org gets a KAN ticket labeled `github` and
`agent:intake`, and the ticket moves to Done when the issue closes. Label an issue `no-jira` to leave it out.

## Cancelled work

KAN has no Cancelled status. To cancel a ticket, move it to Done, add the label `cancelled`, and comment why.
Search `labels = cancelled` to see what was dropped.
