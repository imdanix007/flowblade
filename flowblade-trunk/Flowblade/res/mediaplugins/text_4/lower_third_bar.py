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


def _ease(t, mode):
    t = _clamp01(t)
    if mode == 1:  # Ease In Out Cubic
        if t < 0.5:
            return 4.0 * t * t * t
        return 1.0 - math.pow(-2.0 * t + 2.0, 3) / 2.0
    if mode == 2:  # Linear
        return t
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


def _phase_progress(frame, length, frames_in, frames_out):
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
    fctx.set_name("Lower Third Bar")
    fctx.set_version(1)
    fctx.set_author("Flowblade Contributors")

    fctx.add_editor_group("Text")
    fctx.add_editor("Title", fluxity.EDITOR_TEXT, "JANE DOE")
    fctx.add_editor("Subtitle", fluxity.EDITOR_TEXT, "Creative Director")

    title_font = (
        "Liberation Sans", "Bold", 52, Pango.Alignment.LEFT, (1.0, 1.0, 1.0, 1.0),
        True, (0.0, 0.0, 0.0, 1.0), False, 2, False, (0.0, 0.0, 0.0),
        60, 2, 2, 0.0, None, fluxity.VERTICAL,
    )
    subtitle_font = (
        "Liberation Sans", "Regular", 30, Pango.Alignment.LEFT, (0.88, 0.91, 0.95, 1.0),
        True, (0.0, 0.0, 0.0, 1.0), False, 2, False, (0.0, 0.0, 0.0),
        60, 2, 2, 0.0, None, fluxity.VERTICAL,
    )
    fctx.add_editor("Title Font", fluxity.EDITOR_PANGO_FONT, title_font)
    fctx.add_editor("Subtitle Font", fluxity.EDITOR_PANGO_FONT, subtitle_font)

    fctx.add_editor_group("Style")
    fctx.add_editor("Accent Color", fluxity.EDITOR_COLOR, (0.18, 0.56, 0.98, 1.0))
    fctx.add_editor("Bar Width", fluxity.EDITOR_INT_RANGE, (10, 2, 40))
    fctx.add_editor("Show Background", fluxity.EDITOR_CHECK_BOX, True)
    fctx.add_editor("Background Color", fluxity.EDITOR_COLOR, (0.06, 0.08, 0.12, 1.0))
    fctx.add_editor("Background Opacity", fluxity.EDITOR_INT_RANGE, (85, 0, 100))
    fctx.add_editor("Padding X", fluxity.EDITOR_INT_RANGE, (24, 4, 80))
    fctx.add_editor("Padding Y", fluxity.EDITOR_INT_RANGE, (16, 4, 60))
    fctx.add_editor("Corner Radius", fluxity.EDITOR_INT_RANGE, (6, 0, 40))
    fctx.add_editor("Line Gap", fluxity.EDITOR_INT_RANGE, (6, 0, 40))

    fctx.add_editor_group("Layout")
    fctx.add_editor("Pos X (%)", fluxity.EDITOR_FLOAT_RANGE, (6.0, 0.0, 100.0))
    fctx.add_editor("Pos Y (%)", fluxity.EDITOR_FLOAT_RANGE, (82.0, 0.0, 100.0))
    fctx.add_editor("Side", fluxity.EDITOR_OPTIONS, (0, ["Left", "Right"]))

    fctx.add_editor_group("Animation")
    fctx.add_editor("Frames In", fluxity.EDITOR_INT_RANGE, (24, 0, 120))
    fctx.add_editor("Frames Out", fluxity.EDITOR_INT_RANGE, (18, 0, 120))
    fctx.add_editor("Easing", fluxity.EDITOR_OPTIONS, (0, ["Ease Out", "Ease In Out", "Linear"]))
    fctx.add_editor("Fade Text", fluxity.EDITOR_CHECK_BOX, True)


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

    frames_in = fctx.get_editor_value("Frames In")
    frames_out = fctx.get_editor_value("Frames Out")
    easing = fctx.get_editor_value("Easing")
    fade_text = fctx.get_editor_value("Fade Text")

    raw_t, _is_in = _phase_progress(frame, length, frames_in, frames_out)
    if raw_t <= 0.0:
        return

    bar_t = _ease(_sub_progress(raw_t, 0.0, 0.35), easing)
    card_t = _ease(_sub_progress(raw_t, 0.15, 0.65), easing)
    title_t = _ease(_sub_progress(raw_t, 0.25, 0.85), easing)
    sub_t = _ease(_sub_progress(raw_t, 0.40, 1.0), easing)

    unit = float(h) / 1080.0
    bar_w = fctx.get_editor_value("Bar Width") * unit
    pad_x = fctx.get_editor_value("Padding X") * unit
    pad_y = fctx.get_editor_value("Padding Y") * unit
    radius = fctx.get_editor_value("Corner Radius") * unit
    line_gap = fctx.get_editor_value("Line Gap") * unit

    side = fctx.get_editor_value("Side")  # 0 = Left, 1 = Right
    accent = fctx.get_editor_value("Accent Color")
    show_bg = fctx.get_editor_value("Show Background")
    bg_rgba = fctx.get_editor_value("Background Color")
    bg_alpha = (fctx.get_editor_value("Background Opacity") / 100.0) * bg_rgba[3]

    title_layout = fctx.create_text_layout(fctx.get_data_obj("title_font"))
    title_layout.create_pango_layout(cr, title)
    tw, th = title_layout.get_pixel_size()

    if has_sub:
        sub_layout = fctx.create_text_layout(fctx.get_data_obj("subtitle_font"))
        sub_layout.create_pango_layout(cr, subtitle)
        sw, sh = sub_layout.get_pixel_size()
        text_w = max(tw, sw)
        text_h = th + line_gap + sh
    else:
        sub_layout = None
        sw, sh = 0, 0
        text_w = tw
        text_h = th

    card_w = text_w + pad_x * 2.0
    box_h = text_h + pad_y * 2.0
    total_w = bar_w + card_w

    pos_x = (fctx.get_editor_value("Pos X (%)") / 100.0) * w
    pos_y = (fctx.get_editor_value("Pos Y (%)") / 100.0) * h
    if side == 1:
        box_x = pos_x - total_w
        bar_x = box_x + card_w
        card_x = box_x
    else:
        box_x = pos_x
        bar_x = box_x
        card_x = box_x + bar_w
    box_y = pos_y - box_h / 2.0

    # Background card wipes out from the accent bar
    if show_bg and card_t > 0.0:
        cr.save()
        if side == 0:
            clip_x = card_x
            clip_w = card_w * card_t
        else:
            clip_w = card_w * card_t
            clip_x = card_x + card_w - clip_w
        cr.rectangle(clip_x, box_y, clip_w, box_h)
        cr.clip()
        _rounded_rect(cr, box_x, box_y, total_w, box_h, radius)
        cr.set_source_rgba(bg_rgba[0], bg_rgba[1], bg_rgba[2], bg_alpha)
        cr.fill()
        cr.restore()

    # Accent bar grows vertically from its center
    if bar_t > 0.0:
        cur_bh = box_h * bar_t
        cur_by = box_y + (box_h - cur_bh) / 2.0
        cr.save()
        cr.rectangle(bar_x, cur_by, bar_w, cur_bh)
        cr.set_source_rgba(accent[0], accent[1], accent[2], accent[3])
        cr.fill()
        cr.restore()

    # Text slides out from behind the accent bar inside clipped card bounds
    cr.save()
    cr.rectangle(card_x, box_y, card_w, box_h)
    cr.clip()

    if side == 0:
        title_rest_x = card_x + pad_x
        title_draw_x = title_rest_x - (1.0 - title_t) * (tw + pad_x)
    else:
        title_rest_x = card_x + card_w - pad_x - tw
        title_draw_x = title_rest_x + (1.0 - title_t) * (tw + pad_x)

    title_y = box_y + pad_y
    if title_t > 0.0:
        title_layout.set_opacity(title_t if fade_text else 1.0)
        title_layout.draw_layout(fctx, title, cr, title_draw_x, title_y)

    if has_sub and sub_t > 0.0:
        if side == 0:
            sub_rest_x = card_x + pad_x
            sub_draw_x = sub_rest_x - (1.0 - sub_t) * (sw + pad_x)
        else:
            sub_rest_x = card_x + card_w - pad_x - sw
            sub_draw_x = sub_rest_x + (1.0 - sub_t) * (sw + pad_x)
        sub_y = title_y + th + line_gap
        sub_layout.set_opacity(sub_t if fade_text else 1.0)
        sub_layout.draw_layout(fctx, subtitle, cr, sub_draw_x, sub_y)

    cr.restore()
