---
name: guide-review
description: Review Git Guide contracts, facts, security and CI handoff independently.
user-invocable: true
argument-hint: '<guide or path>'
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

Load `motherduck-guides`. Review $ARGUMENTS and the current diff. Launch `review-glm` and `review-deepseek` with identical briefs; add `security-reviewer-mistral-large-4` for access, sharing or personal-data changes. Check facts, share references, UUID preservation, topic/access and deployment timing. Request existing Guide validation only after inspecting it. Findings only; no source edits, publishing or deletion.
