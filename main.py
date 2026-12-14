import pygame
import random
import math
import array

pygame.init()
try:
    pygame.mixer.init(frequency=22050, size=-16, channels=1)
    SOUND_ENABLED = True
except Exception:
    SOUND_ENABLED = False

# Полноэкранный режим с авто-масштабированием и VSync
BASE_W, BASE_H = 1280, 720
try:
    screen = pygame.display.set_mode((BASE_W, BASE_H), pygame.FULLSCREEN | pygame.SCALED, vsync=1)
except Exception:
    try:
        screen = pygame.display.set_mode((BASE_W, BASE_H), pygame.FULLSCREEN)
    except Exception:
        screen = pygame.display.set_mode((BASE_W, BASE_H))

pygame.display.set_caption("PC Smasher 3D — Разбей свой ПК")
clock = pygame.time.Clock()


def make_hit_sound(freq=120, duration=0.08):
    if not SOUND_ENABLED:
        return None
    sample_rate = 22050
    n_samples = int(sample_rate * duration)
    buf = array.array("h")
    for i in range(n_samples):
        t = i / sample_rate
        noise = random.uniform(-1, 1) * math.exp(-t * 35)
        wave = math.sin(2 * math.pi * freq * t) * math.exp(-t * 25)
        val = int(max(-1, min(1, (noise * 0.7 + wave * 0.3))) * 16000)
        buf.append(val)
    return pygame.mixer.Sound(buffer=buf)


def make_flame_sound():
    if not SOUND_ENABLED:
        return None
    sample_rate = 22050
    n_samples = int(sample_rate * 0.14)
    buf = array.array("h")
    for i in range(n_samples):
        t = i / sample_rate
        roar = random.uniform(-1, 1) * (0.6 + 0.4 * math.sin(2 * math.pi * 45 * t))
        val = int(max(-1, min(1, roar * 0.55)) * 12000)
        buf.append(val)
    return pygame.mixer.Sound(buffer=buf)


sound_punch = make_hit_sound(140, 0.06)
sound_bat = make_hit_sound(95, 0.10)
sound_hammer = make_hit_sound(60, 0.16)
sound_flame = make_flame_sound()

WALL_COLOR = (225, 212, 200)
DESK_TOP = (244, 240, 237)
DESK_FRONT = (212, 206, 200)
MAT_BLUE = (20, 95, 195)
MAT_LIGHT = (135, 195, 245)
CASE_BLACK = (25, 27, 30)
CASE_SIDE = (42, 46, 52)
WHITE_KEY = (245, 245, 248)

WEAPONS = {
    1: {"name": "Кулак", "dmg": 18, "radius": 40, "sound": sound_punch},
    2: {"name": "Бита", "dmg": 42, "radius": 65, "sound": sound_bat},
    3: {"name": "Кувалда", "dmg": 95, "radius": 95, "sound": sound_hammer},
    4: {"name": "Огнемёт", "dmg": 14, "radius": 80, "sound": sound_flame},
}


def draw_3d_box(surf, rect, depth_x, depth_y, front_col, top_col, side_col, border_col=None, radius=4):
    """Рисует объёмный 3D-параллелепипед с верхней и боковой гранями"""
    x, y, w, h = rect.x, rect.y, rect.w, rect.h
    # Верхняя грань
    top_pts = [
        (x, y),
        (x + depth_x, y + depth_y),
        (x + w + depth_x, y + depth_y),
        (x + w, y),
    ]
    pygame.draw.polygon(surf, top_col, top_pts)

    # Боковая грань (левая или правая в зависимости от знака depth_x)
    if depth_x >= 0:
        side_pts = [
            (x + w, y),
            (x + w + depth_x, y + depth_y),
            (x + w + depth_x, y + h + depth_y),
            (x + w, y + h),
        ]
    else:
        side_pts = [
            (x, y),
            (x + depth_x, y + depth_y),
            (x + depth_x, y + h + depth_y),
            (x, y + h),
        ]
    pygame.draw.polygon(surf, side_col, side_pts)

    # Передняя грань
    pygame.draw.rect(surf, front_col, rect, border_radius=radius)
    if border_col:
        pygame.draw.polygon(surf, border_col, top_pts, 1)
        pygame.draw.polygon(surf, border_col, side_pts, 1)
        pygame.draw.rect(surf, border_col, rect, 1, border_radius=radius)


class FlameParticle:
    """Частица огня для огнемёта"""
    def __init__(self, x, y, tx, ty):
        self.x = float(x)
        self.y = float(y)
        ang = math.atan2(ty - y, tx - x) + random.uniform(-0.24, 0.24)
        speed = random.uniform(11, 19)
        self.vx = math.cos(ang) * speed
        self.vy = math.sin(ang) * speed
        self.life = random.randint(18, 34)
        self.max_life = self.life
        self.size = random.randint(8, 18)

    def update(self, dt_scale):
        self.x += self.vx * dt_scale
        self.y += self.vy * dt_scale
        self.vy -= 0.15 * dt_scale
        self.size += 0.35 * dt_scale
        self.life -= 1 * dt_scale

    def draw(self, surf):
        if self.life <= 0:
            return
        ratio = self.life / self.max_life
        if ratio > 0.7:
            col = (255, 250, 170)
        elif ratio > 0.4:
            col = (255, 145, 25)
        elif ratio > 0.18:
            col = (225, 45, 15)
        else:
            col = (70, 70, 75)
        pygame.draw.circle(surf, col, (int(self.x), int(self.y)), max(2, int(self.size)))


class Particle:
    def __init__(self, x, y, color, size, shape="rect"):
        self.x = float(x)
        self.y = float(y)
        self.vx = random.uniform(-10, 10)
        self.vy = random.uniform(-13, -2)
        self.color = color
        self.size = size
        self.shape = shape
        self.angle = random.uniform(0, 360)
        self.v_angle = random.uniform(-12, 12)
        self.settled = False
        self.floor_y = random.randint(610, 665)

    def update(self, dt_scale):
        if self.settled:
            return
        self.vy += 0.45 * dt_scale
        self.x += self.vx * dt_scale
        self.y += self.vy * dt_scale
        self.angle += self.v_angle * dt_scale

        if self.y >= self.floor_y:
            self.y = self.floor_y
            self.vy *= -0.45
            self.vx *= 0.75
            self.v_angle *= 0.7
            if abs(self.vy) < 1.2:
                self.settled = True

    def draw(self, surf):
        if self.shape == "spark":
            pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), self.size)
        else:
            rect_surf = pygame.Surface((self.size, self.size // 2 + 2), pygame.SRCALPHA)
            rect_surf.fill(self.color)
            rotated = pygame.transform.rotate(rect_surf, self.angle)
            surf.blit(rotated, (self.x - rotated.get_width() // 2, self.y - rotated.get_height() // 2))


class ScrapMetal:
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.vx = random.uniform(-8, 8)
        self.vy = random.uniform(-11, -3)
        self.w = random.randint(22, 52)
        self.h = random.randint(12, 30)
        self.floor_y = random.randint(595, 650)
        self.color = random.choice([(80, 85, 92), (120, 125, 132), (55, 58, 64), (150, 155, 160)])
        self.points = [
            (random.randint(0, self.w // 2), 0),
            (self.w, random.randint(0, self.h // 2)),
            (random.randint(self.w // 2, self.w), self.h),
            (0, random.randint(self.h // 2, self.h)),
        ]

    def update(self, dt_scale):
        self.vy += 0.4 * dt_scale
        self.x += self.vx * dt_scale
        self.y += self.vy * dt_scale
        if self.y >= self.floor_y:
            self.y = self.floor_y
            self.vy *= -0.35
            self.vx *= 0.7

    def draw(self, surf):
        shifted = [(self.x + px, self.y + py) for px, py in self.points]
        top_shifted = [(px, py - 5) for px, py in shifted]
        pygame.draw.polygon(surf, (40, 42, 46), shifted)
        pygame.draw.polygon(surf, self.color, top_shifted)
        pygame.draw.polygon(surf, (25, 27, 30), top_shifted, 2)


class SetupGame:
    def __init__(self):
        self.max_hp = 2500
        self.hp = self.max_hp
        self.weapon_id = 1
        self.shake = 0.0
        self.cracks = []
        self.scorch_marks = []
        self.particles = []
        self.flames = []
        self.scrap_pile = []
        self.fan_angle = 0.0
        self.destroyed = False
        self.burn_level = 0.0
        self.flame_timer = 0.0

        # Зоны компонентов
        self.monitor_rect = pygame.Rect(210, 165, 440, 265)
        self.stand_rect = pygame.Rect(380, 430, 100, 95)
        self.case_rect = pygame.Rect(755, 110, 295, 460)
        self.kb_rect = pygame.Rect(150, 560, 340, 75)
        self.mouse_rect = pygame.Rect(640, 575, 78, 46)
        self.headphones_rect = pygame.Rect(185, 465, 130, 62)

        self.keys = [pygame.Rect(160 + (i % 15) * 21, 568 + (i // 15) * 17, 17, 14) for i in range(60)]
        self.fans_intact = [True, True]

        # Кнопки оружия на экране (для удобного клика мышкой в эмуляторе)
        self.weapon_buttons = {}
        for idx in range(1, 5):
            self.weapon_buttons[idx] = pygame.Rect(20 + (idx - 1) * 155, 62, 145, 36)
        self.reset_btn = pygame.Rect(650, 62, 150, 36)

    def cycle_weapon(self):
        self.weapon_id = (self.weapon_id % 4) + 1

    def handle_click(self, pos):
        # Проверяем нажатие по кнопкам интерфейса
        for w_id, rect in self.weapon_buttons.items():
            if rect.collidepoint(pos):
                self.weapon_id = w_id
                return
        if self.reset_btn.collidepoint(pos):
            self.__init__()
            return

        if self.weapon_id != 4:
            self.hit(pos)

    def spray_flame(self, target_pos, dt_scale):
        """Непрерывная струя огнемёта при зажатой ЛКМ"""
        nozzle_x, nozzle_y = 60, BASE_H - 50
        for _ in range(4):
            self.flames.append(FlameParticle(nozzle_x, nozzle_y, target_pos[0], target_pos[1]))

        self.flame_timer -= dt_scale
        if self.flame_timer <= 0:
            self.flame_timer = 5.0
            if sound_flame:
                sound_flame.play()
            self.apply_flame_damage(target_pos)

    def apply_flame_damage(self, pos):
        w = WEAPONS[4]
        self.shake = max(self.shake, 4.0)
        self.burn_level = min(1.0, self.burn_level + 0.015)

        if self.destroyed:
            for s in self.scrap_pile:
                if math.hypot(s.x - pos[0], s.y - pos[1]) < 110:
                    s.vy = random.uniform(-6, -2)
            return

        targets = [
            self.monitor_rect, self.case_rect, self.kb_rect,
            self.mouse_rect, self.headphones_rect, self.stand_rect
        ]
        for rect in targets:
            if rect.inflate(50, 50).collidepoint(pos):
                self.hp = max(0, self.hp - w["dmg"])
                if len(self.scorch_marks) < 160:
                    self.scorch_marks.append((
                        pos[0] + random.randint(-25, 25),
                        pos[1] + random.randint(-25, 25),
                        random.randint(16, 36)
                    ))
                for _ in range(4):
                    self.particles.append(Particle(pos[0], pos[1], (255, 160, 40), 3, "spark"))
                break

        if self.hp <= 0 and not self.destroyed:
            self.turn_into_scrap()

    def hit(self, pos):
        w = WEAPONS[self.weapon_id]
        if w["sound"]:
            w["sound"].play()
        self.shake = min(24.0, w["dmg"] / 2.5 + 5.0)

        if self.destroyed:
            for s in self.scrap_pile:
                if math.hypot(s.x - pos[0], s.y - pos[1]) < w["radius"] + 50:
                    s.vy = random.uniform(-12, -5)
                    s.vx = random.uniform(-9, 9)
            for _ in range(12):
                self.particles.append(Particle(pos[0], pos[1], (255, 210, 80), 4, "spark"))
            return

        hit_any = False
        targets = [
            (self.monitor_rect, (30, 30, 35)),
            (self.case_rect, (40, 45, 50)),
            (self.kb_rect, WHITE_KEY),
            (self.mouse_rect, (30, 30, 30)),
            (self.headphones_rect, (35, 35, 35)),
            (self.stand_rect, (25, 25, 25)),
        ]

        for rect, p_color in targets:
            if rect.collidepoint(pos):
                hit_any = True
                self.hp = max(0, self.hp - w["dmg"])
                self.add_crack(pos, w["radius"])

                if rect == self.kb_rect and self.keys:
                    for _ in range(min(len(self.keys), w["dmg"] // 8 + 1)):
                        k = self.keys.pop(random.randrange(len(self.keys)))
                        self.particles.append(Particle(k.x, k.y, WHITE_KEY, 14))

                if rect == self.case_rect and self.hp < self.max_hp * 0.55 and self.fans_intact[0]:
                    self.fans_intact[0] = False
                    self.particles.append(Particle(820, 230, (230, 230, 235), 48))
                if rect == self.case_rect and self.hp < self.max_hp * 0.30 and self.fans_intact[1]:
                    self.fans_intact[1] = False
                    self.particles.append(Particle(915, 230, (230, 230, 235), 48))

                for _ in range(w["dmg"] // 4 + 5):
                    self.particles.append(Particle(pos[0], pos[1], p_color, random.randint(6, 15)))
                for _ in range(7):
                    self.particles.append(Particle(pos[0], pos[1], (255, 220, 90), 3, "spark"))

        if not hit_any:
            for rect, _ in targets:
                if rect.inflate(w["radius"], w["radius"]).collidepoint(pos):
                    self.hp = max(0, self.hp - w["dmg"] // 3)
                    self.add_crack(pos, w["radius"] // 2)
                    break

        if self.hp <= 0 and not self.destroyed:
            self.turn_into_scrap()

    def add_crack(self, center, radius):
        for _ in range(random.randint(3, 6)):
            ang = random.uniform(0, 2 * math.pi)
            dist = random.uniform(12, radius)
            end = (center[0] + math.cos(ang) * dist, center[1] + math.sin(ang) * dist)
            mid = (
                (center[0] + end[0]) / 2 + random.uniform(-8, 8),
                (center[1] + end[1]) / 2 + random.uniform(-8, 8),
            )
            self.cracks.append((center, mid, end))

    def turn_into_scrap(self):
        self.destroyed = True
        self.shake = 38.0
        if sound_hammer:
            sound_hammer.play()
        for _ in range(55):
            rx = random.randint(180, 1020)
            ry = random.randint(160, 560)
            self.scrap_pile.append(ScrapMetal(rx, ry))
            self.particles.append(Particle(rx, ry, (255, 190, 60), 4, "spark"))

    def draw_environment(self, surf, mx, my):
        # Лёгкий 3D-параллакс камеры от движения мыши
        px = (mx - BASE_W / 2) * 0.025
        py = (my - BASE_H / 2) * 0.015

        surf.fill(WALL_COLOR)
        for wx in range(60, BASE_W + 100, 160):
            pygame.draw.arc(surf, (195, 180, 168), (wx - px * 0.5, -50, 100, 760), 0.5, 2.6, 2)

        # Полка сверху для объёма комнаты
        pygame.draw.rect(surf, (205, 192, 182), (0, 0, BASE_W, 48 + py * 0.4))
        pygame.draw.line(surf, (175, 162, 152), (0, 48 + py * 0.4), (BASE_W, 48 + py * 0.4), 3)

        # 3D-столешница с перспективой и передним торцом
        desk_y = 510 + py
        pygame.draw.rect(surf, DESK_TOP, (0, desk_y, BASE_W, BASE_H - desk_y))
        pygame.draw.rect(surf, DESK_FRONT, (0, BASE_H - 36, BASE_W, 36))
        pygame.draw.line(surf, (195, 190, 185), (0, desk_y), (BASE_W, desk_y), 4)

        # 3D-коврик в перспективе (трапеция)
        mat_pts = [
            (130 + px * 0.4, desk_y + 18),
            (1060 + px * 0.4, desk_y + 18),
            (1130 + px * 0.8, desk_y + 165),
            (75 + px * 0.8, desk_y + 165),
        ]
        pygame.draw.polygon(surf, MAT_BLUE, mat_pts)
        for i in range(7):
            bx = 145 + i * 135
            wave_pts = [
                (bx + px * 0.8, desk_y + 165),
                (bx + 45 + px * 0.6, desk_y + 90),
                (bx + 95 + px * 0.4, desk_y + 18),
                (bx + 135 + px * 0.4, desk_y + 18),
                (bx + 85 + px * 0.6, desk_y + 92),
                (bx + 40 + px * 0.8, desk_y + 165),
            ]
            pygame.draw.polygon(surf, MAT_LIGHT, wave_pts)

    def draw_pc_setup(self, surf, mx, my):
        px = int((mx - BASE_W / 2) * 0.03)
        py = int((my - BASE_H / 2) * 0.015)

        dmg_ratio = 1 - (self.hp / self.max_hp)
        sag = int(dmg_ratio * 26)
        burn_tint = int(self.burn_level * 40)

        # 1. Объёмные наушники слева
        if self.hp > self.max_hp * 0.15:
            hx, hy = 190 + px, 465 + py + sag // 2
            pygame.draw.arc(surf, (32, 32, 36), (hx, hy, 120, 80), 0, math.pi, 12)
            pygame.draw.ellipse(surf, (45, 45, 50), (hx - 14, hy + 22, 38, 48))
            pygame.draw.ellipse(surf, (22, 22, 25), (hx - 8, hy + 24, 34, 46))
            pygame.draw.ellipse(surf, (45, 45, 50), (hx + 96, hy + 22, 38, 48))
            pygame.draw.ellipse(surf, (22, 22, 25), (hx + 92, hy + 24, 34, 46))

        # 2. 3D-ножка монитора
        sx, sy = 380 + px, 430 + py
        pygame.draw.polygon(surf, (26, 28, 32), [
            (sx - 20, sy + 95), (sx + 120, sy + 95),
            (sx + 95, sy + 72), (sx + 5, sy + 72)
        ])
        draw_3d_box(
            surf,
            pygame.Rect(sx + 32, sy - 5 + sag, 36, 82 - sag),
            10, -6, (28, 30, 34), (45, 48, 54), (20, 22, 25), radius=2
        )

        # 3. 3D-Монитор (с толщиной корпуса и верхней гранью)
        mon = self.monitor_rect.move(px, py + sag)
        draw_3d_box(
            surf, mon, 14, -10,
            (22, 24, 27), (44, 48, 54), (16, 18, 20), (12, 12, 14), radius=5
        )
        screen_area = mon.inflate(-16, -20)
        sc = max(10, 34 - burn_tint) if dmg_ratio < 0.4 else 16
        pygame.draw.rect(surf, (sc, sc + 2, sc + 5), screen_area)

        if 0.20 < dmg_ratio < 0.95:
            for _ in range(int(dmg_ratio * 18)):
                gx = random.randint(screen_area.left, screen_area.right - 25)
                gy = random.randint(screen_area.top, screen_area.bottom - 5)
                gcol = random.choice([(0, 255, 180), (255, 40, 120), (255, 255, 255)])
                pygame.draw.rect(surf, gcol, (gx, gy, random.randint(12, 70), 3))

        # 4. 3D-Системный блок (с перспективой передней и верхней стенок)
        case = self.case_rect.move(px, py + sag // 2)
        draw_3d_box(
            surf, case, 26, -16,
            CASE_BLACK, (48, 52, 58), (18, 20, 24), (12, 12, 14), radius=6
        )
        # Передняя стеклянная панель под углом
        front_glass = [
            (case.right, case.top + 6),
            (case.right + 26, case.top - 10),
            (case.right + 26, case.bottom - 18),
            (case.right, case.bottom - 4),
        ]
        pygame.draw.polygon(surf, (30, 38, 46), front_glass)
        pygame.draw.polygon(surf, (80, 95, 110), front_glass, 1)

        # Внутреннее пространство и белые 3D-кулеры
        inner = pygame.Rect(case.left + 16, case.top + 20, case.width - 34, case.height - 60)
        pygame.draw.rect(surf, (15, 17, 20), inner)

        self.fan_angle = (self.fan_angle + (6.0 if self.hp > 500 else 1.2)) % 360
        fan_positions = [(case.left + 78, case.top + 130), (case.left + 172, case.top + 130)]
        for idx, (fx, fy) in enumerate(fan_positions):
            if self.fans_intact[idx]:
                pygame.draw.circle(surf, (170, 175, 182), (fx + 5, fy - 3), 38)
                pygame.draw.circle(surf, (235, 238, 242), (fx, fy), 38)
                for b in range(7):
                    ang = math.radians(self.fan_angle + b * (360 / 7))
                    bx = fx + math.cos(ang) * 33
                    by = fy + math.sin(ang) * 33
                    pygame.draw.line(surf, (150, 155, 162), (fx, fy), (bx, by), 3)
                pygame.draw.circle(surf, (40, 42, 46), (fx, fy), 12)

        # 3D-видеокарта внутри
        draw_3d_box(
            surf, pygame.Rect(case.left + 45, case.top + 215, 165, 28),
            12, -7, (45, 48, 54), (85, 90, 98), (30, 32, 36), radius=2
        )
        # Наклейка
        pygame.draw.rect(surf, (230, 230, 230), (case.left + 24, case.top + 30, 42, 18))

        # 5. 3D-Клавиатура и объёмные клавиши
        kb = self.kb_rect.move(px, py + sag // 3)
        draw_3d_box(
            surf, kb, 12, -10,
            (195, 198, 205), (232, 235, 240), (165, 168, 175), (140, 142, 148), radius=5
        )
        for k in self.keys:
            kr = k.move(px, py + sag // 3)
            draw_3d_box(surf, kr, 3, -3, WHITE_KEY, (255, 255, 255), (200, 202, 208), radius=2)

        # 6. Объёмная мышка
        mr = self.mouse_rect.move(px, py + sag // 3)
        pygame.draw.ellipse(surf, (45, 48, 54), mr.move(4, -4))
        pygame.draw.ellipse(surf, (22, 24, 28), mr)

        # Следы гари от огнемёта
        for sx_m, sy_m, sr in self.scorch_marks:
            scorch_surf = pygame.Surface((sr * 2, sr * 2), pygame.SRCALPHA)
            pygame.draw.circle(scorch_surf, (15, 12, 10, 95), (sr, sr), sr)
            surf.blit(scorch_surf, (sx_m - sr + px, sy_m - sr + py))

        # Трещины
        for c1, c2, c3 in self.cracks:
            p1 = (c1[0] + px, c1[1] + py)
            p2 = (c2[0] + px, c2[1] + py)
            p3 = (c3[0] + px, c3[1] + py)
            pygame.draw.lines(surf, (210, 225, 240), False, [p1, p2, p3], 2)

    def draw_flamethrower_nozzle(self, surf, mx, my):
        """Сопло огнемёта в левом нижнем углу, поворачивается за курсором"""
        ox, oy = 45, BASE_H - 35
        ang = math.atan2(my - oy, mx - ox)
        ex = ox + math.cos(ang) * 95
        ey = oy + math.sin(ang) * 95
        pygame.draw.line(surf, (45, 48, 54), (ox, oy), (ex, ey), 20)
        pygame.draw.line(surf, (95, 100, 108), (ox, oy), (ex, ey), 10)
        pygame.draw.circle(surf, (255, 140, 30), (int(ex), int(ey)), 8)

    def draw_ui(self, surf, fps):
        font = pygame.font.SysFont("arial", 20, bold=True)
        small_font = pygame.font.SysFont("arial", 17, bold=True)
        big_font = pygame.font.SysFont("arial", 32, bold=True)

        # Полоса прочности ПК
        bar_w = 460
        pygame.draw.rect(surf, (40, 42, 48), (20, 18, bar_w, 32), border_radius=6)
        fill_w = int(bar_w * (self.hp / self.max_hp))
        bar_color = (60, 210, 110) if self.hp > 1250 else (245, 175, 45) if self.hp > 500 else (235, 60, 60)
        if fill_w > 0:
            pygame.draw.rect(surf, bar_color, (20, 18, fill_w, 32), border_radius=6)
        pygame.draw.rect(surf, (255, 255, 255), (20, 18, bar_w, 32), 2, border_radius=6)

        hp_text = font.render(f"Прочность ПК: {self.hp} / {self.max_hp}", True, (255, 255, 255))
        surf.blit(hp_text, (34, 22))

        # Счётчик FPS (справа сверху)
        fps_box = pygame.Rect(BASE_W - 210, 18, 190, 34)
        pygame.draw.rect(surf, (25, 28, 34), fps_box, border_radius=6)
        pygame.draw.rect(surf, (90, 220, 130), fps_box, 2, border_radius=6)
        fps_text = small_font.render(f"FPS: {int(fps)} / 240 VSync", True, (90, 240, 140))
        surf.blit(fps_text, (fps_box.x + 14, fps_box.y + 7))

        # Интерактивные кнопки выбора оружия (удобно и мышкой, и клавишами 1-4)
        for w_id, rect in self.weapon_buttons.items():
            active = (self.weapon_id == w_id)
            bg = (240, 110, 30) if (active and w_id == 4) else (55, 145, 235) if active else (42, 46, 54)
            pygame.draw.rect(surf, bg, rect, border_radius=6)
            pygame.draw.rect(surf, (255, 255, 255) if active else (130, 135, 145), rect, 2, border_radius=6)
            label = small_font.render(f"[{w_id}] {WEAPONS[w_id]['name']}", True, (255, 255, 255))
            surf.blit(label, (rect.x + 14, rect.y + 8))

        # Кнопка [R] Новый ПК
        pygame.draw.rect(surf, (45, 155, 85), self.reset_btn, border_radius=6)
        pygame.draw.rect(surf, (255, 255, 255), self.reset_btn, 2, border_radius=6)
        r_label = small_font.render("[R] Новый ПК", True, (255, 255, 255))
        surf.blit(r_label, (self.reset_btn.x + 18, self.reset_btn.y + 8))

        if self.destroyed:
            end_text = big_font.render("ПК РАЗБИТ В КУСОЧКИ МЕТАЛЛА! Нажми [R] или кнопку сверху", True, (215, 25, 25))
            surf.blit(end_text, (BASE_W // 2 - end_text.get_width() // 2, 125))


def main():
    game = SetupGame()
    running = True

    while running:
        # Ограничение 240 FPS с расчётом delta-time для плавной физики
        dt_ms = clock.tick(240)
        dt_scale = min(3.0, (dt_ms / 1000.0) * 60.0)
        mx, my = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_1:
                    game.weapon_id = 1
                elif event.key == pygame.K_2:
                    game.weapon_id = 2
                elif event.key == pygame.K_3:
                    game.weapon_id = 3
                elif event.key == pygame.K_4:
                    game.weapon_id = 4
                elif event.key == pygame.K_r:
                    game = SetupGame()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    game.handle_click(event.pos)
                elif event.button == 3:
                    game.cycle_weapon()

        # Непрерывная атака огнемётом при удержании левой кнопки мыши
        if pygame.mouse.get_pressed()[0] and game.weapon_id == 4:
            game.spray_flame((mx, my), dt_scale)

        for p in game.particles:
            p.update(dt_scale)
        for s in game.scrap_pile:
            s.update(dt_scale)
        for f in game.flames:
            f.update(dt_scale)
        game.flames = [f for f in game.flames if f.life > 0]

        canvas = pygame.Surface((BASE_W, BASE_H))
        game.draw_environment(canvas, mx, my)

        if not game.destroyed:
            game.draw_pc_setup(canvas, mx, my)
        else:
            for s in game.scrap_pile:
                s.draw(canvas)

        for p in game.particles:
            p.draw(canvas)
        for f in game.flames:
            f.draw(canvas)

        if game.weapon_id == 4:
            game.draw_flamethrower_nozzle(canvas, mx, my)

        game.draw_ui(canvas, clock.get_fps())

        shake_int = int(game.shake)
        ox = random.randint(-shake_int, shake_int) if shake_int > 0 else 0
        oy = random.randint(-shake_int, shake_int) if shake_int > 0 else 0
        if game.shake > 0:
            game.shake = max(0.0, game.shake - 1.5 * dt_scale)

        screen.fill((0, 0, 0))
        screen.blit(canvas, (ox, oy))
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
