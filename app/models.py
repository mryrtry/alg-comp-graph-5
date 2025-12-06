from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Iterable, List, Sequence, Tuple

Color = Tuple[float, float, float]
MM_TO_M = 0.001

@dataclass
class Vector3:
    x: float
    y: float
    z: float

    def __add__(self, other: "Vector3") -> "Vector3":
        return Vector3(self.x + other.x, self.y + other.y, self.z + other.z)

    def __sub__(self, other: "Vector3") -> "Vector3":
        return Vector3(self.x - other.x, self.y - other.y, self.z - other.z)

    def __mul__(self, scalar: float) -> "Vector3":
        return Vector3(self.x * scalar, self.y * scalar, self.z * scalar)

    __rmul__ = __mul__

    def dot(self, other: "Vector3") -> float:
        return self.x * other.x + self.y * other.y + self.z * other.z

    def norm(self) -> float:
        return math.sqrt(self.dot(self))

    def normalized(self) -> "Vector3":
        length = self.norm()
        if length == 0:
            return Vector3(0.0, 0.0, 0.0)
        return self * (1.0 / length)

    def distance_to(self, other: "Vector3") -> float:
        return (self - other).norm()

    def as_tuple(self) -> Tuple[float, float, float]:
        return (self.x, self.y, self.z)


@dataclass
class Material:
    color: Color
    ambient: float
    specular_strength: float
    shininess: float


@dataclass
class Sphere:
    center: Vector3
    radius: float
    material: Material
    name: str = "sphere"


@dataclass
class LightSource:
    position: Vector3
    color: Color
    intensity: float


@dataclass
class Camera:
    position: Vector3
    screen_z: float = 0.0


@dataclass
class Screen:
    width_mm: float
    height_mm: float
    width_px: int
    height_px: int
    z: float = 0.0

    @property
    def pixel_pitch_mm(self) -> float:
        return self.width_mm / self.width_px

    @property
    def effective_height_mm(self) -> float:
        return self.pixel_pitch_mm * self.height_px


@dataclass
class Scene:
    screen: Screen
    camera: Camera
    spheres: List[Sphere]
    lights: List[LightSource]
    background: Color = (0.0, 0.0, 0.0)


@dataclass
class RenderResult:
    image: "Image.Image"
    max_value: float
    raw_buffer: Sequence[Sequence[Tuple[float, float, float]]] = field(
        default_factory=list
    )
