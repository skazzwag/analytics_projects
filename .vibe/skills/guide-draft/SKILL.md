---
name: guide-draft
description: Maintain evidence-backed Git Guide content for independent review.
user-invocable: true
argument-hint: '<guide or topic>'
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

Load `motherduck-guides`. Read existing source under `transformation/guides/` and relevant published context. Draft $ARGUMENTS with evidence, correct share references and current/proposed status. Preserve UUIDs and the native metadata shape. If present, inspect and request existing Guide validation with approval; missing implementation means blocked. Do not publish or create sidecar version/review schemas. Use the Guide review workflow before reporting a complex or tracked draft as complete.
