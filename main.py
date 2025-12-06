"""Точка входа приложения."""

from app.ui import LightingApp


def main() -> None:
    """Запуск tkinter-интерфейса."""

    app = LightingApp()
    app.run()


if __name__ == "__main__":
    main()

