---
name: guide-read
description: Read relevant MotherDuck Guides without changing them.
user-invocable: true
argument-hint: '<topic>'
---

> Originally an OpenCode slash command, ported to a Vibe skill. Agent pinning (`agent: ask`)
> and the OpenCode permission system do not carry over; this runs as the current
> session's agent under Vibe's approval prompts. `$ARGUMENTS` below means any text
> the user typed after the command name in their invoking message.
>
> The MotherDuck MCP server is NOT configured in this Vibe setup. If Guide or
> catalog tools are unavailable, report that limitation instead of inventing
> context.

Load `motherduck-guides` in reader mode. Discover and summarize only relevant Guides for $ARGUMENTS, including UUID/version, applicability and gaps. Do not edit, publish or perform unrelated warehouse scans. Distinguish published context from local Git drafts.
