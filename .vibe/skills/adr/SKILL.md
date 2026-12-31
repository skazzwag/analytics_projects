---
name: adr
description: Write and review an architecture decision record.
user-invocable: true
argument-hint: '<topic>'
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

Write an ADR for: $ARGUMENTS

Put it under `documentation/adr/`. Design only; do not implement pipelines or dbt models. Distinguish proposed architectural lineage from computed column lineage. For complex or tracked ADRs, use the dual-review workflow before reporting completion and add security review when the decision affects access, personal data or deployment.
