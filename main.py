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

BASE_W, BASE_H = 1280, 720
try:
    screen = pygame.display.set_mode((BASE_W, BASE_H), pygame.FULLSCREEN | pygame.SCALED, vsync=1)
except Exception:
    try:
        screen = pygame.display.set_mode((BASE_W, BASE_H), pygame.FULLSCREEN)
    except Exception:
        screen = pygame.display.set_mode((BASE_W, BASE_H))

pygame.display.set_caption("PC Smasher 3D: Chaos Edition")
clock = pygame.time.Clock()


def make_sound(freq=120, duration=0.08, noise_mix=0.7, sweep=0.0):
    if not SOUND_ENABLED:
        return None
    sr = 22050
    n = int(sr * duration)
    buf = array.array("h")
    for i in range(n):
        t = i / sr
        f = max(20.0, freq + sweep * t)
        noise = random.uniform(-1, 1) * math.exp(-t * 32)
        wave = math.sin(2 * math.pi * f * t) * math.exp(-t * 22)
        val = int(max(-1, min(1, noise * noise_mix + wave * (1 - noise_mix))) * 15000)
        buf.append(val)
    return pygame.mixer.Sound(buffer=buf)


snd_punch = make_sound(145, 0.06, 0.7)
snd_bat = make_sound(95, 0.10, 0.65)
snd_hammer = make_sound(58, 0.18, 0.75)
snd_flame = make_sound(75, 0.14, 0.95)
snd_laser = make_sound(880, 0.16, 0.15, -3600)
snd_boom = make_sound(48, 0.45, 0.85, -40)
snd_coin = make_sound(720, 0.09, 0.05, 1800)

WALL_LIGHT = (225, 212, 200)
WALL_DARK = (26, 28, 36)
DESK_TOP = (244, 240, 237)
DESK_FRONT = (212, 206, 200)
MAT_BLUE = (20, 95, 195)
MAT_LIGHT = (135, 195, 245)
CASE_BLACK = (25, 27, 30)
WHITE_KEY = (245, 245, 248)

WEAPONS = {
    1: {"name": "Кулак", "dmg": 22, "radius": 42, "sound": snd_punch},
    2: {"name": "Бита", "dmg": 52, "radius": 68, "sound": snd_bat},
    3: {"name": "Кувалда", "dmg": 120, "radius": 98, "sound": snd_hammer},
    4: {"name": "Огнемёт", "dmg": 18, "radius": 85, "sound": snd_flame},
    5: {"name": "Лазер", "dmg": 85, "radius": 50, "sound": snd_laser},
    6: {"name": "Бомба", "dmg": 480, "radius": 220, "sound": snd_boom},
}


def draw_3d_box(surf, rect, dx, dy, front_col, top_col, side_col, border_col=None, radius=4):
    x, y, w, h = rect.x, rect.y, rect.w, rect.h
    top_pts = [(x, y), (x + dx, y + dy), (x + w + dx, y + dy), (x + w, y)]
    pygame.draw.polygon(surf, top_col, top_pts)
    if dx >= 0:
        side_pts = [(x + w, y), (x + w + dx, y + dy), (x + w + dx, y + h + dy), (x + w, y + h)]
    else:
        side_pts = [(x, y), (x + dx, y + dy), (x + dx, y + h + dy), (x, y + h)]
    pygame.draw.polygon(surf, side_col, side_pts)
    pygame.draw.rect(surf, front_col, rect, border_radius=radius)
    if border_col:
        pygame.draw.polygon(surf, border_col, top_pts, 1)
        pygame.draw.polygon(surf, border_col, side_pts, 1)
        pygame.draw.rect(surf, border_col, rect, 1, border_radius=radius)


class FloatingText:
    def __init__(self, x, y, text, color, big=False):
        self.x = float(x)
        self.y = float(y)
        self.text = text
        self.color = color
        self.big = big
        self.life = 55.0

    def update(self, dt):
        self.y -= 1.3 * dt
        self.life -= dt

    def draw(self, surf, f_small, f_big):
        if self.life <= 0:
            return
        font = f_big if self.big else f_small
        img = font.render(self.text, True, self.color)
        surf.blit(img, (int(self.x - img.get_width() // 2), int(self.y)))


class Shockwave:
    def __init__(self, x, y, max_r, color=(255, 210, 120)):
        self.x = x
        self.y = y
        self.r = 10.0
        self.max_r = max_r
        self.color = color
        self.alive = True

    def update(self, dt):
        self.r += 16.0 * dt
        if self.r >= self.max_r:
            self.alive = False

    def draw(self, surf):
        if self.alive:
            w = max(1, int(6 * (1 - self.r / self.max_r)))
            pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), int(self.r), w)


class Grenade:
    def __init__(self, x, y, tx, ty):
        self.x = float(x)
        self.y = float(y)
        self.vx = (tx - x) / 28.0
        self.vy = -12.0
        self.timer = 45.0
        self.exploded = False

    def update(self, dt):
        self.vy += 0.55 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.y > 590:
            self.y = 590
            self.vy *= -0.45
            self.vx *= 0.7
        self.timer -= dt
        if self.timer <= 0:
            self.exploded = True

    def draw(self, surf):
        pygame.draw.circle(surf, (45, 75, 45), (int(self.x), int(self.y)), 12)
        blink = (255, 40, 40) if int(self.timer) % 6 < 3 else (255, 220, 80)
        pygame.draw.circle(surf, blink, (int(self.x), int(self.y - 6)), 4)


class FlameParticle:
    def __init__(self, x, y, tx, ty):
        self.x = float(x)
        self.y = float(y)
        ang = math.atan2(ty - y, tx - x) + random.uniform(-0.22, 0.22)
        spd = random.uniform(12, 20)
        self.vx = math.cos(ang) * spd
        self.vy = math.sin(ang) * spd
        self.life = random.randint(16, 30)
        self.max_life = self.life
        self.size = random.randint(8, 17)

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy -= 0.14 * dt
        self.size += 0.35 * dt
        self.life -= dt

    def draw(self, surf):
        if self.life <= 0:
            return
        r = self.life / self.max_life
        col = (255, 250, 175) if r > 0.7 else (255, 145, 25) if r > 0.4 else (220, 45, 15) if r > 0.18 else (75, 75, 80)
        pygame.draw.circle(surf, col, (int(self.x), int(self.y)), max(2, int(self.size)))


class SmokeParticle:
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.vx = random.uniform(-0.7, 0.7)
        self.vy = random.uniform(-2.2, -1.0)
        self.size = random.randint(10, 22)
        self.life = random.randint(50, 95)
        self.max_life = self.life

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.size += 0.25 * dt
        self.life -= dt

    def draw(self, surf):
        if self.life <= 0:
            return
        alpha = int(120 * (self.life / self.max_life))
        s = int(self.size)
        p_surf = pygame.Surface((s * 2, s * 2), pygame.SRCALPHA)
        pygame.draw.circle(p_surf, (60, 62, 68, alpha), (s, s), s)
        surf.blit(p_surf, (int(self.x - s), int(self.y - s)))


class Particle:
    def __init__(self, x, y, color, size, shape="rect"):
        self.x = float(x)
        self.y = float(y)
        self.vx = random.uniform(-11, 11)
        self.vy = random.uniform(-14, -2)
        self.color = color
        self.size = size
        self.shape = shape
        self.angle = random.uniform(0, 360)
        self.v_angle = random.uniform(-12, 12)
        self.settled = False
        self.floor_y = random.randint(610, 668)

    def update(self, dt, low_grav=False):
        if self.settled and not low_grav:
            return
        g = 0.08 if low_grav else 0.45
        self.vy += g * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.angle += self.v_angle * dt
        if low_grav and self.y < 80:
            self.vy = abs(self.vy) * 0.5
        if self.y >= self.floor_y:
            self.y = self.floor_y
            self.vy *= -0.45
            self.vx *= 0.75
            self.v_angle *= 0.7
            if abs(self.vy) < 1.2 and not low_grav:
                self.settled = True

    def draw(self, surf):
        if self.shape == "spark":
            pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), self.size)
        elif self.shape == "chip":
            pygame.draw.rect(surf, (20, 110, 55), (int(self.x), int(self.y), self.size + 6, self.size))
            pygame.draw.rect(surf, (220, 190, 60), (int(self.x + 2), int(self.y + 2), 4, 4))
        else:
            rect_surf = pygame.Surface((self.size, self.size // 2 + 2), pygame.SRCALPHA)
            rect_surf.fill(self.color)
            rotated = pygame.transform.rotate(rect_surf, self.angle)
            surf.blit(rotated, (self.x - rotated.get_width() // 2, self.y - rotated.get_height() // 2))


class ScrapMetal:
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.vx = random.uniform(-9, 9)
        self.vy = random.uniform(-12, -3)
        self.w = random.randint(22, 54)
        self.h = random.randint(12, 30)
        self.floor_y = random.randint(595, 652)
        self.color = random.choice([(80, 85, 92), (120, 125, 132), (55, 58, 64), (150, 155, 160)])
        self.points = [
            (random.randint(0, self.w // 2), 0),
            (self.w, random.randint(0, self.h // 2)),
            (random.randint(self.w // 2, self.w), self.h),
            (0, random.randint(self.h // 2, self.h)),
        ]

    def update(self, dt, low_grav=False):
        g = 0.07 if low_grav else 0.42
        self.vy += g * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if low_grav and self.y < 90:
            self.vy = abs(self.vy) * 0.4
        if self.y >= self.floor_y:
            self.y = self.floor_y
            self.vy *= -0.35
            self.vx *= 0.72

    def draw(self, surf):
        shifted = [(self.x + px, self.y + py) for px, py in self.points]
        top_shifted = [(px, py - 5) for px, py in shifted]
        pygame.draw.polygon(surf, (40, 42, 46), shifted)
        pygame.draw.polygon(surf, self.color, top_shifted)
        pygame.draw.polygon(surf, (25, 27, 30), top_shifted, 2)


class SetupGame:
    def __init__(self):
        self.max_hp = 3500
        self.hp = self.max_hp
        self.weapon_id = 1
        self.shake = 0.0
        self.cracks = []
        self.scorch_marks = []
        self.particles = []
        self.flames = []
        self.smoke = []
        self.grenades = []
        self.shockwaves = []
        self.floating_texts = []
        self.scrap_pile = []
        self.fan_angle = 0.0
        self.destroyed = False
        self.burn_level = 0.0
        self.flame_timer = 0.0
        self.laser_beam = None

        # Секретные фишки
        self.combo = 0
        self.combo_timer = 0.0
        self.total_hits = 0
        self.elapsed_time = 0.0
        self.final_time = None
        self.night_mode = False
        self.rgb_mode = True
        self.rgb_hue = 0.0
        self.low_gravity = False
        self.slow_mo = False
        self.bsod_active = False
        self.bsod_triggered = False
        self.gpu_fallen = False
        self.gpu_y = 215.0
        self.glass_shattered = False
        self.mug_intact = True
        self.mug_rect = pygame.Rect(1105, 515, 44, 52)
        self.golden_target = None
        self.golden_timer = 180.0
        self.overheat = 0.0
        self.achievements = set()
        self.banner_text = ""
        self.banner_timer = 0.0

        self.monitor_rect = pygame.Rect(210, 165, 440, 265)
        self.stand_rect = pygame.Rect(380, 430, 100, 95)
        self.case_rect = pygame.Rect(755, 110, 295, 460)
        self.kb_rect = pygame.Rect(150, 560, 340, 75)
        self.mouse_rect = pygame.Rect(640, 575, 78, 46)
        self.headphones_rect = pygame.Rect(185, 465, 130, 62)

        self.keys = [pygame.Rect(160 + (i % 15) * 21, 568 + (i // 15) * 17, 17, 14) for i in range(60)]
        self.fans_intact = [True, True]

        self.weapon_buttons = {}
        for idx in range(1, 7):
            self.weapon_buttons[idx] = pygame.Rect(20 + (idx - 1) * 132, 62, 124, 34)
        self.reset_btn = pygame.Rect(820, 62, 125, 34)
        self.night_btn = pygame.Rect(955, 62, 100, 34)
        self.grav_btn = pygame.Rect(1065, 62, 100, 34)
        self.slow_btn = pygame.Rect(1175, 62, 85, 34)

    def unlock(self, title):
        if title not in self.achievements:
            self.achievements.add(title)
            self.banner_text = f"ДОСТИЖЕНИЕ: {title}"
            self.banner_timer = 150.0
            if snd_coin:
                snd_coin.play()

    def register_combo(self, x, y, dmg, is_crit=False):
        self.combo += 1
        self.combo_timer = 95.0
        self.total_hits += 1
        col = (255, 60, 60) if is_crit else (255, 235, 120)
        label = f"КРИТ -{dmg}!" if is_crit else f"-{dmg}"
        self.floating_texts.append(FloatingText(x, y - 15, label, col, big=is_crit))
        if self.combo >= 15:
            self.unlock("Безумное комбо x15!")

    def handle_click(self, pos):
        for w_id, rect in self.weapon_buttons.items():
            if rect.collidepoint(pos):
                self.weapon_id = w_id
                return
        if self.reset_btn.collidepoint(pos):
            self.__init__()
            return
        if self.night_btn.collidepoint(pos):
            self.night_mode = not self.night_mode
            return
        if self.grav_btn.collidepoint(pos):
            self.low_gravity = not self.low_gravity
            self.unlock("Невесомость!")
            return
        if self.slow_btn.collidepoint(pos):
            self.slow_mo = not self.slow_mo
            return

        # Проверка золотой мишени
        if self.golden_target and math.hypot(pos[0] - self.golden_target[0], pos[1] - self.golden_target[1]) < 36:
            bonus = 450
            self.hp = max(0, self.hp - bonus)
            self.shockwaves.append(Shockwave(pos[0], pos[1], 160, (255, 225, 60)))
            self.floating_texts.append(FloatingText(pos[0], pos[1], f"БОНУС -{bonus}!", (255, 230, 50), big=True))
            self.golden_target = None
            self.unlock("Снайпер золотой шестерёнки!")
            if self.hp <= 0 and not self.destroyed:
                self.turn_into_scrap()
            return

        # Разбитие кружки с чаем справа на столе
        if self.mug_intact and self.mug_rect.collidepoint(pos):
            self.mug_intact = False
            if snd_punch:
                snd_punch.play()
            for _ in range(18):
                self.particles.append(Particle(pos[0], pos[1], (240, 240, 245), 9))
                self.particles.append(Particle(pos[0], pos[1], (150, 95, 45), 5, "spark"))
            self.floating_texts.append(FloatingText(pos[0], pos[1], "ЧАЙ РАЗЛИТ!", (255, 190, 90), big=True))
            self.unlock("Прощай, кружка!")
            return

        if self.weapon_id == 6:
            self.grenades.append(Grenade(80, BASE_H - 60, pos[0], pos[1]))
            return
        if self.weapon_id == 5:
            self.fire_laser(pos)
            return
        if self.weapon_id != 4:
            self.hit(pos)

    def fire_laser(self, pos):
        w = WEAPONS[5]
        if w["sound"]:
            w["sound"].play()
        self.laser_beam = ((BASE_W - 50, BASE_H - 40), pos, 14.0)
        self.shake = max(self.shake, 10.0)
        self.shockwaves.append(Shockwave(pos[0], pos[1], 75, (80, 240, 255)))
        if len(self.scorch_marks) < 180:
            self.scorch_marks.append((pos[0], pos[1], 18))
        for _ in range(14):
            self.particles.append(Particle(pos[0], pos[1], (90, 245, 255), 4, "spark"))
        self.apply_area_damage(pos, w["dmg"], w["radius"], is_laser=True)

    def explode_grenade(self, x, y):
        if snd_boom:
            snd_boom.play()
        self.shake = 42.0
        self.shockwaves.append(Shockwave(x, y, 260, (255, 160, 50)))
        for _ in range(45):
            self.particles.append(Particle(x, y, (255, 190, 60), 5, "spark"))
            self.particles.append(Particle(x, y, (55, 58, 64), random.randint(10, 20)))
        for _ in range(14):
            self.smoke.append(SmokeParticle(x + random.randint(-40, 40), y + random.randint(-30, 30)))
        self.apply_area_damage((x, y), WEAPONS[6]["dmg"], WEAPONS[6]["radius"])
        self.unlock("Подрывник!")

    def spray_flame(self, target_pos, dt):
        nozzle_x, nozzle_y = 60, BASE_H - 50
        for _ in range(4):
            self.flames.append(FlameParticle(nozzle_x, nozzle_y, target_pos[0], target_pos[1]))
        self.flame_timer -= dt
        if self.flame_timer <= 0:
            self.flame_timer = 5.0
            if snd_flame:
                snd_flame.play()
            self.shake = max(self.shake, 4.0)
            self.burn_level = min(1.0, self.burn_level + 0.015)
            self.apply_area_damage(target_pos, WEAPONS[4]["dmg"], WEAPONS[4]["radius"], is_fire=True)

    def apply_area_damage(self, pos, base_dmg, radius, is_fire=False, is_laser=False):
        if self.destroyed:
            for s in self.scrap_pile:
                if math.hypot(s.x - pos[0], s.y - pos[1]) < radius + 60:
                    s.vy = random.uniform(-14, -6)
                    s.vx = random.uniform(-10, 10)
            return

        targets = [
            (self.monitor_rect, (30, 30, 35)),
            (self.case_rect, (40, 45, 50)),
            (self.kb_rect, WHITE_KEY),
            (self.mouse_rect, (30, 30, 30)),
            (self.headphones_rect, (35, 35, 35)),
            (self.stand_rect, (25, 25, 25)),
        ]
        hit_any = False
        for rect, p_color in targets:
            if rect.inflate(radius // 2, radius // 2).collidepoint(pos):
                hit_any = True
                is_crit = random.random() < 0.18
                dmg = int(base_dmg * (1.7 if is_crit else 1.0))
                self.hp = max(0, self.hp - dmg)
                self.overheat = min(1.0, self.overheat + 0.06)
                self.register_combo(pos[0], pos[1], dmg, is_crit)

                if is_fire or is_laser:
                    if len(self.scorch_marks) < 180:
                        self.scorch_marks.append((pos[0] + random.randint(-20, 20), pos[1] + random.randint(-20, 20), random.randint(15, 34)))
                else:
                    self.add_crack(pos, radius)

                # Синий экран смерти при ударе по монитору
                if rect == self.monitor_rect and not self.bsod_triggered and self.hp < self.max_hp * 0.85:
                    self.bsod_triggered = True
                    self.bsod_active = True
                    self.unlock("Синий экран смерти!")
                elif rect == self.monitor_rect and self.bsod_active and self.hp < self.max_hp * 0.45:
                    self.bsod_active = False

                # Выбиваем клавиши
                if rect == self.kb_rect and self.keys:
                    for _ in range(min(len(self.keys), dmg // 12 + 1)):
                        k = self.keys.pop(random.randrange(len(self.keys)))
                        self.particles.append(Particle(k.x, k.y, WHITE_KEY, 14))

                # Боковое стекло системника рассыпается
                if rect == self.case_rect and not self.glass_shattered and self.hp < self.max_hp * 0.72:
                    self.glass_shattered = True
                    for _ in range(28):
                        self.particles.append(Particle(random.randint(770, 1020), random.randint(140, 520), (175, 225, 245), 11))
                    self.unlock("Закалённое стекло вдребезги!")

                # Видеокарта отваливается внутри корпуса
                if rect == self.case_rect and not self.gpu_fallen and self.hp < self.max_hp * 0.50:
                    self.gpu_fallen = True
                    self.floating_texts.append(FloatingText(880, 320, "GPU ОТВАЛИЛАСЬ!", (255, 110, 90), big=True))

                # Вылетают кулеры
                if rect == self.case_rect and self.hp < self.max_hp * 0.55 and self.fans_intact[0]:
                    self.fans_intact[0] = False
                    self.particles.append(Particle(820, 230, (230, 230, 235), 48))
                if rect == self.case_rect and self.hp < self.max_hp * 0.30 and self.fans_intact[1]:
                    self.fans_intact[1] = False
                    self.particles.append(Particle(915, 230, (230, 230, 235), 48))

                # Вылетают микросхемы
                if random.random() < 0.35:
                    self.particles.append(Particle(pos[0], pos[1], (20, 120, 60), 10, "chip"))

                for _ in range(min(18, dmg // 8 + 4)):
                    self.particles.append(Particle(pos[0], pos[1], p_color, random.randint(6, 15)))
                break

        if hit_any and self.hp <= 0 and not self.destroyed:
            self.turn_into_scrap()

    def hit(self, pos):
        w = WEAPONS[self.weapon_id]
        if w["sound"]:
            w["sound"].play()
        self.shake = min(26.0, w["dmg"] / 3.0 + 5.0)
        self.shockwaves.append(Shockwave(pos[0], pos[1], w["radius"] * 0.9))
        self.apply_area_damage(pos, w["dmg"], w["radius"])

    def add_crack(self, center, radius):
        for _ in range(random.randint(3, 5)):
            ang = random.uniform(0, 2 * math.pi)
            dist = random.uniform(12, radius)
            end = (center[0] + math.cos(ang) * dist, center[1] + math.sin(ang) * dist)
            mid = ((center[0] + end[0]) / 2 + random.uniform(-8, 8), (center[1] + end[1]) / 2 + random.uniform(-8, 8))
            self.cracks.append((center, mid, end))

    def turn_into_scrap(self):
        self.destroyed = True
        self.final_time = self.elapsed_time
        self.shake = 44.0
        if snd_boom:
            snd_boom.play()
        self.shockwaves.append(Shockwave(620, 380, 420, (255, 200, 80)))
        for _ in range(65):
            rx = random.randint(180, 1020)
            ry = random.randint(160, 560)
            self.scrap_pile.append(ScrapMetal(rx, ry))
            self.particles.append(Particle(rx, ry, (255, 190, 60), 4, "spark"))
        for _ in range(18):
            self.smoke.append(SmokeParticle(random.randint(250, 950), random.randint(250, 500)))
        self.unlock("Груда металлолома!")

    def get_rgb_color(self, offset=0.0):
        h = (self.rgb_hue + offset) % 360.0
        c = pygame.Color(0)
        c.hsva = (h, 90, 100, 100)
        return (c.r, c.g, c.b)

    def draw_environment(self, surf, mx, my):
        px = (mx - BASE_W / 2) * 0.025
        py = (my - BASE_H / 2) * 0.015

        wall = WALL_DARK if self.night_mode else WALL_LIGHT
        surf.fill(wall)
        line_col = (40, 44, 58) if self.night_mode else (195, 180, 168)
        for wx in range(60, BASE_W + 100, 160):
            pygame.draw.arc(surf, line_col, (wx - px * 0.5, -50, 100, 760), 0.5, 2.6, 2)

        shelf_col = (45, 48, 60) if self.night_mode else (205, 192, 182)
        pygame.draw.rect(surf, shelf_col, (0, 0, BASE_W, 48 + py * 0.4))

        # Неоновая лента за столом в ночном режиме
        desk_y = 510 + py
        if self.night_mode and self.rgb_mode and not self.destroyed:
            glow_col = self.get_rgb_color(60)
            pygame.draw.line(surf, glow_col, (80, desk_y - 4), (1180, desk_y - 4), 8)

        d_top = (55, 58, 68) if self.night_mode else DESK_TOP
        d_front = (38, 40, 48) if self.night_mode else DESK_FRONT
        pygame.draw.rect(surf, d_top, (0, desk_y, BASE_W, BASE_H - desk_y))
        pygame.draw.rect(surf, d_front, (0, BASE_H - 36, BASE_W, 36))

        # 3D-коврик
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

        # Кружка с чаем справа
        if self.mug_intact:
            mr = self.mug_rect.move(px, py)
            draw_3d_box(surf, mr, 8, -5, (235, 238, 242), (140, 85, 40), (195, 198, 205), (120, 125, 130), radius=4)
            pygame.draw.arc(surf, (220, 224, 230), (mr.right - 2, mr.y + 10, 18, 28), -1.5, 1.5, 5)

        # Наушники
        if self.hp > self.max_hp * 0.15:
            hx, hy = 190 + px, 465 + py + sag // 2
            pygame.draw.arc(surf, (32, 32, 36), (hx, hy, 120, 80), 0, math.pi, 12)
            pygame.draw.ellipse(surf, (22, 22, 25), (hx - 8, hy + 24, 34, 46))
            pygame.draw.ellipse(surf, (22, 22, 25), (hx + 92, hy + 24, 34, 46))

        # Ножка монитора
        sx, sy = 380 + px, 430 + py
        pygame.draw.polygon(surf, (26, 28, 32), [(sx - 20, sy + 95), (sx + 120, sy + 95), (sx + 95, sy + 72), (sx + 5, sy + 72)])
        draw_3d_box(surf, pygame.Rect(sx + 32, sy - 5 + sag, 36, 82 - sag), 10, -6, (28, 30, 34), (45, 48, 54), (20, 22, 25), radius=2)

        # 3D-Монитор
        mon = self.monitor_rect.move(px, py + sag)
        draw_3d_box(surf, mon, 14, -10, (22, 24, 27), (44, 48, 54), (16, 18, 20), (12, 12, 14), radius=5)
        screen_area = mon.inflate(-16, -20)

        if self.bsod_active:
            pygame.draw.rect(surf, (18, 105, 205), screen_area)
            f_bsod = pygame.font.SysFont("arial", 28, bold=True)
            f_sub = pygame.font.SysFont("arial", 15, bold=True)
            surf.blit(f_bsod.render(":(  CRITICAL_PC_DAMAGE", True, (255, 255, 255)), (screen_area.x + 22, screen_area.y + 35))
            surf.blit(f_sub.render("ОСТАНОВКА СИСТЕМЫ: ОБНАРУЖЕН МОЛОТОК", True, (230, 240, 255)), (screen_area.x + 22, screen_area.y + 85))
        else:
            pygame.draw.rect(surf, (26, 28, 32), screen_area)
            if 0.18 < dmg_ratio < 0.95:
                for _ in range(int(dmg_ratio * 20)):
                    gx = random.randint(screen_area.left, screen_area.right - 25)
                    gy = random.randint(screen_area.top, screen_area.bottom - 5)
                    gcol = random.choice([(0, 255, 180), (255, 40, 120), (255, 255, 255)])
                    pygame.draw.rect(surf, gcol, (gx, gy, random.randint(12, 70), 3))

        # 3D-Системный блок
        case = self.case_rect.move(px, py + sag // 2)
        draw_3d_box(surf, case, 26, -16, CASE_BLACK, (48, 52, 58), (18, 20, 24), (12, 12, 14), radius=6)
        front_glass = [(case.right, case.top + 6), (case.right + 26, case.top - 10), (case.right + 26, case.bottom - 18), (case.right, case.bottom - 4)]
        pygame.draw.polygon(surf, (30, 38, 46), front_glass)
        inner = pygame.Rect(case.left + 16, case.top + 20, case.width - 34, case.height - 60)
        pygame.draw.rect(surf, (15, 17, 20), inner)

        # RGB-подсветка кулеров внутри корпуса
        self.fan_angle = (self.fan_angle + (7.0 if self.hp > 500 else 1.5)) % 360
        fan_positions = [(case.left + 78, case.top + 130), (case.left + 172, case.top + 130)]
        for idx, (fx, fy) in enumerate(fan_positions):
            if self.fans_intact[idx]:
                if self.rgb_mode and self.hp > 350:
                    pygame.draw.circle(surf, self.get_rgb_color(idx * 90), (fx, fy), 42)
                pygame.draw.circle(surf, (235, 238, 242), (fx, fy), 36)
                for b in range(7):
                    ang = math.radians(self.fan_angle + b * (360 / 7))
                    pygame.draw.line(surf, (150, 155, 162), (fx, fy), (fx + math.cos(ang) * 32, fy + math.sin(ang) * 32), 3)
                pygame.draw.circle(surf, (40, 42, 46), (fx, fy), 11)

        # Видеокарта (падает вниз при повреждении!)
        gy = int(self.gpu_y) + py + sag // 2
        tilt = 14 if self.gpu_fallen else 0
        draw_3d_box(surf, pygame.Rect(case.left + 45, gy + tilt, 165, 28), 12, -7, (45, 48, 54), (85, 90, 98), (30, 32, 36), radius=2)
        pygame.draw.rect(surf, (230, 230, 230), (case.left + 24, case.top + 30, 42, 18))

        # Стеклянная крышка сбоку (если ещё не разбита)
        if not self.glass_shattered:
            glass_surf = pygame.Surface((inner.w, inner.h), pygame.SRCALPHA)
            glass_surf.fill((140, 185, 220, 26))
            surf.blit(glass_surf, inner.topleft)

        # 3D-Клавиатура с RGB-подложкой
        kb = self.kb_rect.move(px, py + sag // 3)
        if self.rgb_mode and self.hp > 300:
            pygame.draw.rect(surf, self.get_rgb_color(180), kb.inflate(6, 6), border_radius=6)
        draw_3d_box(surf, kb, 12, -10, (195, 198, 205), (232, 235, 240), (165, 168, 175), (140, 142, 148), radius=5)
        for k in self.keys:
            draw_3d_box(surf, k.move(px, py + sag // 3), 3, -3, WHITE_KEY, (255, 255, 255), (200, 202, 208), radius=2)

        # Мышка с RGB-полосой
        mr = self.mouse_rect.move(px, py + sag // 3)
        pygame.draw.ellipse(surf, (22, 24, 28), mr)
        if self.rgb_mode and self.hp > 300:
            pygame.draw.arc(surf, self.get_rgb_color(240), mr.inflate(-8, -8), 0.2, 2.9, 3)

        # Гари и трещины
        for sx_m, sy_m, sr in self.scorch_marks:
            scorch_surf = pygame.Surface((sr * 2, sr * 2), pygame.SRCALPHA)
            pygame.draw.circle(scorch_surf, (15, 12, 10, 95), (sr, sr), sr)
            surf.blit(scorch_surf, (sx_m - sr + px, sy_m - sr + py))
        for c1, c2, c3 in self.cracks:
            pygame.draw.lines(surf, (210, 225, 240), False, [(c1[0] + px, c1[1] + py), (c2[0] + px, c2[1] + py), (c3[0] + px, c3[1] + py)], 2)

    def draw_ui(self, surf, fps):
        font = pygame.font.SysFont("arial", 19, bold=True)
        small = pygame.font.SysFont("arial", 15, bold=True)
        big = pygame.font.SysFont("arial", 30, bold=True)

        # Полоса прочности ПК
        bar_w = 430
        pygame.draw.rect(surf, (40, 42, 48), (20, 18, bar_w, 32), border_radius=6)
        fill_w = int(bar_w * (self.hp / self.max_hp))
        bar_col = (60, 210, 110) if self.hp > 1800 else (245, 175, 45) if self.hp > 700 else (235, 60, 60)
        if fill_w > 0:
            pygame.draw.rect(surf, bar_col, (20, 18, fill_w, 32), border_radius=6)
        pygame.draw.rect(surf, (255, 255, 255), (20, 18, bar_w, 32), 2, border_radius=6)
        surf.blit(font.render(f"Прочность ПК: {self.hp} / {self.max_hp}", True, (255, 255, 255)), (32, 22))

        # Таймер и Достижения
        t_val = self.final_time if self.final_time is not None else self.elapsed_time
        info_txt = small.render(f"Время: {t_val:.1f}с  |  Ударов: {self.total_hits}  |  Ачивки: {len(self.achievements)}/7", True, (255, 255, 255) if self.night_mode else (30, 32, 36))
        surf.blit(info_txt, (470, 24))

        # FPS Счётчик
        fps_box = pygame.Rect(BASE_W - 210, 18, 190, 32)
        pygame.draw.rect(surf, (25, 28, 34), fps_box, border_radius=6)
        pygame.draw.rect(surf, (90, 220, 130), fps_box, 2, border_radius=6)
        surf.blit(small.render(f"FPS: {int(fps)} / 240 VSync", True, (90, 240, 140)), (fps_box.x + 14, fps_box.y + 7))

        # Кнопки 6 видов оружия
        for w_id, rect in self.weapon_buttons.items():
            active = (self.weapon_id == w_id)
            bg = (235, 95, 30) if (active and w_id in (4, 6)) else (40, 165, 220) if active else (42, 46, 54)
            pygame.draw.rect(surf, bg, rect, border_radius=6)
            pygame.draw.rect(surf, (255, 255, 255) if active else (130, 135, 145), rect, 2, border_radius=6)
            surf.blit(small.render(f"[{w_id}] {WEAPONS[w_id]['name']}", True, (255, 255, 255)), (rect.x + 10, rect.y + 8))

        # Кнопки режимов
        btns = [
            (self.reset_btn, (45, 155, 85), "[R] Новый ПК"),
            (self.night_btn, (85, 65, 165) if self.night_mode else (55, 60, 70), "Ночь: ВКЛ" if self.night_mode else "Ночь"),
            (self.grav_btn, (45, 135, 165) if self.low_gravity else (55, 60, 70), "Космос" if self.low_gravity else "Гравит."),
            (self.slow_btn, (175, 85, 45) if self.slow_mo else (55, 60, 70), "Слоу-мо"),
        ]
        for r, col, txt in btns:
            pygame.draw.rect(surf, col, r, border_radius=6)
            pygame.draw.rect(surf, (255, 255, 255), r, 1, border_radius=6)
            surf.blit(small.render(txt, True, (255, 255, 255)), (r.x + 10, r.y + 8))

        # Счётчик комбо
        if self.combo > 1:
            c_txt = big.render(f"COMBO x{self.combo}!", True, (255, 195, 40))
            surf.blit(c_txt, (BASE_W - 230, 110))

        # Баннер достижения
        if self.banner_timer > 0:
            b_rect = pygame.Rect(BASE_W // 2 - 220, 108, 440, 38)
            pygame.draw.rect(surf, (30, 34, 42), b_rect, border_radius=8)
            pygame.draw.rect(surf, (255, 210, 60), b_rect, 2, border_radius=8)
            b_img = font.render(self.banner_text, True, (255, 225, 80))
            surf.blit(b_img, (b_rect.centerx - b_img.get_width() // 2, b_rect.y + 7))

        if self.destroyed:
            end_text = big.render(f"ПК УНИЧТОЖЕН ЗА {self.final_time:.1f} СЕК! Нажми [R] для нового", True, (235, 45, 45))
            surf.blit(end_text, (BASE_W // 2 - end_text.get_width() // 2, 155))


def main():
    game = SetupGame()
    running = True
    f_small = pygame.font.SysFont("arial", 18, bold=True)
    f_big = pygame.font.SysFont("arial", 24, bold=True)

    while running:
        dt_ms = clock.tick(240)
        raw_dt = min(3.0, (dt_ms / 1000.0) * 60.0)
        dt = raw_dt * (0.35 if game.slow_mo else 1.0)
        mx, my = pygame.mouse.get_pos()

        if not game.destroyed:
            game.elapsed_time += dt_ms / 1000.0

        game.rgb_hue = (game.rgb_hue + 1.8 * raw_dt) % 360.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif pygame.K_1 <= event.key <= pygame.K_6:
                    game.weapon_id = event.key - pygame.K_0
                elif event.key == pygame.K_r:
                    game = SetupGame()
                elif event.key == pygame.K_n:
                    game.night_mode = not game.night_mode
                elif event.key == pygame.K_g:
                    game.low_gravity = not game.low_gravity
                elif event.key == pygame.K_t:
                    game.slow_mo = not game.slow_mo
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    game.handle_click(event.pos)
                elif event.button == 3:
                    game.weapon_id = (game.weapon_id % 6) + 1

        if pygame.mouse.get_pressed()[0] and game.weapon_id == 4:
            game.spray_flame((mx, my), dt)

        # Спавн бонусной золотой мишени
        game.golden_timer -= dt
        if game.golden_timer <= 0 and not game.destroyed:
            game.golden_timer = random.randint(240, 420)
            game.golden_target = [random.randint(220, 1020), random.randint(150, 520), 150.0]
        if game.golden_target:
            game.golden_target[2] -= dt
            if game.golden_target[2] <= 0:
                game.golden_target = None

        # Падение видеокарты внутри корпуса
        if game.gpu_fallen and game.gpu_y < 435:
            game.gpu_y = min(435.0, game.gpu_y + 9.0 * dt)

        # Постоянный дым из повреждённого системника
        if game.hp < game.max_hp * 0.45 and not game.destroyed and random.random() < 0.25 * dt:
            game.smoke.append(SmokeParticle(random.randint(790, 990), random.randint(240, 460)))

        # Обновление объектов
        if game.combo_timer > 0:
            game.combo_timer -= raw_dt
            if game.combo_timer <= 0:
                game.combo = 0
        if game.banner_timer > 0:
            game.banner_timer -= raw_dt
        if game.laser_beam:
            p1, p2, lt = game.laser_beam
            game.laser_beam = (p1, p2, lt - raw_dt) if lt - raw_dt > 0 else None

        for p in game.particles:
            p.update(dt, game.low_gravity)
        for s in game.scrap_pile:
            s.update(dt, game.low_gravity)
        for f in game.flames:
            f.update(dt)
        game.flames = [f for f in game.flames if f.life > 0]
        for sm in game.smoke:
            sm.update(dt)
        game.smoke = [sm for sm in game.smoke if sm.life > 0]
        for sw in game.shockwaves:
            sw.update(dt)
        game.shockwaves = [sw for sw in game.shockwaves if sw.alive]
        for ft in game.floating_texts:
            ft.update(raw_dt)
        game.floating_texts = [ft for ft in game.floating_texts if ft.life > 0]

        for gr in game.grenades:
            gr.update(dt)
            if gr.exploded:
                game.explode_grenade(gr.x, gr.y)
        game.grenades = [gr for gr in game.grenades if not gr.exploded]

        canvas = pygame.Surface((BASE_W, BASE_H))
        game.draw_environment(canvas, mx, my)

        if not game.destroyed:
            game.draw_pc_setup(canvas, mx, my)
        else:
            for s in game.scrap_pile:
                s.draw(canvas)

        for sm in game.smoke:
            sm.draw(canvas)
        for p in game.particles:
            p.draw(canvas)
        for f in game.flames:
            f.draw(canvas)
        for gr in game.grenades:
            gr.draw(canvas)
        for sw in game.shockwaves:
            sw.draw(canvas)

        # Золотая мишень
        if game.golden_target:
            gx, gy, _ = game.golden_target
            pygame.draw.circle(canvas, (255, 215, 40), (int(gx), int(gy)), 24)
            pygame.draw.circle(canvas, (255, 255, 220), (int(gx), int(gy)), 12)

        # Лазерный луч
        if game.laser_beam:
            p1, p2, _ = game.laser_beam
            pygame.draw.line(canvas, (40, 210, 255), p1, p2, 12)
            pygame.draw.line(canvas, (255, 255, 255), p1, p2, 4)

        # Сопло огнемёта
        if game.weapon_id == 4:
            ox, oy = 45, BASE_H - 35
            ang = math.atan2(my - oy, mx - ox)
            ex, ey = ox + math.cos(ang) * 95, oy + math.sin(ang) * 95
            pygame.draw.line(canvas, (45, 48, 54), (ox, oy), (ex, ey), 20)
            pygame.draw.circle(canvas, (255, 140, 30), (int(ex), int(ey)), 8)

        for ft in game.floating_texts:
            ft.draw(canvas, f_small, f_big)

        game.draw_ui(canvas, clock.get_fps())

        sh = int(game.shake)
        ox = random.randint(-sh, sh) if sh > 0 else 0
        oy = random.randint(-sh, sh) if sh > 0 else 0
        if game.shake > 0:
            game.shake = max(0.0, game.shake - 1.5 * raw_dt)

        screen.fill((0, 0, 0))
        screen.blit(canvas, (ox, oy))
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
