# claude-barra-retomar

[Español](README.md)

A status line for **Claude Code on Windows**: it shows which folder you are in, how to get back to this conversation, whether Remote Control is on, and how much of your plan you have used.

![Sample status line with made-up data](vista-en.svg)

## What it shows

- Session name, folder, git branch and RAM.
- **Resume:** a ready-to-copy PowerShell command that brings you back to this conversation.
- **REMOTE:** whether the session has Remote Control on.
- Model, effort, version, context used, estimated cost, duration, and session and weekly limits.

## Install

You need Windows, Claude Code and [Python](https://www.python.org/downloads/) 3.8 or later (tick *Add Python to PATH* when installing).

1. At the top of this page: **Code** → **Download ZIP**, then unzip.
2. Open PowerShell in that folder and run:

```powershell
python instalar.py --lang en
```

The status line appears with your next message.

## Uninstall

```powershell
python instalar.py --uninstall
```

If you had another status line, it comes back.

## What it does and does not do

- The status line only displays information. **No internet access, no data sent, no other programs run, nothing left running.** (The installer runs `python` once, to check your version.)
- **It never turns on Remote Control nor changes your permissions.**
- To draw itself it reads: what Claude Code passes to it, RAM usage, your folder's `.git/HEAD`, and Claude Code's session records (`~/.claude/sessions`) for the REMOTE label.
- The installer only changes `statusLine` in your `settings.json`, after saving a backup.

It is two short files (`barra.py` and `instalar.py`): read them before installing.

## Limits

- The REMOTE label relies on an internal, undocumented Claude Code value that may change with any update. **"Not detected" does not guarantee it is off**: if it matters, check whether the session shows up in [claude.ai/code](https://claude.ai/code).
- Session and weekly limits are only provided on Pro or Max plans, after the first response.
- The dollar cost is Claude Code's estimate; on a subscription it is not a charge.
- Tested on Windows 11. It does not work on Mac or Linux.
- The status line shows session names and folders: check your screenshots before sharing them.

---

Personal project, not affiliated with Anthropic. [MIT](LICENSE) license.
