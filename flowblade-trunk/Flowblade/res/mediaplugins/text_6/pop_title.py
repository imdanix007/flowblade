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
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * math.pow(t - 1.0, 3) + c1 * math.pow(t - 1.0, 2)


def _ease(t, mode):
    t = _clamp01(t)
    if mode == 0:  # Back Out (Overshoot)
        return _ease_out_back(t)
    if mode == 1:  # Ease Out Cubic
        return 1.0 - math.pow(1.0 - t, 3)
    if mode == 2:  # Ease In Out Cubic
        if t < 0.5:
            return 4.0 * t * t * t
        return 1.0 - math.pow(-2.0 * t + 2.0, 3) / 2.0
    return t  # Linear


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
    fctx.set_name("Pop Title")
    fctx.set_version(1)
    fctx.set_author("Flowblade Contributors")

    fctx.add_editor_group("Text")
    fctx.add_editor("Title", fluxity.EDITOR_TEXT, "BIG MOMENT")
    fctx.add_editor("Subtitle", fluxity.EDITOR_TEXT, "Kinetic pop-in headline")

    title_font = (
        "Liberation Sans", "Bold", 96, Pango.Alignment.CENTER, (1.0, 1.0, 1.0, 1.0),
        True, (0.0, 0.0, 0.0, 1.0), False, 2, True, (0.0, 0.0, 0.0),
        60, 4, 4, 8.0, None, fluxity.VERTICAL,
    )
    subtitle_font = (
        "Liberation Sans", "Regular", 38, Pango.Alignment.CENTER, (0.95, 0.80, 0.25, 1.0),
        True, (0.0, 0.0, 0.0, 1.0), False, 2, True, (0.0, 0.0, 0.0),
        55, 2, 2, 5.0, None, fluxity.VERTICAL,
    )
    fctx.add_editor("Title Font", fluxity.EDITOR_PANGO_FONT, title_font)
    fctx.add_editor("Subtitle Font", fluxity.EDITOR_PANGO_FONT, subtitle_font)

    fctx.add_editor_group("Style")
    fctx.add_editor("Show Background", fluxity.EDITOR_CHECK_BOX, False)
    fctx.add_editor("Background Color", fluxity.EDITOR_COLOR, (0.06, 0.08, 0.12, 1.0))
    fctx.add_editor("Background Opacity", fluxity.EDITOR_INT_RANGE, (80, 0, 100))
    fctx.add_editor("Padding X", fluxity.EDITOR_INT_RANGE, (36, 0, 120))
    fctx.add_editor("Padding Y", fluxity.EDITOR_INT_RANGE, (20, 0, 100))
    fctx.add_editor("Corner Radius", fluxity.EDITOR_INT_RANGE, (14, 0, 60))
    fctx.add_editor("Line Gap", fluxity.EDITOR_INT_RANGE, (14, 0, 80))

    fctx.add_editor_group("Layout")
    fctx.add_editor("Pos X (%)", fluxity.EDITOR_FLOAT_RANGE, (50.0, 0.0, 100.0))
    fctx.add_editor("Pos Y (%)", fluxity.EDITOR_FLOAT_RANGE, (50.0, 0.0, 100.0))

    fctx.add_editor_group("Animation")
    fctx.add_editor("Frames In", fluxity.EDITOR_INT_RANGE, (18, 0, 120))
    fctx.add_editor("Frames Out", fluxity.EDITOR_INT_RANGE, (14, 0, 120))
    fctx.add_editor("Easing", fluxity.EDITOR_OPTIONS, (0, ["Back Out (Pop)", "Ease Out", "Ease In Out", "Linear"]))
    fctx.add_editor("Start Scale", fluxity.EDITOR_FLOAT_RANGE, (0.35, 0.05, 1.5))
    fctx.add_editor("Fade", fluxity.EDITOR_CHECK_BOX, True)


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

    raw_t, is_in = _phase_raw(
        frame, length,
        fctx.get_editor_value("Frames In"),
        fctx.get_editor_value("Frames Out"),
    )
    if raw_t <= 0.0:
        return

    easing = fctx.get_editor_value("Easing")
    # Avoid bouncy overshoot on exit; use crisp ease-out/cubic on exit
    exit_mode = 1 if easing == 0 else easing
    title_raw = _sub_progress(raw_t, 0.0, 0.82) if has_sub else raw_t
    sub_raw = _sub_progress(raw_t, 0.22, 1.0) if has_sub else 0.0

    title_e = _ease(title_raw, easing if is_in else exit_mode)
    sub_e = _ease(sub_raw, easing if is_in else exit_mode)

    start_scale = fctx.get_editor_value("Start Scale")
    fade_on = fctx.get_editor_value("Fade")
    unit = float(h) / 1080.0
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
    title_cy = cy - block_h / 2.0 + th / 2.0
    sub_cy = cy + block_h / 2.0 - sh / 2.0

    # Optional rounded pill backdrop scaled with the block
    if fctx.get_editor_value("Show Background"):
        bg_e = title_e
        bg_scale = max(0.01, start_scale + (1.0 - start_scale) * bg_e)
        pad_x = fctx.get_editor_value("Padding X") * unit
        pad_y = fctx.get_editor_value("Padding Y") * unit
        radius = fctx.get_editor_value("Corner Radius") * unit
        bg_rgba = fctx.get_editor_value("Background Color")
        bg_alpha = (fctx.get_editor_value("Background Opacity") / 100.0) * bg_rgba[3]
        if fade_on:
            bg_alpha *= _clamp01(title_raw * 1.4)
        bw = (block_w + pad_x * 2.0) * bg_scale
        bh = (block_h + pad_y * 2.0) * bg_scale
        cr.save()
        _rounded_rect(cr, cx - bw / 2.0, cy - bh / 2.0, bw, bh, radius * bg_scale)
        cr.set_source_rgba(bg_rgba[0], bg_rgba[1], bg_rgba[2], bg_alpha)
        cr.fill()
        cr.restore()

    # Title centered scaling pop
    if title_raw > 0.0:
        t_scale = max(0.01, start_scale + (1.0 - start_scale) * title_e)
        t_alpha = _clamp01(title_raw * 1.6) if fade_on else 1.0
        tx = cx - (tw * t_scale) / 2.0
        ty = title_cy - (th * t_scale) / 2.0
        title_layout.set_opacity(t_alpha)
        title_layout.draw_layout(fctx, title, cr, tx, ty, 0.0, t_scale, t_scale)

    # Staggered subtitle centered scaling pop
    if has_sub and sub_raw > 0.0:
        s_scale = max(0.01, start_scale + (1.0 - start_scale) * sub_e)
        s_alpha = _clamp01(sub_raw * 1.6) if fade_on else 1.0
        sx = cx - (sw * s_scale) / 2.0
        sy = sub_cy - (sh * s_scale) / 2.0
        sub_layout.set_opacity(s_alpha)
        sub_layout.draw_layout(fctx, subtitle, cr, sx, sy, 0.0, s_scale, s_scale)
