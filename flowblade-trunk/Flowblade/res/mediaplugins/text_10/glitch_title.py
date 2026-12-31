"""
    Copyright 2026 Flowblade Contributors, licensed under GPL3.
    See <http://www.gnu.org/licenses/> for license text.
"""
import math
import cairo
from gi.repository import Pango, PangoCairo

import fluxity


def _clamp01(t):
    if t < 0.0:
        return 0.0
    if t > 1.0:
        return 1.0
    return t


def _hash_float(seed, salt):
    # Deterministic pseudo-random float in [-1.0, 1.0] for reproducible renders
    x = math.sin(seed * 12.9898 + salt * 78.233) * 43758.5453
    return (x - math.floor(x)) * 2.0 - 1.0


def _phase_intensity(frame, length, frames_in, frames_out, pulse_enabled):
    frames_in = max(0, int(frames_in))
    frames_out = max(0, int(frames_out))
    total = frames_in + frames_out
    if total > 0 and total >= length:
        scale = float(max(1, length - 1)) / float(total)
        frames_in = int(frames_in * scale)
        frames_out = int(frames_out * scale)

    if frames_in > 0 and frame < frames_in:
        t = float(frame) / float(frames_in)
        alpha = _clamp01(t * 2.2)
        glitch = math.pow(1.0 - t, 1.6)
        return alpha, glitch
    if frames_out > 0 and frame >= length - frames_out:
        t = float(length - 1 - frame) / float(frames_out)
        alpha = _clamp01(t * 2.2)
        glitch = math.pow(1.0 - t, 1.6)
        return alpha, glitch

    # Crisp hold with optional brief micro-glitch pulses every ~45 frames
    glitch = 0.0
    if pulse_enabled:
        cycle = frame % 45
        if cycle < 3:
            glitch = 0.35
    return 1.0, glitch


def _render_text_layer(title, subtitle, has_sub, title_font, sub_font, color_rgba, alpha, cx, cy, line_gap, fctx, w, h):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    lcr = cairo.Context(surf)
    lcr.set_antialias(cairo.Antialias.GOOD)

    tf = list(title_font)
    tf[4] = color_rgba
    tf[9] = False  # Disable shadow on individual RGB split layers for crispness
    tf[15] = None  # Solid channel tint
    title_layout = fctx.create_text_layout(tuple(tf))
    title_layout.create_pango_layout(lcr, title)
    tw, th = title_layout.get_pixel_size()

    if has_sub:
        sf = list(sub_font)
        sf[4] = color_rgba
        sf[9] = False
        sf[15] = None
        sub_layout = fctx.create_text_layout(tuple(sf))
        sub_layout.create_pango_layout(lcr, subtitle)
        sw, sh = sub_layout.get_pixel_size()
        block_h = th + line_gap + sh
    else:
        sub_layout = None
        sw, sh = 0, 0
        block_h = th

    title_x = cx - tw / 2.0
    title_y = cy - block_h / 2.0
    title_layout.set_opacity(alpha)
    title_layout.draw_layout(fctx, title, lcr, title_x, title_y)

    if has_sub:
        sub_x = cx - sw / 2.0
        sub_y = title_y + th + line_gap
        sub_layout.set_opacity(alpha)
        sub_layout.draw_layout(fctx, subtitle, lcr, sub_x, sub_y)

    top_y = title_y
    return surf, top_y, block_h


def _draw_sliced(cr, surf, top_y, block_h, w, glitch, intensity, frame, seed_offset):
    if glitch <= 0.001 or intensity <= 0.0:
        cr.set_source_surface(surf, 0, 0)
        cr.paint()
        return

    slice_count = 8
    y_start = max(0.0, top_y - 8.0)
    y_end = top_y + block_h + 8.0
    slice_h = max(4.0, (y_end - y_start) / float(slice_count))

    for i in range(slice_count):
        sy = y_start + i * slice_h
        r = _hash_float(frame * 1.7 + seed_offset, i * 3.1)
        # Only displace a subset of slices per frame for authentic digital glitch
        if abs(r) > 0.35:
            dx = r * intensity * glitch
        else:
            dx = 0.0
        cr.save()
        cr.rectangle(0, sy, w, slice_h + 1.0)
        cr.clip()
        cr.set_source_surface(surf, dx, 0)
        cr.paint()
        cr.restore()


def init_script(fctx):
    fctx.set_name("Glitch Title")
    fctx.set_version(1)
    fctx.set_author("Flowblade Contributors")

    fctx.add_editor_group("Text")
    fctx.add_editor("Title", fluxity.EDITOR_TEXT, "SIGNAL LOST")
    fctx.add_editor("Subtitle", fluxity.EDITOR_TEXT, "SYSTEM OVERRIDE")

    title_font = (
        "Liberation Sans", "Bold", 94, Pango.Alignment.CENTER, (1.0, 1.0, 1.0, 1.0),
        True, (0.0, 0.0, 0.0, 1.0), False, 2, True, (0.0, 0.0, 0.0),
        55, 3, 3, 6.0, None, fluxity.VERTICAL,
    )
    subtitle_font = (
        "Liberation Sans", "Bold", 30, Pango.Alignment.CENTER, (0.85, 0.90, 0.96, 1.0),
        True, (0.0, 0.0, 0.0, 1.0), False, 2, False, (0.0, 0.0, 0.0),
        50, 2, 2, 4.0, None, fluxity.VERTICAL,
    )
    fctx.add_editor("Title Font", fluxity.EDITOR_PANGO_FONT, title_font)
    fctx.add_editor("Subtitle Font", fluxity.EDITOR_PANGO_FONT, subtitle_font)

    fctx.add_editor_group("Glitch")
    fctx.add_editor("RGB Split (px)", fluxity.EDITOR_FLOAT_RANGE, (18.0, 0.0, 60.0))
    fctx.add_editor("Slice Jitter (px)", fluxity.EDITOR_FLOAT_RANGE, (42.0, 0.0, 120.0))
    fctx.add_editor("Color A", fluxity.EDITOR_COLOR, (1.0, 0.14, 0.34, 1.0))
    fctx.add_editor("Color B", fluxity.EDITOR_COLOR, (0.0, 0.92, 0.98, 1.0))
    fctx.add_editor("Hold Micro-Glitch", fluxity.EDITOR_CHECK_BOX, False)

    fctx.add_editor_group("Layout")
    fctx.add_editor("Pos X (%)", fluxity.EDITOR_FLOAT_RANGE, (50.0, 0.0, 100.0))
    fctx.add_editor("Pos Y (%)", fluxity.EDITOR_FLOAT_RANGE, (50.0, 0.0, 100.0))
    fctx.add_editor("Line Gap", fluxity.EDITOR_INT_RANGE, (16, 0, 80))

    fctx.add_editor_group("Animation")
    fctx.add_editor("Frames In", fluxity.EDITOR_INT_RANGE, (18, 0, 90))
    fctx.add_editor("Frames Out", fluxity.EDITOR_INT_RANGE, (15, 0, 90))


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

    alpha, glitch = _phase_intensity(
        frame, length,
        fctx.get_editor_value("Frames In"),
        fctx.get_editor_value("Frames Out"),
        fctx.get_editor_value("Hold Micro-Glitch"),
    )
    if alpha <= 0.0 or frame == 0 or frame == length - 1:
        return

    unit = float(h) / 1080.0
    rgb_shift = fctx.get_editor_value("RGB Split (px)") * unit * glitch
    jitter_px = fctx.get_editor_value("Slice Jitter (px)") * unit
    color_a = fctx.get_editor_value("Color A")
    color_b = fctx.get_editor_value("Color B")
    line_gap = fctx.get_editor_value("Line Gap") * unit

    cx = (fctx.get_editor_value("Pos X (%)") / 100.0) * w
    cy = (fctx.get_editor_value("Pos Y (%)") / 100.0) * h
    title_font = fctx.get_data_obj("title_font")
    sub_font = fctx.get_data_obj("subtitle_font")

    if glitch <= 0.01:
        # Clean crisp hold frame using native Fluxity draw_layout (keeps shadow/gradient/outline!)
        title_layout = fctx.create_text_layout(title_font)
        title_layout.create_pango_layout(cr, title)
        tw, th = title_layout.get_pixel_size()
        if has_sub:
            sub_layout = fctx.create_text_layout(sub_font)
            sub_layout.create_pango_layout(cr, subtitle)
            sw, sh = sub_layout.get_pixel_size()
            block_h = th + line_gap + sh
        else:
            sub_layout = None
            sw, sh = 0, 0
            block_h = th
        title_y = cy - block_h / 2.0
        title_layout.set_opacity(alpha)
        title_layout.draw_layout(fctx, title, cr, cx - tw / 2.0, title_y)
        if has_sub:
            sub_layout.set_opacity(alpha)
            sub_layout.draw_layout(fctx, subtitle, cr, cx - sw / 2.0, title_y + th + line_gap)
        return

    # RGB chromatic split layers with horizontal slice displacement
    shift_a_x = _hash_float(frame, 1.3) * rgb_shift
    shift_a_y = _hash_float(frame, 2.9) * rgb_shift * 0.25
    shift_b_x = -shift_a_x * 0.9
    shift_b_y = -shift_a_y

    surf_a, top_y, block_h = _render_text_layer(title, subtitle, has_sub, title_font, sub_font, color_a, alpha * 0.85, cx + shift_a_x, cy + shift_a_y, line_gap, fctx, w, h)
    surf_b, _, _ = _render_text_layer(title, subtitle, has_sub, title_font, sub_font, color_b, alpha * 0.85, cx + shift_b_x, cy + shift_b_y, line_gap, fctx, w, h)
    surf_main, _, _ = _render_text_layer(title, subtitle, has_sub, title_font, sub_font, title_font[4], alpha, cx, cy, line_gap, fctx, w, h)

    cr.save()
    cr.set_operator(cairo.OPERATOR_ADD)
    _draw_sliced(cr, surf_a, top_y, block_h, w, glitch, jitter_px * 1.15, frame, 3.0)
    _draw_sliced(cr, surf_b, top_y, block_h, w, glitch, jitter_px * 1.15, frame, 7.0)
    cr.restore()

    _draw_sliced(cr, surf_main, top_y, block_h, w, glitch, jitter_px, frame, 11.0)
