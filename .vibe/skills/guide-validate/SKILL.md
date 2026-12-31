---
name: guide-validate
description: Validate Guide source using the repository's existing scripts.
user-invocable: true
argument-hint: '[guide]'
---

> Originally an OpenCode slash command, ported to a Vibe skill. Agent pinning (`agent: engineer`)
> and the OpenCode permission system do not carry over; this runs as the current
> session's agent under Vibe's approval prompts. `$ARGUMENTS` below means any text
> the user typed after the command name in their invoking message.

Inspect the actual guides-validate Make target and `transformation/guides/validate.sh`, then request `make guides-validate`. Missing scripts means blocked. Do not substitute a removed generic validator, require IDs for brand-new unpublished Guides, publish or delete. Record the exact command result and source revision.
