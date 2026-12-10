import os
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib


class SpeedReader(Gtk.Window):
    def __init__(self):
        super().__init__(title="Speed Reader")
        self.set_default_size(680, 420)
        self.set_border_width(20)

        self.words = []
        self.idx = 0
        self.chunk = 1
        self.delay = 300
        self.timer = None
        self.font_size = 32
        self.color_mode = "Rainbow Dark"

        self.themes = {
            "Rainbow Dark": ["#FF6B6B", "#4ECDC4", "#FFE66D", "#A8E6CF", "#C7CEEA"],
            "Cyber Neon": ["#00F5D4", "#00BBF9", "#FEE440", "#F15BB5", "#9B5DE5"],
            "Warm Sunset": ["#FF595E", "#FF924C", "#FFCA3A", "#8AC926", "#1982C4"],
            "High Contrast": ["#FFFFFF", "#FFD166", "#06D6A0", "#118AB2", "#EF476F"],
            "Monochrome White": ["#FFFFFF"],
            "Monochrome Black": ["#111111"],
        }

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=15)
        self.add(box)

        # File Picker Row (Auto-opens ~/Calibre Library if available)
        file_box = Gtk.Box(spacing=10, halign=Gtk.Align.CENTER)
        open_btn = Gtk.Button(label="Open .txt File")
        open_btn.connect("clicked", self.open_file)
        file_box.pack_start(open_btn, False, False, 0)

        calibre_btn = Gtk.Button(label="Open from Calibre")
        calibre_btn.connect("clicked", self.open_calibre)
        file_box.pack_start(calibre_btn, False, False, 0)
        box.pack_start(file_box, False, False, 0)

        # Main Reading Display
        self.label = Gtk.Label()
        self.label.set_line_wrap(True)
        self.label.set_justify(Gtk.Justification.CENTER)
        box.pack_start(self.label, True, True, 0)

        # 5-Position Switch (1 to 5 words)
        sw_box = Gtk.Box(spacing=5, halign=Gtk.Align.CENTER)
        sw_box.pack_start(Gtk.Label(label="Words:"), False, False, 5)
        first = None
        for i in range(1, 6):
            btn = Gtk.RadioButton.new_with_label_from_widget(first, str(i))
            if i == 1:
                first = btn
            btn.set_mode(False)
            btn.connect("toggled", self.set_chunk, i)
            sw_box.pack_start(btn, False, False, 0)
        box.pack_start(sw_box, False, False, 0)

        # Text Size & Per-Word Color Controls
        style_box = Gtk.Box(spacing=12, halign=Gtk.Align.CENTER)
        style_box.pack_start(Gtk.Label(label="Text Size:"), False, False, 0)
        size_adj = Gtk.Adjustment(value=32, lower=14, upper=96, step_increment=2, page_increment=6)
        self.size_spin = Gtk.SpinButton(adjustment=size_adj, climb_rate=1, digits=0)
        self.size_spin.connect("value-changed", self.set_font_size)
        style_box.pack_start(self.size_spin, False, False, 0)

        style_box.pack_start(Gtk.Label(label="Word Colors:"), False, False, 5)
        self.theme_combo = Gtk.ComboBoxText()
        for name in self.themes:
            self.theme_combo.append_text(name)
        self.theme_combo.set_active(0)
        self.theme_combo.connect("changed", self.set_color_theme)
        style_box.pack_start(self.theme_combo, False, False, 0)
        box.pack_start(style_box, False, False, 0)

        # Speed Slider (ms on screen)
        speed_box = Gtk.Box(spacing=10)
        speed_box.pack_start(Gtk.Label(label="Delay (ms):"), False, False, 0)
        self.slider = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 50, 1000, 10)
        self.slider.set_value(300)
        self.slider.connect("value-changed", self.set_speed)
        speed_box.pack_start(self.slider, True, True, 0)
        box.pack_start(speed_box, False, False, 0)

        # Play/Pause & Reset Controls
        ctrl = Gtk.Box(spacing=10, halign=Gtk.Align.CENTER)
        self.play_btn = Gtk.Button(label="Play")
        self.play_btn.connect("clicked", self.toggle_play)
        reset_btn = Gtk.Button(label="Reset")
        reset_btn.connect("clicked", self.reset)
        ctrl.pack_start(self.play_btn, False, False, 0)
        ctrl.pack_start(reset_btn, False, False, 0)
        box.pack_start(ctrl, False, False, 0)

        # Spacebar shortcut for Play/Pause
        self.connect("key-press-event", self.on_key_press)

        if os.path.exists("sample.txt"):
            self.load("sample.txt")
        else:
            self.words = ["Click", "Open", ".txt", "File", "or", "Open", "from", "Calibre", "to", "begin!"]
            self.show_words()

    def load(self, path):
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            self.words = f.read().split()
        self.idx = 0
        self.show_words()

    def open_file(self, _):
        self._launch_file_dialog(use_calibre=False)

    def open_calibre(self, _):
        self._launch_file_dialog(use_calibre=True)

    def _launch_file_dialog(self, use_calibre=False):
        dlg = Gtk.FileChooserDialog(
            title="Open .txt Book",
            parent=self,
            action=Gtk.FileChooserAction.OPEN,
        )
        dlg.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "Open", Gtk.ResponseType.OK)

        calibre_path = os.path.expanduser("~/Calibre Library")
        if os.path.isdir(calibre_path):
            dlg.set_current_folder(calibre_path)
        elif not use_calibre:
            dlg.set_current_folder(os.path.expanduser("~"))

        txt_filter = Gtk.FileFilter()
        txt_filter.set_name("Text Books (*.txt)")
        txt_filter.add_pattern("*.txt")
        dlg.add_filter(txt_filter)

        all_filter = Gtk.FileFilter()
        all_filter.set_name("All Files")
        all_filter.add_pattern("*")
        dlg.add_filter(all_filter)

        if dlg.run() == Gtk.ResponseType.OK:
            self.stop()
            self.load(dlg.get_filename())
        dlg.destroy()

    def set_chunk(self, btn, n):
        if btn.get_active():
            self.chunk = n
            if not self.timer:
                self.show_words()

    def set_font_size(self, spin):
        self.font_size = int(spin.get_value())
        if not self.timer:
            self.show_words()

    def set_color_theme(self, combo):
        text = combo.get_active_text()
        if text:
            self.color_mode = text
            if not self.timer:
                self.show_words()

    def set_speed(self, s):
        self.delay = int(s.get_value())

    def show_words(self):
        if self.idx >= len(self.words):
            self.label.set_markup(f'<span font="{self.font_size}" weight="bold">Done</span>')
            self.stop()
            return

        palette = self.themes[self.color_mode]
        chunk_words = self.words[self.idx:self.idx + self.chunk]
        styled = []
        for i, w in enumerate(chunk_words):
            safe_w = GLib.markup_escape_text(w)
            color = palette[i % len(palette)]
            styled.append(f'<span foreground="{color}">{safe_w}</span>')

        joined = " ".join(styled)
        self.label.set_markup(f'<span font="{self.font_size}" weight="bold">{joined}</span>')

    def tick(self):
        self.show_words()
        self.idx += self.chunk
        if self.timer:
            self.timer = GLib.timeout_add(self.delay, self.tick)
        return False

    def toggle_play(self, _):
        if self.timer:
            self.stop()
        else:
            if self.idx >= len(self.words):
                self.idx = 0
            self.play_btn.set_label("Pause")
            self.timer = 1
            self.tick()

    def stop(self):
        if self.timer and self.timer != 1:
            GLib.source_remove(self.timer)
        self.timer = None
        self.play_btn.set_label("Play")

    def reset(self, _):
        self.stop()
        self.idx = 0
        self.show_words()

    def on_key_press(self, _, event):
        if event.keyval == 32:  # Spacebar
            self.toggle_play(None)
            return True
        return False


win = SpeedReader()
win.connect("destroy", Gtk.main_quit)
win.show_all()
Gtk.main()
