"""Render settings and the cutaway cutters.

The film is rendered with Workbench: flat studio light, cavity shading, a soft
directional shadow and thin object outlines, on a transparent film. The background,
grid, labels and captions are drawn afterwards by the compositor (overlay.py), so
the type is crisp and set in real fonts.
"""
import math

import bpy
from mathutils import Vector

from . import geo
from .palette import M


def setup_render(scene, w=1920, h=1080, fps=24, aa='11'):
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.image_settings.color_depth = '8'
    scene.display_settings.display_device = 'sRGB'
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    d = scene.display
    d.render_aa = aa
    d.light_direction = (0.42, -0.55, 0.72)
    d.shadow_shift = 0.05
    d.shadow_focus = 0.35
    sh = d.shading
    sh.light = 'STUDIO'
    sh.studio_light = 'paint.sl'
    sh.use_world_space_lighting = True
    sh.studiolight_rotate_z = 0.0
    sh.color_type = 'MATERIAL'
    sh.show_shadows = False
    sh.shadow_intensity = 0.38
    sh.show_cavity = True
    sh.cavity_type = 'BOTH'
    sh.cavity_ridge_factor = 0.6
    sh.cavity_valley_factor = 1.1
    sh.curvature_ridge_factor = 0.35
    sh.curvature_valley_factor = 0.6
    sh.show_object_outline = True
    sh.object_outline_color = (0.03, 0.035, 0.04)
    sh.show_specular_highlight = True
    sh.show_backface_culling = False
    sh.show_xray = False


def make_cutters(col, size=80.0):
    """A quadrant box (x > 0, y < 0) for the vehicle cut.

    Moving the parent along (+1, -1) slides it away until nothing is cut, so the
    cut can be animated as a slice sweeping into the vehicle. One child box per cut
    material, because a boolean gives its new faces the cutter's material.
    """
    root = geo.empty('CUT_root', col, (0, 0, 0))
    cutters = {}
    for key in ('cut', 'MAT_lox', 'MAT_rp1'):
        mname = key if key != 'cut' else 'cut'
        m = M['cut'] if key == 'cut' else bpy.data.materials[key]
        c = geo.box(f'CUT_{key}', (size, size, 140.0), col, m, loc=(size / 2, -size / 2, 40.0))
        c.parent = root
        c.hide_render = True
        c.display_type = 'WIRE'
        cutters[key] = c
    return root, cutters


def apply_cuts(objs, cutters):
    for o in objs:
        if not o.get('cut'):
            continue
        key = o.get('cutmat', 'cut')
        c = cutters.get(key, cutters['cut'])
        geo.bool_cut(o, c, 'MANIFOLD')


def finish_shading(objs, angle_deg=35.0):
    """Smooth-by-angle as the last modifier, so cut faces and solidify rims stay crisp."""
    for o in objs:
        if o.type == 'MESH' and o.modifiers:
            geo.add_autosmooth(o, angle_deg)


def set_cut_open(root, amount, frame=None):
    """amount = 1: full quarter removed; 0: the cutter's corner sits just outside the
    widest part (the 2.25 m fairing), so the cut starts as soon as it moves."""
    off = (1.0 - amount) * 1.66
    root.location = (off, -off, 0)
    if frame is not None:
        root.keyframe_insert('location', frame=frame)
