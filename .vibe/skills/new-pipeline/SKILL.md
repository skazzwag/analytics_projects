---
name: new-pipeline
description: Draft a plan for a new or changed dlt plus Dagster pipeline.
user-invocable: true
argument-hint: '<pipeline>'
---

> Originally an OpenCode slash command, ported to a Vibe skill. Agent pinning (`agent: plan`)
> and the OpenCode permission system do not carry over; this runs as the current
> session's agent under Vibe's approval prompts. `$ARGUMENTS` below means any text
> the user typed after the command name in their invoking message.
>
> The OpenCode primary agents (Build/Engineer/Plan/Ask) are NOT imported into this
> Vibe setup; do the work in the current session and say when independent review
> did not run.

Draft an execution plan for this pipeline work: $ARGUMENTS

Research `ingestion/sources/` and `ingestion/defs/`. Name the implementation steps, affected paths, data-quality checks, verification commands, security triggers and review needs. Do not implement or delegate until the plan is approved. Use Build for explicitly quick local work or Engineer for complex implementation and review coordination.
