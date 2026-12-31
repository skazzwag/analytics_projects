---
name: new-model
description: Plan a dbt model change and its quality, lineage and Guide impact.
user-invocable: true
argument-hint: '<model change>'
---

> Originally an OpenCode slash command, ported to a Vibe skill. Agent pinning (`agent: plan`)
> and the OpenCode permission system do not carry over; this runs as the current
> session's agent under Vibe's approval prompts. `$ARGUMENTS` below means any text
> the user typed after the command name in their invoking message.
>
> The OpenCode primary agents (Build/Engineer/Plan/Ask) are NOT imported into this
> Vibe setup; do the work in the current session and say when independent review
> did not run.

Research $ARGUMENTS with approved read context. Define grain, layer, affected paths, dbt test cases, column-impact scope and Guide impact. Read `.vibe/rules/dbt-standards.md` and load one relevant installed Altimate `dbt-*` workflow; do not load them all. Do not implement before approval. Runtime uses only the enabled dev runner with separate approval; no raw dbt or Guide publication. Use Engineer for implementation and review coordination after approval.
