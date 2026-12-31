---
name: check-model
description: Check compiled model SQL and lineage using approved evidence.
user-invocable: true
argument-hint: '<model>'
---

> Originally an OpenCode slash command, ported to a Vibe skill. Agent pinning (`agent: engineer`)
> and the OpenCode permission system do not carry over; this runs as the current
> session's agent under Vibe's approval prompts. `$ARGUMENTS` below means any text
> the user typed after the command name in their invoking message.

Load `altimate-sql-analysis` for $ARGUMENTS. Use current compiled artifacts. If missing or stale, request the enabled dev runner or user/CI artifacts; do not silently execute or bypass. Do not edit source or publish Guides. Report exact target/source identity, checks, mappings and limitations. Missing native compatibility or artifacts is inconclusive.
