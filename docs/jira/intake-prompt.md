# What the intake script asks the model

The intake script sends the ticket's title, description, parent epic and labels, and asks for the template sections
back as JSON: intent, done_when (list), context (list), limits (list), autonomy (research, draft-pr or pr),
questions (list).

Rules in the prompt:

- Use only what the ticket and its epic say. Do not invent file paths, people or numbers; put unknowns in questions.
- Pick the lowest autonomy level that gets the work done. Anything touching customers, money, security settings or
  production is `research`.
- Keep each line short and plain.

The script posts the result as one comment that starts "Proposed scope (from the intake script, needs a person to
confirm)", then swaps `agent:intake` for `agent:proposed`. If the model declines, the script comments nothing and
leaves the ticket as it was.
