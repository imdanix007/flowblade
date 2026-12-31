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
    if mode == 2:  # Linear
        return t
    return 1.0 - math.pow(1.0 - t, 3)


def _sub_progress(t, start, end):
    if end <= start:
        return 1.0 if t >= end else 0.0
    return _clamp01((t - start) / (end - start))


def _phase_progress(frame, length, frames_in, frames_out):
    frames_in = max(0, int(frames_in))
    frames_out = max(0, int(frames_out))
    total = frames_in + frames_out
    if total > 0 and total >= length:
        scale = float(max(1, length - 1)) / float(total)
        frames_in = int(frames_in * scale)
        frames_out = int(frames_out * scale)

    if frames_in > 0 and frame < frames_in:
        return float(frame) / float(frames_in)
    if frames_out > 0 and frame >= length - frames_out:
        return float(length - 1 - frame) / float(frames_out)
    return 1.0


def init_script(fctx):
    fctx.set_name("Lower Third Split Line")
    fctx.set_version(1)
    fctx.set_author("Flowblade Contributors")

    fctx.add_editor_group("Text")
    fctx.add_editor("Title", fluxity.EDITOR_TEXT, "ALEX RIVERA")
    fctx.add_editor("Subtitle", fluxity.EDITOR_TEXT, "Lead Cinematographer")

    title_font = (
        "Liberation Sans", "Bold", 54, Pango.Alignment.LEFT, (1.0, 1.0, 1.0, 1.0),
        True, (0.0, 0.0, 0.0, 1.0), False, 2, True, (0.0, 0.0, 0.0),
        55, 2, 2, 4.0, None, fluxity.VERTICAL,
    )
    subtitle_font = (
        "Liberation Sans", "Regular", 28, Pango.Alignment.LEFT, (0.90, 0.92, 0.96, 1.0),
        True, (0.0, 0.0, 0.0, 1.0), False, 2, True, (0.0, 0.0, 0.0),
        55, 2, 2, 4.0, None, fluxity.VERTICAL,
    )
    fctx.add_editor("Title Font", fluxity.EDITOR_PANGO_FONT, title_font)
    fctx.add_editor("Subtitle Font", fluxity.EDITOR_PANGO_FONT, subtitle_font)

    fctx.add_editor_group("Style")
    fctx.add_editor("Line Color", fluxity.EDITOR_COLOR, (0.98, 0.72, 0.16, 1.0))
    fctx.add_editor("Line Thickness", fluxity.EDITOR_INT_RANGE, (4, 1, 20))
    fctx.add_editor("Line Gap", fluxity.EDITOR_INT_RANGE, (12, 2, 40))
    fctx.add_editor("Show Background", fluxity.EDITOR_CHECK_BOX, True)
    fctx.add_editor("Background Color", fluxity.EDITOR_COLOR, (0.05, 0.07, 0.10, 1.0))
    fctx.add_editor("Background Opacity", fluxity.EDITOR_INT_RANGE, (60, 0, 100))
    fctx.add_editor("Padding", fluxity.EDITOR_INT_RANGE, (18, 0, 60))

    fctx.add_editor_group("Layout")
    fctx.add_editor("Pos X (%)", fluxity.EDITOR_FLOAT_RANGE, (6.0, 0.0, 100.0))
    fctx.add_editor("Pos Y (%)", fluxity.EDITOR_FLOAT_RANGE, (82.0, 0.0, 100.0))
    fctx.add_editor("Alignment", fluxity.EDITOR_OPTIONS, (0, ["Left", "Center", "Right"]))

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

    easing = fctx.get_editor_value("Easing")
    raw_t = _phase_progress(
        frame, length,
        fctx.get_editor_value("Frames In"),
        fctx.get_editor_value("Frames Out"),
    )
    if raw_t <= 0.0:
        return

    line_t = _ease(_sub_progress(raw_t, 0.0, 0.45), easing)
    bg_t = _ease(_sub_progress(raw_t, 0.15, 0.70), easing)
    title_t = _ease(_sub_progress(raw_t, 0.25, 0.90), easing)
    sub_t = _ease(_sub_progress(raw_t, 0.35, 1.0), easing)
    fade_text = fctx.get_editor_value("Fade Text")

    unit = float(h) / 1080.0
    line_thick = fctx.get_editor_value("Line Thickness") * unit
    line_gap = fctx.get_editor_value("Line Gap") * unit
    pad = fctx.get_editor_value("Padding") * unit
    line_color = fctx.get_editor_value("Line Color")
    show_bg = fctx.get_editor_value("Show Background")
    bg_rgba = fctx.get_editor_value("Background Color")
    bg_alpha = (fctx.get_editor_value("Background Opacity") / 100.0) * bg_rgba[3]
    align = fctx.get_editor_value("Alignment")  # 0=Left, 1=Center, 2=Right

    title_layout = fctx.create_text_layout(fctx.get_data_obj("title_font"))
    title_layout.create_pango_layout(cr, title)
    tw, th = title_layout.get_pixel_size()

    if has_sub:
        sub_layout = fctx.create_text_layout(fctx.get_data_obj("subtitle_font"))
        sub_layout.create_pango_layout(cr, subtitle)
        sw, sh = sub_layout.get_pixel_size()
    else:
        sub_layout = None
        sw, sh = 0, 0

    content_w = max(tw, sw)
    line_y = (fctx.get_editor_value("Pos Y (%)") / 100.0) * h
    anchor_x = (fctx.get_editor_value("Pos X (%)") / 100.0) * w

    if align == 1:  # Center
        left_x = anchor_x - content_w / 2.0
        title_x = anchor_x - tw / 2.0
        sub_x = anchor_x - sw / 2.0
    elif align == 2:  # Right
        left_x = anchor_x - content_w
        title_x = anchor_x - tw
        sub_x = anchor_x - sw
    else:  # Left
        left_x = anchor_x
        title_x = anchor_x
        sub_x = anchor_x

    # Translucent backdrop behind text block
    if show_bg and bg_t > 0.0:
        bg_top = line_y - line_gap - th - pad
        bg_bottom = (line_y + line_thick + line_gap + sh + pad) if has_sub else (line_y + line_thick + pad)
        cr.save()
        cr.set_source_rgba(bg_rgba[0], bg_rgba[1], bg_rgba[2], bg_alpha * bg_t)
        cr.rectangle(left_x - pad, bg_top, content_w + pad * 2.0, bg_bottom - bg_top)
        cr.fill()
        cr.restore()

    # Title rises up from behind the divider line (clipped above line)
    if title_t > 0.0:
        cr.save()
        cr.rectangle(0, 0, w, line_y)
        cr.clip()
        title_rest_y = line_y - line_gap - th
        title_draw_y = title_rest_y + (1.0 - title_t) * (th + line_gap)
        title_layout.set_opacity(title_t if fade_text else 1.0)
        title_layout.draw_layout(fctx, title, cr, title_x, title_draw_y)
        cr.restore()

    # Subtitle drops down from behind the divider line (clipped below line)
    if has_sub and sub_t > 0.0:
        cr.save()
        clip_y = line_y + line_thick
        cr.rectangle(0, clip_y, w, h - clip_y)
        cr.clip()
        sub_rest_y = clip_y + line_gap
        sub_draw_y = sub_rest_y - (1.0 - sub_t) * (sh + line_gap)
        sub_layout.set_opacity(sub_t if fade_text else 1.0)
        sub_layout.draw_layout(fctx, subtitle, cr, sub_x, sub_draw_y)
        cr.restore()

    # Divider line expands horizontally according to alignment
    if line_t > 0.0:
        cur_lw = content_w * line_t
        if align == 1:
            lx = anchor_x - cur_lw / 2.0
        elif align == 2:
            lx = anchor_x - cur_lw
        else:
            lx = left_x
        cr.save()
        cr.set_source_rgba(line_color[0], line_color[1], line_color[2], line_color[3])
        cr.rectangle(lx, line_y, cur_lw, line_thick)
        cr.fill()
        cr.restore()
