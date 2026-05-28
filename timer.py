#!/usr/bin/env python3
"""Focus Timer — Pomodoro-style terminal timer with live countdown."""

from __future__ import annotations
import sys
import time
import os
import threading
import select
import tty
import termios

WORK_SECS = 25 * 60
SHORT_BREAK_SECS = 5 * 60
LONG_BREAK_SECS = 15 * 60
SESSIONS_BEFORE_LONG_BREAK = 4

BAR_WIDTH = 30

GREEN  = "\033[92m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
RED    = "\033[91m"
BOLD   = "\033[1m"
DIM    = "\033[2m"
RESET  = "\033[0m"
CLEAR_LINE = "\033[2K\r"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
UP_LINE = "\033[1A"


def fmt_time(seconds: int) -> str:
    m, s = divmod(max(0, seconds), 60)
    return f"{m:02d}:{s:02d}"


def progress_bar(elapsed: int, total: int) -> str:
    filled = int(BAR_WIDTH * elapsed / total) if total else 0
    empty = BAR_WIDTH - filled
    return f"[{'█' * filled}{'░' * empty}]"


def notify(message: str) -> None:
    """macOS notification + terminal bell."""
    print("\a", end="", flush=True)
    os.system(
        f'osascript -e \'display notification "{message}" with title "Focus Timer"\' 2>/dev/null'
    )


def get_key_nonblock() -> str | None:
    """Return a single keypress if one is waiting, else None."""
    if select.select([sys.stdin], [], [], 0)[0]:
        return sys.stdin.read(1)
    return None


class FocusTimer:
    def __init__(self):
        self.session = 1
        self.paused = False
        self.skip = False
        self.quit = False
        self._lock = threading.Lock()

    def _phase_label(self, is_work: bool) -> str:
        if is_work:
            return f"{GREEN}{BOLD}FOCUS{RESET}"
        long_due = (self.session % SESSIONS_BEFORE_LONG_BREAK == 0)
        label = "LONG BREAK" if long_due else "SHORT BREAK"
        return f"{YELLOW}{BOLD}{label}{RESET}"

    def _render(self, remaining: int, elapsed: int, total: int, is_work: bool) -> None:
        phase = self._phase_label(is_work)
        bar = progress_bar(elapsed, total)
        status = f"{DIM}[paused]{RESET} " if self.paused else ""
        sessions_str = f"{CYAN}Session {self.session}/{SESSIONS_BEFORE_LONG_BREAK}{RESET}"

        print(CLEAR_LINE, end="")
        print(f"  {phase}  {sessions_str}  {status}{BOLD}{fmt_time(remaining)}{RESET}  {bar}", end="", flush=True)

    def _run_phase(self, duration: int, is_work: bool) -> bool:
        """Run one phase. Returns True if we should continue, False if quitting."""
        elapsed = 0
        self.skip = False

        while elapsed < duration:
            if self.quit:
                return False
            if self.skip:
                break

            self.paused = self.paused  # no-op, just re-read
            if not self.paused:
                remaining = duration - elapsed
                self._render(remaining, elapsed, duration, is_work)
                time.sleep(1)
                elapsed += 1
            else:
                self._render(duration - elapsed, elapsed, duration, is_work)
                time.sleep(0.1)

        return True

    def _input_loop(self) -> None:
        """Reads keypresses in a separate thread."""
        old_settings = termios.tcgetattr(sys.stdin)
        try:
            tty.setcbreak(sys.stdin.fileno())
            while not self.quit:
                key = get_key_nonblock()
                if key:
                    k = key.lower()
                    if k == 'q':
                        self.quit = True
                    elif k in (' ', '\r', '\n'):
                        self.paused = not self.paused
                    elif k == 's':
                        self.skip = True
                time.sleep(0.05)
        finally:
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)

    def run(self) -> None:
        print(HIDE_CURSOR, end="")
        print(f"\n  {BOLD}Focus Timer{RESET}  {DIM}space=pause  s=skip  q=quit{RESET}\n")

        input_thread = threading.Thread(target=self._input_loop, daemon=True)
        input_thread.start()

        try:
            while not self.quit:
                # Work phase
                ok = self._run_phase(WORK_SECS, is_work=True)
                if not ok:
                    break
                print()
                notify(f"Session {self.session} done! Time for a break.")
                print(f"\n  {GREEN}Session {self.session} complete!{RESET} Starting break...\n")
                time.sleep(2)

                # Break phase
                long_due = (self.session % SESSIONS_BEFORE_LONG_BREAK == 0)
                break_dur = LONG_BREAK_SECS if long_due else SHORT_BREAK_SECS
                ok = self._run_phase(break_dur, is_work=False)
                if not ok:
                    break
                print()
                notify("Break over. Back to focus!")
                print(f"\n  {CYAN}Break over! Starting session {self.session + 1}...{RESET}\n")
                self.session += 1
                time.sleep(2)

        finally:
            print(SHOW_CURSOR)
            print(f"\n\n  {BOLD}Goodbye!{RESET} Completed {self.session - 1} full session(s).\n")


def main():
    if not sys.stdin.isatty():
        print("Focus Timer requires an interactive terminal.")
        sys.exit(1)
    FocusTimer().run()


if __name__ == "__main__":
    main()
