from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional, Tuple

from PIL import Image

from .models import (
    MM_TO_M,
    RenderResult,
    Scene,
    Sphere,
    Vector3,
)


@dataclass
class RenderSettings:
    shadow_bias: float = 1e-3


class Renderer:

    def __init__(self, settings: Optional[RenderSettings] = None) -> None:
        self.settings = settings or RenderSettings()

    def render(self, scene: Scene) -> RenderResult:

        width_px, height_px = scene.screen.width_px, scene.screen.height_px
        pitch = scene.screen.pixel_pitch_mm
        half_width = scene.screen.width_mm / 2
        half_height = scene.screen.effective_height_mm / 2
        buffer: List[List[Tuple[float, float, float]]] = []
        max_component = 1e-9

        for j in range(height_px):
            row: List[Tuple[float, float, float]] = []
            screen_y = half_height - (j + 0.5) * pitch
            for i in range(width_px):
                screen_x = -half_width + (i + 0.5) * pitch
                ray_origin = scene.camera.position
                ray_dir = Vector3(
                    screen_x - ray_origin.x,
                    screen_y - ray_origin.y,
                    scene.screen.z - ray_origin.z,
                ).normalized()

                color = self._trace_ray(ray_origin, ray_dir, scene)
                max_component = max(max_component, *color)
                row.append(color)
            buffer.append(row)

        scale = 255.0 / max_component
        img = Image.new("RGB", (width_px, height_px))
        flat_pixels = [
            (
                int(max(0, min(255, round(c[0] * scale)))),
                int(max(0, min(255, round(c[1] * scale)))),
                int(max(0, min(255, round(c[2] * scale)))),
            )
            for row in buffer
            for c in row
        ]
        img.putdata(flat_pixels)
        return RenderResult(image=img, max_value=max_component, raw_buffer=buffer)

    def _trace_ray(
        self, origin: Vector3, direction: Vector3, scene: Scene
    ) -> Tuple[float, float, float]:
        

        hit_sphere, hit_distance = self.intersect_ray(origin, direction, scene.spheres)
        if hit_sphere is None:
            return scene.background

        hit_point = origin + direction * hit_distance
        normal = (hit_point - hit_sphere.center).normalized()
        view_dir = (scene.camera.position - hit_point).normalized()
        return self._shade_point(hit_point, normal, view_dir, hit_sphere, scene)

    def intersect_ray(
        self, origin: Vector3, direction: Vector3, spheres: Iterable[Sphere]
    ) -> Tuple[Optional[Sphere], float]:
        

        hit_distance = math.inf
        hit_sphere: Optional[Sphere] = None

        for sphere in spheres:
            t = self._ray_sphere_intersection(origin, direction, sphere)
            if t is not None and self.settings.shadow_bias < t < hit_distance:
                hit_distance = t
                hit_sphere = sphere
        return hit_sphere, hit_distance

    def _ray_sphere_intersection(
        self, origin: Vector3, direction: Vector3, sphere: Sphere
    ) -> Optional[float]:
        

        oc = origin - sphere.center
        a = direction.dot(direction)
        b = 2.0 * oc.dot(direction)
        c = oc.dot(oc) - sphere.radius * sphere.radius
        discriminant = b * b - 4 * a * c

        if discriminant < 0:
            return None

        sqrt_disc = math.sqrt(discriminant)
        t1 = (-b - sqrt_disc) / (2 * a)
        t2 = (-b + sqrt_disc) / (2 * a)

        if t1 > self.settings.shadow_bias:
            return t1
        if t2 > self.settings.shadow_bias:
            return t2
        return None

    def _shade_point(
        self,
        point: Vector3,
        normal: Vector3,
        view_dir: Vector3,
        sphere: Sphere,
        scene: Scene,
    ) -> Tuple[float, float, float]:
        

        material = sphere.material
        color_r, color_g, color_b = (
            material.color[0] * material.ambient,
            material.color[1] * material.ambient,
            material.color[2] * material.ambient,
        )

        for light in scene.lights:
            light_dir = (light.position - point)
            distance = light_dir.norm()
            if distance == 0:
                continue

            light_dir = light_dir * (1.0 / distance)
            if self._is_in_shadow(point, light_dir, distance, sphere, scene.spheres):
                continue

            lambert = max(normal.dot(light_dir), 0.0)
            # Переводим миллиметры в метры для физически корректного затухания.
            distance_m = max(distance * MM_TO_M, 1e-12)
            attenuation = light.intensity / (distance_m * distance_m)

            diffuse_r = material.color[0] * light.color[0] * lambert * attenuation
            diffuse_g = material.color[1] * light.color[1] * lambert * attenuation
            diffuse_b = material.color[2] * light.color[2] * lambert * attenuation

            half_vec = (light_dir + view_dir).normalized()
            spec_angle = max(normal.dot(half_vec), 0.0)
            specular = (
                material.specular_strength * (spec_angle ** material.shininess)
            )
            spec_r = specular * light.color[0] * attenuation
            spec_g = specular * light.color[1] * attenuation
            spec_b = specular * light.color[2] * attenuation

            color_r += diffuse_r + spec_r
            color_g += diffuse_g + spec_g
            color_b += diffuse_b + spec_b

        return (color_r, color_g, color_b)

    def _is_in_shadow(
        self,
        origin: Vector3,
        light_dir: Vector3,
        max_distance: float,
        owner: Sphere,
        spheres: Iterable[Sphere],
    ) -> bool:

        shadow_origin = origin + light_dir * self.settings.shadow_bias

        for sphere in spheres:
            if sphere is owner:
                continue
            t = self._ray_sphere_intersection(shadow_origin, light_dir, sphere)
            if t is not None and t < max_distance:
                return True
        return False


def save_image(image: Image.Image, path: Path) -> Path:

    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)
    return path
