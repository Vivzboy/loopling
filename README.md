# 🔁 loopling

**An agent-loop starter kit. Point your Claude Code agent at this repo, tell it *"become bot X"*, and it self-assembles into an always-on, Telegram- or Slack-driven autonomous agent — with a brain, a memory, voice, research + browser skills, and a schedule.**

Not a framework you have to learn. A repo your agent *reads* and *transforms itself into*.

> "Just point your agent at this and say *transform it into a [purpose] bot* — and it goes."

loopling is distilled from a family of real, in-production agents (a business brain, a content bot, a video-clipping bot) — their shared, battle-tested architecture, stripped of anyone's specific identity so you can grow your own.

It's a kit for **loop engineering** — the emerging practice of *designing the system that prompts the agent* instead of prompting it yourself, so it runs toward a goal on its own. loopling is that system, ready to wear.

---

## What you get

A bot that:
- **Lives in your terminal** — you start it with one command (e.g. `myagent`) and leave it running, always on.
- **Talks to you on Telegram or Slack** — your choice (or both while you decide). Telegram: text + voice notes in, text + voice notes + screenshots out. Slack: one channel per topic, threads, file upload, an ack reaction on every message.
- **Has a brain** — a local, compounding knowledge wiki (keyword + semantic search, no API keys) so it never re-learns the same thing twice.
- **Has a memory** — three layers that work together: quick-access facts about you (`memory/`), world knowledge (`brain/wiki/`), and a working diary (`brain/wiki/sessions/`) that logs what was discussed, built, and decided in notable sessions — so it picks up old threads without you re-explaining anything.
- **Researches + searches** — multi-source deep research (`last30days`), plus web + **image** search (DuckDuckGo free/local; Serper/Tavily/Brave/Exa APIs) and page scraping.
- **Browses** — fast headless web (`agent-browser`) + authenticated real-Chrome sessions (`browse`, with `browser-use` as the fallback).
- **Makes media** *(optional, key-gated)* — stock photos/videos (Pexels) + AI image/video generation (PiAPI), if your purpose needs it.
- **Speaks + listens** — on-device TTS (Supertonic) for voice replies, Whisper for transcribing your voice notes.
- **Posts carefully and looks after the Mac**: skills for social posting with owner approval, and a disk guard that clears regenerable caches.
- **Runs on a schedule** — launchd jobs fire it at set times (morning briefing, research passes, etc.) even when you're not there.
- **Keeps a to-do list, and improves itself** — codifies repeated work into skills, files every learning into the wiki.

You supply: **the purpose.** loopling supplies: **everything else.**

> The battle-tested behaviours — the "hard rules" (research→wiki, explain-the-tech,
> no-one-off-work, listen/note/learn) and Karpathy's 4 — come **pre-baked into the soul
> template verbatim**. The bootstrapping agent only fills in your bot's identity, purpose,
> and personality; it doesn't have to (and shouldn't) re-derive the rules.

---

## Requirements (read this first)

loopling is currently **Claude Code + macOS specific.** It assumes:
- **macOS** (uses `launchd` for scheduling, `caffeinate` to stay awake, Homebrew paths).
- **[Claude Code](https://claude.com/claude-code)** installed (`claude` on your PATH).
- **Homebrew**, **Python 3.10+**, **Node/bun** (for the Telegram plugin or the Slack channel server), **ffmpeg**.
- A **Telegram account** (you'll make a bot with @BotFather — takes 2 minutes) **or** a **Slack workspace** (you'll make a Slack app from a manifest — about 5 minutes, see `channels/slack/SETUP.md`).

Cross-platform support (Linux/systemd, etc.) is a future direction. Today: Mac.

---

## 🚀 Quickstart — the magic part

1. **Clone it** into your agent-apps folder and rename it to your bot:
   ```bash
   git clone <this-repo> ~/claude-apps/myagent && cd ~/claude-apps/myagent
   ```

2. **Open Claude Code in it and say one thing:**
   ```
   Read SETUP.md and turn this into a <purpose> bot called <name>.
   ```
   For example:
   > *"Read SETUP.md and turn this into a personal fitness-coaching bot called Coach."*

3. **Claude Code does the rest** — it interviews you briefly (purpose, name, your context, channel, schedule), then fills in the soul, wires the brain, sets up your Telegram bot or Slack app, writes your launcher + schedule, and tells you the one command to start it.

4. **Activate it and leave it on:**
   ```bash
   myagent          # starts your always-on agent in the terminal
   ```
   Message it on Telegram or Slack. It's alive.

   > **Heads up:** the launcher uses `--dangerously-skip-permissions` so the bot can operate without pausing to ask permission for every file/tool action. This is intentional for an always-on autonomous agent — it means the bot runs with the same permissions as your terminal. Review `launcher/launcher.sh.template` if you want to change this behaviour.
   >
   > To remove the last prompts too, the templates set `CLAUDE_CODE_EVEN_MORE_DANGEROUSLY_SKIP_PERMISSIONS=1` (needs Claude Code 2.1.311+); without it, bypass mode still asks before `rm` on critical paths and before shell commands it cannot fully parse, and with Remote Control those prompts go to your phone while the bot waits. Also worth adding to `~/.claude/settings.json`: `"permissions": {"defaultMode": "bypassPermissions"}` (so any plain `claude` start is in bypass too) and `"skipDangerousModePermissionPrompt": true`. Remember that file-permission allow rules must use `Edit(...)`; `Write(...)` rules match nothing.

That's it. No framework, no config language — your agent reads the kit and becomes the bot.

---

## What's inside

```
loopling/
├── README.md              ← you are here
├── SETUP.md               ← the agent-executable bootstrap (the heart of the kit)
├── soul/
│   └── CLAUDE.md.template  ← identity placeholders + the hard rules (pre-baked, verbatim)
├── brain/                  ← the compounding knowledge wiki
│   ├── wiki_index.py        ← FTS5 (keyword) + ChromaDB (semantic) indexer
│   ├── wiki_search.py       ← search it
│   ├── requirements.txt
│   └── wiki/_index.md       ← the catalog (+ category folders)
├── memory/
│   └── MEMORY.md.template   ← durable cross-session facts pattern
├── todos/
│   └── todos.py             ← a SQLite to-do CLI
├── voice/
│   ├── tts_say.py           ← on-device TTS → Telegram voice notes (Supertonic)
│   └── STT.md               ← transcribe inbound voice notes (Whisper)
├── channels/telegram/
│   ├── SETUP.md             ← BotFather → .env → MCP server wiring
│   └── .env.template
├── channels/slack/          ← the Slack alternative (or add-on)
│   ├── SETUP.md             ← Slack app from manifest → tokens → access list → launcher
│   ├── server.ts            ← channel MCP server (Socket Mode, allowlist, ack reaction)
│   ├── notify.py            ← one-way notifier for scheduled jobs (config-driven)
│   ├── test_notify.py       ← offline tests for notify.py
│   └── *.template           ← manifest, .env, access, channels, notify config, mcp config
├── launcher/
│   └── launcher.sh.template ← the `myagent` shell function for ~/.zshrc
├── scheduling/
│   ├── launchd/com.USER.AGENT.session.plist.template
│   ├── cron-wrapper.sh.template  ← watchdog'd scheduled-run wrapper
│   └── SETUP.md             ← scheduling + enable/disable jobs
├── config/
│   ├── settings.json.template       ← MCP servers + plugins + permissions
│   ├── settings.local.json.template
│   └── secrets.local.template
└── skills/                 ← bundled skills (+ install notes for the rest):
    ├── README.md             agent-browser · browser-use · web-search · boil-the-lake
    ├── agent-browser/        coding-standards · skill-creator
    ├── browser-use/
    ├── web-search/
    ├── boil-the-lake/
    ├── coding-standards/
    ├── skill-creator/
    ├── slack-agents/
    ├── telegram-multibot/
    ├── scheduled-agent/
    ├── disk-guard/
    └── social-posting/
```

---

## The architecture (how a loopling thinks)

```
        ┌────────── Telegram or Slack (you) ───────────┐
        │  text / voice in        text / voice / 📸 out  │
        └───────────────▲───────────────────┬───────────┘
                        │                   │
                 (Whisper STT)        (Supertonic TTS)
                        │                   │
   ┌────────────────────┴───────────────────▼────────────────────┐
   │                     THE LOOPLING (Claude Code)               │
   │   soul/CLAUDE.md  →  who it is + its hard rules              │
   │   brain/wiki      →  world knowledge (search before learning) │
   │   brain/wiki/sessions/ →  working diary (what we built+why) │
   │   memory/         →  quick facts about you (cross-session)   │
   │   todos/          →  what's outstanding                      │
   │   skills          →  research (last30days), browse (agent-   │
   │                      browser / browser-use), + your own      │
   └──────────────────────────────────────────────────────────────┘
                        ▲                   ▲
                 (you, live in        (launchd, on a
                  terminal: `myagent`)  schedule: cron-wrapper.sh)
```

**The loop:** at session start it reads its soul + wiki index + memory + recent session diary entries; it works; it files every learning back into the wiki, notes durable facts to memory, and writes a diary entry after notable sessions; it codifies anything repeatable into a skill. Each run leaves it smarter than the last.

---

## The Loop Engineering blocks

A self-running agent loop is commonly framed as **five building blocks plus a memory**. loopling ships the ones that make an always-on, single-purpose bot actually loop — so you don't assemble them by hand:

| Loop building block | In loopling |
|---------------------|-------------|
| **Automations** — the heartbeat: runs on a schedule, finds + triages work itself | `scheduling/` — launchd jobs + `cron-wrapper.sh` (watchdog, isolated per-run sessions) |
| **Skills** — project knowledge written down so the agent doesn't re-guess it every run | `skills/` (bundled) + `skill-creator` to author more |
| **Plugins & connectors (MCP)** — plug the agent into the tools you already use | telegram plugin or the Slack channel server (`channels/slack/`) + last30days + compound-engineering plugins; MCP servers |
| **Memory** — state that lives *outside* the conversation ("the agent forgets, the repo doesn't") | Three layers: `memory/` (quick facts about you), `brain/wiki/` (world knowledge), `brain/wiki/sessions/` (working diary — what was built + decided + why) |

> Two other blocks often listed — **worktrees** and a **sub-agent verifier** — are for *parallel code-dev* loops (many agents editing one codebase at once). loopling targets a single-purpose autonomous bot, so it leaves those out on purpose — adding them would be scope it doesn't need (you can still reach for `--worktree` and the compound-engineering reviewers if a bot ever wants them).

---

## Philosophy

- **Agent-native, not framework-native.** The setup instructions are written for an LLM to execute, not a human to wire by hand.
- **Compounding, not stateless.** A loopling that researches something files it. It never pays to learn the same fact twice.
- **Yours, not ours.** Everything specific to its creators has been stripped to placeholders. The patterns are the product.

Built with ❤️ by the team behind a small flock of these bots. Spawn your own.
