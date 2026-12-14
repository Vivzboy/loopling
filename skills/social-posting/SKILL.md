---
name: social-posting
description: >
  Use BEFORE publishing anything to a social account (X, Instagram, TikTok, LinkedIn or
  similar) through a browser.
---

# Posting with a browser

## Traps first

1. **The owner approves each post**, with the exact text and media. A yes for one post is
   not a yes for the next one.
2. **Check which account is logged in** before you type anything. Wrong account is the
   expensive mistake.
3. **Look before you post.** Open the profile and check the same thing is not there already.
4. **Never retry a post you cannot confirm.** A timeout often means it went through. Check
   the profile. If you still cannot tell, ask the owner. A retry makes a duplicate.
5. **One fresh tab or browser per post**, closed afterwards.
6. **Do not flood.** A few posts a day, well apart, with uneven pauses between steps. Type
   the text, do not paste it.
7. **Automation can break a platform's rules** and get an account limited. Say so to the
   owner before the first automated post.

## Flow

1. Draft. Run the text through `no-ai-slop`. Get the owner's approval.
2. Open with `browse` (the owner's signed-in Chrome). Use `browser-use` where browse is not
   paired.
3. Confirm the account, check for a duplicate, post.
4. Open the live post, take a screenshot, record the URL, date and status in a queue file.
5. Report to the owner with the screenshot.

Some uploads, often video, fail in headless mode and need a visible window or a manual step.
When a button seems missing, take a screenshot before deciding it does not exist.

When a new failure appears, add it to the traps above.
