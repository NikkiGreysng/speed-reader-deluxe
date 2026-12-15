Speed Reader V. 02.01 — Deluxe Edition
A fast, distraction-free, 100% offline GTK3 + PangoCairo speed reading, physical book OCR, and editorial auditing workstation built for Linux.
Read digital e-books directly from your file manager or Calibre library, snap physical book pages with your webcam, pipe text straight from your terminal, and audit your own writing—all inside one lightweight native desktop app.
Key Features

    Universal Input Pipeline: Open .epub, .docx, .pdf, and .txt files directly from your file manager (Open with Speed Reader), browse your ~/Calibre Library, or pipe text from any Linux command via stdin.
    Physical Book & Screenshot OCR: Capture physical pages from your webcam or load page screenshots with built-in offline Tesseract OCR (Scan Page) so you can speed-read print books without typing.
    Adaptive Cognitive Pacing Engine: Goes beyond flat metronome flashing—automatically adjusts dwell times for terminal punctuation, clause breaks, 8+ letter words, numbers, acronyms, a 20-word warm-up ramp, and post-rewind deceleration.
    60 FPS Smooth Glide & Multi-Mode Chunking: Switch seamlessly between classic RSVP flashing and hardware-smooth PangoCairo gliding across 1–5 word chunks, Random chunking, or 1–5 sentence mode with automatic font scaling.
    Smart Book Navigation & Persistent Memory: Auto-indexes chapters, displays virtual page/line progress, calculates live WPM reading ETAs, and saves SHA-256 content-hashed bookmarks so your place is remembered even if you move or rename files.
    Editorial Red-Pen Auditor (Audit Draft): Inspect manuscripts or piped drafts for passive voice, filler words, overly long sentences (35+ words), and repeated phrasing—complete with one-click jump-to-flag navigation and .txt report exports.
    Custom Themes & Zen Mode: Includes 6 built-in themes (Warm Sunset, Rainbow Dark, Cyber Neon, High Contrast, Monochrome White, Monochrome Black), a live + Custom color builder saved to themes.json, and fullscreen F11 Zen Mode.

How Speed Reader V2 Compares
Feature	Speed Reader V2 (Deluxe)	Spedread (GTK4)	Fast Reader (GTK)	CLI Tools (speedread / uniread)
Direct E-Book & Doc Imports
	✅ EPUB, PDF, DOCX, TXT + Calibre	❌ Paste / TXT only	❌ Paste / TXT only	⚠️ Basic (uniread only)
Physical Book & Image OCR
	✅ Built-in Webcam + Image OCR	❌ None	❌ None	❌ None
Unix stdin Piping
	✅ Native GUI pipe support	❌ GUI paste only	❌ GUI paste only	✅ Terminal-only
Adaptive Cognitive Pacing
	✅ Punctuation, length, warmup, rewind	❌ Fixed word delay	⚠️ Word-length formula only	❌ Fixed WPM
Chunk & Sentence Modes
	✅ 1–5 words, random, or 1–5 sentences	❌ 1 word at a time	⚠️ Multi-word only	❌ 1 word at a time
Chapter Index & Bookmarks
	✅ Auto-chapters + SHA-256 bookmarks	❌ None	❌ None	❌ None
Editorial / Draft Auditor
	✅ Built-in Red-Pen diagnostic tool	❌ None	❌ None	❌ None
Terminal Download & Quick Setup (Linux Mint / Ubuntu / Debian)
bash

git clone https://github.com && cd gtk-speed-reader && chmod +x setup_mint.sh && ./setup_mint.sh



(Or run python3 reader.py directly after installing python3-gi, tesseract-ocr, and Python dependencies.)
Usage Examples

    Launch the GUI:
    bash

    python3 reader.py

    Use code with caution.
    Open a book or document directly:
    bash

    python3 reader.py ~/Books/count_of_monte_cristo.epub

    Use code with caution.
    Pipe text from the terminal (stdin):
    bash

    echo "Hello from the Linux terminal pipe!" | python3 reader.py
    cat notes.txt | python3 reader.py

    Use code with caution.
    Read Libby / Library Books via Calibre:
        Import your library loans into Calibre (via DRM-free EPUB download or the community OverDrive Libby Calibre plugin).
        Click Open from Calibre in Speed Reader to jump straight into your ~/Calibre Library.

Keyboard Shortcuts
Key	Action
Space / Media Play-Pause
	Play or pause reading
Left Arrow
	Smart rewind (15+ words or previous sentence at relaxed pace)
Right Arrow
	Step forward one chunk/sentence
F11
	Toggle fullscreen Zen Mode
Esc
	Exit Zen Mode


<img width="1920" height="1080" alt="speedreader" src="https://github.com/user-attachments/assets/4a906dfb-0b12-4be4-b1aa-2fbaccc8448f" />


