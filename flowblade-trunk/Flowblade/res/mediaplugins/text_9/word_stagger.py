"""
    Copyright 2026 Flowblade Contributors, licensed under GPL3.
    See <http://www.gnu.org/licenses/> for license text.
"""
import math
from gi.repository import Pango

import fluxity


def _clamp01(t):
    if t < 0.0:
        return 0.0
    if t > 1.0:
        return 1.0
    return t


def _ease(t, mode):
    t = _clamp01(t)
    if mode == 1:  # Ease In Out Cubic
        if t < 0.5:
            return 4.0 * t * t * t
        return 1.0 - math.pow(-2.0 * t + 2.0, 3) / 2.0
    if mode == 2:  # Back Out (Pop)
        c1 = 1.4
        c3 = c1 + 1.0
        return 1.0 + c3 * math.pow(t - 1.0, 3) + c1 * math.pow(t - 1.0, 2)
    # Default 0: Ease Out Cubic
    return 1.0 - math.pow(1.0 - t, 3)


def _sub_progress(t, start, end):
    if end <= start:
        return 1.0 if t >= end else 0.0
    return _clamp01((t - start) / (end - start))


def _phase_raw(frame, length, frames_in, frames_out):
    frames_in = max(0, int(frames_in))
    frames_out = max(0, int(frames_out))
    total = frames_in + frames_out
    if total > 0 and total >= length:
        scale = float(max(1, length - 1)) / float(total)
        frames_in = int(frames_in * scale)
        frames_out = int(frames_out * scale)

    if frames_in > 0 and frame < frames_in:
        return float(frame) / float(frames_in), True
    if frames_out > 0 and frame >= length - frames_out:
        return float(length - 1 - frame) / float(frames_out), False
    return 1.0, True


def init_script(fctx):
    fctx.set_name("Word Stagger Rise")
    fctx.set_version(1)
    fctx.set_author("Flowblade Contributors")

    fctx.add_editor_group("Text")
    fctx.add_editor("Text", fluxity.EDITOR_TEXT_AREA, "MAKE EVERY\nFRAME COUNT")

    font_defaults = (
        "Liberation Sans", "Bold", 82, Pango.Alignment.CENTER, (1.0, 1.0, 1.0, 1.0),
        True, (0.0, 0.0, 0.0, 1.0), False, 2, True, (0.0, 0.0, 0.0),
        60, 3, 3, 6.0, None, fluxity.VERTICAL,
    )
    fctx.add_editor("Font", fluxity.EDITOR_PANGO_FONT, font_defaults)
    fctx.add_editor("Highlight Color", fluxity.EDITOR_COLOR, (0.98, 0.78, 0.18, 1.0))
    fctx.add_editor("Highlight Last Word", fluxity.EDITOR_CHECK_BOX, True)

    fctx.add_editor_group("Layout")
    fctx.add_editor("Pos X (%)", fluxity.EDITOR_FLOAT_RANGE, (50.0, 0.0, 100.0))
    fctx.add_editor("Pos Y (%)", fluxity.EDITOR_FLOAT_RANGE, (50.0, 0.0, 100.0))
    fctx.add_editor("Alignment", fluxity.EDITOR_OPTIONS, (1, ["Left", "Center", "Right"]))
    fctx.add_editor("Line Gap", fluxity.EDITOR_INT_RANGE, (18, 0, 100))

    fctx.add_editor_group("Animation")
    fctx.add_editor("Frames In", fluxity.EDITOR_INT_RANGE, (30, 0, 150))
    fctx.add_editor("Frames Out", fluxity.EDITOR_INT_RANGE, (18, 0, 150))
    fctx.add_editor("Overlap (%)", fluxity.EDITOR_INT_RANGE, (55, 0, 90))
    fctx.add_editor("Rise Distance (%)", fluxity.EDITOR_INT_RANGE, (85, 10, 200))
    fctx.add_editor("Easing", fluxity.EDITOR_OPTIONS, (0, ["Ease Out", "Ease In Out", "Back Out"]))
    fctx.add_editor("Fade", fluxity.EDITOR_CHECK_BOX, True)


def init_render(fctx):
    fctx.set_data_obj("font_data", fctx.get_editor_value("Font"))


def render_frame(frame, fctx, w, h):
    cr = fctx.get_frame_cr()
    length = fctx.get_length()

    raw_text = fctx.get_editor_value("Text")
    lines_words = []
    total_words = 0
    for line in raw_text.splitlines():
        words = [tok for tok in line.split() if len(tok) > 0]
        if len(words) > 0:
            lines_words.append(words)
            total_words += len(words)
    if total_words == 0:
        return

    raw_t, is_in = _phase_raw(
        frame, length,
        fctx.get_editor_value("Frames In"),
        fctx.get_editor_value("Frames Out"),
    )
    if raw_t <= 0.0:
        return

    font_data = fctx.get_data_obj("font_data")
    highlight_last = fctx.get_editor_value("Highlight Last Word")
    highlight_rgba = fctx.get_editor_value("Highlight Color")
    hi_font_data = list(font_data)
    hi_font_data[4] = highlight_rgba
    hi_font_data = tuple(hi_font_data)

    align = fctx.get_editor_value("Alignment")
    unit = float(h) / 1080.0
    line_gap = fctx.get_editor_value("Line Gap") * unit
    overlap = fctx.get_editor_value("Overlap (%)") / 100.0
    rise_frac = fctx.get_editor_value("Rise Distance (%)") / 100.0
    easing = fctx.get_editor_value("Easing")
    exit_mode = 0 if easing == 2 else easing
    fade_on = fctx.get_editor_value("Fade")

    # Measure space width once
    space_layout = fctx.create_text_layout(font_data)
    space_layout.create_pango_layout(cr, " ")
    space_w, line_h = space_layout.get_pixel_size()

    # Measure each word and line
    measured_lines = []
    max_line_w = 0.0
    word_idx = 0
    for words in lines_words:
        entries = []
        lw = 0.0
        lh = line_h
        for i, word in enumerate(words):
            is_last = (word_idx == total_words - 1) and highlight_last
            use_font = hi_font_data if is_last else font_data
            wl = fctx.create_text_layout(use_font)
            wl.create_pango_layout(cr, word)
            ww, wh = wl.get_pixel_size()
            entries.append((word, wl, ww, wh, word_idx))
            lw += ww
            if i < len(words) - 1:
                lw += space_w
            if wh > lh:
                lh = wh
            word_idx += 1
        measured_lines.append((entries, lw, lh))
        if lw > max_line_w:
            max_line_w = lw

    block_h = sum(lh for _e, _lw, lh in measured_lines) + line_gap * max(0, len(measured_lines) - 1)
    anchor_x = (fctx.get_editor_value("Pos X (%)") / 100.0) * w
    anchor_y = (fctx.get_editor_value("Pos Y (%)") / 100.0) * h
    cur_y = anchor_y - block_h / 2.0

    # Stagger math: each word gets duration d with overlap factor
    if total_words == 1:
        word_dur = 1.0
        word_step = 0.0
    else:
        step_factor = max(0.1, 1.0 - overlap)
        word_dur = 1.0 / (1.0 + step_factor * (total_words - 1))
        word_step = word_dur * step_factor

    for entries, lw, lh in measured_lines:
        if align == 1:
            cur_x = anchor_x - lw / 2.0
        elif align == 2:
            cur_x = anchor_x - lw
        else:
            cur_x = anchor_x

        for word, wl, ww, wh, idx in entries:
            w_start = idx * word_step
            w_end = min(1.0, w_start + word_dur)
            w_raw = _sub_progress(raw_t, w_start, w_end)
            if w_raw > 0.0:
                w_e = _ease(w_raw, easing if is_in else exit_mode)
                rise_px = wh * rise_frac
                draw_y = cur_y + (1.0 - w_e) * rise_px

                # Clip tightly to line slot so words rise up out of an invisible baseline
                cr.save()
                clip_pad = wh * 0.35
                cr.rectangle(0, cur_y - clip_pad, w, lh + clip_pad)
                cr.clip()
                wl.set_opacity(_clamp01(w_raw * 1.4) if fade_on else 1.0)
                wl.draw_layout(fctx, word, cr, cur_x, draw_y)
                cr.restore()

            cur_x += ww + space_w
        cur_y += lh + line_gap
