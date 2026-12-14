#!/bin/bash
# disk-guard: keep the Mac's Data volume from filling up, without needing an agent.
# A full disk stops Claude Code from running any command, so launchd runs this instead.
#
# It deletes only things that are rebuilt or downloaded again on demand, plus its own
# ballast file. Read the list in SKILL.md before you install it.
#
#   DRY_RUN=1 bash disk-guard.sh     # show what would be deleted, delete nothing
#
# Tiers by free space: under WARN_GB it messages you once a day, under LOW_GB it cleans,
# under CRIT_GB (or when ~/.disk-guard-now exists) it releases the ballast and cleans more.

WARN_GB=${WARN_GB:-15}
LOW_GB=${LOW_GB:-5}
CRIT_GB=${CRIT_GB:-2}
DRY_RUN=${DRY_RUN:-0}
KIT="$(cd "$(dirname "$0")/../.." && pwd)"
BALLAST="$HOME/.disk-guard-ballast"
TRIGGER="$HOME/.disk-guard-now"
LOG="$HOME/Library/Logs/disk-guard.log"
mkdir -p "$HOME/Library/Logs"

free_gb() { df -g /System/Volumes/Data | awk 'NR==2{print $4}'; }
log() { echo "$(date '+%F %T') $*" >> "$LOG"; [ "$DRY_RUN" = 1 ] && echo "$*"; return 0; }
remove() {
  if [ "$DRY_RUN" = 1 ]; then printf 'would delete: %s\n' "$@"; else rm -rf "$@" 2>/dev/null; fi
}
# Slack notify.py if you set it up, else the Telegram sender, else a Mac notification.
tell() {
  [ "$DRY_RUN" = 1 ] && { echo "would send: $1"; return 0; }
  if [ -f "$KIT/channels/slack/notify.config.json" ]; then
    python3 "$KIT/channels/slack/notify.py" --session "disk guard" "$1" >/dev/null 2>&1 && return 0
  fi
  if [ -n "$LOOPLING_BOT_TOKEN" ]; then
    python3 "$KIT/voice/tg_send.py" "$1" >/dev/null 2>&1 && return 0
  fi
  osascript -e "display notification \"$1\" with title \"disk guard\"" >/dev/null 2>&1
}
# True when the file is missing or older than $2 minutes.
stale() { [ ! -e "$1" ] || [ -n "$(find "$1" -mmin +"$2" 2>/dev/null)" ]; }

# A spare file that can be thrown away in an emergency. Deleting needs no free space, so
# `rm -f ~/.disk-guard-ballast` works from Terminal even at 0 bytes. 2GB beats one swap file.
top_up_ballast() {
  local f have=0 want=0
  f=$(free_gb)
  if [ "$f" -ge 10 ]; then want=2048; elif [ "$f" -ge 4 ]; then want=300; fi
  [ -e "$BALLAST" ] && have=$(( $(stat -f %z "$BALLAST") / 1048576 ))
  [ "$want" -gt "$have" ] || return 0
  [ "$DRY_RUN" = 1 ] && { echo "would create ${want}MB ballast"; return 0; }
  rm -f "$BALLAST"
  dd if=/dev/zero of="$BALLAST" bs=1m count="$want" 2>/dev/null && log "ballast ${want}MB"
}

warn_if_low() {
  local f stamp="$HOME/.disk-guard-last-warn"
  f=$(free_gb)
  if [ "$f" -lt "$WARN_GB" ] && stale "$stamp" 1440; then
    [ "$DRY_RUN" = 1 ] || touch "$stamp"
    tell "Disk getting low: ${f}GB free (warning line ${WARN_GB}GB)."
  fi
}

# browser-use leaves a temp Chrome profile behind after every run. Keep the ones a running
# Chrome uses. Compare folder names, because the same path can show as /var or /private/var.
prune_browser_profiles() {
  local held d
  held=$(ps -axo command= | grep -oE "browser-use-user-data-dir-[A-Za-z0-9_]+" | sort -u)
  for d in $(find /private/var/folders -maxdepth 4 -type d -name "browser-use-user-data-dir-*" -mmin +2 2>/dev/null); do
    echo "$held" | grep -qx "$(basename "$d")" || remove "$d"
  done
}

# Chrome leaves a code-signing clone per launch. Ones older than an hour are safe to drop.
prune_chrome_clones() {
  local c d
  for c in /private/var/folders/*/*/X/com.google.Chrome.code_sign_clone; do
    [ -d "$c" ] || continue
    for d in $(find "$c" -mindepth 1 -maxdepth 1 -mmin +60 2>/dev/null); do remove "$d"; done
  done
}

clean_caches() {
  local d used
  prune_browser_profiles
  prune_chrome_clones
  # Chrome crash blobs, only with Chrome closed.
  if ! pgrep -x 'Google Chrome' >/dev/null; then
    for d in /private/var/folders/*/*/T/.com.google.Chrome.*; do [ -e "$d" ] && remove "$d"; done
  fi
  # npx downloads, except any that a running process (such as an MCP server) runs from.
  used=$(pgrep -fl "_npx" | grep -oE "_npx/[a-f0-9]+" | sed 's|_npx/||' | sort -u)
  for d in "$HOME"/.npm/_npx/*/; do
    [ -d "$d" ] || continue
    echo "$used" | grep -qx "$(basename "$d")" || remove "$d"
  done
  # Xcode simulator caches.
  d=/Library/Developer/CoreSimulator/Caches
  [ -d "$d" ] && remove "$d"
  # Gradle's derived files, never during a build.
  if ! pgrep -f GradleWrapperMain >/dev/null; then
    for d in "$HOME"/.gradle/caches/*/transforms "$HOME"/.gradle/daemon; do [ -d "$d" ] && remove "$d"; done
  fi
}

before=$(free_gb)
triggered=0
if [ -e "$TRIGGER" ]; then triggered=1; [ "$DRY_RUN" = 1 ] || rm -f "$TRIGGER"; fi

# Plenty of space: only the two leaks that grow fastest.
if [ "$triggered" -eq 0 ] && [ "$before" -ge "$LOW_GB" ] && [ "$DRY_RUN" != 1 ]; then
  prune_browser_profiles
  prune_chrome_clones
  warn_if_low
  top_up_ballast
  exit 0
fi

log "cleaning: ${before}GB free, triggered=$triggered"
critical=0
if [ "$triggered" -eq 1 ] || [ "$before" -lt "$CRIT_GB" ]; then critical=1; fi
[ "$critical" -eq 1 ] && [ -e "$BALLAST" ] && remove "$BALLAST"
clean_caches
# Still critical: all Gradle caches. The next Android build downloads them again.
if [ "$critical" -eq 1 ] && ! pgrep -f GradleWrapperMain >/dev/null; then
  [ -d "$HOME/.gradle/caches" ] && remove "$HOME/.gradle/caches"
fi

after=$(free_gb)
log "done: ${before}GB -> ${after}GB free"
warn_if_low
top_up_ballast
if [ "$critical" -eq 1 ] && stale "$HOME/.disk-guard-last-ping" 360; then
  [ "$DRY_RUN" = 1 ] || touch "$HOME/.disk-guard-last-ping"
  tell "Disk guard ran: ${before}GB to ${after}GB free."
fi
