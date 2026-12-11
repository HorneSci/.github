# GitHub issues and Jira

Anyone can open a GitHub issue on a HorneSci repo. Until now those issues only reached Jira when someone copied
them by hand, so some were never picked up. The sync below makes sure each one gets a KAN ticket.

## What it does

`.github/scripts/github_issues_to_jira.py` runs over every active repo in the org:

- An open issue with no KAN ticket gets one: `[repo] title`, a link back, the first part of the issue text,
  and the labels `github`, `repo-<name>`, `gh-<repo>-<number>` and `agent:intake`.
  The `agent:intake` label means the intake step proposes a scope, the same as a one-line ask from a lead.
- When the GitHub issue closes, the KAN ticket moves to Done with a comment saying how it closed.
- The GitHub issue stays the source. Nobody needs to edit the Jira copy by hand.

It leaves alone:

- issues that started in Jira (the hst-scoreboard mirror marks them with `<!-- hornesci-jira-mirror: KEY -->`),
- issues labeled `no-jira`,
- pull requests and archived repos.

It never reopens a ticket, and never changes a ticket's description, assignee or priority after creating it.

## Turning it on

1. Add the repo secret `ORG_ISSUES_TOKEN`: a fine-grained GitHub token with read access to issues on the
   org's repos. The workflow's own token only sees this repo. Add write access to issues only if you also want
   the Jira link commented back on each issue (set `GH_COMMENT=1`).
2. `JIRA_EMAIL` and `JIRA_API_TOKEN` are the same secrets the digest and intake use.
3. Optionally set the repo variable `GH_REPOS` to a comma-separated list to start with a few repos.
4. Run `github-issues-sync` by hand with `dry_run` true and read the list it prints.
5. Run it once with `dry_run` false, then uncomment the hourly schedule.

## Atlassian's GitHub for Jira app (optional)

Atlassian's own app links branches, commits and pull requests to a ticket when they mention its key
(for example `KAN-61` in a branch name). It does not create tickets from issues, so it complements this sync.
Installing it needs a GitHub org owner and a Jira admin.
