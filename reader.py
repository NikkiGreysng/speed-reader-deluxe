import os
import gi
import random
import re
gi.require_version("Gtk", "3.0")
gi.require_version("PangoCairo", "1.0")
from input_loader import load_any_file, SUPPORTED_EXTENSIONS
from cli_entry import parse_cli_startup
from gi.repository import Gtk, GLib, Gdk, Pango, PangoCairo


class SpeedReader(Gtk.Window):
    def __init__(self):
        super().__init__(title="Speed Reader")
        self.set_default_size(820, 440)
        self.set_size_request(820, 440)
        self.set_resizable(True)
        self.set_border_width(20)

        self.words = []
        self.sentences = []
        self.idx = 0
        self.chunk = 1
        self.word_chunk = 1
        self.random_chunk = False
        self.sentence_mode = False
        self.wpm = 350
        self.timer = None
        self.warmup_words = 0
        self.rewind_words = 0
        self.smooth_scroll = True
        self.current_markup = ""
        self.scroll_offset = 0.0
        self.anim_timer = None
        self.speed_scale = 1.0
        self.font_size = 32
        self.color_mode = "Warm Sunset"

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
        self.canvas = Gtk.DrawingArea()
        self.canvas.set_size_request(702, 210)
        self.canvas.connect("draw", self.on_draw_canvas)
        box.pack_start(self.canvas, True, True, 0)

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

        rnd_btn = Gtk.RadioButton.new_with_label_from_widget(first, "Random")
        rnd_btn.connect("toggled", self.set_random_chunk)
        sw_box.pack_start(rnd_btn, False, False, 0)
        box.pack_start(sw_box, False, False, 0)
        sent_box = Gtk.Box(spacing=5, halign=Gtk.Align.CENTER)
        sent_box.pack_start(Gtk.Label(label="Sentences:"), False, False, 5)
        self.sent_zero_btn = None
        for i in range(0, 6):
            s_btn = Gtk.RadioButton.new_with_label_from_widget(self.sent_zero_btn, str(i))
            if i == 0:
                self.sent_zero_btn = s_btn
            s_btn.set_mode(False)
            s_btn.connect("toggled", self.set_sentence_chunk, i)
            sent_box.pack_start(s_btn, False, False, 0)
        box.pack_start(sent_box, False, False, 0)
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
        self.theme_combo.set_active(2)
        self.theme_combo.connect("changed", self.set_color_theme)
        style_box.pack_start(self.theme_combo, False, False, 0)
        self.smooth_chk = Gtk.CheckButton(label="Smooth Glide")
        self.smooth_chk.set_active(True)
        self.smooth_chk.connect("toggled", self.on_toggle_smooth)
        style_box.pack_start(self.smooth_chk, False, False, 10)
        box.pack_start(style_box, False, False, 0)

        # Speed Slider (ms on screen)
        speed_box = Gtk.Box(spacing=10)
        speed_box.pack_start(Gtk.Label(label="Speed (wpm):"), False, False, 0)
        self.slider = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 15, 10000, 5)
        self.slider.set_value(self.wpm)
        self.slider.connect("value-changed", self.set_speed)
        speed_box.pack_start(self.slider, True, True, 0)
        box.pack_start(speed_box, False, False, 0)

        # Play/Pause & Reset Controls
        ctrl = Gtk.Box(spacing=10, halign=Gtk.Align.CENTER)
        self.play_btn = Gtk.Button(label="Play")
        self.play_btn.connect("clicked", self.toggle_play)
        reset_btn = Gtk.Button(label="Reset")
        reset_btn.connect("clicked", self.reset)
        self.back_btn = Gtk.Button(label="<< Back")
        self.fwd_btn = Gtk.Button(label="Forward >>")
        self.back_btn.connect("clicked", self.step_back)
        self.fwd_btn.connect("clicked", self.step_forward)
        ctrl.pack_start(self.fwd_btn, False, False, 0)
        ctrl.pack_start(self.back_btn, False, False, 0)
        ctrl.pack_start(self.play_btn, False, False, 0)
        ctrl.pack_start(reset_btn, False, False, 0)
        box.pack_start(ctrl, False, False, 0)

        self.zen_mode = False
        self.control_bars = [w for w in box.get_children() if w is not self.canvas]

        # Spacebar shortcut for Play/Pause
        self.connect("key-press-event", self.on_key_press)

        if os.path.exists("sample.txt"):
            self.load("sample.txt")
        else:
            self.words = ["Click", "Open", ".txt", "File", "or", "Open", "from", "Calibre", "to", "begin!"]
            self.show_words()

    def load_text(self, text, source_name="Stream"):
        self.words = text.split()
        self.sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', text.strip()) if s.strip()]
        self.idx = 0
        self.warmup_words = 0
        self.rewind_words = 0
        self.speed_scale = 1.0
        self.set_title(f"Speed Reader — {source_name}")
        self.show_words()

    def load(self, path):
        text = load_any_file(path)
        self.load_text(text, os.path.basename(path))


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
            self.word_chunk = n
            self.random_chunk = False
            if self.sentence_mode:
                self.sentence_mode = False
                self.idx = 0
                if self.sent_zero_btn:
                    self.sent_zero_btn.set_active(True)
            self.chunk = n
            if not self.timer:
                self.show_words()

    def set_random_chunk(self, btn):
        if btn.get_active():
            self.random_chunk = True
            if self.sentence_mode:
                self.sentence_mode = False
                self.idx = 0
                if self.sent_zero_btn:
                    self.sent_zero_btn.set_active(True)
            self.chunk = random.randint(1, 5)
            if not self.timer:
                self.show_words()

    def set_sentence_chunk(self, btn, n):
        if btn.get_active():
           if n == 0:
               if self.sentence_mode:
                   self.sentence_mode = False
                   self.idx = 0
                   self.chunk = random.randint(1, 5) if self.random_chunk else self.word_chunk
                   if not self.timer:
                       self.show_words()
           else:
               if not self.sentence_mode:
                   self.idx = 0
               self.sentence_mode = True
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
        self.wpm = int(s.get_value())

    def on_toggle_smooth(self, widget):
          self.smooth_scroll = widget.get_active()
          self.scroll_offset = 0.0
          self.canvas.queue_draw()

    def set_display_markup(self, markup):
        self.current_markup = markup
        if getattr(self, "smooth_scroll", True):
            self.scroll_offset = 45.0
        if getattr(self, "anim_timer", None):
            GLib.source_remove(self.anim_timer)
            self.anim_timer = GLib.timeout_add(16, self.animate_step)
        else:
            self.scroll_offset = 0.0
            self.canvas.queue_draw()

    def animate_step(self):
        self.scroll_offset *= 0.65
        if self.scroll_offset < 0.8:
           self.scroll_offset = 0.0
           self.anim_timer = None
           self.canvas.queue_draw()
        return False
        self.canvas.queue_draw()
        return True

    def on_draw_canvas(self, widget, cr):
        alloc = widget.get_allocation()
        w, h = alloc.width, alloc.height
        layout = PangoCairo.create_layout(cr)
        layout.set_alignment(Pango.Alignment.CENTER)
        layout.set_wrap(Pango.WrapMode.WORD_CHAR)
        layout.set_width(int(max(200, w - 48) * Pango.SCALE))
#removed line here in case i have to put it back layout.set_ellipsize(Pango.EllipsizeMode.END)
        layout.set_height(int(max(120, h - 24) * Pango.SCALE))
        layout.set_markup(getattr(self, "current_markup", ""), -1)
        _, logical = layout.get_pixel_extents()
        x = 24.0 + getattr(self, "scroll_offset", 0.0)
        y = (h - logical.height) / 2.0
        cr.move_to(x, y)
        PangoCairo.show_layout(cr, layout)
        return False

    def show_words(self):
        items = self.sentences if self.sentence_mode else self.words
        if self.idx >= len(items):
            self.set_display_markup(f'<span font="{self.font_size}" weight="bold">Done</span>')
            self.stop()
            return

        palette = self.themes[self.color_mode]
        chunk_items = items[self.idx:self.idx + self.chunk]
        styled = []
        for i, item in enumerate(chunk_items):
            safe_w = GLib.markup_escape_text(item)
            color = palette[i % len(palette)]
            styled.append(f'<span foreground="{color}">{safe_w}</span>')

        joined = " ".join(styled)
        raw_len = len(" ".join(chunk_items))
        base_size = max(14, int(self.font_size * 0.55)) if self.sentence_mode else self.font_size
        if raw_len > 14:
            scale = min(1.0, (24.0 / raw_len)** 0.65)
            display_size = max(14, int(base_size * scale))
        else:
            display_size = base_size
        self.set_display_markup(f'<span font="{display_size}" weight="bold">{joined}</span>')

    def compute_chunk_ms(self, chunk_items):
        words =' '.join(chunk_items).split() if chunk_items else []
        if not words:
            return 250
        base_ms = 60000.0 / max(1, self.wpm)
        total_ms = 0.0
        for w in words:
            mult = 1.0
            if re.search(r'[.!?]["\')\]]*$', w):
                mult += 0.65
            elif re.search(r'[,;:]["\')\]]*$', w):
                mult += 0.30
            if len(re.sub(r'\W+',"", w)) >= 8:
                mult += 0.25
            if re.search(r'\d', w) or (len(w) >= 2 and w.isupper()):
                mult += 0.25
            if self.warmup_words < 20:
                mult *= 1.4 - (0.4 *(self.warmup_words / 20.0))
                self.warmup_words += 1
            if self.rewind_words > 0:
                mult *= 1.25
                self.rewind_words -= 1
            total_ms += base_ms * mult
        return min(30000, max(40,int(total_ms)))

    def tick(self):
        items = self.sentences if self.sentence_mode else self.words
        chunk_items = items[self.idx:self.idx + self.chunk]
        self.show_words()
        self.idx += self.chunk
        if self.random_chunk and not self.sentence_mode:
            self.chunk = random.randint(1, 5)
        if self.timer:
            wait_ms = self.compute_chunk_ms(chunk_items)
            self.timer = GLib.timeout_add(wait_ms, self.tick)
        return False

    def toggle_play(self, _):
        if self.timer:
            self.stop()
        else:
            items = self.sentences if self.sentence_mode else self.words
            if self.idx >= len(items):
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
        self.warmup_words = 0
        self.speed_scale = 1.0
        self.show_words()
    def step_back(self, _= None):
        items = self.sentences if self.sentence_mode else self.words
        if not items:
            return
        if self.sentence_mode:
            self.idx = max(0, self.idx - 1)
            self.rewind_words = 15
        else:
            step = max(15, self.chunk)
            self.idx = max(0, self.idx - step)
            self.rewind_words = step
        self.show_words()

    def step_forward(self, _= None):
        items = self.sentences if self.sentence_mode else self.words
        if not items:
            return
        if self.idx + self.chunk < len(items):
           self.idx += self.chunk
           self.show_words()

    def toggle_zen(self, force_state= None):
        self.zen_mode = (not self.zen_mode) if force_state is None else force_state
        if self.zen_mode:
            self.fullscreen()
            for bar in getattr(self, "control_bars", []):
                bar.hide()
        else:
            self.unfullscreen()
            for bar in getattr(self, "control_bars", []):
                bar.show()

    def on_key_press(self, widget, event):
        if event.keyval == Gdk.KEY_F11:
            self.toggle_zen()
            return True
        if event.keyval == Gdk.KEY_Escape and getattr(self, "zen_mode", False):
            self.toggle_zen(False)
            return True
        if event.keyval == 32:  # Spacebar
            self.toggle_play(None)
            return True
        elif event.keyval == 65361:
            self.step_back()
            return True
        elif event.keyval == 65363:
            self.step_forward()
            return True
        return False


win = SpeedReader()
parse_cli_startup(win)
win.connect("destroy", Gtk.main_quit)
win.show_all()
Gtk.main()
