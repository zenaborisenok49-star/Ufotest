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

WIDTH, HEIGHT = 1000, 650
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("PC Smasher — Разбей свой ПК")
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


sound_punch = make_hit_sound(140, 0.06)
sound_bat = make_hit_sound(95, 0.10)
sound_hammer = make_hit_sound(60, 0.16)

WALL_COLOR = (225, 212, 200)
DESK_COLOR = (242, 238, 235)
MAT_BLUE = (20, 95, 195)
MAT_LIGHT = (135, 195, 245)
CASE_BLACK = (25, 27, 30)
WHITE_KEY = (245, 245, 248)

WEAPONS = {
    1: {"name": "Кулак", "dmg": 12, "radius": 35, "sound": sound_punch},
    2: {"name": "Бита", "dmg": 28, "radius": 55, "sound": sound_bat},
    3: {"name": "Кувалда", "dmg": 65, "radius": 85, "sound": sound_hammer},
}


class Particle:
    def __init__(self, x, y, color, size, shape="rect"):
        self.x = x
        self.y = y
        self.vx = random.uniform(-9, 9)
        self.vy = random.uniform(-12, -2)
        self.color = color
        self.size = size
        self.shape = shape
        self.angle = random.uniform(0, 360)
        self.v_angle = random.uniform(-12, 12)
        self.settled = False

    def update(self):
        if self.settled:
            return
        self.vy += 0.45
        self.x += self.vx
        self.y += self.vy
        self.angle += self.v_angle

        if self.y >= 585:
            self.y = 585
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
        self.x = x
        self.y = y
        self.vx = random.uniform(-7, 7)
        self.vy = random.uniform(-10, -3)
        self.w = random.randint(18, 45)
        self.h = random.randint(10, 26)
        self.color = random.choice([(80, 85, 92), (120, 125, 132), (55, 58, 64), (150, 155, 160)])
        self.points = [
            (random.randint(0, self.w // 2), 0),
            (self.w, random.randint(0, self.h // 2)),
            (random.randint(self.w // 2, self.w), self.h),
            (0, random.randint(self.h // 2, self.h)),
        ]

    def update(self):
        self.vy += 0.4
        self.x += self.vx
        self.y += self.vy
        if self.y >= 575:
            self.y = 575
            self.vy *= -0.35
            self.vx *= 0.7

    def draw(self, surf):
        shifted = [(self.x + px, self.y + py) for px, py in self.points]
        pygame.draw.polygon(surf, self.color, shifted)
        pygame.draw.polygon(surf, (30, 32, 35), shifted, 2)


class SetupGame:
    def __init__(self):
        self.max_hp = 1500
        self.hp = self.max_hp
        self.weapon_id = 1
        self.shake = 0
        self.cracks = []
        self.particles = []
        self.scrap_pile = []
        self.fan_angle = 0
        self.destroyed = False

        self.monitor_rect = pygame.Rect(160, 150, 380, 235)
        self.stand_rect = pygame.Rect(305, 385, 90, 85)
        self.case_rect = pygame.Rect(610, 105, 250, 410)
        self.kb_rect = pygame.Rect(110, 495, 275, 70)
        self.mouse_rect = pygame.Rect(515, 505, 65, 42)
        self.headphones_rect = pygame.Rect(145, 415, 115, 55)

        self.keys = [pygame.Rect(118 + (i % 15) * 17, 502 + (i // 15) * 16, 14, 13) for i in range(60)]
        self.fans_intact = [True, True]

    def hit(self, pos):
        w = WEAPONS[self.weapon_id]
        if w["sound"]:
            w["sound"].play()
        self.shake = min(22, w["dmg"] // 2 + 4)

        if self.destroyed:
            for s in self.scrap_pile:
                if math.hypot(s.x - pos[0], s.y - pos[1]) < w["radius"] + 40:
                    s.vy = random.uniform(-11, -5)
                    s.vx = random.uniform(-8, 8)
            for _ in range(10):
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
                    for _ in range(min(len(self.keys), w["dmg"] // 6 + 1)):
                        k = self.keys.pop(random.randrange(len(self.keys)))
                        self.particles.append(Particle(k.x, k.y, WHITE_KEY, 12))

                if rect == self.case_rect and self.hp < self.max_hp * 0.55 and self.fans_intact[0]:
                    self.fans_intact[0] = False
                    self.particles.append(Particle(670, 210, (230, 230, 235), 42))
                if rect == self.case_rect and self.hp < self.max_hp * 0.30 and self.fans_intact[1]:
                    self.fans_intact[1] = False
                    self.particles.append(Particle(745, 210, (230, 230, 235), 42))

                for _ in range(w["dmg"] // 3 + 4):
                    self.particles.append(Particle(pos[0], pos[1], p_color, random.randint(6, 14)))
                for _ in range(6):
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
            dist = random.uniform(10, radius)
            end = (center[0] + math.cos(ang) * dist, center[1] + math.sin(ang) * dist)
            mid = (
                (center[0] + end[0]) / 2 + random.uniform(-8, 8),
                (center[1] + end[1]) / 2 + random.uniform(-8, 8),
            )
            self.cracks.append((center, mid, end))

    def turn_into_scrap(self):
        self.destroyed = True
        self.shake = 35
        if sound_hammer:
            sound_hammer.play()
        for _ in range(45):
            rx = random.randint(150, 840)
            ry = random.randint(150, 520)
            self.scrap_pile.append(ScrapMetal(rx, ry))
            self.particles.append(Particle(rx, ry, (255, 190, 60), 4, "spark"))

    def draw_environment(self, surf):
        surf.fill(WALL_COLOR)
        for wx in range(80, WIDTH, 140):
            pygame.draw.arc(surf, (195, 180, 168), (wx, -50, 90, 700), 0.5, 2.6, 2)

        pygame.draw.rect(surf, DESK_COLOR, (0, 460, WIDTH, 190))
        pygame.draw.line(surf, (200, 195, 190), (0, 460), (WIDTH, 460), 4)

        mat_rect = pygame.Rect(70, 475, 810, 130)
        pygame.draw.rect(surf, MAT_BLUE, mat_rect, border_radius=8)
        for i in range(6):
            pts = [
                (85 + i * 130, 600),
                (120 + i * 130, 535),
                (175 + i * 130, 480),
                (210 + i * 130, 480),
                (155 + i * 130, 540),
                (120 + i * 130, 600),
            ]
            pygame.draw.polygon(surf, MAT_LIGHT, pts)

    def draw_pc_setup(self, surf):
        dmg_ratio = 1 - (self.hp / self.max_hp)
        sag = int(dmg_ratio * 22)

        if self.hp > self.max_hp * 0.15:
            pygame.draw.arc(surf, (30, 30, 34), (150, 415 + sag // 2, 105, 70), 0, math.pi, 10)
            pygame.draw.ellipse(surf, (22, 22, 25), (142, 435 + sag // 2, 32, 42))
            pygame.draw.ellipse(surf, (22, 22, 25), (230, 435 + sag // 2, 32, 42))

        pygame.draw.polygon(surf, (32, 34, 38), [
            (285, 470), (415, 470), (390, 450), (310, 450)
        ])
        pygame.draw.rect(surf, (28, 30, 34), (335, 380 + sag, 30, 75 - sag))

        mon = self.monitor_rect.move(0, sag)
        pygame.draw.rect(surf, (22, 24, 27), mon, border_radius=4)
        screen_area = mon.inflate(-14, -18)
        screen_color = (34, 36, 40) if dmg_ratio < 0.4 else (18, 20, 24)
        pygame.draw.rect(surf, screen_color, screen_area)

        if 0.25 < dmg_ratio < 0.95:
            for _ in range(int(dmg_ratio * 15)):
                gx = random.randint(screen_area.left, screen_area.right - 20)
                gy = random.randint(screen_area.top, screen_area.bottom - 5)
                gcol = random.choice([(0, 255, 180), (255, 40, 120), (255, 255, 255)])
                pygame.draw.rect(surf, gcol, (gx, gy, random.randint(10, 60), 3))

        case = self.case_rect.move(0, sag // 2)
        pygame.draw.rect(surf, CASE_BLACK, case, border_radius=6)
        pygame.draw.rect(surf, (15, 17, 20), (case.right - 52, case.top + 8, 44, case.height - 16))
        inner = pygame.Rect(case.left + 14, case.top + 18, case.width - 74, case.height - 55)
        pygame.draw.rect(surf, (16, 18, 21), inner)

        self.fan_angle = (self.fan_angle + (6 if self.hp > 400 else 1)) % 360
        fan_positions = [(case.left + 60, case.top + 115), (case.left + 135, case.top + 115)]
        for idx, (fx, fy) in enumerate(fan_positions):
            if self.fans_intact[idx]:
                pygame.draw.circle(surf, (235, 238, 242), (fx, fy), 32)
                for b in range(7):
                    ang = math.radians(self.fan_angle + b * (360 / 7))
                    bx = fx + math.cos(ang) * 28
                    by = fy + math.sin(ang) * 28
                    pygame.draw.line(surf, (160, 165, 170), (fx, fy), (bx, by), 3)
                pygame.draw.circle(surf, (40, 42, 46), (fx, fy), 10)

        pygame.draw.rect(surf, (45, 48, 54), (case.left + 35, case.top + 185, 130, 24))
        pygame.draw.line(surf, (200, 205, 210), (case.left + 35, case.top + 185), (case.left + 165, case.top + 185), 2)
        pygame.draw.rect(surf, (230, 230, 230), (case.left + 20, case.top + 26, 36, 16))

        kb = self.kb_rect.move(0, sag // 3)
        pygame.draw.rect(surf, (220, 222, 228), kb, border_radius=5)
        for k in self.keys:
            pygame.draw.rect(surf, WHITE_KEY, k.move(0, sag // 3), border_radius=2)

        pygame.draw.ellipse(surf, (24, 26, 30), self.mouse_rect.move(0, sag // 3))

        for c1, c2, c3 in self.cracks:
            pygame.draw.lines(surf, (210, 225, 240), False, [c1, c2, c3], 2)

    def draw_ui(self, surf):
        font = pygame.font.SysFont("arial", 20, bold=True)
        big_font = pygame.font.SysFont("arial", 28, bold=True)

        bar_w = 420
        pygame.draw.rect(surf, (40, 42, 48), (20, 20, bar_w, 28), border_radius=6)
        fill_w = int(bar_w * (self.hp / self.max_hp))
        bar_color = (60, 210, 110) if self.hp > 750 else (245, 175, 45) if self.hp > 300 else (235, 60, 60)
        if fill_w > 0:
            pygame.draw.rect(surf, bar_color, (20, 20, fill_w, 28), border_radius=6)
        pygame.draw.rect(surf, (255, 255, 255), (20, 20, bar_w, 28), 2, border_radius=6)

        hp_text = font.render(f"Прочность ПК: {self.hp} / {self.max_hp}", True, (255, 255, 255))
        surf.blit(hp_text, (32, 23))

        w_text = font.render(
            f"[1] Кулак  [2] Бита  [3] Кувалда  |  Выбрано: {WEAPONS[self.weapon_id]['name']}  |  [R] Новый ПК",
            True, (30, 32, 36)
        )
        surf.blit(w_text, (20, 58))

        if self.destroyed:
            end_text = big_font.render("ПК РАЗБИТ В КУСОЧКИ МЕТАЛЛА! Нажми [R], чтобы собрать заново", True, (200, 30, 30))
            surf.blit(end_text, (WIDTH // 2 - end_text.get_width() // 2, 110))


def main():
    game = SetupGame()
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_1:
                    game.weapon_id = 1
                elif event.key == pygame.K_2:
                    game.weapon_id = 2
                elif event.key == pygame.K_3:
                    game.weapon_id = 3
                elif event.key == pygame.K_r:
                    game = SetupGame()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                game.hit(event.pos)

        for p in game.particles:
            p.update()
        for s in game.scrap_pile:
            s.update()

        canvas = pygame.Surface((WIDTH, HEIGHT))
        game.draw_environment(canvas)

        if not game.destroyed:
            game.draw_pc_setup(canvas)
        else:
            for s in game.scrap_pile:
                s.draw(canvas)

        for p in game.particles:
            p.draw(canvas)

        game.draw_ui(canvas)

        ox = random.randint(-game.shake, game.shake) if game.shake > 0 else 0
        oy = random.randint(-game.shake, game.shake) if game.shake > 0 else 0
        if game.shake > 0:
            game.shake = max(0, game.shake - 2)

        screen.fill((0, 0, 0))
        screen.blit(canvas, (ox, oy))
        pygame.display.flip()
        clock.tick(60)

    pygame.quit()


if __name__ == "__main__":
    main()
