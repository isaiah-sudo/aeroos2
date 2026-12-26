#!/usr/bin/env python3
"""Procedural 4K Liquid Glass wallpaper & AeroOS 2 emblem generator."""
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT_DIR = sys.argv[1] if len(sys.argv) > 1 else "/tmp/aeroos-assets"
WALL_DIR = os.path.join(OUT_DIR, "wallpapers")
ICON_DIR = os.path.join(OUT_DIR, "icons")
PLYMOUTH_DIR = os.path.join(OUT_DIR, "plymouth")
os.makedirs(WALL_DIR, exist_ok=True)
os.makedirs(ICON_DIR, exist_ok=True)
os.makedirs(PLYMOUTH_DIR, exist_ok=True)


def make_mesh_wallpaper(filename, base_rgb, blobs, size=(3840, 2160)):
    """Generate a smooth 4K mesh-gradient + refractive glass caustic wallpaper."""
    # Render at 960x540 then bicubic upscale + subtle dithered grain for ultra-fast, zero-banding 4K
    w, h = 960, 540
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = xx / w
    ny = yy / h

    canvas = np.zeros((h, w, 3), dtype=np.float32)
    canvas[:, :, 0] = base_rgb[0]
    canvas[:, :, 1] = base_rgb[1]
    canvas[:, :, 2] = base_rgb[2]

    for cx, cy, rx, ry, col, strength in blobs:
        dx = (nx - cx) / rx
        dy = (ny - cy) / ry
        dist2 = dx * dx + dy * dy
        weight = np.exp(-dist2 * 1.8) * strength
        for c in range(3):
            canvas[:, :, c] += (col[c] - canvas[:, :, c]) * np.clip(weight, 0.0, 1.0)

    # Subtle refractive caustic wave
    wave = np.sin(nx * 6.5 + ny * 3.2) * np.cos(ny * 5.0 - nx * 2.4)
    caustic = np.clip(wave * 0.5 + 0.5, 0.0, 1.0) ** 3.0 * 18.0
    canvas[:, :, 0] += caustic * 0.7
    canvas[:, :, 1] += caustic * 0.9
    canvas[:, :, 2] += caustic * 1.1

    # Dithered film grain to eliminate 8-bit gradient banding
    rng = np.random.default_rng(42)
    canvas += rng.normal(0.0, 1.2, size=canvas.shape).astype(np.float32)

    img = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8), mode="RGB")
    img = img.resize(size, Image.Resampling.BICUBIC)
    img.save(os.path.join(WALL_DIR, filename), "JPEG", quality=94, optimize=True)
    print(f"Generated {filename}")


WALLPAPERS = [
    ("crystal-aurora.jpg", (14, 22, 44), [
        (0.22, 0.28, 0.42, 0.48, (35, 130, 246), 0.85),
        (0.78, 0.25, 0.40, 0.45, (140, 75, 255), 0.78),
        (0.55, 0.75, 0.45, 0.42, (20, 210, 200), 0.72),
        (0.15, 0.82, 0.35, 0.35, (60, 90, 220), 0.65),
    ]),
    ("arctic-frost.jpg", (215, 232, 248), [
        (0.25, 0.25, 0.45, 0.45, (145, 205, 255), 0.85),
        (0.75, 0.30, 0.42, 0.45, (205, 185, 255), 0.80),
        (0.50, 0.78, 0.50, 0.40, (165, 245, 240), 0.75),
        (0.85, 0.82, 0.35, 0.35, (255, 220, 235), 0.65),
    ]),
    ("deep-obsidian.jpg", (10, 12, 20), [
        (0.25, 0.35, 0.40, 0.45, (30, 65, 140), 0.75),
        (0.75, 0.30, 0.38, 0.42, (85, 40, 145), 0.68),
        (0.50, 0.80, 0.42, 0.38, (18, 105, 125), 0.62),
    ]),
    ("rose-quartz.jpg", (34, 16, 36), [
        (0.28, 0.30, 0.45, 0.45, (235, 85, 145), 0.80),
        (0.75, 0.28, 0.40, 0.42, (160, 75, 245), 0.75),
        (0.55, 0.78, 0.45, 0.40, (255, 155, 115), 0.65),
    ]),
    ("cyber-emerald.jpg", (10, 26, 26), [
        (0.25, 0.30, 0.42, 0.45, (16, 185, 129), 0.82),
        (0.76, 0.32, 0.40, 0.42, (14, 165, 233), 0.75),
        (0.48, 0.78, 0.45, 0.40, (110, 231, 183), 0.55),
    ]),
    ("golden-horizon.jpg", (28, 20, 18), [
        (0.25, 0.35, 0.45, 0.45, (245, 158, 11), 0.78),
        (0.75, 0.30, 0.40, 0.42, (239, 68, 68), 0.70),
        (0.52, 0.78, 0.48, 0.40, (59, 130, 246), 0.60),
    ]),
]

for name, base, blobs in WALLPAPERS:
    make_mesh_wallpaper(name, base, blobs)


def make_emblem(size=256):
    """Create the AeroOS 2 Liquid Glass emblem PNG."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad = int(size * 0.08)
    # Outer glowing glass squircle
    d.rounded_rectangle([pad, pad, size - pad, size - pad], radius=int(size * 0.24),
                        fill=(30, 115, 245, 225), outline=(200, 235, 255, 220), width=max(2, size // 48))
    # Inner 4-pane Windows-inspired glass grid with iOS specular highlights
    mid = size // 2
    gap = max(4, size // 32)
    q_pad = int(size * 0.23)
    r = int(size * 0.07)
    panes = [
        ([q_pad, q_pad, mid - gap, mid - gap], (255, 255, 255, 230)),
        ([mid + gap, q_pad, size - q_pad, mid - gap], (180, 230, 255, 210)),
        ([q_pad, mid + gap, mid - gap, size - q_pad], (160, 215, 255, 195)),
        ([mid + gap, mid + gap, size - q_pad, size - q_pad], (255, 255, 255, 225)),
    ]
    for rect, col in panes:
        d.rounded_rectangle(rect, radius=r, fill=col)
    img.save(os.path.join(ICON_DIR, "aeroos-emblem.png"), "PNG")
    img.resize((160, 160), Image.Resampling.LANCZOS).save(os.path.join(PLYMOUTH_DIR, "logo.png"), "PNG")
    print("Generated AeroOS emblem")


make_emblem(256)
