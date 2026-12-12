# Slack channel setup

This gives your loopling its own Slack bot and an **isolated** inbox, so several looplings on
the same Mac never collide. Each loopling has its own Slack app and its own `SLACK_STATE_DIR`.
Slack is a first-class alternative to Telegram (`channels/telegram/SETUP.md`). You can run both
at the same time while you decide.

Why one Slack app per loopling: with Socket Mode, Slack **splits** events between all
connections of one app. It does not copy them to each connection. Two sessions on one app would
each see about half of your messages.

## What is in this folder

| File | Purpose |
|------|---------|
| `server.ts` | The channel server (a Claude Code channel MCP server). Needs `bun`. |
| `package.json` | Its three dependencies. Run `bun install` here once. |
| `notify.py` | One-way notifier for scheduled jobs (the Slack version of `voice/tg_send.py`). |
| `test_notify.py` | Offline tests for `notify.py`. |
| `manifest.json.template` | The Slack app manifest. |
| `.env.template`, `access.json.template`, `channels.json.template`, `notify.config.json.template`, `mcp.json.template` | Config templates. Fill them in, never commit the filled copies. |

## 1. Create the Slack app (about 5 min)

1. Open <https://api.slack.com/apps>. Click **Create New App**, then **Pick features** (From scratch). Pick your workspace.
   - Do **not** start with "Paste a manifest". Its Next button stays disabled until the workspace is linked.
   - No workspace yet? Create one at <https://slack.com/get-started>. reCAPTCHA is the human's step: do not tick it. Ask them to, then read the email code and carry on.
2. Open the app, go to **App Manifest**. Paste `manifest.json.template` (substitute `{{AGENT_DISPLAY}}`). Click **Save**.
3. **Install App** page: Install to Workspace, then Allow.
4. **OAuth and Permissions**: copy the **Bot User OAuth Token** (`xoxb-...`).
5. **Basic Information**, App-Level Tokens: Generate Token, scope `connections:write`. Copy it (`xapp-...`).

## 2. State dir and tokens

```bash
mkdir -p ~/.{{AGENT_NAME}}/channels/slack && chmod 700 ~/.{{AGENT_NAME}}/channels/slack
cp channels/slack/.env.template ~/.{{AGENT_NAME}}/channels/slack/.env && chmod 600 ~/.{{AGENT_NAME}}/channels/slack/.env
# edit .env and paste both tokens
```

If an agent does this in a browser: click the Copy button with a real mouse click, then write
the file with `pbpaste`. Never print a token. Clear the clipboard after (`printf '' | pbcopy`).

## 3. Access list

Find your Slack user id (profile, three dots, Copy member ID; it starts with `U`).

```bash
cp channels/slack/access.json.template ~/.{{AGENT_NAME}}/channels/slack/access.json
# edit it: put your member id in allowFrom
```

Only ids in `allowFrom` reach the agent. Messages from anyone else are dropped. `ackReaction`
is the emoji the server puts on every accepted message so you see it landed (`eyes`). Optional
key: `ignoreChannels` (a list of channel ids to ignore).

## 4. Channels

Create the channels the bot should use (for example `{{AGENT_NAME}}-chat` and `alerts`) and
invite yourself. The bot can do this with `conversations.create` and `conversations.invite`
(the manifest has `channels:manage`). A channel cannot be named like a bot user, so do not call
a channel exactly the bot's name; use a suffix such as `-chat`.

Write the name to id map to `~/.{{AGENT_NAME}}/channels/slack/channels.json`
(`channels.json.template`). `notify.py` reads it. Use one channel per scheduled job if you want separate histories; `skills/slack-agents/SKILL.md` has an example layout and the steps to add a job.

## 5. Install dependencies and register the server

```bash
cd channels/slack && bun install && cd ../..
cp channels/slack/mcp.json.template channels/slack/mcp.json     # substitute {{USER}} and {{AGENT_NAME}}
cp channels/slack/notify.config.json.template channels/slack/notify.config.json   # fill in
```

The server is loaded with `--mcp-config channels/slack/mcp.json` in the launcher (Step 6 of
`SETUP.md`). Do **not** register it in `~/.claude/settings.json`: a global server would load in
every Claude session, including ones that should stay quiet.

## 6. Test and start

```bash
python3 channels/slack/test_notify.py                                   # offline tests
python3 channels/slack/notify.py --channel {{AGENT_NAME}}-chat "hello from notify.py"
```

Then start the loopling with its launcher and write to `#{{AGENT_NAME}}-chat`. You should see
the eyes reaction at once, then the answer. The launcher passes
`--dangerously-load-development-channels server:slack-{{AGENT_NAME}}` (a `server:` channel is a
development channel, so the flag is required) and `--mcp-config`.

## How isolation works

```
~/.{{AGENT_NAME}}/channels/slack/
├── .env            ← this agent's two tokens (the lever for isolation)
├── access.json     ← who may talk to it
├── channels.json   ← channel name to id map (for notify.py)
├── bot.pid         ← single-consumer lock
└── inbox/          ← downloaded attachments
```

## Safe by design

- `server.ts` exits at once with code 1 when `SLACK_STATE_DIR` or the tokens are missing. A
  scheduled `claude -p` run has no state dir, so it never starts the server and cannot take
  events from the live session. (Scheduled runs also use `--strict-mcp-config`.)
- A second live copy on the same state dir exits (the `bot.pid` lock).
- The `reply` tool refuses to send files from the state dir (only `inbox/`).

## Gotchas

- **Claude Code adds "NOT from your user" to channel messages that arrive while a turn is
  running.** Slack does not add it and cannot remove it. If your allowlist is right, the message
  is yours. Tell your agent to act on safe requests and ask for a one-word "go" before risky ones.
- A channel named exactly like the bot user (for example the agent name alone) is refused (`name_taken`). Use a suffix such as `-chat`.
- Free plan: 10 apps, 1 year of message history.
- The Slack mobile app signs in with email code if you have no password.
- Full reference, with the `notify.py` examples and testing checklist: `skills/slack-agents/SKILL.md`.

## Shared channels (two agents in one channel)

If two agent bots are members of the same channel, both sessions hear every message. Avoid double answers with two optional keys in each agent's `access.json`:

- `mentionOnly`: list of channel ids where this agent answers only when it is @mentioned.
- `yieldWhenMentioned`: map of channel id to a list of other bot user ids. This agent stays quiet when one of them is @mentioned and it is not.

Example: the main agent uses `yieldWhenMentioned` and the helper agent uses `mentionOnly` for the same channel. Unmentioned messages then go to the main agent only.
