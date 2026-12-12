#!/usr/bin/env python3
"""loopling: post a message (and optional files) to Slack as your agent's bot.

This is the one place every scheduled session, launchd script and report helper sends to
the owner. It is the Slack counterpart of voice/tg_send.py. It makes one-way HTTPS calls, so
it never opens a live connection and cannot take events from the live session.

    notify.py "text"                                   # default channel
    notify.py --session "Morning pass" "text"          # channel picked by the routes rules
    notify.py --channel alerts --file /abs/x.pdf "text"
    echo "long report" | notify.py --session "Weekly review"

Config (JSON, no secrets in it). Looked up in this order:
    --config PATH  |  env LOOPLING_SLACK_CONFIG  |  notify.config.json next to this script
Copy channels/slack/notify.config.json.template and fill it in. Keys:
    state_dir          folder with .env (SLACK_BOT_TOKEN=xoxb-...) and channels.json
                       (name to id map). Env SLACK_STATE_DIR overrides it.
    default_channel    channel name or id used when nothing else matches
    routes             list of [regex, channel]; first regex that matches --session wins
    fallback           optional: {"telegram_env": "/path/.env", "chat_id": "123"}; used only
                       if Slack fails. The token is read from TELEGRAM_BOT_TOKEN in that file
                       (or env LOOPLING_BOT_TOKEN), the chat id from "chat_id" (or env
                       LOOPLING_OWNER_CHAT_ID). With no fallback, a Slack failure is an error.

Long text: a line that is exactly ---8<--- splits the report into separate messages (each must
stand alone); any part over 3500 characters is split at line boundaries ("(continued)").

Exit code 0 means delivered somewhere, 2 means it was not delivered anywhere.

Importable: from notify import notify; notify("text", session="Morning pass")
"""
import argparse, json, os, re, sys, time, urllib.request, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
MAX = 3500
BREAK = "---8<---"


def load_config(path=None):
    path = path or os.environ.get("LOOPLING_SLACK_CONFIG") or os.path.join(HERE, "notify.config.json")
    try:
        with open(os.path.expanduser(path)) as f:
            cfg = json.load(f)
    except (OSError, ValueError) as e:
        raise RuntimeError("cannot read notify config %s: %s" % (path, e))
    state = os.environ.get("SLACK_STATE_DIR") or cfg.get("state_dir")
    if not state:
        raise RuntimeError("no state_dir in config and no SLACK_STATE_DIR env")
    cfg["state_dir"] = os.path.expanduser(state)
    return cfg


def read_env(path):
    out = {}
    try:
        with open(path) as f:
            for line in f:
                if "=" in line and not line.lstrip().startswith("#"):
                    k, v = line.strip().split("=", 1)
                    out[k] = v
    except OSError:
        pass
    return out


def _api(token, method, data=None, raw=None, headers=None, timeout=20):
    body = raw if raw is not None else json.dumps(data or {}).encode()
    h = {"Authorization": "Bearer " + token}
    h.update(headers or {"Content-Type": "application/json; charset=utf-8"})
    req = urllib.request.Request("https://slack.com/api/" + method, data=body, headers=h)
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def resolve_channel(cfg, session=None, channel=None):
    if channel:
        return channel
    for pattern, chan in cfg.get("routes", []):
        if session and re.search(pattern, session, re.I):
            return chan
    return cfg.get("default_channel", "general")


def channel_id(cfg, name_or_id):
    if re.fullmatch(r"[CGD][A-Z0-9]{8,}", name_or_id):
        return name_or_id
    try:
        with open(os.path.join(cfg["state_dir"], "channels.json")) as f:
            return json.load(f)[name_or_id.lstrip("#")]
    except (OSError, ValueError, KeyError):
        return name_or_id.lstrip("#")  # Slack accepts a public channel name for chat.postMessage


def split_text(text):
    parts = [p.strip("\n") for p in text.split("\n" + BREAK + "\n")] if BREAK in text else [text]
    out = []
    for part in (p for p in parts if p.strip()):
        if len(part) <= MAX:
            out.append(part)
            continue
        chunk = ""
        for line in part.split("\n"):
            cand = chunk + "\n" + line if chunk else line
            if len(cand) > MAX:
                if chunk:
                    out.append(chunk)
                chunk = "(continued)\n" + line
            else:
                chunk = cand
        if chunk:
            out.append(chunk)
    return out


def _slack(cfg, chan, text, files, thread):
    tok = read_env(os.path.join(cfg["state_dir"], ".env")).get("SLACK_BOT_TOKEN")
    if not tok:
        raise RuntimeError("no SLACK_BOT_TOKEN in %s/.env" % cfg["state_dir"])
    cid = channel_id(cfg, chan)
    for i, part in enumerate(split_text(text)):
        if i:
            time.sleep(0.5)
        r = _api(tok, "chat.postMessage", {"channel": cid, "text": part, "thread_ts": thread, "unfurl_links": False})
        if not r.get("ok"):
            raise RuntimeError("slack: " + str(r.get("error")))
    for f in files:
        _upload(tok, cid, f, thread)


def _upload(tok, cid, path, thread):
    size = os.path.getsize(path)
    r = _api(tok, "files.getUploadURLExternal",
             raw=urllib.parse.urlencode({"filename": os.path.basename(path), "length": size}).encode(),
             headers={"Content-Type": "application/x-www-form-urlencoded"})
    if not r.get("ok"):
        raise RuntimeError("slack upload: " + str(r.get("error")))
    with open(path, "rb") as fh:
        urllib.request.urlopen(urllib.request.Request(r["upload_url"], data=fh.read(), method="POST"), timeout=120)
    done = {"files": [{"id": r["file_id"], "title": os.path.basename(path)}], "channel_id": cid}
    if thread:
        done["thread_ts"] = thread
    c = _api(tok, "files.completeUploadExternal", done)
    if not c.get("ok"):
        raise RuntimeError("slack upload: " + str(c.get("error")))


def _telegram(cfg, text):
    fb = cfg.get("fallback") or {}
    tok = os.environ.get("LOOPLING_BOT_TOKEN") or read_env(os.path.expanduser(fb.get("telegram_env", ""))).get("TELEGRAM_BOT_TOKEN")
    chat = os.environ.get("LOOPLING_OWNER_CHAT_ID") or fb.get("chat_id")
    if not tok or not chat:
        raise RuntimeError("no Telegram fallback configured")
    for i, part in enumerate(split_text("[via Telegram, Slack failed]\n" + text)):
        if i:
            time.sleep(0.5)
        urllib.request.urlopen("https://api.telegram.org/bot%s/sendMessage" % tok,
                               data=urllib.parse.urlencode({"chat_id": chat, "text": part}).encode(), timeout=15)


def notify(text, session=None, channel=None, files=None, thread=None, config=None):
    """Deliver text. Returns 'slack:<channel>' or 'telegram'. Raises only if all routes fail."""
    cfg = load_config(config)
    chan = resolve_channel(cfg, session, channel)
    try:
        _slack(cfg, chan, text, files or [], thread)
        return "slack:" + chan
    except Exception as e:
        if not cfg.get("fallback") and not os.environ.get("LOOPLING_BOT_TOKEN"):
            raise
        sys.stderr.write("notify: Slack failed (%s), falling back to Telegram\n" % e)
        _telegram(cfg, text)
        return "telegram"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config")
    ap.add_argument("--channel")
    ap.add_argument("--session", default=os.environ.get("LOOPLING_SESSION"))
    ap.add_argument("--thread")
    ap.add_argument("--file", action="append", default=[])
    ap.add_argument("text", nargs="?")
    a = ap.parse_args()
    text = a.text if a.text is not None else sys.stdin.read()
    if not text.strip() and not a.file:
        sys.exit("notify: nothing to send")
    try:
        print(notify(text, a.session, a.channel, a.file, a.thread, a.config))
    except Exception as e:
        sys.stderr.write("notify: not delivered anywhere: %s\n" % e)
        sys.exit(2)


if __name__ == "__main__":
    main()
