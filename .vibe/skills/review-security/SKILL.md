---
name: review-security
description: Run an independent Mistral Large 4 security and data-protection review.
user-invocable: true
argument-hint: '[paths]'
---

> Originally an OpenCode slash command, ported to a Vibe skill. Agent pinning (`agent: engineer`)
> and the OpenCode permission system do not carry over; this runs as the current
> session's agent under Vibe's approval prompts. `$ARGUMENTS` below means any text
> the user typed after the command name in their invoking message.
>
> The reviewer subagents (`review-glm`, `review-deepseek`,
> `security-reviewer-mistral-large-4`) are NOT imported into this Vibe setup. If
> they are unavailable, state that the independent review did not run; never
> simulate one.

Load `.vibe/rules/data-access.md` and `.vibe/rules/data-protection.md`. Review the current Git diff and these paths: $ARGUMENTS

Launch only `security-reviewer-mistral-large-4` with the exact source revision and scope. Report security and privacy findings without editing source or running pipelines. State any runtime verification that remains blocked.
