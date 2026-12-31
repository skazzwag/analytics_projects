---
name: review
description: Run independent GLM and DeepSeek reviews, adding security review for sensitive changes.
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

Review the current Git diff and these additional paths when supplied: $ARGUMENTS

Record the exact source revision and scope. Launch `review-glm` and `review-deepseek` in parallel with identical briefs. Add `security-reviewer-mistral-large-4` when the change touches credentials, personal data, access, exports, deployment, CI, dependencies, hooks or the dbt runner. Do not share findings between reviewers. Synthesize Required fixes and Suggestions without editing source, and state whether the final revision was reviewed.
