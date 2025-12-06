from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True)
class ParameterSpec:
    

    label: str
    min_value: float
    max_value: float
    default: float
    step: float
    units: str = ""
    as_int: bool = False


# Диапазоны взяты из задания.
SCREEN_WIDTH = ParameterSpec(
    "Ширина экрана", 100, 10000, 800, 10, "мм", False
)
SCREEN_HEIGHT = ParameterSpec(
    "Высота экрана", 100, 10000, 600, 10, "мм", False
)
SCREEN_WRES = ParameterSpec(
    "Разрешение по ширине", 200, 800, 400, 10, "пикс", True
)
SCREEN_HRES = ParameterSpec(
    "Разрешение по высоте", 200, 800, 300, 10, "пикс", True
)

CAMERA_Z = ParameterSpec("Расстояние до камеры", 200, 5000, 1200, 10, "мм", False)

SPHERE_RADIUS = ParameterSpec("Радиус", 30, 600, 120, 1, "мм", False)
SPHERE_X = ParameterSpec("X центра", -10000, 10000, -120, 10, "мм", False)
SPHERE_Y = ParameterSpec("Y центра", -10000, 10000, 0, 10, "мм", False)
SPHERE_Z = ParameterSpec("Z центра", 100, 10000, 600, 10, "мм", False)

SPHERE2_RADIUS = ParameterSpec("Радиус", 30, 600, 150, 1, "мм", False)
SPHERE2_X = ParameterSpec("X центра", -10000, 10000, 140, 10, "мм", False)
SPHERE2_Y = ParameterSpec("Y центра", -10000, 10000, 60, 10, "мм", False)
SPHERE2_Z = ParameterSpec("Z центра", 100, 10000, 800, 10, "мм", False)

LIGHT_INTENSITY = ParameterSpec("Сила излучения", 0.01, 10000, 5000, 10, "Вт/ср", False)
LIGHT_X = ParameterSpec("X источника", -10000, 10000, -500, 10, "мм", False)
LIGHT_Y = ParameterSpec("Y источника", -10000, 10000, 500, 10, "мм", False)
LIGHT_Z = ParameterSpec("Z источника", 100, 10000, 300, 10, "мм", False)

LIGHT2_INTENSITY = ParameterSpec("Сила излучения", 0.01, 10000, 2500, 10, "Вт/ср", False)
LIGHT2_X = ParameterSpec("X источника", -10000, 10000, 600, 10, "мм", False)
LIGHT2_Y = ParameterSpec("Y источника", -10000, 10000, 200, 10, "мм", False)
LIGHT2_Z = ParameterSpec("Z источника", 100, 10000, 700, 10, "мм", False)

COLOR_COMPONENT = ParameterSpec("Цветовой канал", 0.0, 1.0, 0.9, 0.01, "", False)

SPECULAR = ParameterSpec("Specular", 0.0, 1.0, 0.35, 0.01, "", False)
AMBIENT = ParameterSpec("Ambient", 0.0, 0.5, 0.08, 0.01, "", False)
SHININESS = ParameterSpec("Шероховатость", 1.0, 128.0, 32.0, 1.0, "", False)
