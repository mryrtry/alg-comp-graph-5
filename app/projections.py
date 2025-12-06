from __future__ import annotations

from pathlib import Path
from typing import Iterable, Tuple

from PIL import Image, ImageDraw

from .models import LightSource, Scene, Sphere

CANVAS_SIZE = 640
MARGIN = 20


def _bounds_2d(
    spheres: Iterable[Sphere], lights: Iterable[LightSource], axes: Tuple[str, str]
) -> Tuple[float, float, float, float]:
    min_a = float("inf")
    max_a = float("-inf")
    min_b = float("inf")
    max_b = float("-inf")

    def update(v1: float, v2: float, radius: float = 0.0) -> None:
        nonlocal min_a, max_a, min_b, max_b
        min_a = min(min_a, v1 - radius)
        max_a = max(max_a, v1 + radius)
        min_b = min(min_b, v2 - radius)
        max_b = max(max_b, v2 + radius)

    for s in spheres:
        a = getattr(s.center, axes[0])
        b = getattr(s.center, axes[1])
        update(a, b, s.radius)

    for l in lights:
        a = getattr(l.position, axes[0])
        b = getattr(l.position, axes[1])
        update(a, b)

    if min_a == float("inf"):
        min_a = max_a = min_b = max_b = 0.0
    return min_a, max_a, min_b, max_b


def _project(
    scene: Scene, axes: Tuple[str, str], name: str, folder: Path
) -> Path:
    min_a, max_a, min_b, max_b = _bounds_2d(scene.spheres, scene.lights, axes)
    span_a = max(max_a - min_a, 1e-6)
    span_b = max(max_b - min_b, 1e-6)
    scale = min(
        (CANVAS_SIZE - 2 * MARGIN) / span_a,
        (CANVAS_SIZE - 2 * MARGIN) / span_b,
    )

    def to_px(a: float, b: float) -> Tuple[float, float]:
        x = MARGIN + (a - min_a) * scale
        y = CANVAS_SIZE - (MARGIN + (b - min_b) * scale)
        return x, y

    img = Image.new("RGB", (CANVAS_SIZE, CANVAS_SIZE), color=(240, 240, 240))
    draw = ImageDraw.Draw(img)

    # Сферы
    for s in scene.spheres:
        a = getattr(s.center, axes[0])
        b = getattr(s.center, axes[1])
        cx, cy = to_px(a, b)
        r = s.radius * scale
        bbox = (cx - r, cy - r, cx + r, cy + r)
        color = tuple(int(c * 255) for c in s.material.color)
        draw.ellipse(bbox, outline=color, width=2, fill=(color[0], color[1], color[2],))
        draw.text((cx + 4, cy + 4), s.name, fill=(20, 20, 20))

    # Источники света
    for idx, l in enumerate(scene.lights, 1):
        a = getattr(l.position, axes[0])
        b = getattr(l.position, axes[1])
        x, y = to_px(a, b)
        color = (255, 200, 80)
        size = 6
        draw.line((x - size, y, x + size, y), fill=color, width=2)
        draw.line((x, y - size, x, y + size), fill=color, width=2)
        draw.text((x + 8, y + 2), f"L{idx}", fill=(20, 20, 20))

    draw.text((10, 10), f"{name} ({axes[0]}-{axes[1]})", fill=(20, 20, 20))

    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.png"
    img.save(path)
    return path


def save_projections(scene: Scene, folder: Path) -> Tuple[Path, Path, Path]:
    xy = _project(scene, ("x", "y"), "projection_xy_top", folder)
    xz = _project(scene, ("x", "z"), "projection_xz_front", folder)
    yz = _project(scene, ("y", "z"), "projection_yz_side", folder)
    return xy, xz, yz

