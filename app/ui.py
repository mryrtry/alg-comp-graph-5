
from __future__ import annotations

import datetime as dt
import tkinter as tk
from pathlib import Path
from tkinter import messagebox
from tkinter import ttk
from typing import Dict, Optional

from PIL import ImageTk

from . import config
from .config import ParameterSpec
from .models import (
    MM_TO_M,
    Camera,
    LightSource,
    Material,
    Scene,
    Screen,
    Sphere,
    Vector3,
)
from .renderer import Renderer, save_image
from .projections import save_projections


class NumericControl(ttk.Frame):
    def __init__(
        self,
        master: tk.Misc,
        spec: ParameterSpec,
        key: str,
        initial: Optional[float] = None,
        label_text: Optional[str] = None,
    ) -> None:
        super().__init__(master)
        self.spec = spec
        self.key = key
        start_value = spec.default if initial is None else initial
        self.var = tk.DoubleVar(value=start_value)
        self.entry_var = tk.StringVar(value=self._fmt(start_value))

        text = (
            label_text
            if label_text is not None
            else spec.label + (f", {spec.units}" if spec.units else "")
        )
        ttk.Label(self, text=text).grid(row=0, column=0, sticky="w")

        self.scale = tk.Scale(
            self,
            from_=spec.min_value,
            to=spec.max_value,
            resolution=spec.step,
            orient=tk.HORIZONTAL,
            showvalue=False,
            length=140,
            variable=self.var,
            command=self._on_slider,
        )
        self.scale.grid(row=0, column=1, sticky="ew", padx=(6, 6))

        self.entry = ttk.Entry(self, width=8, textvariable=self.entry_var)
        self.entry.grid(row=0, column=2, sticky="e")
        self.entry.bind("<FocusOut>", self._on_entry)
        self.entry.bind("<Return>", self._on_entry)

        self.columnconfigure(1, weight=1)

    def _fmt(self, value: float) -> str:
        """Человеко-читаемое отображение числа."""

        if self.spec.as_int:
            return str(int(round(value)))
        return f"{value:.3f}".rstrip("0").rstrip(".")

    def _clamp(self, value: float) -> float:
        return max(self.spec.min_value, min(self.spec.max_value, value))

    def _on_slider(self, _: str) -> None:
        self.entry_var.set(self._fmt(self.var.get()))

    def _on_entry(self, _event: tk.Event) -> None:
        try:
            value = float(self.entry_var.get().replace(",", "."))
        except ValueError:
            value = self.spec.default
        value = self._clamp(value)
        self.var.set(value)
        self.entry_var.set(self._fmt(value))

    def get(self) -> float:
        """Возвращает числовое значение (int, если параметр целочисленный)."""

        value = self._clamp(self.var.get())
        if self.spec.as_int:
            return int(round(value))
        return float(value)


class LightingApp:
    """Основное окно приложения."""

    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("ЛР5. Освещение сфер (Lambert + Blinn-Phong)")
        self.controls: Dict[str, NumericControl] = {}
        self.renderer = Renderer()
        self.status_var = tk.StringVar(value="Готово к расчёту.")
        self.preview_image: Optional[ImageTk.PhotoImage] = None
        self._build_layout()

    def _add_control(
        self,
        parent: tk.Misc,
        key: str,
        spec: ParameterSpec,
        row: int,
        column: int = 0,
        initial: Optional[float] = None,
        label_text: Optional[str] = None,
    ) -> NumericControl:
        """Создаёт числовой контрол и кладёт его в сетку."""

        control = NumericControl(parent, spec, key, initial=initial, label_text=label_text)
        control.grid(row=row, column=column, sticky="ew", pady=2, padx=4)
        self.controls[key] = control
        return control

    def _build_layout(self) -> None:
        """Собирает основной макет: вкладки и область предпросмотра."""

        paned = ttk.Panedwindow(self.root, orient=tk.HORIZONTAL)
        paned.pack(fill="both", expand=True, padx=8, pady=8)

        notebook = ttk.Notebook(paned)
        paned.add(notebook, weight=1)

        screen_tab = ttk.Frame(notebook, padding=6)
        spheres_tab = ttk.Frame(notebook, padding=6)
        lights_tab = ttk.Frame(notebook, padding=6)
        shading_tab = ttk.Frame(notebook, padding=6)

        notebook.add(screen_tab, text="Экран/камера")
        notebook.add(spheres_tab, text="Сферы")
        notebook.add(lights_tab, text="Источники")
        notebook.add(shading_tab, text="Материал")

        self._build_screen_tab(screen_tab)
        self._build_spheres_tab(spheres_tab)
        self._build_lights_tab(lights_tab)
        self._build_shading_tab(shading_tab)

        preview_frame = ttk.Frame(paned, padding=6)
        paned.add(preview_frame, weight=1)
        self._build_preview(preview_frame)

    def _build_screen_tab(self, tab: ttk.Frame) -> None:
        """Вкладка с параметрами экрана и наблюдателя."""

        self._add_control(
            tab, "screen_width", config.SCREEN_WIDTH, 0, label_text="Ширина W (мм)"
        )
        self._add_control(
            tab, "screen_height", config.SCREEN_HEIGHT, 1, label_text="Высота H (мм)"
        )
        self._add_control(
            tab,
            "screen_wres",
            config.SCREEN_WRES,
            2,
            label_text="Разрешение Wres (пикс)",
        )
        self._add_control(
            tab,
            "screen_hres",
            config.SCREEN_HRES,
            3,
            label_text="Разрешение Hres (пикс)",
        )
        self._add_control(
            tab,
            "camera_z",
            config.CAMERA_Z,
            4,
            label_text="Коорд. наблюдателя zO (мм)",
        )

    def _build_spheres_tab(self, tab: ttk.Frame) -> None:
        """Вкладка с координатами, размерами и цветами сфер."""

        sphere1 = ttk.LabelFrame(tab, text="Сфера 1 (отбрасывает тень)")
        sphere1.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
        self._add_control(
            sphere1,
            "s1_x",
            config.SPHERE_X,
            0,
            label_text="Центр X (мм)",
        )
        self._add_control(
            sphere1,
            "s1_y",
            config.SPHERE_Y,
            1,
            label_text="Центр Y (мм)",
        )
        self._add_control(
            sphere1,
            "s1_z",
            config.SPHERE_Z,
            2,
            label_text="Центр Z (мм)",
        )
        self._add_control(sphere1, "s1_r", config.SPHERE_RADIUS, 3)
        self._add_control(
            sphere1,
            "s1_cr",
            config.COLOR_COMPONENT,
            4,
            initial=0.9,
            label_text="Цвет R (0..1)",
        )
        self._add_control(
            sphere1,
            "s1_cg",
            config.COLOR_COMPONENT,
            5,
            initial=0.25,
            label_text="Цвет G (0..1)",
        )
        self._add_control(
            sphere1,
            "s1_cb",
            config.COLOR_COMPONENT,
            6,
            initial=0.2,
            label_text="Цвет B (0..1)",
        )

        sphere2 = ttk.LabelFrame(tab, text="Сфера 2 (в тени)")
        sphere2.grid(row=0, column=1, sticky="nsew", padx=4, pady=4)
        self._add_control(
            sphere2,
            "s2_x",
            config.SPHERE2_X,
            0,
            label_text="Центр X (мм)",
        )
        self._add_control(
            sphere2,
            "s2_y",
            config.SPHERE2_Y,
            1,
            label_text="Центр Y (мм)",
        )
        self._add_control(
            sphere2,
            "s2_z",
            config.SPHERE2_Z,
            2,
            label_text="Центр Z (мм)",
        )
        self._add_control(sphere2, "s2_r", config.SPHERE2_RADIUS, 3)
        self._add_control(
            sphere2,
            "s2_cr",
            config.COLOR_COMPONENT,
            4,
            initial=0.25,
            label_text="Цвет R (0..1)",
        )
        self._add_control(
            sphere2,
            "s2_cg",
            config.COLOR_COMPONENT,
            5,
            initial=0.55,
            label_text="Цвет G (0..1)",
        )
        self._add_control(
            sphere2,
            "s2_cb",
            config.COLOR_COMPONENT,
            6,
            initial=0.95,
            label_text="Цвет B (0..1)",
        )

        tab.columnconfigure(0, weight=1)
        tab.columnconfigure(1, weight=1)

    def _build_lights_tab(self, tab: ttk.Frame) -> None:
        """Вкладка с параметрами источников света."""

        light1 = ttk.LabelFrame(tab, text="Источник 1")
        light1.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
        self._add_control(
            light1, "l1_x", config.LIGHT_X, 0, label_text="X (мм)"
        )
        self._add_control(
            light1, "l1_y", config.LIGHT_Y, 1, label_text="Y (мм)"
        )
        self._add_control(
            light1, "l1_z", config.LIGHT_Z, 2, label_text="Z (мм)"
        )
        self._add_control(
            light1, "l1_i", config.LIGHT_INTENSITY, 3, label_text="I0 (Вт/ср)"
        )
        self._add_control(
            light1,
            "l1_r",
            config.COLOR_COMPONENT,
            4,
            initial=1.0,
            label_text="Цвет R (0..1)",
        )
        self._add_control(
            light1,
            "l1_g",
            config.COLOR_COMPONENT,
            5,
            initial=0.98,
            label_text="Цвет G (0..1)",
        )
        self._add_control(
            light1,
            "l1_b",
            config.COLOR_COMPONENT,
            6,
            initial=0.95,
            label_text="Цвет B (0..1)",
        )

        light2 = ttk.LabelFrame(tab, text="Источник 2")
        light2.grid(row=0, column=1, sticky="nsew", padx=4, pady=4)
        self._add_control(
            light2, "l2_x", config.LIGHT2_X, 0, label_text="X (мм)"
        )
        self._add_control(
            light2, "l2_y", config.LIGHT2_Y, 1, label_text="Y (мм)"
        )
        self._add_control(
            light2, "l2_z", config.LIGHT2_Z, 2, label_text="Z (мм)"
        )
        self._add_control(
            light2, "l2_i", config.LIGHT2_INTENSITY, 3, label_text="I0 (Вт/ср)"
        )
        self._add_control(
            light2,
            "l2_r",
            config.COLOR_COMPONENT,
            4,
            initial=0.9,
            label_text="Цвет R (0..1)",
        )
        self._add_control(
            light2,
            "l2_g",
            config.COLOR_COMPONENT,
            5,
            initial=0.9,
            label_text="Цвет G (0..1)",
        )
        self._add_control(
            light2,
            "l2_b",
            config.COLOR_COMPONENT,
            6,
            initial=1.0,
            label_text="Цвет B (0..1)",
        )

        tab.columnconfigure(0, weight=1)
        tab.columnconfigure(1, weight=1)

    def _build_shading_tab(self, tab: ttk.Frame) -> None:
        """Вкладка с параметрами материала (Блинн-Фонг)."""

        self._add_control(tab, "ambient", config.AMBIENT, 0)
        self._add_control(tab, "specular", config.SPECULAR, 1)
        self._add_control(tab, "shininess", config.SHININESS, 2)

    def _build_preview(self, frame: ttk.Frame) -> None:
        """Правый блок: кнопка и виджет предпросмотра."""

        button = ttk.Button(frame, text="Рассчитать изображение", command=self.render)
        button.pack(anchor="w")

        blank = ImageTk.PhotoImage(self._blank_image())
        self.preview_image = blank
        self.preview_label = ttk.Label(frame, image=blank)
        self.preview_label.pack(fill="both", expand=True, pady=8)

        ttk.Label(frame, textvariable=self.status_var, foreground="#444").pack(
            anchor="w"
        )

    def _build_scene(self) -> tuple[Scene, str]:
        width_mm = self.controls["screen_width"].get()
        height_mm_target = self.controls["screen_height"].get()
        width_px = int(self.controls["screen_wres"].get())
        height_px = int(self.controls["screen_hres"].get())

        pixel_pitch = width_mm / width_px
        height_mm_effective = pixel_pitch * height_px
        geom_note = (
            f"Шаг пикселя {pixel_pitch:.3f} мм; высота по шагу "
            f"{height_mm_effective:.1f} мм (задано {height_mm_target:.1f} мм)"
        )

        screen = Screen(
            width_mm=width_mm,
            height_mm=height_mm_effective,
            width_px=width_px,
            height_px=height_px,
            z=0.0,
        )
        camera = Camera(position=Vector3(0.0, 0.0, -self.controls["camera_z"].get()))

        ambient = self.controls["ambient"].get()
        specular = self.controls["specular"].get()
        shininess = self.controls["shininess"].get()

        sphere1_material = Material(
            color=(
                self.controls["s1_cr"].get(),
                self.controls["s1_cg"].get(),
                self.controls["s1_cb"].get(),
            ),
            ambient=ambient,
            specular_strength=specular,
            shininess=shininess,
        )
        sphere2_material = Material(
            color=(
                self.controls["s2_cr"].get(),
                self.controls["s2_cg"].get(),
                self.controls["s2_cb"].get(),
            ),
            ambient=ambient,
            specular_strength=specular,
            shininess=shininess,
        )

        sphere1 = Sphere(
            center=Vector3(
                self.controls["s1_x"].get(),
                self.controls["s1_y"].get(),
                self.controls["s1_z"].get(),
            ),
            radius=self.controls["s1_r"].get(),
            material=sphere1_material,
            name="sphere-1",
        )
        sphere2 = Sphere(
            center=Vector3(
                self.controls["s2_x"].get(),
                self.controls["s2_y"].get(),
                self.controls["s2_z"].get(),
            ),
            radius=self.controls["s2_r"].get(),
            material=sphere2_material,
            name="sphere-2",
        )

        light1 = LightSource(
            position=Vector3(
                self.controls["l1_x"].get(),
                self.controls["l1_y"].get(),
                self.controls["l1_z"].get(),
            ),
            color=(
                self.controls["l1_r"].get(),
                self.controls["l1_g"].get(),
                self.controls["l1_b"].get(),
            ),
            intensity=self.controls["l1_i"].get(),
        )
        light2 = LightSource(
            position=Vector3(
                self.controls["l2_x"].get(),
                self.controls["l2_y"].get(),
                self.controls["l2_z"].get(),
            ),
            color=(
                self.controls["l2_r"].get(),
                self.controls["l2_g"].get(),
                self.controls["l2_b"].get(),
            ),
            intensity=self.controls["l2_i"].get(),
        )

        scene = Scene(
            screen=screen,
            camera=camera,
            spheres=[sphere1, sphere2],
            lights=[light1, light2],
        )
        return scene, geom_note

    def render(self) -> None:
        """Запускает расчёт и обновляет предпросмотр."""

        try:
            scene, geom_note = self._build_scene()
            result = self.renderer.render(scene)
            physics_note = self._physical_check(scene, result)
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Ошибка", f"Не удалось выполнить расчёт: {exc}")
            return

        timestamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        base_dir = Path("output")
        path = base_dir / f"render_{timestamp}.png"
        save_image(result.image, path)
        proj_paths = save_projections(scene, base_dir / f"projections_{timestamp}")
        preview = result.image.copy()
        preview.thumbnail((520, 520))
        self.preview_image = ImageTk.PhotoImage(preview)
        self.preview_label.configure(image=self.preview_image)
        self.status_var.set(
            " | ".join(
                [
                    f"Максимальная яркость {result.max_value:.3f}",
                    f"Файл: {path}",
                    geom_note,
                    physics_note,
                    f"Проекции: {', '.join(str(p) for p in proj_paths)}",
                ]
            )
        )

    def run(self) -> None:
        """Запуск цикла обработки событий."""

        self.root.mainloop()

    def _blank_image(self) -> "Image.Image":

        from PIL import Image

        return Image.new("RGB", (520, 520), color=(240, 240, 240))

    def _physical_check(self, scene: Scene, result) -> str:
        """Сравнивает расчёт по формуле I=I0*cos(theta)/r^2 с пикселем."""

        if not scene.spheres:
            return "Нет сферы для проверки."
        sphere = scene.spheres[0]
        camera = scene.camera.position
        screen = scene.screen
        pitch = screen.pixel_pitch_mm
        half_w = screen.width_mm / 2
        half_h = screen.effective_height_mm / 2

        scale = (screen.z - camera.z) / (sphere.center.z - camera.z)
        screen_x = camera.x + (sphere.center.x - camera.x) * scale
        screen_y = camera.y + (sphere.center.y - camera.y) * scale
        i = int(round((screen_x + half_w) / pitch - 0.5))
        j = int(round((half_h - screen_y) / pitch - 0.5))
        if not (0 <= i < screen.width_px and 0 <= j < screen.height_px):
            return "Тестовая точка вне экрана."

        ray_dir = Vector3(
            screen_x - camera.x, screen_y - camera.y, screen.z - camera.z
        ).normalized()
        hit_sphere, t = self.renderer.intersect_ray(camera, ray_dir, scene.spheres)
        if hit_sphere is None:
            return "Лучи к центру сферы не попадают."

        hit_point = camera + ray_dir * t
        normal = (hit_point - hit_sphere.center).normalized()
        total_r = total_g = total_b = 0.0

        for light in scene.lights:
            light_vec = light.position - hit_point
            dist_mm = light_vec.norm()
            if dist_mm == 0:
                continue
            light_dir = light_vec * (1.0 / dist_mm)
            if self.renderer._is_in_shadow(  # noqa: SLF001
                hit_point, light_dir, dist_mm, hit_sphere, scene.spheres
            ):
                continue
            cos_theta = max(normal.dot(light_dir), 0.0)
            dist_m = max(dist_mm * MM_TO_M, 1e-9)
            irradiance = light.intensity * cos_theta / (dist_m * dist_m)
            total_r += irradiance * hit_sphere.material.color[0] * light.color[0]
            total_g += irradiance * hit_sphere.material.color[1] * light.color[1]
            total_b += irradiance * hit_sphere.material.color[2] * light.color[2]

        rendered = result.raw_buffer[j][i]
        deviation = max(
            abs(rendered[0] - total_r),
            abs(rendered[1] - total_g),
            abs(rendered[2] - total_b),
        )
        return (
            f"Проверка (центр сферы1): формула R/G/B="
            f"{total_r:.3f}/{total_g:.3f}/{total_b:.3f}, "
            f"в пикселе {rendered[0]:.3f}/{rendered[1]:.3f}/{rendered[2]:.3f}, "
            f"дельта={deviation:.3f}"
        )
