"""Игровые объекты, параметры и правила игры «Астероиды»."""

import math
import random
import time

# Размер игрового поля и частота обновления окна.
WIDTH = 960
HEIGHT = 640
FRAME_DELAY_MS = 16

# Параметры корабля. Скорости задаются в пикселях в секунду.
SHIP_TURN_SPEED = 3.8
SHIP_THRUST = 300
SHIP_MAX_SPEED = 360
SHIP_DRAG = 0.42
SHIP_RADIUS = 15
SHIP_INVULNERABLE_TIME = 1.8

# Параметры выстрела. За время жизни ракета проходит меньше высоты поля.
BULLET_SPEED = 500
BULLET_LIFETIME = 0.48
BULLET_COOLDOWN = 0.22
BULLET_RADIUS = 3

# Параметры астероидов и частоты их появления.
ASTEROID_MIN_RADIUS = 18
ASTEROID_MAX_RADIUS = 42
ASTEROID_SPAWN_INTERVAL = 1.15
MAX_ASTEROIDS = 18

# Начальное состояние игры.
START_LIVES = 3
TITLE = "title"
PLAYING = "playing"
PAUSED = "paused"


class Ship:
    """Корабль игрока: положение, направление и линейная скорость."""

    def __init__(self, x, y):
        """Создать неподвижный корабль в точке (x, y)."""
        self.x = x
        self.y = y
        self.angle = 0.0
        self.vx = 0.0
        self.vy = 0.0
        self.invulnerable_until = 0.0

    def update(self, dt, turn, thrust, width, height):
        """Повернуть и переместить корабль за dt секунд.

        Аргумент turn равен -1, 0 или 1. Ускорение направлено вдоль носа;
        сопротивление среды постепенно уменьшает обе компоненты скорости.
        """
        self.angle += turn * SHIP_TURN_SPEED * dt
        if thrust:
            self.vx += math.sin(self.angle) * SHIP_THRUST * dt
            self.vy -= math.cos(self.angle) * SHIP_THRUST * dt

        # Ограничиваем скорость, чтобы корабль оставался управляемым.
        speed = math.hypot(self.vx, self.vy)
        if speed > SHIP_MAX_SPEED:
            scale = SHIP_MAX_SPEED / speed
            self.vx *= scale
            self.vy *= scale

        # Множитель трения зависит от времени кадра, поэтому замедление
        # остаётся примерно одинаковым на разных компьютерах.
        drag = max(0.0, 1.0 - SHIP_DRAG * dt)
        self.vx *= drag
        self.vy *= drag
        self.x = (self.x + self.vx * dt) % width
        self.y = (self.y + self.vy * dt) % height


class Asteroid:
    """Астероид с неровным контуром и случайным вращением."""

    def __init__(self, x, y, radius):
        """Создать астероид радиуса radius в точке (x, y)."""
        self.x = x
        self.y = y
        self.radius = radius
        self.angle = random.uniform(0, math.tau)
        self.rotation_speed = random.uniform(-1.0, 1.0)
        self.speed = random.uniform(35, 105)
        direction = random.uniform(0, math.tau)
        self.vx = math.cos(direction) * self.speed
        self.vy = math.sin(direction) * self.speed

        # Неравные расстояния от центра создают узнаваемый каменный контур.
        point_count = random.randint(8, 11)
        self.shape = [
            random.uniform(0.76, 1.12) for _ in range(point_count)
        ]

    def update(self, dt, width, height):
        """Сдвинуть астероид, повернуть его и завернуть через границы."""
        self.x = (self.x + self.vx * dt) % width
        self.y = (self.y + self.vy * dt) % height
        self.angle = (self.angle + self.rotation_speed * dt) % math.tau


class Bullet:
    """Ракета, летящая по направлению носа корабля."""

    def __init__(self, ship, now):
        """Выпустить ракету из носа корабля и задать ей время жизни."""
        direction_x = math.sin(ship.angle)
        direction_y = -math.cos(ship.angle)
        nose_distance = SHIP_RADIUS + 5
        self.x = (ship.x + direction_x * nose_distance) % WIDTH
        self.y = (ship.y + direction_y * nose_distance) % HEIGHT
        self.vx = ship.vx + direction_x * BULLET_SPEED
        self.vy = ship.vy + direction_y * BULLET_SPEED
        self.radius = BULLET_RADIUS
        self.expires_at = now + BULLET_LIFETIME

    def update(self, dt):
        """Переместить ракету с переходом через края поля."""
        self.x = (self.x + self.vx * dt) % WIDTH
        self.y = (self.y + self.vy * dt) % HEIGHT


class Explosion:
    """Короткая анимация вспышки в месте столкновения."""

    def __init__(self, x, y, now):
        """Создать вспышку в точке (x, y)."""
        self.x = x
        self.y = y
        self.started_at = now
        self.duration = 0.48

    def progress(self, now):
        """Вернуть долю времени анимации от нуля до единицы."""
        return min(1.0, (now - self.started_at) / self.duration)


class GameModel:
    """Хранить состояние игры и обновлять правила одного кадра."""

    def __init__(self):
        """Подготовить игровое поле и показать стартовую заставку."""
        self.score = 0
        self.lives = START_LIVES
        self.state = TITLE
        self.ship = None
        self.asteroids = []
        self.bullets = []
        self.explosions = []
        self.last_shot_at = 0.0
        self.next_asteroid_at = 0.0
        self.last_message = ""

    def start(self):
        """Начать новую игру после щелчка по прямоугольнику заставки."""
        self.score = 0
        self.lives = START_LIVES
        self.asteroids = []
        self.bullets = []
        self.explosions = []
        self.ship = Ship(WIDTH / 2, HEIGHT / 2)
        self.state = PLAYING
        self.last_message = ""
        self.next_asteroid_at = time.monotonic() + 0.4

    def fire(self):
        """Выпустить ракету, если игра идёт и перезарядка завершена."""
        now = time.monotonic()
        if (self.state == PLAYING and self.ship
                and now - self.last_shot_at >= BULLET_COOLDOWN):
            self.bullets.append(Bullet(self.ship, now))
            self.last_shot_at = now

    def update(self, dt, turn=0, thrust=False):
        """Обновить все игровые объекты на один промежуток времени."""
        if self.state != PLAYING:
            return

        now = time.monotonic()
        self.ship.update(dt, turn, thrust, WIDTH, HEIGHT)
        for asteroid in self.asteroids:
            asteroid.update(dt, WIDTH, HEIGHT)
        for bullet in self.bullets:
            bullet.update(dt)

        self.bullets = [
            bullet for bullet in self.bullets if now < bullet.expires_at
        ]
        self.explosions = [
            explosion for explosion in self.explosions
            if explosion.progress(now) < 1.0
        ]
        self.spawn_asteroid(now)
        self.check_bullet_hits(now)
        self.check_ship_hit(now)

    def spawn_asteroid(self, now):
        """Добавлять астероид через заданный промежуток времени."""
        if now < self.next_asteroid_at or len(self.asteroids) >= MAX_ASTEROIDS:
            return

        # Не создаём астероид прямо на возродившемся корабле.
        for _ in range(20):
            x = random.uniform(0, WIDTH)
            y = random.uniform(0, HEIGHT)
            if self.distance(x, y, self.ship.x, self.ship.y) > 150:
                break
        radius = random.uniform(ASTEROID_MIN_RADIUS, ASTEROID_MAX_RADIUS)
        self.asteroids.append(Asteroid(x, y, radius))
        self.next_asteroid_at = now + ASTEROID_SPAWN_INTERVAL

    def check_bullet_hits(self, now):
        """Удалить столкнувшиеся ракеты и астероиды, начислить очки."""
        hit_bullets = set()
        hit_asteroids = set()
        for bullet_index, bullet in enumerate(self.bullets):
            for asteroid_index, asteroid in enumerate(self.asteroids):
                if asteroid_index in hit_asteroids:
                    continue
                distance = self.distance(
                    bullet.x, bullet.y, asteroid.x, asteroid.y
                )
                if distance < bullet.radius + asteroid.radius:
                    hit_bullets.add(bullet_index)
                    hit_asteroids.add(asteroid_index)
                    self.explosions.append(
                        Explosion(asteroid.x, asteroid.y, now)
                    )
                    self.score += 1
                    break

        self.bullets = [
            bullet for index, bullet in enumerate(self.bullets)
            if index not in hit_bullets
        ]
        self.asteroids = [
            asteroid for index, asteroid in enumerate(self.asteroids)
            if index not in hit_asteroids
        ]

    def check_ship_hit(self, now):
        """Снять жизнь при столкновении и возродить корабль в центре."""
        if now < self.ship.invulnerable_until:
            return

        for index, asteroid in enumerate(self.asteroids):
            if self.distance(self.ship.x, self.ship.y,
                             asteroid.x, asteroid.y) < (
                                 SHIP_RADIUS + asteroid.radius
                             ):
                self.explosions.append(
                    Explosion(asteroid.x, asteroid.y, now)
                )
                self.asteroids.pop(index)
                self.lives -= 1
                if self.lives <= 0:
                    self.state = TITLE
                    self.ship = None
                    self.bullets.clear()
                    self.asteroids.clear()
                    self.last_message = "ПОПЫТКИ ЗАКОНЧИЛИСЬ"
                else:
                    self.ship = Ship(WIDTH / 2, HEIGHT / 2)
                    self.ship.invulnerable_until = (
                        now + SHIP_INVULNERABLE_TIME
                    )
                return

    @staticmethod
    def distance(x1, y1, x2, y2):
        """Найти кратчайшее расстояние с учётом перехода через края."""
        dx = abs(x1 - x2)
        dy = abs(y1 - y2)
        dx = min(dx, WIDTH - dx)
        dy = min(dy, HEIGHT - dy)
        return math.hypot(dx, dy)

    def toggle_pause(self):
        """Остановить игру или продолжить её после паузы."""
        if self.state == PLAYING:
            self.state = PAUSED
        elif self.state == PAUSED:
            self.state = PLAYING
