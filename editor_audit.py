import re

FILLER_WORDS = {
    "very", "really", "just", "actually", "basically", "literally",
    "quite", "simply", "totally", "completely", "suddenly", "somewhat",
    "perhaps", "maybe", "apparently", "obviously",
}

PASSIVE_RE = re.compile(
    r"\b(?:am|is|are|was|were|be|been|being)\s+(?:\w+ly\s+)?(\w+(?:ed|en|wn|nt|lt|pt|ft))\b",
    re.IGNORECASE,
)

REPEAT_RE = re.compile(r"\b(\w+)\s+\1\b", re.IGNORECASE)


def audit_manuscript(text, word_starts=None):
    """
    Scans loaded text for passive voice, weak filler words, repeated words,
    and marathon sentences (35+ words).
    Returns a dict with summary counts and flagged sentence entries.
    """
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]
    if not sentences:
        return {
            "total_words": 0,
            "total_sentences": 0,
            "avg_sentence_len": 0.0,
            "counts": {"passive": 0, "filler": 0, "repeat": 0, "long": 0},
            "flags": [],
        }

    counts = {"passive": 0, "filler": 0, "repeat": 0, "long": 0}
    flags = []
    total_words = 0

    for idx, sent in enumerate(sentences):
        words = sent.split()
        w_count = len(words)
        total_words += w_count
        reasons = []

        # 1. Marathon sentences (35+ words)
        if w_count >= 35:
            counts["long"] += 1
            reasons.append(f"Long sentence ({w_count} words)")

        # 2. Passive voice check
        passives = PASSIVE_RE.findall(sent)
        if passives:
            counts["passive"] += len(passives)
            reasons.append(f"Passive voice ({', '.join(passives[:2])})")

        # 3. Weak filler / crutch words
        clean_tokens = [re.sub(r"^\W+|\W+$", "", w).lower() for w in words]
        found_fillers = [w for w in clean_tokens if w in FILLER_WORDS]
        if found_fillers:
            counts["filler"] += len(found_fillers)
            unique_f = list(dict.fromkeys(found_fillers))
            reasons.append(f"Filler words ({', '.join(unique_f[:3])})")

        # 4. Accidental consecutive duplicate words ("the the")
        repeats = REPEAT_RE.findall(sent)
        if repeats:
            counts["repeat"] += len(repeats)
            reasons.append(f"Repeated word ('{repeats[0]}')")

        if reasons:
            word_pos = word_starts[idx] if (word_starts and idx < len(word_starts)) else 0
            preview = sent if len(sent) <= 135 else sent[:132].rstrip() + "..."
            flags.append({
                "sentence_idx": idx,
                "word_pos": word_pos,
                "reasons": reasons,
                "preview": preview,
            })

    avg_len = round(total_words / max(1, len(sentences)), 1)
    return {
        "total_words": total_words,
        "total_sentences": len(sentences),
        "avg_sentence_len": avg_len,
        "counts": counts,
        "flags": flags,
    }


def format_audit_report(source_name, report):
    c = report["counts"]
    lines = [
        f"EDITORIAL AUDIT REPORT: {source_name}",
        "=" * 52,
        f"Total Words: {report['total_words']:,}  |  Sentences: {report['total_sentences']:,}  |  Avg Length: {report['avg_sentence_len']} words",
        f"Passive Voice: {c['passive']}  |  Filler Words: {c['filler']}  |  Long Sentences (35+): {c['long']}  |  Repeated Words: {c['repeat']}",
        "=" * 52,
        "",
    ]
    if not report["flags"]:
        lines.append("No editorial issues flagged. Clean draft!")
    else:
        for i, item in enumerate(report["flags"], 1):
            lines.append(f"{i}. [{'; '.join(item['reasons'])}]")
            lines.append(f"   \"{item['preview']}\"")
            lines.append("")
    return "\n".join(lines)


