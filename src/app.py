"""Окно tkinter, ввод с клавиатуры и цикл кадров игры."""

import time
import tkinter as tk

from src.models import FRAME_DELAY_MS, HEIGHT, PAUSED, PLAYING, TITLE, WIDTH
from src.renderer import BACKGROUND, Renderer
from src.models import GameModel


class App:
    """Связать окно, игровую модель и отрисовщик."""

    def __init__(self):
        """Создать окно, холст, модель и обработчики ввода."""
        self.window = tk.Tk()
        self.window.title("Астероиды | Asteroids")
        self.window.resizable(False, False)
        self.canvas = tk.Canvas(
            self.window, width=WIDTH, height=HEIGHT, bg=BACKGROUND,
            highlightthickness=0
        )
        self.canvas.pack()
        self.model = GameModel()
        self.renderer = Renderer(self.canvas)
        self.pressed = set()
        self.last_frame_at = time.monotonic()

        self.window.bind("<KeyPress>", self.on_key_press)
        self.window.bind("<KeyRelease>", self.on_key_release)
        self.canvas.bind("<Button-1>", self.on_click)

    def on_key_press(self, event):
        """Запомнить клавишу или выполнить разовое действие."""
        key = event.keysym.lower()
        self.pressed.add(key)
        if key == "space":
            self.model.fire()
        elif key in ("p", "cyrillic_з"):
            self.model.toggle_pause()

    def on_key_release(self, event):
        """Удалить клавишу из множества зажатых клавиш."""
        self.pressed.discard(event.keysym.lower())

    def on_click(self, event):
        """Начать игру только при щелчке внутри кнопки заставки."""
        if self.model.state == TITLE:
            item = self.canvas.find_withtag("current")
            if item and "start_button" in self.canvas.gettags(item[0]):
                self.model.start()

    def controls(self):
        """Вернуть направление поворота и состояние двигателя."""
        turn = 0
        if self.pressed & {"left", "a", "cyrillic_ф"}:
            turn -= 1
        if self.pressed & {"right", "d", "cyrillic_в"}:
            turn += 1
        thrust = bool(self.pressed & {"up", "w", "cyrillic_ц"})
        return turn, thrust

    def update(self):
        """Обновить игру и экран, затем запланировать следующий кадр."""
        now = time.monotonic()
        dt = min(0.05, now - self.last_frame_at)
        self.last_frame_at = now
        turn, thrust = self.controls()

        if self.model.state == PLAYING:
            self.model.update(dt, turn, thrust)
        elif self.model.state == PAUSED:
            # Не оставляем поворот или двигатель зажатыми после паузы.
            self.pressed.clear()

        self.renderer.draw(self.model, thrust=thrust)
        self.window.after(FRAME_DELAY_MS, self.update)

    def run(self):
        """Запустить обновление кадров и основной цикл tkinter."""
        self.update()
        self.window.mainloop()
