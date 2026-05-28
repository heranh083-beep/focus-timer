# Focus Timer

A Pomodoro-style terminal timer with a live countdown and progress bar.

## How it works

The timer cycles through work sessions and breaks automatically:

- **25 min** — focus session
- **5 min** — short break
- **15 min** — long break (every 4 sessions)

## Usage

```bash
python3 timer.py
```

## Controls

| Key | Action |
|-----|--------|
| `Space` or `Enter` | Pause / resume |
| `s` | Skip to next phase |
| `q` | Quit |

## Requirements

- Python 3.7+
- macOS (uses `osascript` for desktop notifications)
