import argparse
import os
import sys
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk


def read_piped_stdin() -> str:
    """Return piped stdin text if stdin is not an interactive terminal."""
    if sys.stdin is not None and not sys.stdin.isatty():
        try:
            data = sys.stdin.read()
            return data.strip()
        except Exception:
            return ""
    return ""


def read_clipboard_text() -> str:
    """Read current UTF-8 text from the GTK system clipboard."""
    clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
    text = clipboard.wait_for_text()
    return (text or "").strip()


def parse_cli_startup(win, argv=None):
    """Handle CLI flags, piped stdin streams, --clipboard, and positional file paths."""
    parser = argparse.ArgumentParser(
        prog="speedreader",
        description="GTK Speed Reader v2 — RSVP & Smooth-Scroll Reader",
    )
    parser.add_argument("file", nargs="?", help="Path to a book or text document to open")
    parser.add_argument(
        "--clipboard", "-c", action="store_true", help="Read text directly from the clipboard"
    )
    parser.add_argument("--wpm", type=int, help="Override starting reading speed (15-1500 WPM)")
    parser.add_argument(
        "--zen", action="store_true", help="Launch directly into F11 Zen borderless mode"
    )

    args, _ = parser.parse_known_args(argv)

    if args.wpm:
        clamped = max(15, min(1500, args.wpm))
        win.wpm = clamped
        if hasattr(win, "slider"):
            win.slider.set_value(clamped)

    piped = read_piped_stdin()
    if piped:
        win.load_text(piped, "Stdin Pipe")
    elif args.clipboard:
        clip = read_clipboard_text()
        if clip:
            win.load_text(clip, "Clipboard")
        else:
            win.load_text("Clipboard is empty. Copy some text and try again.", "Clipboard")
    elif args.file and os.path.exists(args.file):
        win.load(args.file)

    if args.zen and hasattr(win, "toggle_zen"):
        win.toggle_zen(True)

    return args
