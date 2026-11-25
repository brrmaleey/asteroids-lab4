"""Отрисовка игрового поля, фона и интерфейса на холсте tkinter."""

import math
import random
import time
import tkinter as tk

from src import __author__, __group__
from src.models import (
    HEIGHT, PAUSED, PLAYING, SHIP_RADIUS, TITLE, WIDTH,
)

# Цвета интерфейса: почти чёрный космос с бирюзовыми и янтарными акцентами.
BACKGROUND = "#07111f"
STAR_COLOR = "#93b6c8"
MINT = "#59f0d0"
AMBER = "#ffca75"
TEXT = "#e8f3f7"
MUTED = "#91a8b5"
PANEL = "#0c1b2b"


class Renderer:
    """Рисовать один полный кадр игры на переданном холсте."""

    def __init__(self, canvas):
        """Сохранить холст и создать неподвижное звёздное поле."""
        self.canvas = canvas
        random.seed(14)
        self.stars = [
            (random.randrange(WIDTH), random.randrange(HEIGHT),
             random.choice((1, 1, 2)))
            for _ in range(115)
        ]
        self.drifting_rocks = [
            [random.randrange(WIDTH), random.randrange(HEIGHT),
             random.randrange(10, 25), random.random() * 0.7 + 0.35]
            for _ in range(13)
        ]
        self.last_background_time = time.monotonic()

    def draw(self, model, thrust=False):
        """Нарисовать фон, интерфейс и объекты текущего состояния."""
        now = time.monotonic()
        self.canvas.delete("all")
        self.draw_background(now)
        self.draw_hud(model)

        if model.state in (PLAYING, PAUSED):
            for asteroid in model.asteroids:
                self.draw_asteroid(asteroid)
            for bullet in model.bullets:
                self.draw_bullet(bullet)
            for explosion in model.explosions:
                self.draw_explosion(explosion, now)
            if model.ship:
                self.draw_ship(model.ship, thrust, now)

        if model.state == TITLE:
            self.draw_title(model)
        elif model.state == PAUSED:
            self.draw_pause()

    def draw_background(self, now):
        """Нарисовать неподвижные звёзды и движущийся слой камней."""
        self.canvas.configure(bg=BACKGROUND)
        for x, y, size in self.stars:
            self.canvas.create_oval(
                x, y, x + size, y + size,
                fill=STAR_COLOR, outline=""
            )

        dt = min(0.05, now - self.last_background_time)
        self.last_background_time = now
        for rock in self.drifting_rocks:
            rock[0] -= 24 * rock[3] * dt
            if rock[0] < -rock[2] * 2:
                rock[0] = WIDTH + rock[2]
                rock[1] = random.randrange(HEIGHT)
            self.draw_background_rock(rock)

        # Тонкие линии помогают глазу видеть границы поля без рамки.
        self.canvas.create_line(18, 18, WIDTH - 18, 18,
                                fill="#172c3e", width=1)
        self.canvas.create_line(18, HEIGHT - 18, WIDTH - 18, HEIGHT - 18,
                                fill="#172c3e", width=1)

    def draw_background_rock(self, rock):
        """Нарисовать полупрозрачный астероид дальнего плана."""
        x, y, radius, _speed = rock
        self.canvas.create_oval(
            x - radius, y - radius, x + radius, y + radius,
            fill="#102234", outline="#294154", width=1, stipple="gray50"
        )
        self.canvas.create_oval(
            x - radius * 0.36, y - radius * 0.32,
            x - radius * 0.08, y - radius * 0.04,
            fill="#0a1725", outline=""
        )

    def draw_hud(self, model):
        """Показать очки и оставшиеся жизни в верхней панели."""
        self.canvas.create_text(
            36, 35, anchor="w", text="ASTEROID FIELD / 04",
            fill=MUTED, font=("Helvetica", 10, "bold")
        )
        self.canvas.create_text(
            36, 65, anchor="w", text=f"ОЧКИ   {model.score:03d}",
            fill=TEXT, font=("Helvetica", 18, "bold")
        )
        hearts = "◆ " * max(0, model.lives)
        self.canvas.create_text(
            WIDTH - 36, 65, anchor="e", text=f"ЖИЗНИ   {hearts.strip()}",
            fill=AMBER, font=("Helvetica", 15, "bold")
        )
        self.canvas.create_line(30, 88, WIDTH - 30, 88,
                                fill="#1b3347", width=1)

    def draw_title(self, model):
        """Нарисовать заставку и активную область запуска игры."""
        center_x = WIDTH / 2
        center_y = HEIGHT / 2
        self.canvas.create_text(
            center_x, center_y - 112, text="ASTEROIDS",
            fill=TEXT, font=("Helvetica", 42, "bold")
        )
        self.canvas.create_text(
            center_x, center_y - 70, text="ГЛУБОКИЙ КОСМОС • ОДИН ПИЛОТ",
            fill=MINT, font=("Helvetica", 11, "bold")
        )
        self.canvas.create_text(
            center_x, center_y - 28,
            text="Разверни корабль. Держи курс. Не дай камням задеть корпус.",
            fill=MUTED, font=("Helvetica", 12)
        )

        # Только этот прямоугольник реагирует на щелчок мыши.
        self.canvas.create_rectangle(
            center_x - 132, center_y + 12,
            center_x + 132, center_y + 66,
            fill=PANEL, outline=MINT, width=2, tags="start_button"
        )
        label = model.last_message or "НАЧАТЬ ПОЛЁТ"
        self.canvas.create_text(
            center_x, center_y + 39, text=label,
            fill=TEXT, font=("Helvetica", 14, "bold"), tags="start_button"
        )
        self.canvas.create_text(
            center_x, center_y + 104,
            text="← → поворот     ↑ ускорение     ПРОБЕЛ выстрел     P пауза",
            fill=MUTED, font=("Helvetica", 10)
        )
        self.canvas.create_text(
            center_x, HEIGHT - 38,
            text=f"{__author__}  •  {__group__}",
            fill="#536e7e", font=("Helvetica", 9)
        )

    def draw_asteroid(self, asteroid):
        """Построить неровный многоугольник астероида на экране."""
        points = []
        count = len(asteroid.shape)
        for index, variation in enumerate(asteroid.shape):
            angle = asteroid.angle + math.tau * index / count
            radius = asteroid.radius * variation
            points.extend((
                asteroid.x + math.cos(angle) * radius,
                asteroid.y + math.sin(angle) * radius,
            ))
        self.canvas.create_polygon(
            *points, fill="#182b3a", outline=AMBER,
            width=2, joinstyle=tk.ROUND
        )
        self.canvas.create_oval(
            asteroid.x - asteroid.radius * 0.2,
            asteroid.y - asteroid.radius * 0.1,
            asteroid.x + asteroid.radius * 0.16,
            asteroid.y + asteroid.radius * 0.24,
            fill="#0b1723", outline=""
        )

    def draw_bullet(self, bullet):
        """Нарисовать яркую ракету с коротким световым следом."""
        length = 12
        speed = math.hypot(bullet.vx, bullet.vy)
        tail_x = bullet.x - bullet.vx / speed * length
        tail_y = bullet.y - bullet.vy / speed * length
        self.canvas.create_line(
            tail_x, tail_y, bullet.x, bullet.y,
            fill=MINT, width=3, capstyle=tk.ROUND
        )

    def draw_ship(self, ship, thrust, now):
        """Повернуть контур корабля; включить пламя при ускорении."""
        angle = ship.angle

        def rotate(point):
            """Перевести локальную точку корабля в координаты холста."""
            x, y = point
            return (ship.x + x * math.cos(angle) - y * math.sin(angle),
                    ship.y + x * math.sin(angle) + y * math.cos(angle))

        if thrust:
            flicker = 7 + 5 * abs(math.sin(now * 34))
            flame = [rotate((-6, 10)), rotate((0, 14 + flicker)),
                     rotate((6, 10))]
            self.canvas.create_polygon(
                *[coordinate for point in flame for coordinate in point],
                fill=AMBER, outline=""
            )

        points = [rotate(point) for point in
                  ((0, -SHIP_RADIUS), (-11, 12), (0, 7), (11, 12))]
        flat_points = [coordinate for point in points for coordinate in point]
        outline = MINT
        if now < ship.invulnerable_until and int(now * 12) % 2 == 0:
            outline = "#315c66"
        self.canvas.create_polygon(
            *flat_points, fill=BACKGROUND, outline=outline,
            width=2, joinstyle=tk.ROUND
        )
        center = rotate((0, 2))
        self.canvas.create_oval(
            center[0] - 2, center[1] - 2, center[0] + 2, center[1] + 2,
            fill=TEXT, outline=""
        )

    def draw_explosion(self, explosion, now):
        """Показать расширяющиеся кольца и искры после столкновения."""
        progress = explosion.progress(now)
        radius = 8 + progress * 38
        color = AMBER if progress < 0.55 else "#df805b"
        self.canvas.create_oval(
            explosion.x - radius, explosion.y - radius,
            explosion.x + radius, explosion.y + radius,
            outline=color, width=max(1, int(4 * (1 - progress)))
        )
        for index in range(8):
            angle = math.tau * index / 8
            spark_radius = radius * (0.55 + 0.3 * math.sin(index + progress))
            x = explosion.x + math.cos(angle) * spark_radius
            y = explosion.y + math.sin(angle) * spark_radius
            self.canvas.create_oval(x - 2, y - 2, x + 2, y + 2,
                                    fill=color, outline="")

    def draw_pause(self):
        """Показать надпись паузы, пока объекты остаются видимыми."""
        self.canvas.create_rectangle(
            WIDTH / 2 - 130, HEIGHT / 2 - 50,
            WIDTH / 2 + 130, HEIGHT / 2 + 50,
            fill=PANEL, outline=MINT, width=2
        )
        self.canvas.create_text(
            WIDTH / 2, HEIGHT / 2 - 8, text="ПАУЗА",
            fill=TEXT, font=("Helvetica", 24, "bold")
        )
        self.canvas.create_text(
            WIDTH / 2, HEIGHT / 2 + 25, text="P — продолжить",
            fill=MUTED, font=("Helvetica", 11)
        )
