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
    if mode == 1:  # Ease Out Cubic
        return 1.0 - math.pow(1.0 - t, 3)
    if mode == 2:  # Linear
        return t
    # Default 0: Ease In Out Cubic
    if t < 0.5:
        return 4.0 * t * t * t
    return 1.0 - math.pow(-2.0 * t + 2.0, 3) / 2.0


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
    fctx.set_name("Mask Wipe Title")
    fctx.set_version(1)
    fctx.set_author("Flowblade Contributors")

    fctx.add_editor_group("Text")
    fctx.add_editor("Title", fluxity.EDITOR_TEXT, "CHAPTER ONE")
    fctx.add_editor("Subtitle", fluxity.EDITOR_TEXT, "Clean bar-wipe reveal")

    title_font = (
        "Liberation Sans", "Bold", 88, Pango.Alignment.CENTER, (1.0, 1.0, 1.0, 1.0),
        True, (0.0, 0.0, 0.0, 1.0), False, 2, True, (0.0, 0.0, 0.0),
        55, 3, 3, 6.0, None, fluxity.VERTICAL,
    )
    subtitle_font = (
        "Liberation Sans", "Regular", 34, Pango.Alignment.CENTER, (0.86, 0.90, 0.95, 1.0),
        True, (0.0, 0.0, 0.0, 1.0), False, 2, True, (0.0, 0.0, 0.0),
        50, 2, 2, 4.0, None, fluxity.VERTICAL,
    )
    fctx.add_editor("Title Font", fluxity.EDITOR_PANGO_FONT, title_font)
    fctx.add_editor("Subtitle Font", fluxity.EDITOR_PANGO_FONT, subtitle_font)

    fctx.add_editor_group("Style")
    fctx.add_editor("Bar Color", fluxity.EDITOR_COLOR, (0.96, 0.32, 0.36, 1.0))
    fctx.add_editor("Bar Width", fluxity.EDITOR_INT_RANGE, (14, 2, 60))
    fctx.add_editor("Padding X", fluxity.EDITOR_INT_RANGE, (20, 0, 80))
    fctx.add_editor("Padding Y", fluxity.EDITOR_INT_RANGE, (14, 0, 60))
    fctx.add_editor("Line Gap", fluxity.EDITOR_INT_RANGE, (16, 0, 80))
    fctx.add_editor("Bar Mode", fluxity.EDITOR_OPTIONS, (0, ["Sweep Block", "Leading Line"]))

    fctx.add_editor_group("Layout")
    fctx.add_editor("Pos X (%)", fluxity.EDITOR_FLOAT_RANGE, (50.0, 0.0, 100.0))
    fctx.add_editor("Pos Y (%)", fluxity.EDITOR_FLOAT_RANGE, (50.0, 0.0, 100.0))
    fctx.add_editor("Direction", fluxity.EDITOR_OPTIONS, (0, ["Left to Right", "Right to Left"]))

    fctx.add_editor_group("Animation")
    fctx.add_editor("Frames In", fluxity.EDITOR_INT_RANGE, (26, 0, 120))
    fctx.add_editor("Frames Out", fluxity.EDITOR_INT_RANGE, (20, 0, 120))
    fctx.add_editor("Easing", fluxity.EDITOR_OPTIONS, (0, ["Ease In Out", "Ease Out", "Linear"]))


def init_render(fctx):
    fctx.set_data_obj("title_font", fctx.get_editor_value("Title Font"))
    fctx.set_data_obj("subtitle_font", fctx.get_editor_value("Subtitle Font"))


def render_frame(frame, fctx, w, h):
    cr = fctx.get_frame_cr()
    length = fctx.get_length()

    title = fctx.get_editor_value("Title")
    subtitle = fctx.get_editor_value("Subtitle")
    has_sub = len(subtitle.strip()) > 0
    if len(title.strip()) == 0 and not has_sub:
        return

    raw_t, _is_in = _phase_raw(
        frame, length,
        fctx.get_editor_value("Frames In"),
        fctx.get_editor_value("Frames Out"),
    )
    if raw_t <= 0.0:
        return

    easing = fctx.get_editor_value("Easing")
    direction = fctx.get_editor_value("Direction")  # 0=L->R, 1=R->L
    bar_mode = fctx.get_editor_value("Bar Mode")    # 0=Sweep Block, 1=Leading Line
    bar_color = fctx.get_editor_value("Bar Color")

    unit = float(h) / 1080.0
    bar_w = fctx.get_editor_value("Bar Width") * unit
    pad_x = fctx.get_editor_value("Padding X") * unit
    pad_y = fctx.get_editor_value("Padding Y") * unit
    line_gap = fctx.get_editor_value("Line Gap") * unit

    title_layout = fctx.create_text_layout(fctx.get_data_obj("title_font"))
    title_layout.create_pango_layout(cr, title)
    tw, th = title_layout.get_pixel_size()

    if has_sub:
        sub_layout = fctx.create_text_layout(fctx.get_data_obj("subtitle_font"))
        sub_layout.create_pango_layout(cr, subtitle)
        sw, sh = sub_layout.get_pixel_size()
        block_w = max(tw, sw)
        block_h = th + line_gap + sh
    else:
        sub_layout = None
        sw, sh = 0, 0
        block_w = tw
        block_h = th

    cx = (fctx.get_editor_value("Pos X (%)") / 100.0) * w
    cy = (fctx.get_editor_value("Pos Y (%)") / 100.0) * h
    left_x = cx - block_w / 2.0 - pad_x
    top_y = cy - block_h / 2.0 - pad_y
    area_w = block_w + pad_x * 2.0
    area_h = block_h + pad_y * 2.0

    title_x = cx - tw / 2.0
    title_y = cy - block_h / 2.0
    sub_x = cx - sw / 2.0
    sub_y = title_y + th + line_gap

    if bar_mode == 0:
        # Phase A (0..0.5): solid block wipes across to cover area
        # Phase B (0.5..1.0): block sweeps off leaving text revealed behind
        cover_t = _ease(_sub_progress(raw_t, 0.0, 0.50), easing)
        reveal_t = _ease(_sub_progress(raw_t, 0.50, 1.0), easing)

        if raw_t >= 0.50:
            cr.save()
            if direction == 0:
                cr.rectangle(left_x, top_y, area_w * reveal_t, area_h)
            else:
                rw = area_w * reveal_t
                cr.rectangle(left_x + area_w - rw, top_y, rw, area_h)
            cr.clip()
            title_layout.draw_layout(fctx, title, cr, title_x, title_y)
            if has_sub:
                sub_layout.draw_layout(fctx, subtitle, cr, sub_x, sub_y)
            cr.restore()

        # Draw sweeping block over the unrevealed portion
        if direction == 0:
            bx = left_x + area_w * reveal_t
            bw = area_w * (cover_t - reveal_t)
        else:
            bx = left_x + area_w * (1.0 - cover_t)
            bw = area_w * (cover_t - reveal_t)
        if bw > 0.5:
            cr.save()
            cr.set_source_rgba(bar_color[0], bar_color[1], bar_color[2], bar_color[3])
            cr.rectangle(bx, top_y, bw, area_h)
            cr.fill()
            cr.restore()
    else:
        # Leading Line mode: thin accent bar sweeps across revealing text directly behind it
        sweep_t = _ease(_sub_progress(raw_t, 0.0, 0.90), easing)
        bar_fade = 1.0 - _ease(_sub_progress(raw_t, 0.85, 1.0), 1)

        if sweep_t > 0.0:
            cr.save()
            if direction == 0:
                rw = area_w * sweep_t
                cr.rectangle(left_x, top_y, rw, area_h)
                bar_x = left_x + rw - bar_w / 2.0
            else:
                rw = area_w * sweep_t
                cr.rectangle(left_x + area_w - rw, top_y, rw, area_h)
                bar_x = left_x + area_w - rw - bar_w / 2.0
            cr.clip()
            title_layout.draw_layout(fctx, title, cr, title_x, title_y)
            if has_sub:
                sub_layout.draw_layout(fctx, subtitle, cr, sub_x, sub_y)
            cr.restore()

            if bar_fade > 0.01:
                cr.save()
                cr.set_source_rgba(bar_color[0], bar_color[1], bar_color[2], bar_color[3] * bar_fade)
                cr.rectangle(bar_x, top_y, bar_w, area_h)
                cr.fill()
                cr.restore()
