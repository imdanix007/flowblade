"""
    Copyright 2026 Flowblade Contributors, licensed under GPL3.
    See <http://www.gnu.org/licenses/> for license text.
"""
import math
import cairo
from gi.repository import Pango

import fluxity


def _clamp01(t):
    if t < 0.0:
        return 0.0
    if t > 1.0:
        return 1.0
    return t


def _ease_out_back(t):
    t = _clamp01(t)
    c1 = 1.45
    c3 = c1 + 1.0
    return 1.0 + c3 * math.pow(t - 1.0, 3) + c1 * math.pow(t - 1.0, 2)


def _ease(t, mode):
    t = _clamp01(t)
    if mode == 1:  # Ease In Out Cubic
        if t < 0.5:
            return 4.0 * t * t * t
        return 1.0 - math.pow(-2.0 * t + 2.0, 3) / 2.0
    if mode == 2:  # Back Out (Pop)
        return _ease_out_back(t)
    # Default 0: Ease Out Cubic
    return 1.0 - math.pow(1.0 - t, 3)


def _sub_progress(t, start, end):
    if end <= start:
        return 1.0 if t >= end else 0.0
    return _clamp01((t - start) / (end - start))


def _rounded_rect(cr, x, y, w, h, r):
    if w <= 0 or h <= 0:
        return
    r = max(0.0, min(r, w / 2.0, h / 2.0))
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2.0, 0.0)
    cr.arc(x + w - r, y + h - r, r, 0.0, math.pi / 2.0)
    cr.arc(x + r, y + h - r, r, math.pi / 2.0, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3.0 * math.pi / 2.0)
    cr.close_path()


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
    fctx.set_name("Callout Pill")
    fctx.set_version(1)
    fctx.set_author("Flowblade Contributors")

    fctx.add_editor_group("Text")
    fctx.add_editor("Label", fluxity.EDITOR_TEXT, "NEW FEATURE")

    label_font = (
        "Liberation Sans", "Bold", 40, Pango.Alignment.CENTER, (1.0, 1.0, 1.0, 1.0),
        True, (0.0, 0.0, 0.0, 1.0), False, 2, False, (0.0, 0.0, 0.0),
        50, 2, 2, 3.0, None, fluxity.VERTICAL,
    )
    fctx.add_editor("Font", fluxity.EDITOR_PANGO_FONT, label_font)

    fctx.add_editor_group("Style")
    fctx.add_editor("Pill Color", fluxity.EDITOR_COLOR, (0.09, 0.11, 0.16, 1.0))
    fctx.add_editor("Pill Opacity", fluxity.EDITOR_INT_RANGE, (92, 0, 100))
    fctx.add_editor("Show Border", fluxity.EDITOR_CHECK_BOX, True)
    fctx.add_editor("Border Color", fluxity.EDITOR_COLOR, (0.28, 0.72, 0.98, 1.0))
    fctx.add_editor("Border Width", fluxity.EDITOR_INT_RANGE, (3, 1, 16))
    fctx.add_editor("Show Accent Dot", fluxity.EDITOR_CHECK_BOX, True)
    fctx.add_editor("Padding X", fluxity.EDITOR_INT_RANGE, (32, 8, 100))
    fctx.add_editor("Padding Y", fluxity.EDITOR_INT_RANGE, (16, 6, 60))

    fctx.add_editor_group("Layout")
    fctx.add_editor("Pos X (%)", fluxity.EDITOR_FLOAT_RANGE, (50.0, 0.0, 100.0))
    fctx.add_editor("Pos Y (%)", fluxity.EDITOR_FLOAT_RANGE, (80.0, 0.0, 100.0))

    fctx.add_editor_group("Animation")
    fctx.add_editor("Frames In", fluxity.EDITOR_INT_RANGE, (22, 0, 120))
    fctx.add_editor("Frames Out", fluxity.EDITOR_INT_RANGE, (16, 0, 120))
    fctx.add_editor("Easing", fluxity.EDITOR_OPTIONS, (2, ["Ease Out", "Ease In Out", "Back Out (Pop)"]))


def init_render(fctx):
    fctx.set_data_obj("font_data", fctx.get_editor_value("Font"))


def render_frame(frame, fctx, w, h):
    cr = fctx.get_frame_cr()
    length = fctx.get_length()

    label = fctx.get_editor_value("Label")
    if len(label.strip()) == 0:
        return

    raw_t, is_in = _phase_raw(
        frame, length,
        fctx.get_editor_value("Frames In"),
        fctx.get_editor_value("Frames Out"),
    )
    if raw_t <= 0.0:
        return

    easing = fctx.get_editor_value("Easing")
    exit_mode = 0 if easing == 2 else easing
    mode = easing if is_in else exit_mode

    dot_t = _ease(_sub_progress(raw_t, 0.0, 0.35), mode)
    pill_t = _ease(_sub_progress(raw_t, 0.15, 0.80), mode)
    text_t = _ease(_sub_progress(raw_t, 0.38, 1.0), 0)
    fade_t = _clamp01(_sub_progress(raw_t, 0.38, 0.90))

    unit = float(h) / 1080.0
    pad_x = fctx.get_editor_value("Padding X") * unit
    pad_y = fctx.get_editor_value("Padding Y") * unit
    show_dot = fctx.get_editor_value("Show Accent Dot")
    show_border = fctx.get_editor_value("Show Border")
    border_w = fctx.get_editor_value("Border Width") * unit
    border_color = fctx.get_editor_value("Border Color")
    pill_rgba = fctx.get_editor_value("Pill Color")
    pill_alpha = (fctx.get_editor_value("Pill Opacity") / 100.0) * pill_rgba[3]

    layout = fctx.create_text_layout(fctx.get_data_obj("font_data"))
    layout.create_pango_layout(cr, label)
    tw, th = layout.get_pixel_size()

    dot_r = max(4.0, th * 0.22) if show_dot else 0.0
    dot_gap = (th * 0.35) if show_dot else 0.0
    dot_reserve = (dot_r * 2.0 + dot_gap) if show_dot else 0.0

    full_h = th + pad_y * 2.0
    full_w = max(full_h, tw + dot_reserve + pad_x * 2.0)
    cx = (fctx.get_editor_value("Pos X (%)") / 100.0) * w
    cy = (fctx.get_editor_value("Pos Y (%)") / 100.0) * h

    # Start from a circle of diameter full_h, then expand smoothly into a full pill
    cur_scale = max(0.01, _clamp01(dot_t))
    cur_h = full_h * cur_scale
    cur_w = max(cur_h, cur_h + (full_w - full_h) * max(0.0, pill_t))
    pill_x = cx - cur_w / 2.0
    pill_y = cy - cur_h / 2.0
    radius = cur_h / 2.0

    # Pill background
    cr.save()
    _rounded_rect(cr, pill_x, pill_y, cur_w, cur_h, radius)
    cr.set_source_rgba(pill_rgba[0], pill_rgba[1], pill_rgba[2], pill_alpha * _clamp01(raw_t * 3.0))
    cr.fill()
    cr.restore()

    # Optional border
    if show_border and dot_t > 0.01:
        cr.save()
        _rounded_rect(cr, pill_x, pill_y, cur_w, cur_h, radius)
        cr.set_source_rgba(border_color[0], border_color[1], border_color[2], border_color[3] * _clamp01(raw_t * 3.0))
        cr.set_line_width(border_w)
        cr.stroke()
        cr.restore()

    # Clip contents inside the expanding pill
    cr.save()
    _rounded_rect(cr, pill_x, pill_y, cur_w, cur_h, radius)
    cr.clip()

    content_left = cx - (tw + dot_reserve) / 2.0
    if show_dot and dot_t > 0.0:
        # Dot sits at pill center while circular, then glides left with the text
        rest_dot_cx = content_left + dot_r
        cur_dot_cx = cx + (rest_dot_cx - cx) * _clamp01(pill_t)
        cr.save()
        cr.arc(cur_dot_cx, cy, dot_r * cur_scale, 0.0, 2.0 * math.pi)
        cr.set_source_rgba(border_color[0], border_color[1], border_color[2], border_color[3])
        cr.fill()
        cr.restore()

    if fade_t > 0.0:
        text_x = content_left + dot_reserve + (1.0 - text_t) * (16.0 * unit)
        text_y = cy - th / 2.0
        layout.set_opacity(fade_t)
        layout.draw_layout(fctx, label, cr, text_x, text_y)

    cr.restore()
