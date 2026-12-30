#!/usr/bin/env python3
"""
Generates the tileable normal and roughness maps used by the PBR materials of
the Blender 3D remake ("The Horse Who Would Be Consul", Episode 04).

Every map is synthesised from periodic spectral noise and written as an 8-bit
PNG with a tiny pure-Python encoder, so the only dependency is numpy.
Outputs go to blender/textures/:
  marble_normal.png / marble_rough.png
  gold_normal.png   / gold_rough.png
  wood_normal.png   / wood_rough.png
  fabric_normal.png / fabric_rough.png
  horse_normal.png  / horse_rough.png
  skin_normal.png   / skin_rough.png
"""

import os
import struct
import zlib

import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "textures")
SIZE = 256


def write_png(path, arr):
    """Write a uint8 array (H, W) or (H, W, 3) as a PNG file."""
    arr = np.ascontiguousarray(arr, dtype=np.uint8)
    h, w = arr.shape[:2]
    color_type = 2 if arr.ndim == 3 else 0
    raw = bytearray()
    for y in range(h):
        raw.append(0)  # filter type 0 (None)
        raw.extend(arr[y].tobytes())

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, color_type, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)


def spectral_noise(n, beta, seed, aniso=(1.0, 1.0)):
    """Periodic (tileable) fractal noise in [-1, 1] with 1/f^beta spectrum."""
    rng = np.random.default_rng(seed)
    fx = np.fft.fftfreq(n)[None, :] * aniso[0]
    fy = np.fft.fftfreq(n)[:, None] * aniso[1]
    f = np.sqrt(fx * fx + fy * fy)
    f[0, 0] = 1.0
    amp = 1.0 / np.power(f, beta)
    amp[0, 0] = 0.0
    phase = rng.uniform(0.0, 2.0 * np.pi, (n, n))
    spec = amp * np.exp(1j * phase)
    img = np.real(np.fft.ifft2(spec))
    img -= img.mean()
    peak = np.abs(img).max()
    return img / (peak + 1e-9)


def normal_from_height(height, strength):
    """Convert a periodic height field to a tangent-space normal map (uint8)."""
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5
    nx = -dx * strength
    ny = dy * strength
    nz = np.ones_like(height)
    length = np.sqrt(nx * nx + ny * ny + nz * nz)
    out = np.stack([nx / length, ny / length, nz / length], axis=-1)
    return np.clip((out * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)


def normalize01(a):
    lo = a.min()
    hi = a.max()
    return (a - lo) / (hi - lo + 1e-9)


def to_gray(a):
    return np.clip(normalize01(a) * 255.0, 0, 255).astype(np.uint8)


def hammered(n, seed, dents=70, rmin=6.0, rmax=15.0):
    """Periodic hammered-metal height field made of round dents."""
    rng = np.random.default_rng(seed)
    h = np.zeros((n, n))
    grid = np.arange(n)
    yy, xx = np.meshgrid(grid, grid, indexing="ij")
    for _ in range(dents):
        cx = rng.uniform(0, n)
        cy = rng.uniform(0, n)
        r = rng.uniform(rmin, rmax)
        depth = rng.uniform(0.5, 1.0) * r
        dx = np.minimum(np.abs(xx - cx), n - np.abs(xx - cx))
        dy = np.minimum(np.abs(yy - cy), n - np.abs(yy - cy))
        d2 = dx * dx + dy * dy
        h -= depth * np.exp(-d2 / (2.0 * (r * 0.55) ** 2))
    return h


def build_maps():
    os.makedirs(OUT, exist_ok=True)
    n = SIZE
    written = []

    def emit(name, arr):
        path = os.path.join(OUT, name)
        write_png(path, arr)
        written.append(name)

    # ---- marble: soft veining in the height, uneven polish in roughness
    vein = spectral_noise(n, 1.55, 11)
    ridged = 1.0 - np.abs(spectral_noise(n, 1.75, 15))
    marble_h = 0.55 * vein + 0.45 * (ridged - 0.6) ** 2
    marble_h += 0.12 * spectral_noise(n, 0.9, 17)
    emit("marble_normal.png", normal_from_height(marble_h, 2.2))
    marble_r = 0.6 * spectral_noise(n, 1.4, 21) + 0.4 * spectral_noise(n, 2.1, 23)
    emit("marble_rough.png", to_gray(marble_r))

    # ---- gold: hammered dents, polish streaks in the roughness
    gold_h = hammered(n, 31, dents=72, rmin=6.0, rmax=14.0)
    gold_h += 0.35 * spectral_noise(n, 1.1, 33)
    emit("gold_normal.png", normal_from_height(gold_h, 4.2))
    gold_r = 0.75 * spectral_noise(n, 1.15, 35, aniso=(1.0, 0.5)) + 0.25 * spectral_noise(n, 2.0, 37)
    emit("gold_rough.png", to_gray(gold_r))

    # ---- wood: stretched grain ridges
    grain = spectral_noise(n, 1.25, 41, aniso=(0.22, 7.5))
    rings = np.sin(np.linspace(0, 2 * np.pi * 6, n))[None, :] * 0.35 * spectral_noise(n, 2.4, 43, aniso=(0.15, 3.0))
    wood_h = 0.8 * grain + rings + 0.2 * spectral_noise(n, 0.8, 45, aniso=(0.3, 5.0))
    emit("wood_normal.png", normal_from_height(wood_h, 3.4))
    wood_r = spectral_noise(n, 1.35, 47, aniso=(0.25, 6.0))
    emit("wood_rough.png", to_gray(wood_r))

    # ---- fabric: woven crosshatch plus fibre fuzz
    y, x = np.meshgrid(np.arange(n) / n, np.arange(n) / n, indexing="ij")
    weave = np.sin(x * 2 * np.pi * 12) * np.sin(y * 2 * np.pi * 12)
    fuzz = spectral_noise(n, 0.75, 51)
    fabric_h = 0.65 * weave + 0.35 * fuzz + 0.25 * spectral_noise(n, 1.6, 53)
    emit("fabric_normal.png", normal_from_height(fabric_h, 2.6))
    fabric_r = 0.55 * spectral_noise(n, 0.9, 55) + 0.45 * spectral_noise(n, 2.0, 57)
    emit("fabric_rough.png", to_gray(fabric_r))

    # ---- horse coat: flowing hair flow, subtle grain
    flow = spectral_noise(n, 2.1, 61, aniso=(0.45, 2.2))
    hair = spectral_noise(n, 0.85, 63, aniso=(0.5, 3.0))
    horse_h = 0.7 * flow + 0.3 * hair
    emit("horse_normal.png", normal_from_height(horse_h, 1.5))
    horse_r = 0.65 * spectral_noise(n, 1.7, 65, aniso=(0.5, 2.5)) + 0.35 * spectral_noise(n, 1.0, 67)
    emit("horse_rough.png", to_gray(horse_r))

    # ---- skin: fine pores and soft creases
    pores = spectral_noise(n, 0.65, 71)
    creases = spectral_noise(n, 1.9, 73)
    skin_h = 0.65 * pores + 0.35 * creases
    emit("skin_normal.png", normal_from_height(skin_h, 1.4))
    skin_r = 0.55 * spectral_noise(n, 0.8, 75) + 0.45 * spectral_noise(n, 1.8, 77)
    emit("skin_rough.png", to_gray(skin_r))

    return written


def main():
    written = build_maps()
    print("Wrote %d texture maps to %s" % (len(written), OUT))
    for name in written:
        print("  " + name)


if __name__ == "__main__":
    main()
