"""Точка входа в игру «Астероиды»."""

from src.app import App


def main():
    """Создать окно игры и запустить главный цикл tkinter."""
    App().run()


if __name__ == "__main__":
    main()
