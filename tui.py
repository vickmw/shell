#!/usr/bin/env python3
import curses
import os
import shutil
import subprocess


def get_mem_usage() -> str:
    """Read MemTotal and MemAvailable directly from /proc/meminfo."""
    mem = {}
    with open("/proc/meminfo", "r", encoding="utf-8") as f:
        for line in f:
            parts = line.split()
            if parts[0] in ("MemTotal:", "MemAvailable:"):
                mem[parts[0][:-1]] = int(parts[1])  # kB
    total_gb = mem["MemTotal"] / 1024 / 1024
    used_gb = (mem["MemTotal"] - mem["MemAvailable"]) / 1024 / 1024
    pct = (used_gb / total_gb) * 100
    return f"{used_gb:.1f} / {total_gb:.1f} GiB ({pct:.0f}%)"


def get_load_avg() -> str:
    """Read 1m, 5m, 15m CPU load averages from /proc/loadavg."""
    with open("/proc/loadavg", "r", encoding="utf-8") as f:
        parts = f.read().split()
    return f"{parts[0]}  {parts[1]}  {parts[2]}"


def get_disk_usage() -> str:
    """Read root partition usage via shutil."""
    total, used, _ = shutil.disk_usage("/")
    gb = 1024 ** 3
    pct = (used / total) * 100
    return f"{used / gb:.1f} / {total / gb:.1f} GiB ({pct:.0f}%)"


def safe_addstr(stdscr, y: int, x: int, text: str, attr: int = 0) -> None:
    """Write text safely inside terminal bounds so resizes never crash."""
    max_y, max_x = stdscr.getmaxyx()
    if 0 <= y < max_y and 0 <= x < max_x:
        stdscr.addstr(y, x, text[: max_x - x - 1], attr)


def run_shell_action(stdscr, cmd: list[str]) -> None:
    """Temporarily restore terminal, run a shell command/script, then return to TUI."""
    curses.def_prog_mode()
    curses.endwin()
    try:
        subprocess.run(cmd)
        input("\n[Press Enter to return to TUI]")
    finally:
        curses.reset_prog_mode()
        stdscr.refresh()


def main(stdscr) -> None:
    # 1. Terminal setup
    curses.curs_set(0)          # Hide blinking cursor
    stdscr.keypad(True)         # Enable arrow keys
    stdscr.timeout(1000)        # Refresh stats every 1000ms without blocking keys

    # 2. Color pairs (foreground, background; -1 keeps terminal transparency)
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(1, curses.COLOR_CYAN, -1)     # Headers / borders
    curses.init_pair(2, curses.COLOR_GREEN, -1)    # Live telemetry values
    curses.init_pair(3, curses.COLOR_BLACK, curses.COLOR_CYAN)  # Active menu row

    # Hook your own repo shell scripts into this list
    actions = [
        ("Open Interactive Shell (zsh/bash)", [os.environ.get("SHELL", "/bin/bash")]),
        ("Check Open Ports (ss -tulnp)", ["ss", "-tulnp"]),
        ("System Update Check (pacman -Qu)", ["pacman", "-Qu"]),
        ("Exit", None),
    ]
    selected = 0

    while True:
        stdscr.erase()
        max_y, max_x = stdscr.getmaxyx()

        # Draw outer border on stdscr
        stdscr.attron(curses.color_pair(1))
        stdscr.box()
        stdscr.attroff(curses.color_pair(1))

        # Header
        title = f" vickmw/shell :: {os.uname().nodename} "
        safe_addstr(stdscr, 0, 2, title, curses.color_pair(1) | curses.A_BOLD)

        # System Telemetry Section
        safe_addstr(stdscr, 2, 3, "SYSTEM TELEMETRY", curses.A_BOLD | curses.A_UNDERLINE)
        safe_addstr(stdscr, 3, 3, f"Load Avg : {get_load_avg()}", curses.color_pair(2))
        safe_addstr(stdscr, 4, 3, f"Memory   : {get_mem_usage()}", curses.color_pair(2))
        safe_addstr(stdscr, 5, 3, f"Disk (/) : {get_disk_usage()}", curses.color_pair(2))

        # Action Menu Section (hook your shell scripts here)
        safe_addstr(stdscr, 7, 3, "SHELL ACTIONS", curses.A_BOLD | curses.A_UNDERLINE)
        for idx, (label, _) in enumerate(actions):
            row_y = 8 + idx
            prefix = " > " if idx == selected else "   "
            attr = curses.color_pair(3) | curses.A_BOLD if idx == selected else 0
            safe_addstr(stdscr, row_y, 3, f"{prefix}{label} ", attr)

        # Footer hint
        footer = " [Up/Down or j/k] Move  [Enter] Run  [q] Quit "
        safe_addstr(stdscr, max_y - 1, 2, footer, curses.color_pair(1))

        stdscr.refresh()

        # Input handling
        key = stdscr.getch()
        if key in (ord("q"), ord("Q"), 27):  # q or Esc
            break
        elif key in (curses.KEY_UP, ord("k")):
            selected = (selected - 1) % len(actions)
        elif key in (curses.KEY_DOWN, ord("j")):
            selected = (selected + 1) % len(actions)
        elif key in (curses.KEY_ENTER, 10, 13):
            _, cmd = actions[selected]
            if cmd is None:
                break
            run_shell_action(stdscr, cmd)


if __name__ == "__main__":
    curses.wrapper(main)
