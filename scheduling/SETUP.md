# Scheduling — autonomous runs via launchd

For recurring autonomous sessions (a morning briefing, a research pass, an evening
review…) that fire even when you're not at the keyboard. macOS uses **launchd** for this.

> Interactive use (you chatting to it live) doesn't need any of this — just run the
> launcher and leave it open. Scheduling is only for *unattended* recurring runs.

## ⭐ Live vs scheduled — why a scheduled job won't steal your Telegram or Slack

A Telegram bot can hold only **one live polling (`getUpdates`) connection at a time**. A Slack app in Socket Mode **splits** events between all its live connections, so a second listener on the same app takes about half of your messages. So:

| Mode | How it runs | Telegram |
|------|-------------|----------|
| **Live** (`<AGENT_NAME>` launcher) | `claude --dangerously-load-development-channels server:telegram-<name>` | Holds the **one** two-way polling connection — full chat. |
| **Scheduled** (cron-wrapper via launchd) | `claude --strict-mcp-config -p "…"` | Loads **NO** MCP servers → opens **no** polling connection. Reports to you via a one-way HTTP push (`voice/tg_send.py` / `curl …/sendMessage`). |

For **Slack** the same rule holds. The live launcher loads `channels/slack/server.ts` with `--mcp-config`. A scheduled run uses `--strict-mcp-config` and has no `SLACK_STATE_DIR`, and the server exits with code 1 if that variable or the tokens are missing, so it can never take events from the live session. The scheduled run reports with `python3 channels/slack/notify.py --session "<label>" "text"` (one-way HTTPS, channel picked by the `routes` rules in `notify.config.json`, optional Telegram fallback). **Never set `SLACK_STATE_DIR` in the wrapper or the plist.**

So a scheduled run **talks to you without ever touching the live connection** — it can't steal
it (no 409 conflict, your live bot never goes deaf). This is the whole reason the cron-wrapper
uses `--strict-mcp-config` + curl, not the live reply tool. The scheduled session's prompt tells
it to report with `python3 voice/tg_send.py "…"` (the plist passes it the bot token + chat id) or, on Slack, `python3 channels/slack/notify.py "…"`.

You can run the live launcher AND scheduled jobs at the same time — they coexist by design.

## 1. Install the wrapper

```bash
cp scheduling/cron-wrapper.sh.template cron-wrapper.sh
# edit cron-wrapper.sh: substitute {{AGENT_NAME}}, {{BOT_TOKEN}}, {{OWNER_CHAT_ID}}, {{USER}}
chmod +x cron-wrapper.sh
```
The wrapper runs one headless `claude -p "<prompt>"` session and **force-kills it after 40 min** (watchdog) so a hung run never blocks future jobs. It pings you if that happens (on Telegram, or on Slack through `channels/slack/notify.py` when `channels/slack/notify.config.json` exists).

## 2. Create a job

```bash
cp scheduling/launchd/com.USER.AGENT.session.plist.template \
   ~/Library/LaunchAgents/com.<USER>.<AGENT_NAME>.sessiona.plist
# edit it: substitute placeholders, set the Hour/Minute, and write the session PROMPT
launchctl load ~/Library/LaunchAgents/com.<USER>.<AGENT_NAME>.sessiona.plist
```
Each job = one `.plist`. Want a morning research pass + an evening review? Two plists, two times. The **prompt** in `ProgramArguments` tells the bot what to do that session — keep it short and point it at the soul.

`StartCalendarInterval` schedule keys:
- `Hour` + `Minute` → daily at HH:MM
- add `Weekday` (0=Sun) → specific day(s)
- add `Month` + `Day` → specific dates

## 3. Manage jobs

```bash
launchctl list | grep <AGENT_NAME>                  # is it loaded?
launchctl start com.<USER>.<AGENT_NAME>.sessiona     # run it now (test)
tail -f data/launchd.log                             # watch output
```

### Permanently disable a job (survives reboot)
macOS reloads `~/Library/LaunchAgents/` on every login, so `launchctl unload` alone does **not** stick. To kill a job for good:
```bash
launchctl disable "gui/$(id -u)/com.<USER>.<AGENT_NAME>.sessiona"
launchctl unload  ~/Library/LaunchAgents/com.<USER>.<AGENT_NAME>.sessiona.plist
```
Re-enable:
```bash
launchctl enable "gui/$(id -u)/com.<USER>.<AGENT_NAME>.sessiona"
launchctl load   ~/Library/LaunchAgents/com.<USER>.<AGENT_NAME>.sessiona.plist
```

## Gotchas
- **PATH matters.** launchd runs with a minimal env — the plist sets `PATH` so `claude`, `python3`, `ffmpeg`, `browser-use` resolve. Adjust to your install paths.
- **Browser sessions:** if scheduled runs use `browser-use`, give each job its own `--session <name>` so concurrent jobs don't trample shared Chrome state.
- **The Mac must be awake.** Scheduled jobs only fire when the machine is on (and not asleep). For 24/7, keep it plugged in with sleep disabled, or run on an always-on Mac.
