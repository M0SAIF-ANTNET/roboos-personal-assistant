# RoboOS Personal Assistant

A personal assistant that lives on your own Linux laptop. You say a wake word, speak in Arabic or English, and it answers out loud and does the thing: opens the app, searches the web, drives your browser, takes the screenshot, changes the setting, sends the Telegram message, sets the reminder.

No cloud account sits behind it. Speech recognition runs locally, the language model is a local Ollama model, and the assistant's memory is a markdown file on the disk. The only network calls are the ones you ask for.

Built for Arabic first, because that is where most assistants fall apart: it listens in Arabic, answers in Arabic, and switches to an English voice mid-sentence when the reply contains English words.

---

## What it actually does

| Area | Capability |
| --- | --- |
| Voice | Wake word, offline speech-to-text, spoken replies, per-language voices, streaming so it starts speaking before the full answer is ready |
| Desktop | Open apps, URLs and files, search, screenshots, bell, media, wallpaper, volume, brightness, Wi-Fi, Bluetooth, dark mode, text size, any settings panel |
| Browser | Drives your own logged-in Brave/Chrome through the DevTools Protocol: read text, list links, click, fill, submit, evaluate JS, screenshot |
| Phone | A Telegram bot: send a command from anywhere, get the answer back, screenshots arrive as photos |
| Memory | Durable facts in markdown, plus a profile it can answer "what do you know about me" from |
| Proactive | Wakes every 20 minutes, decides whether anything is worth raising, and picks the right channel for where you are |
| Power mode | Opt-in: run shell commands by voice, after confirmation, through an allowlist |

---

## How it works

```
        mic
         │  wake word (Vosk, offline)
         ▼
  ┌──────────────┐   text    ┌────────────────────────────────────┐
  │ jarvis-daemon│──────────▶│            jarvis-ctl              │
  │ roboos-wake  │  speech   │  intent router → action or LLM     │
  └──────────────┘           │  memory · history · planning       │
                             └───────┬──────────────────┬─────────┘
                                     │ actions          │ replies
                     ┌───────────────┼──────────┐       ▼
                     ▼               ▼          ▼   ┌──────────┐
              xdotool / gsettings  CDP browser  sh  │ TTS      │
              apps · settings      roboos-browse    │ ar + en  │
                                                   └──────────┘
        ┌─────────────────────┐   ┌──────────────────────┐
        │ roboos-console (Qt) │   │ roboos-bot (Telegram)│
        │ the window you see  │   │ the phone you carry  │
        └─────────────────────┘   └──────────────────────┘
                    ▲                        ▲
                    └──── roboos-proactive ──┘  every 20 minutes
```

Two ideas hold the design together:

**A router, not a chatbot.** Every message is first matched against a table of real intents. Only what the router cannot place reaches the language model. That is why "open Telegram" opens Telegram instead of producing a paragraph about Telegram, and why the assistant stays fast on a small model.

**Nothing is claimed that did not happen.** Actions that touch the outside world verify themselves before the assistant speaks: the Telegram send reads back the active window title, the browser reports the page it landed on, the screenshot confirms the file on disk. If the check fails, it says it is not sure instead of saying done.

---

## Talking to it

Arabic is the primary language; the same commands work in English.

```
افتح تيليجرام                     open Telegram
افتح جوجل كروم                    open Chrome
خش شات أحمد                       open Telegram and search a chat
افتح github.com                   open a URL
ابحث عن python asyncio            search the web in the browser
خد سكرين شوت                      take a screenshot
اعمل صوت جرس                      ring the bell
شغل أغنية عمرو دياب                play music
كام الساعة / النهاردة كام          time and date
شغل الوضع الليلي                   dark mode on
اقفل الوضع الليلي                  dark mode off
علي الصوت / وطي الصوت             volume
زود النور / قلل النور              brightness
افتح الإعدادات                     open a settings panel
ضيفها خلفية                        set the last photo as wallpaper
افتح /home/shon/file.pdf          open a file by path
فكرني بعد ١٠ دقايق أتصل بأمي       remind me in 10 minutes
افتكر إن ...                       remember this
تعرف ايه عني                       what do you know about me
ضيف مهمة ...                       add a task
```

## Configuration

Everything lives in `~/.config/jarvis/jarvis.env`. Nothing is hardcoded, and no credential is ever committed to this repository.

| Variable | Meaning |
| --- | --- |
| `JARVIS_LLM` | Fast local model for ordinary turns |
| `JARVIS_LLM_BIG` | Larger model for memory and harder questions |
| `JARVIS_LLM_CODE` | Model used for code generation |
| `JARVIS_OLLAMA_URL` | Ollama endpoint, default `http://127.0.0.1:11434` |
| `JARVIS_WHISPER` | Whisper model size for speech-to-text |
| `JARVIS_VOICE` / `JARVIS_LANG` | Default reply voice and recognition language |
| `JARVIS_CITY` | Used by the weather answer |
| `JARVIS_POWER` | `1` enables the shell-command mode |
| `JARVIS_CONFIRM` | `1` requires spoken confirmation before a command runs |
| `ROBOOS_TG_TOKEN` | Telegram bot token from @BotFather |
| `ROBOOS_VOSK` | Path to the Vosk Arabic model directory |

## Components

| File | Role |
| --- | --- |
| `bin/jarvis-ctl` | The engine: intent routing, actions, LLM, TTS, memory, history |
| `bin/jarvis-daemon` | Wake-word listener and recorder |
| `bin/roboos-wake` | Wake-word process; launches the window on a hotword |
| `bin/roboos-console` | The PySide6 overlay window |
| `bin/roboos-ui` | Thin launcher for the console |
| `bin/roboos-worker` | Queue worker: queued tasks and reminders |
| `bin/roboos-bot` | Telegram bot |
| `bin/roboos-proactive` | Proactive check engine |
| `bin/roboos-browse` | Chrome DevTools Protocol driver, standard library only |
| `bin/roboos-screend.py`, `bin/roboos-shot.py` | Screen capture helpers |
| `systemd/` | User units and the proactive timer |

## Requirements

- Linux with GNOME on **X11** (desktop automation uses `xdotool` and `ffmpeg` X11 capture; Wayland would need `ydotool`/`grim` instead)
- Python 3.10+
- `PySide6`, `sounddevice`, `numpy`, `requests`, `vosk`
- A local [Ollama](https://ollama.com) server with the models you configure
- `xdotool`, `xclip`, `ffmpeg`, `pactl`, `notify-send`
- Brave or Chrome for browser automation

## Install

```bash
git clone https://github.com/M0SAIF-ANTNET/roboos-personal-assistant.git
cd roboos-personal-assistant
./install.sh
cp config/jarvis.env.example ~/.config/jarvis/jarvis.env
$EDITOR ~/.config/jarvis/jarvis.env
jarvis-ctl doctor
systemctl --user enable --now roboos-console roboos-wake roboos-worker roboos-proactive.timer
```

`jarvis-ctl doctor` checks the machine for the pieces each feature needs and tells you exactly what is missing.

The Vosk Arabic model is not bundled, because it is a large download. Point `ROBOOS_VOSK` at a model directory, or place it at `~/.local/share/jarvis/vosk-ar`.

## Security model

- **Local by default.** Recognition, the model, the memory and the history stay on the machine. There is no hosted service holding your audio.
- **Secrets stay in one file.** The Telegram token and model settings are read from `jarvis.env`, which is ignored by git and never printed.
- **Shell mode is opt-in.** `JARVIS_POWER=0` by default. When it is on, every command passes an allowlist, package installs and downloads are refused, and it asks for spoken confirmation first.
- **The browser is yours.** It attaches to your own profile over the DevTools port, in its own tab, and leaves your other tabs alone.
- **Actions verify.** Anything that leaves the machine reports back before the assistant says it is done.

## Limitations

- Written and used on one Ubuntu laptop with a GNOME X11 session. Paths assume `~/.local/bin`; some actions assume GNOME (`gsettings`, `nautilus`, `gnome-terminal`).
- The wake word is only as good as the Vosk model you give it; a noisy room needs tuning.
- One user, one machine, no multi-user accounts.
- The UI is a single always-on-top window by design: it is a companion, not a desktop environment.

## Status

A working personal system, developed in the open because the interesting parts (an offline Arabic voice loop, a dependency-free CDP driver, a verifying action layer) are worth reading. Expect sharp edges rather than a packaged product.

## License

MIT. See [LICENSE](LICENSE).
