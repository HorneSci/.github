# Jira and Slack

## What posts, and where

One digest an hour in **#engineering-feed**, the channel #technical-team's description already points to for
automated updates. Nothing posts when nothing changed. It lists, in this order:

1. Epics that changed status (for example Sentinel moved to In Review).
2. Tickets that moved to Done, grouped by epic.
3. New one-line asks (`agent:intake`) so leads see they landed.
4. Tickets waiting for a person to confirm a proposal (`agent:proposed`).

Comments, edits, reassignments and status moves below Done are left out. Those belong in Jira.

The digest comes from `.github/scripts/jira_feed.py`, which works the same way as the engineering feed script:
one Slack incoming webhook, a dry run by default, and a time window that starts where the last successful run ended.

## Turning it on

The workflow `.github/workflows/jira-feed.yml` only runs by hand and posts nothing unless `dry_run` is false.
To turn it on:

1. Add repo secrets `JIRA_EMAIL`, `JIRA_API_TOKEN` (an Atlassian API token for a service account that can read KAN)
   and `JIRA_FEED_WEBHOOK` (an incoming webhook for #engineering-feed).
2. Run it once by hand with `dry_run` true and read the output.
3. Add the hourly schedule.

## The Jira Cloud app for Slack (optional)

Atlassian's own Slack app can also post per-ticket notifications and lets people create tickets from a Slack message.
It needs a Slack admin to install it and a Jira admin to connect it. If the team installs it, point its
notifications at a single epic or label so it does not repeat what the digest already says.
