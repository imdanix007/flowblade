"""
    Copyright 2026 Flowblade Contributors, licensed under GPL3.
    See <http://www.gnu.org/licenses/> for license text.
"""
import array
import math
import cairo
from gi.repository import Pango, PangoCairo
from PIL import Image, ImageFilter

import fluxity


def _clamp01(t):
    if t < 0.0:
        return 0.0
    if t > 1.0:
        return 1.0
    return t


def _ease_out_cubic(t):
    t = _clamp01(t)
    return 1.0 - math.pow(1.0 - t, 3)


def _ease_in_cubic(t):
    t = _clamp01(t)
    return t * t * t


def _ease_in_out_cubic(t):
    t = _clamp01(t)
    if t < 0.5:
        return 4.0 * t * t * t
    return 1.0 - math.pow(-2.0 * t + 2.0, 3) / 2.0


def _build_tracked_layout(font_data, text, letter_spacing_px):
    font_family, font_face, font_size = font_data[0], font_data[1], font_data[2]
    alignment = font_data[3]

    fontmap = PangoCairo.font_map_new()
    context = fontmap.create_context()
    font_options = cairo.FontOptions()
    font_options.set_antialias(cairo.Antialias.GOOD)
    PangoCairo.context_set_font_options(context, font_options)
    context.changed()

    layout = Pango.Layout.new(context)
    layout.set_text(text, -1)
    font_desc = Pango.FontDescription(font_family + " " + font_face + " " + str(font_size))
    layout.set_font_description(font_desc)
    layout.set_alignment(alignment)

    attrs = Pango.AttrList()
    attrs.insert(Pango.attr_letter_spacing_new(int(round(letter_spacing_px * Pango.SCALE))))
    layout.set_attributes(attrs)

    metrics = context.get_metrics(font_desc, None)
    height = (metrics.get_ascent() + metrics.get_descent()) / float(Pango.SCALE)
    lw, _lh = layout.get_size()
    return layout, (lw / float(Pango.SCALE), height)


def _draw_tracked_text(fctx, cr, font_data, text, letter_spacing_px, cx, cy, opacity):
    opacity = _clamp01(opacity)
    if opacity <= 0.0 or len(text) == 0:
        return (0.0, 0.0)

    (
        _family, _face, _size, _align, color_rgba, fill_on,
        outline_color_rgba, outline_on, outline_width,
        shadow_on, shadow_color_rgb, shadow_opacity,
        shadow_xoff, shadow_yoff, shadow_blur,
        gradient_color_rgba, gradient_direction,
    ) = font_data

    layout, (lw, lh) = _build_tracked_layout(font_data, text, letter_spacing_px)
    x = cx - lw / 2.0
    y = cy - lh / 2.0

    cr.save()

    if shadow_on:
        cr.save()
        sr, sg, sb = shadow_color_rgb
        sa = (shadow_opacity / 100.0) * opacity
        if shadow_blur > 0.0:
            fw, fh = fctx.get_dimensions()
            blur_surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, fw, fh)
            bcr = cairo.Context(blur_surface)
            bcr.set_antialias(cairo.Antialias.GOOD)
            bcr.set_source_rgba(sr, sg, sb, sa)
            bcr.move_to(x + shadow_xoff, y + shadow_yoff)
            PangoCairo.update_layout(bcr, layout)
            PangoCairo.show_layout(bcr, layout)
            img = Image.frombuffer("RGBA", (fw, fh), blur_surface.get_data(), "raw", "RGBA", 0, 1)
            img = img.filter(ImageFilter.GaussianBlur(radius=int(round(shadow_blur))))
            buf = array.array("B", img.tobytes())
            draw_surface = cairo.ImageSurface.create_for_data(buf, cairo.FORMAT_ARGB32, fw, fh, fw * 4)
            cr.restore()
            cr.set_source_surface(draw_surface, 0, 0)
            cr.paint()
        else:
            cr.set_source_rgba(sr, sg, sb, sa)
            cr.move_to(x + shadow_xoff, y + shadow_yoff)
            PangoCairo.update_layout(cr, layout)
            PangoCairo.show_layout(cr, layout)
            cr.restore()

    if fill_on:
        if gradient_color_rgba == None:
            cr.set_source_rgba(color_rgba[0], color_rgba[1], color_rgba[2], color_rgba[3] * opacity)
        else:
            if gradient_direction == fluxity.HORIZONTAL:
                grad = cairo.LinearGradient(x, 0, x + lw, 0)
            else:
                grad = cairo.LinearGradient(0, y, 0, y + lh)
            r, g, b, a = color_rgba
            rg, gg, bg, ag = gradient_color_rgba
            grad.add_color_stop_rgba(0, r, g, b, a * opacity)
            grad.add_color_stop_rgba(1, rg, gg, bg, ag * opacity)
            cr.set_source(grad)

        cr.move_to(x, y)
        PangoCairo.update_layout(cr, layout)
        PangoCairo.show_layout(cr, layout)

    if outline_on:
        if not fill_on:
            cr.move_to(x, y)
        PangoCairo.layout_path(cr, layout)
        cr.set_source_rgba(
            outline_color_rgba[0], outline_color_rgba[1], outline_color_rgba[2],
            outline_color_rgba[3] * opacity,
        )
        cr.set_line_width(outline_width)
        cr.stroke()

    cr.restore()
    return (lw, lh)


def init_script(fctx):
    fctx.set_name("Cinematic Tracking Title")
    fctx.set_version(1)
    fctx.set_author("Flowblade Contributors")

    fctx.add_editor_group("Text")
    fctx.add_editor("Title", fluxity.EDITOR_TEXT, "HORIZON")
    fctx.add_editor("Subtitle", fluxity.EDITOR_TEXT, "A FILM BY STUDIO")

    title_font = (
        "Liberation Sans", "Bold", 78, Pango.Alignment.CENTER, (1.0, 1.0, 1.0, 1.0),
        True, (0.0, 0.0, 0.0, 1.0), False, 2, True, (0.0, 0.0, 0.0),
        50, 0, 2, 6.0, None, fluxity.VERTICAL,
    )
    subtitle_font = (
        "Liberation Sans", "Regular", 26, Pango.Alignment.CENTER, (0.85, 0.88, 0.92, 1.0),
        True, (0.0, 0.0, 0.0, 1.0), False, 2, False, (0.0, 0.0, 0.0),
        50, 0, 2, 4.0, None, fluxity.VERTICAL,
    )
    fctx.add_editor("Title Font", fluxity.EDITOR_PANGO_FONT, title_font)
    fctx.add_editor("Subtitle Font", fluxity.EDITOR_PANGO_FONT, subtitle_font)

    fctx.add_editor_group("Tracking")
    fctx.add_editor("Start Tracking (px)", fluxity.EDITOR_FLOAT_RANGE, (48.0, 0.0, 120.0))
    fctx.add_editor("End Tracking (px)", fluxity.EDITOR_FLOAT_RANGE, (10.0, 0.0, 80.0))
    fctx.add_editor("Hold Drift (px)", fluxity.EDITOR_FLOAT_RANGE, (6.0, -40.0, 40.0))
    fctx.add_editor("Subtitle Tracking (px)", fluxity.EDITOR_FLOAT_RANGE, (12.0, 0.0, 60.0))

    fctx.add_editor_group("Layout")
    fctx.add_editor("Pos X (%)", fluxity.EDITOR_FLOAT_RANGE, (50.0, 0.0, 100.0))
    fctx.add_editor("Pos Y (%)", fluxity.EDITOR_FLOAT_RANGE, (50.0, 0.0, 100.0))
    fctx.add_editor("Line Gap", fluxity.EDITOR_INT_RANGE, (22, 0, 100))

    fctx.add_editor_group("Animation")
    fctx.add_editor("Frames In", fluxity.EDITOR_INT_RANGE, (30, 0, 150))
    fctx.add_editor("Frames Out", fluxity.EDITOR_INT_RANGE, (24, 0, 150))
    fctx.add_editor("Easing", fluxity.EDITOR_OPTIONS, (0, ["Ease Out", "Ease In Out", "Linear"]))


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

    frames_in = max(0, int(fctx.get_editor_value("Frames In")))
    frames_out = max(0, int(fctx.get_editor_value("Frames Out")))
    total = frames_in + frames_out
    if total > 0 and total >= length:
        scale = float(max(1, length - 1)) / float(total)
        frames_in = int(frames_in * scale)
        frames_out = int(frames_out * scale)

    easing = fctx.get_editor_value("Easing")
    unit = float(h) / 1080.0
    start_tr = fctx.get_editor_value("Start Tracking (px)") * unit
    end_tr = fctx.get_editor_value("End Tracking (px)") * unit
    drift_tr = fctx.get_editor_value("Hold Drift (px)") * unit
    sub_base_tr = fctx.get_editor_value("Subtitle Tracking (px)") * unit
    line_gap = fctx.get_editor_value("Line Gap") * unit

    hold_len = max(1, length - frames_in - frames_out)
    if frames_in > 0 and frame < frames_in:
        raw = float(frame) / float(frames_in)
        if easing == 1:
            e = _ease_in_out_cubic(raw)
        elif easing == 2:
            e = raw
        else:
            e = _ease_out_cubic(raw)
        tracking = start_tr + (end_tr - start_tr) * e
        alpha = _clamp01(raw * 1.35)
        sub_alpha = _clamp01((raw - 0.25) / 0.75)
        sub_tracking = sub_base_tr + (start_tr - end_tr) * 0.25 * (1.0 - e)
    elif frames_out > 0 and frame >= length - frames_out:
        raw = float(length - 1 - frame) / float(frames_out)
        if easing == 1:
            e = _ease_in_out_cubic(raw)
        elif easing == 2:
            e = raw
        else:
            e = _ease_in_cubic(raw)
        hold_end_tr = end_tr + drift_tr
        tracking = hold_end_tr + (end_tr - start_tr) * 0.35 * (e - 1.0)
        alpha = e
        sub_alpha = e
        sub_tracking = sub_base_tr + drift_tr * 0.35
    else:
        hold_t = _clamp01(float(frame - frames_in) / float(hold_len))
        tracking = end_tr + drift_tr * hold_t
        alpha = 1.0
        sub_alpha = 1.0
        sub_tracking = sub_base_tr + drift_tr * 0.35 * hold_t

    title_font = fctx.get_data_obj("title_font")
    sub_font = fctx.get_data_obj("subtitle_font")

    _t_layout, (_tw, th) = _build_tracked_layout(title_font, title, tracking)
    if has_sub:
        _s_layout, (_sw, sh) = _build_tracked_layout(sub_font, subtitle, sub_tracking)
        block_h = th + line_gap + sh
    else:
        sh = 0.0
        block_h = th

    cx = (fctx.get_editor_value("Pos X (%)") / 100.0) * w
    cy = (fctx.get_editor_value("Pos Y (%)") / 100.0) * h
    title_cy = cy - block_h / 2.0 + th / 2.0
    sub_cy = cy + block_h / 2.0 - sh / 2.0

    _draw_tracked_text(fctx, cr, title_font, title, tracking, cx, title_cy, alpha)
    if has_sub:
        _draw_tracked_text(fctx, cr, sub_font, subtitle, sub_tracking, cx, sub_cy, sub_alpha)
