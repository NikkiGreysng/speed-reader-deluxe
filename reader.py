import os
import gi
import random
import re
import time
import json
import os, math
import hashlib
gi.require_version("Gtk", "3.0")
gi.require_version("PangoCairo", "1.0")
from input_loader import load_any_file, SUPPORTED_EXTENSIONS
from cli_entry import parse_cli_startup
from gi.repository import Gtk, GLib, Gdk, Pango, PangoCairo
from ocr_scan import ocr_image_file, capture_and_ocr_webcam
from editor_audit import audit_manuscript, format_audit_report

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

        self.theme_styles = {
            "Rainbow Dark": ("#121417", "#1C2026", "#4ECDC4"),
            "Cyber Neon": ("#090B14", "#12172B", "#00F5D4"),
            "Warm Sunset": ("#1A1210", "#261B18", "#FF924C"),
            "High Contrast": ("#000000", "#111111", "#FFD166"),
            "Monochrome White": ("#0D0D0D", "#181818", "#FFFFFF"),
            "Monochrome Black": ("#F4F1EA", "#FFFFFF", "#222222"),
        }
        self.load_themes_json()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=15)
        self.add(box)

        # File Picker Row (Auto-opens ~/Calibre Library if available)
        file_box = Gtk.Box(spacing=10, halign=Gtk.Align.CENTER)
        open_btn = Gtk.Button(label="Open .txt File")
        open_btn.connect("clicked", self.open_file)
        file_box.pack_start(open_btn, False, False, 0)

        scan_btn = Gtk.Button(label="Scan Page")
        scan_btn.connect("clicked", self.on_scan_page)
        file_box.pack_start(scan_btn, False, False, 0)

        calibre_btn = Gtk.Button(label="Open from Calibre")
        calibre_btn.connect("clicked", self.open_calibre)
        file_box.pack_start(calibre_btn, False, False, 0)
        box.pack_start(file_box, False, False, 0)

        audit_btn = Gtk.Button(label="Audit Draft")
        audit_btn.connect("clicked", self.on_audit_draft)
        file_box.pack_start(audit_btn, False, False, 0)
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
        self.theme_combo.set_size_request(120, -1)
        for name in self.themes:
            self.theme_combo.append_text(name)
        self.theme_combo.append_text("+ Custom")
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
    # Phase 4: Bottom Status Taskbar + Click-to-Jump
        self.status_box = Gtk.EventBox()
        self.status_lbl = Gtk.Label(label="Chapter 1 | Page 1 / 1 | Line 1")
        self.status_lbl.set_halign(Gtk.Align.CENTER)
        self.status_lbl.set_opacity(0.65)
        self.status_box.add(self.status_lbl)
        self.status_box.connect("button-press-event", self.on_status_clicked)
        box.pack_start(self.status_box, False, False, 0)

        self.session_words = 0
        self.session_seconds = 0.0
        self.play_started_at = None

        self.zen_mode = False
        self.control_bars = [w for w in box.get_children() if w not in (self.canvas, self.status_box)]



        # Spacebar shortcut for Play/Pause
        self.connect("key-press-event", self.on_key_press)
        self.connect("delete-event", self.on_window_close)
        if os.path.exists("sample.txt"):
            self.load("sample.txt")
        else:
            self.words = ["Click", "Open", ".txt", "File", "or", "Open", "from", "Calibre", "to", "begin!"]
            self.show_words()

    def load_text(self, text, source_name="Stream"):
        self.raw_text = text
        self.source_name = source_name
        self.words = text.split()
        self.sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', text.strip()) if s.strip()]

        # Map each sentence index to its cumulative word index
        self.sentence_word_starts = []
        w_cursor = 0
        for s in self.sentences:
            self.sentence_word_starts.append(w_cursor)
            w_cursor += len(s.split())

        # Detect chapter markers: (word_idx, label)
        self.chapters = [(0, "Chapter 1")]
        for m in re.finditer(r'(?im)^(?:chapter|part|book|prologue|epilogue)\s+[0-9ivxlcdm]+[^\n]*', text):
            prefix_words = len(text[:m.start()].split())
            title = m.group(0).strip()[:28]
            if prefix_words == 0:
                self.chapters[0] = (0, title)
            else:
                self.chapters.append((prefix_words, title))

        self.book_hash = hashlib.sha256(text.encode("utf-8", errors="ignore")).hexdigest()[:16]
        self.idx = 0
        self.warmup_words = 0
        self.rewind_words = 0
        self.speed_scale = 1.0
        self.restore_bookmark()
        self.set_title(f"Speed Reader - {source_name}")
        self.show_words()

    def _bookmark_path(self):
        cfg_dir = os.path.expanduser("~/.config/gtk-speed-reader")
        os.makedirs(cfg_dir, exist_ok=True)
        return os.path.join(cfg_dir, "bookmarks.json")

    def save_bookmark(self):
        book_hash = getattr(self, "book_hash", None)
        if not book_hash or len(self.words) < 20:
            return
        if self.sentence_mode:
            starts = getattr(self, "sentence_word_starts", [])
            word_pos = starts[self.idx] if self.idx < len(starts) else len(self.words)
        else:
            word_pos = min(self.idx, len(self.words))

        path = self._bookmark_path()
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = {}

        data[book_hash] = {
            "word_pos": int(word_pos),
            "wpm": int(self.wpm),
            "updated_at": int(time.time()),
        }
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass

    def restore_bookmark(self):
        book_hash = getattr(self, "book_hash", None)
        if not book_hash:
            return
        path = self._bookmark_path()
        if not os.path.exists(path):
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            entry = data.get(book_hash)
            if not entry:
                return
            saved_wpm = int(entry.get("wpm", self.wpm))
            self.wpm = max(15, min(10000, saved_wpm))
            if hasattr(self, "slider"):
                self.slider.set_value(self.wpm)
            saved_word = int(entry.get("word_pos", 0))
            if saved_word > 0:
                self.jump_to_word(saved_word)
        except Exception:
            pass

    def on_window_close(self, *_):
        self.stop()
        return False



    def load(self, path):
        text = load_any_file(path)
        self.load_text(text, os.path.basename(path))


    def open_file(self, _):
        self._launch_file_dialog(use_calibre=False)

    def open_calibre(self, _):
        self._launch_file_dialog(use_calibre=True)
    def on_scan_page(self, _):
        self.stop()
        dlg = Gtk.Dialog(title="Scan Page (OCR)", parent=self, flags=0)
        dlg.add_buttons(
            "Load Image File", 1,
            "Snap Webcam Photo", 2,
            Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
        )
        area = dlg.get_content_area()
        area.set_border_width(12)
        lbl = Gtk.Label(label="Choose an image/screenshot of text or snap a page with your webcam:")
        area.pack_start(lbl, False, False, 6)
        dlg.show_all()
        choice = dlg.run()
        dlg.destroy()

        if choice == 1:
            fc = Gtk.FileChooserDialog(
                title="Select Page Image or Screenshot",
                parent=self,
                action=Gtk.FileChooserAction.OPEN,
            )
            fc.add_buttons(
                Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
                Gtk.STOCK_OPEN, Gtk.ResponseType.OK,
            )
            flt = Gtk.FileFilter()
            flt.set_name("Images (PNG, JPG, WebP, BMP, TIFF)")
            for pat in ("*.png", "*.jpg", "*.jpeg", "*.webp", "*.bmp", "*.tif", "*.tiff"):
                flt.add_pattern(pat)
            fc.add_filter(flt)

            if fc.run() == Gtk.ResponseType.OK:
                img_path = fc.get_filename()
                fc.destroy()
                try:
                    text = ocr_image_file(img_path)
                    if text:
                        self.load_text(text, f"OCR: {os.path.basename(img_path)}")
                    else:
                        self._show_ocr_error("No readable text was detected in that image.")
                except Exception as exc:
                    self._show_ocr_error(str(exc))
            else:
                fc.destroy()

        elif choice == 2:
            try:
                text = capture_and_ocr_webcam()
                if text:
                    self.load_text(text, "Webcam Page Scan")
                else:
                    self._show_ocr_error("No readable text detected from webcam snapshot.")
            except Exception as exc:
                self._show_ocr_error(f"Webcam scan failed:\n{exc}")

    def _show_ocr_error(self, msg):
        err = Gtk.MessageDialog(
            parent=self,
            flags=0,
            message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.OK,
            text="OCR Scan Notice",
        )
        err.format_secondary_text(msg)
        err.run()
        err.destroy()

    def on_audit_draft(self, _):
        self.stop()
        raw = getattr(self, "raw_text", " ".join(self.words))
        if not raw.strip():
            return

        starts = getattr(self, "sentence_word_starts", None)
        report = audit_manuscript(raw, starts)
        c = report["counts"]

        dlg = Gtk.Dialog(title="Editorial Red-Pen Audit", parent=self, flags=0)
        dlg.set_default_size(640, 440)
        dlg.add_buttons(
            "Save Report (.txt)", 1,
            Gtk.STOCK_CLOSE, Gtk.ResponseType.CLOSE,
        )

        area = dlg.get_content_area()
        area.set_border_width(12)
        area.set_spacing(10)

        summary = Gtk.Label()
        summary.set_markup(
            f"<b>Scorecard — {GLib.markup_escape_text(getattr(self, 'source_name', 'Draft'))}</b>\n"
            f"Words: <b>{report['total_words']:,}</b>  |  "
            f"Sentences: <b>{report['total_sentences']:,}</b>  |  "
            f"Avg Length: <b>{report['avg_sentence_len']}</b> words\n"
            f"Passive Voice: <b>{c['passive']}</b>  |  "
            f"Filler Words: <b>{c['filler']}</b>  |  "
            f"Long (35+): <b>{c['long']}</b>  |  "
            f"Repeated: <b>{c['repeat']}</b>"
        )
        area.pack_start(summary, False, False, 0)

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)

        if not report["flags"]:
            ok_lbl = Gtk.Label(label="No editorial issues flagged — clean draft!")
            list_box.pack_start(ok_lbl, False, False, 12)
        else:
            for item in report["flags"][:150]:
                row = Gtk.Box(spacing=8)
                reasons_str = GLib.markup_escape_text(" • ".join(item["reasons"]))
                prev_str = GLib.markup_escape_text(item["preview"])

                txt_lbl = Gtk.Label()
                txt_lbl.set_xalign(0.0)
                txt_lbl.set_line_wrap(True)
                txt_lbl.set_max_width_chars(62)
                txt_lbl.set_markup(f"<span foreground='#FF6B6B'><b>{reasons_str}</b></span>\n<i>\"{prev_str}\"</i>")

                jump_btn = Gtk.Button(label="Jump")
                target_word = item["word_pos"]

                def make_jumper(w_idx):
                    def _jump(_btn):
                        self.jump_to_word(w_idx)
                        dlg.response(Gtk.ResponseType.CLOSE)
                    return _jump

                jump_btn.connect("clicked", make_jumper(target_word))
                row.pack_start(txt_lbl, True, True, 0)
                row.pack_start(jump_btn, False, False, 0)
                list_box.pack_start(row, False, False, 2)

        scroll.add(list_box)
        area.pack_start(scroll, True, True, 0)
        dlg.show_all()

        if dlg.run() == 1:
            fc = Gtk.FileChooserDialog(
                title="Save Editorial Audit Report",
                parent=self,
                action=Gtk.FileChooserAction.SAVE,
            )
            fc.add_buttons(
                Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
                Gtk.STOCK_SAVE, Gtk.ResponseType.OK,
            )
            fc.set_current_name("editorial_audit_report.txt")
            if fc.run() == Gtk.ResponseType.OK:
                out_path = fc.get_filename()
                with open(out_path, "w", encoding="utf-8") as f:
                    f.write(format_audit_report(getattr(self, "source_name", "Draft"), report))
            fc.destroy()

        dlg.destroy()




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

    def _themes_path(self):
        cfg_dir = os.path.expanduser("~/.config/gtk-speed-reader")
        os.makedirs(cfg_dir, exist_ok=True)
        return os.path.join(cfg_dir, "themes.json")

    def load_themes_json(self):
        path = self._themes_path()
        if not os.path.exists(path):
            self.save_themes_json()
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for name, cfg in data.items():
                if "words" in cfg and "style" in cfg:
                    self.themes[name] = cfg["words"]
                    self.theme_styles[name] = tuple(cfg["style"])
        except Exception:
            pass

    def save_themes_json(self):
        data = {}
        for name, words in self.themes.items():
            style = list(self.theme_styles.get(name, ("#121417", "#1C2026", "#4ECDC4")))
            data[name] = {"words": words, "style": style}
        try:
            with open(self._themes_path(), "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass

    def _rgba_to_hex(self, rgba):
        return "#{:02X}{:02X}{:02X}".format(
            int(round(rgba.red * 255)),
            int(round(rgba.green * 255)),
            int(round(rgba.blue * 255)),
        )

    def open_custom_theme_dialog(self):
        dlg = Gtk.Dialog(title="Create Custom Theme", parent=self, flags=0)
        dlg.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, "Save Theme", Gtk.ResponseType.OK)
        box = dlg.get_content_area()
        box.set_spacing(8)
        box.set_border_width(12)

        name_entry = Gtk.Entry()
        name_entry.set_text("My Custom Theme")
        box.pack_start(Gtk.Label(label="Theme Name:"), False, False, 0)
        box.pack_start(name_entry, False, False, 0)

        txt_btn = Gtk.ColorButton()
        bg_btn = Gtk.ColorButton()
        brd_btn = Gtk.ColorButton()

        c_txt, c_bg, c_brd = Gdk.RGBA(), Gdk.RGBA(), Gdk.RGBA()
        c_txt.parse("#72EFDD")
        c_bg.parse("#141824")
        c_brd.parse("#56CFE1")
        txt_btn.set_rgba(c_txt)
        bg_btn.set_rgba(c_bg)
        brd_btn.set_rgba(c_brd)

        for label_txt, btn in [
            ("Word Color:", txt_btn),
            ("Card Background:", bg_btn),
            ("Border Glow:", brd_btn),
        ]:
            row = Gtk.Box(spacing=8)
            row.pack_start(Gtk.Label(label=label_txt), True, True, 0)
            row.pack_start(btn, False, False, 0)
            box.pack_start(row, False, False, 0)

        dlg.show_all()
        resp = dlg.run()
        if resp == Gtk.ResponseType.OK:
            t_name = name_entry.get_text().strip() or "Custom Theme"
            w_hex = self._rgba_to_hex(txt_btn.get_rgba())
            b_hex = self._rgba_to_hex(bg_btn.get_rgba())
            g_hex = self._rgba_to_hex(brd_btn.get_rgba())

            is_new = t_name not in self.themes
            self.themes[t_name] = [w_hex]
            self.theme_styles[t_name] = (b_hex, b_hex, g_hex)
            self.save_themes_json()

            if is_new:
                insert_pos = len(self.themes) - 1
                self.theme_combo.insert_text(insert_pos, t_name)
            self.color_mode = t_name
            keys = list(self.themes.keys())
            if t_name in keys:
                self.theme_combo.set_active(keys.index(t_name))
        else:
            keys = list(self.themes.keys())
            if self.color_mode in keys:
                self.theme_combo.set_active(keys.index(self.color_mode))
        dlg.destroy()

    def set_color_theme(self, combo):
        text = combo.get_active_text()
        if not text:
            return
        if text == "+ Custom":
            self.open_custom_theme_dialog()
            return
        self.color_mode = text
        if not self.timer:
            self.show_words()
        self.canvas.queue_draw()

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

    def _hex_to_rgb(self, hex_color):
        h = hex_color.lstrip("#")
        return tuple(int(h[i:i+2], 16) / 255.0 for i in (0, 2, 4))

    def _rounded_rect(self, cr, x, y, w, h, r):
        cr.new_sub_path()
        cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
        cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
        cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
        cr.close_path()

    def on_draw_canvas(self, widget, cr):
        alloc = widget.get_allocation()
        w, h = alloc.width, alloc.height

        bg_hex, box_hex, border_hex = getattr(
            self, "theme_styles", {}
        ).get(self.color_mode, ("#121417", "#1C2026", "#4ECDC4"))

        # 1. Canvas backdrop
        cr.set_source_rgb(*self._hex_to_rgb(bg_hex))
        cr.rectangle(0, 0, w, h)
        cr.fill()

        # 2. Rounded word-box card
        pad = 12
        bx, by, bw, bh = pad, pad, max(40, w - pad * 2), max(40, h - pad * 2)
        self._rounded_rect(cr, bx, by, bw, bh, 14)
        cr.set_source_rgb(*self._hex_to_rgb(box_hex))
        cr.fill_preserve()

        # 3. Subtle glowing border
        r, g, b = self._hex_to_rgb(border_hex)
        cr.set_source_rgba(r, g, b, 0.45)
        cr.set_line_width(2.0)
        cr.stroke()

        # 4. Pango text layout
        layout = PangoCairo.create_layout(cr)
        layout.set_alignment(Pango.Alignment.CENTER)
        layout.set_wrap(Pango.WrapMode.WORD_CHAR)
        layout.set_width(int(max(200, w - 56) * Pango.SCALE))
        layout.set_height(int(max(120, h - 32) * Pango.SCALE))
        layout.set_markup(getattr(self, "current_markup", ""), -1)
        _, logical = layout.get_pixel_extents()
        x = 28.0 + getattr(self, "scroll_offset", 0.0)
        y = (h - logical.height) / 2.0
        cr.move_to(x, y)
        PangoCairo.show_layout(cr, layout)
        return False

    def update_status_bar(self):
        if not hasattr(self, "status_lbl"):
            return
        total_words = len(self.words)
        if total_words == 0:
            self.status_lbl.set_text("Chapter 1 | Page 0 / 0 | Line 0")
            return

        if self.sentence_mode:
            starts = getattr(self, "sentence_word_starts", [])
            word_pos = starts[self.idx] if self.idx < len(starts) else total_words
        else:
            word_pos = min(self.idx, total_words)

        curr_page = (word_pos // 250) + 1
        total_pages = max(1, (total_words + 249) // 250)
        curr_line = (word_pos // 12) + 1

        chapter_label = "Chapter 1"
        for ch_word_idx, ch_name in getattr(self, "chapters", []):
            if word_pos >= ch_word_idx:
                chapter_label = ch_name
            else:
                break

        self.status_lbl.set_text(f"{chapter_label} | Page {curr_page} / {total_pages} | Line {curr_line}")
    def on_status_clicked(self, widget, event):
        if self.timer or not self.words:
            return

        total_words = len(self.words)
        if self.sentence_mode:
            starts = getattr(self, "sentence_word_starts", [])
            word_pos = starts[self.idx] if self.idx < len(starts) else total_words
        else:
            word_pos = min(self.idx, total_words)

        rem_words = max(0, total_words - word_pos)
        est_mins = int(round(rem_words / max(1, self.wpm)))
        read_mins = int(self.session_seconds // 60)
        read_secs = int(self.session_seconds % 60)

        pop = Gtk.Popover()
        pop.set_relative_to(widget)
        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        vbox.set_border_width(12)

        stats_lbl = Gtk.Label()
        stats_lbl.set_markup(
            f"<b>Session Stats</b>\n"
            f"Words read: {self.session_words:,}  |  Time: {read_mins}m {read_secs}s\n"
            f"Est. remaining at {int(self.wpm)} WPM: ~{est_mins} min"
        )
        vbox.pack_start(stats_lbl, False, False, 0)

        chapters = getattr(self, "chapters", [(0, "Chapter 1")])
        if len(chapters) > 1:
            ch_combo = Gtk.ComboBoxText()
            for _, ch_name in chapters:
                ch_combo.append_text(ch_name)
            ch_combo.set_active(0)
            ch_btn = Gtk.Button(label="Jump to Chapter")

            def go_chapter(_):
                target_word = chapters[ch_combo.get_active()][0]
                self.jump_to_word(target_word)
                pop.popdown()

            ch_btn.connect("clicked", go_chapter)
            ch_row = Gtk.Box(spacing=6)
            ch_row.pack_start(ch_combo, True, True, 0)
            ch_row.pack_start(ch_btn, False, False, 0)
            vbox.pack_start(ch_row, False, False, 0)

        total_pages = max(1, (total_words + 249) // 250)
        curr_page = (word_pos // 250) + 1
        page_spin = Gtk.SpinButton.new_with_range(1, total_pages, 1)
        page_spin.set_value(curr_page)
        page_btn = Gtk.Button(label="Go to Page")

        def go_page(_):
            target_word = (int(page_spin.get_value()) - 1) * 250
            self.jump_to_word(target_word)
            pop.popdown()

        page_btn.connect("clicked", go_page)
        pg_row = Gtk.Box(spacing=6)
        pg_row.pack_start(Gtk.Label(label="Page:"), False, False, 0)
        pg_row.pack_start(page_spin, True, True, 0)
        pg_row.pack_start(page_btn, False, False, 0)
        vbox.pack_start(pg_row, False, False, 0)

        pop.add(vbox)
        pop.show_all()

    def jump_to_word(self, target_word):
        target_word = max(0, min(target_word, max(0, len(self.words) - 1)))
        if self.sentence_mode:
            starts = getattr(self, "sentence_word_starts", [])
            best = 0
            for i, s_word in enumerate(starts):
                if s_word <= target_word:
                    best = i
                else:
                    break
            self.idx = best
        else:
            self.idx = target_word
        self.show_words()


    def show_words(self):
        self.update_status_bar()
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
        self.session_words += sum(len(x.split()) for x in chunk_items)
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
            self.play_started_at = time.time()
            self.play_btn.set_label("Pause")
            self.timer = 1
            self.tick()

    def stop(self):
        if self.timer and getattr(self, "play_started_at", None):
            self.session_seconds += time.time() - self.play_started_at
            self.play_started_at = None
        if self.timer and self.timer != 1:
            GLib.source_remove(self.timer)
        self.timer = None
        self.play_btn.set_label("Play")
        self.save_bookmark()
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
        if event.keyval in (32, Gdk.KEY_AudioPlay, Gdk.KEY_AudioPause):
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
