# How I used Claude Code

Claude Code was my local coding agent on a Mac. The cloud agents handled research, lists and outreach. Claude Code handled the work that needed a real repo checkout, local MCP servers and a terminal.

```mermaid
flowchart LR
    A[Brief from me] --> B[Claude Code on Mac<br/>repo checkout + terminal]
    B --> C[BrandWell Visibility plugin<br/>AI-search visibility checks]
    B --> D[CodoSEO local MCP<br/>SEO audit tools]
    B --> E[Scripts<br/>Python / shell / Apps Script]
    C --> F[Site edits on a branch<br/>llms.txt, meta, JSON-LD]
    D --> F
    F --> G[Human review]
    G --> H[Deploy as a separate step]
```

## Setup

1. **Install.** I used the official native installer on macOS, then ran `claude` once in the repo to sign in. No package-manager wrappers.
2. **Project memory.** I kept a `CLAUDE.md` at the repo root. It holds the rules the agent must follow every session: what it may edit, what it must never touch, how to verify, and that deploys are not its job. A template is in [CLAUDE.md](CLAUDE.md).
3. **Plugins and MCP servers.**
   - **BrandWell Visibility plugin.** Checks how a brand shows up in AI answers and search. I loaded the same plugin in Cursor so both editors gave the same view.
   - **CodoSEO.** A local MCP server (a release candidate at the time) for SEO audits. Its tool list failed to load inside Claude Code, so I registered it in the Claude desktop app instead and kept Claude Code for edits. I chose to note that limit instead of hacking around it.
   - Servers are declared per project. See [.mcp.json.example](.mcp.json.example). Keys come from the shell environment, never from the file.

## What I used it for

- **Technical SEO and AEO edits on a website repo.** Added `llms.txt`, fixed titles and meta descriptions, and added JSON-LD (Organization, LocalBusiness, FAQ) so AI answer engines can read the site. Every change went on a branch, was reviewed, and was deployed separately. Claude Code never deployed.
- **Scripting.** I turned repeated browser work into scripts. The [gui-capture-to-api-script](../skills/gui-capture-to-api-script/SKILL.md) skill describes the method: capture the network calls once, then replay them with a script instead of clicking every run.
- **Lead-engine code.** Filter rules, dedupe and the gosom batch runner were written and refactored as plain Python with tests, so any agent (or person) could rerun them.
- **The free AI visibility check.** A lead magnet built with a coding agent from my spec. See [04-ai-visibility-check](../../04-ai-visibility-check/).

## Rules I gave it

- Read the repo and `CLAUDE.md` first. Smallest diff that solves the brief.
- Never commit secrets. `.env` stays local. Use the placeholder in `.env.example`.
- Run tests or a build before saying done. Show the output.
- No deploys, no force-pushes, no history rewrites.
- If a tool fails (like the MCP tool list), report it and suggest the fallback. Don't route around it.
