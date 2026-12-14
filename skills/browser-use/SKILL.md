---
name: browser-use
description: >
  Command line browser automation in its own Chrome window, with named parallel sessions
  and a manual-login handoff. Use when `browse` is not paired with the Chrome profile you
  need, or the job wants a separate, isolated browser. For the owner's signed-in Chrome,
  use `browse` first.
---

# browser-use: isolated browser sessions from the command line

**Docs:** <https://docs.browser-use.com/open-source/browser-use-cli> · **Repo:** <https://github.com/browser-use/browser-use>

**Read this first.** `--profile` opens a temporary **copy** of a Chrome profile, not the
profile itself. As of late 2026 that copy often opens logged out, and anything you log in to
inside it is gone when the session closes. Do not promise the owner their existing logins.

| Task | Tool |
|------|------|
| Web research, reading pages, scraping (logged out) | **agent-browser** (fast headless) |
| Anything in the owner's signed-in Chrome | **browse** (`../browse/`) |
| `browse` not paired, or you want an isolated window | **browser-use** (this), with a manual login if needed |

## Install (once)

```bash
python3 -m venv ~/.browser-use-env && ~/.browser-use-env/bin/pip install browser-use
BU=~/.browser-use-env/bin/browser-use   # handy alias
```

## Core usage

```bash
BU=~/.browser-use-env/bin/browser-use
$BU --session mybot --profile "Default" open "https://example.com/home"
$BU --session mybot --profile "Default" get title         # read state
$BU --session mybot --profile "Default" screenshot /tmp/x.png
$BU --session mybot --profile "Default" close             # ALWAYS close when done
```

- `--profile "<name>"` picks which Chrome profile to copy. Run
  Chrome → `chrome://version` (Profile Path) to find profile names; "Default" = Person 1.
- `--session "<name>"` isolates concurrent runs (see next section — this is the big one).

## Session isolation — run many without colliding (hard rule)

**Every command should pass a `--session <name>`.** Without it, it uses the `default`
session, which collides with *any* other browser-use user (another bot, your own browsing,
a scheduled job). A named session gets its **own daemon process, its own Unix socket
(`~/.browser-use/<name>.sock`), its own Chrome temp-profile copy, and its own CDP port** —
so two named sessions run in complete parallel with zero interference.

Naming convention that keeps an always-on bot + its scheduled jobs from trampling each other:
- **Live/interactive** runs → the bot's base name, e.g. `--session mybot`.
- **Each scheduled job gets its OWN suffixed name**, never the base name:
  - morning job → `--session mybot-am`
  - evening job → `--session mybot-pm`

  Two scheduled jobs sharing one session name would share the same daemon/socket/Chrome
  temp profile and corrupt each other's state mid-run. One session name = one concurrent
  user. (Enforce this from the launchd prompt; don't override it inside the job.)
- **One-off / per-action runs → a UNIQUE session id.** For fresh-session-per-action loops, or
  any case where you can't guarantee a fixed name is free (parallel sub-tasks, a job that
  may overlap its previous run), append a unique suffix so collisions are impossible:
  ```bash
  $BU --session "mybot-$$" ...              # $$ = the shell PID (PID-unique)
  $BU --session "mybot-$(date +%s)" ...     # or a timestamp
  ```
  This is the "PID-unique session" pattern — it guarantees each run gets its own
  daemon/Chrome and never trips over a stale or concurrent session of the same bot.
  **Always `close` a unique-id session when done** so they don't accumulate (`$BU sessions`
  to audit, `close --all` to sweep).

## Detecting a logged-out / expired session

After `open`, check the title:
```bash
$BU --session mybot --profile "Default" get title
# title contains "Log in" / "Sign in"  → not logged in (common with a copied profile)
```
If logged out, switch to `browse`. Without it, use `$BU handoff` so the user logs in
manually in the visible window, then carry on in the same session. Never try to brute-force credentials.

## ⚠️ Bot-detection hygiene (hard rule for detection-sensitive sites)

Some sites fingerprint automation. When acting on one that does:
- **Type, don't paste.** Use real keystroke typing with a small delay (`type`, `delay 10–20ms`); never paste via clipboard or `execCommand('insertText')` into user-facing fields.
- **Real clicks.** Prefer real pixel-coordinate mouse clicks over programmatic `.click()` where possible; use JS `dispatchEvent` only when an overlay blocks native clicks.
- **Human pacing.** 2–5s pauses between major steps. Robotic speed = detection. Vary the durations slightly — don't hardcode `sleep(3)` everywhere.
- **Fresh session per action.** Don't reuse one browser session across many actions in a tight loop — looks robotic.
- **Don't flood.** Cap actions per site per day; leave real gaps between them.

(These keep automation from being flagged or blocked on sites that fingerprint it.)

## Gotchas
- **Always `close`** when done — a left-open daemon blocks the next run / wrong profile.
  `$BU sessions` lists active ones; `$BU --session <name> close` (or `close --all`) cleans up.
- **Click by index, not `eval`.** React ignores synthetic JS click events — get the element
  index from `$BU --session <s> state` and `click <index>` (or click pixel `x y`).
- **React controlled inputs** (e.g. search fields) ignore plain `fill`/`type` — set the
  value via the React native setter + dispatch an `input` event (see the agent-browser skill
  for the exact eval snippet).
- **Verify which account is loaded before any destructive action.** If multiple profiles
  exist, confirm the logged-in identity first (check the page) — acting as the wrong
  profile is a real incident class.
- **Keep Chrome alive across the wrapper.** If a long action outlives the launching process,
  kill only the browser-use wrapper PID, not Chrome — Chrome is held open via CDP and dies
  if you kill it directly.
- **Set a sane viewport** on open if buttons hide (`--window-size=1440,900`); some profiles
  start very narrow and hide controls below ~1000px.
- **Bot walls need `--headed`.** Turnstile-protected dashboards loop forever on "Performing
  security verification" in the default headless mode and the tab ends at `about:blank`.
  `--headed` clears it and the page loads normally. Confirmed 2026-08-17 on Cloudflare's own
  dashboard, which had been written off as un-automatable.
- **`open` can navigate a DIFFERENT tab from the one `screenshot`/`click` act on.** The most
  confusing failure in this tool: the screenshot shows exactly the page you wanted while every
  click lands on another tab, so nothing responds and the DOM reads empty. Confirm the active
  tab with `state` or `switch <n>` BEFORE trusting a screenshot or clicking.
- **A framed app makes `eval` look like a broken page.** Apps rendered in an iframe return an
  empty DOM to `eval` against the top document — zero rows, zero buttons, as if nothing loaded.
  That is not evidence the page failed. `state` + `click <index>` reaches into frames and
  shadow DOM; `eval` does not. This is the concrete reason for the click-by-index rule above.
- **Some flows** (large uploads, certain media widgets) are blocked headless — may need a manual/visible step.
- The profile is copied at open time. Closing the session throws the copy away, logins included.
