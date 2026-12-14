import pygame
import sys
import random
import math
import time

# --- ИНИЦИАЛИЗАЦИЯ ---
pygame.init()
WIDTH, HEIGHT = 1280, 720
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("SMASH PC: DELUXE EDITION 💥")
clock = pygame.time.Clock()
FONT_SMALL = pygame.font.SysFont("Impact", 24)
FONT_MED = pygame.font.SysFont("Impact", 36)
FONT_LARGE = pygame.font.SysFont("Impact", 72)

# --- ЦВЕТА (в стиле твоего сетапа) ---
BG_TOP = (35, 15, 45)
BG_BOT = (20, 10, 30)
DESK_COLOR = (210, 190, 170)
MAT_COLOR = (40, 120, 220)
MAT_DARK = (20, 80, 160)
BLACK = (15, 15, 15)
DARK_GREY = (40, 40, 45)
WHITE = (245, 245, 245)
RED = (220, 40, 40)
GREEN = (40, 220, 40)
METAL = (160, 160, 170)
SPARK = (255, 220, 50)
SMOKE = (80, 80, 80)
PURPLE_LIGHT = (180, 50, 255)

# --- ГЛОБАЛЬНЫЕ ПЕРЕМЕННЫЕ ---
score = 0
combo = 0
combo_timer = 0
max_combo = 0
shake_trauma = 0.0
game_state = "MENU" # MENU, PLAYING, GAMEOVER
current_weapon = 1 # 1 - Fist, 2 - Hammer, 3 - Sledge
mouse_click_timer = 0
particles = []
floating_texts = []
scrap_metal_count = 0

# --- КЛАСС ЧАСТИЦ (Крошки, искры, дым) ---
class Particle:
    def __init__(self, x, y, p_type="debris", color=WHITE):
        self.x = x
        self.y = y
        self.p_type = p_type
        self.color = color
        self.vx = random.uniform(-10, 10)
        self.vy = random.uniform(-15, 5)
        self.size = random.randint(2, 6)
        self.life = 255
        self.decay = random.randint(3, 8)
        self.gravity = 0.8
        
        if p_type == "spark":
            self.vx = random.uniform(-15, 15)
            self.vy = random.uniform(-20, -5)
            self.size = random.randint(1, 3)
            self.life = 100
            self.decay = 5
        elif p_type == "smoke":
            self.vx = random.uniform(-2, 2)
            self.vy = random.uniform(-4, -1)
            self.size = random.randint(10, 20)
            self.life = 150
            self.decay = 2
            self.gravity = -0.1

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy += self.gravity * dt
        self.life -= self.decay * dt * 60
        
        if self.p_type == "debris" or self.p_type == "spark":
            if self.y > HEIGHT - 150: # Отскок от стола
                self.y = HEIGHT - 150
                self.vy *= -0.5
                self.vx *= 0.8

    def draw(self, surface):
        if self.life > 0:
            alpha = max(0, min(255, int(self.life)))
            if self.p_type == "smoke":
                pygame.draw.circle(surface, (*self.color, alpha), (int(self.x), int(self.y)), int(self.size))
            elif self.p_type == "spark":
                pygame.draw.circle(surface, SPARK, (int(self.x), int(self.y)), self.size)
            else:
                pygame.draw.rect(surface, self.color, (int(self.x), int(self.y), self.size, self.size))

# --- КЛАСС ВСПЛЫВАЮЩЕГО ТЕКСТА (Урон) ---
class FloatingText:
    def __init__(self, x, y, text, color=WHITE, size=24):
        self.x = x
        self.y = y
        self.text = text
        self.color = color
        self.size = size
        self.life = 60
        self.vy = -2

    def update(self, dt):
        self.y += self.vy * dt * 60
        self.life -= dt * 60

    def draw(self, surface):
        if self.life > 0:
            alpha = min(255, int(self.life * 4))
            font = pygame.font.SysFont("Impact", self.size)
            text_surf = font.render(self.text, True, self.color)
            text_surf.set_alpha(alpha)
            surface.blit(text_surf, (self.x, self.y))

# --- КЛАСС ДЕТАЛИ КОМПЬЮТЕРА ---
class PCComponent:
    def __init__(self, x, y, w, h, name, hp, color, scrap_value):
        self.rect = pygame.Rect(x, y, w, h)
        self.name = name
        self.max_hp = hp
        self.hp = hp
        self.color = color
        self.scrap_value = scrap_value
        self.destroyed = False
        self.cracks = []
        self.flash_timer = 0
        
    def take_damage(self, dmg, hit_pos):
        if self.destroyed: return 0
        
        self.hp -= dmg
        self.flash_timer = 10
        actual_dmg = min(dmg, self.hp + dmg)
        
        # Добавляем трещины
        if self.hp > 0 and random.random() < 0.6:
            cx = random.randint(self.rect.left + 5, self.rect.right - 5)
            cy = random.randint(self.rect.top + 5, self.rect.bottom - 5)
            self.cracks.append((cx, cy, random.randint(-30, 30), random.randint(-30, 30)))
        
        # Спавн частиц при ударе
        for _ in range(int(dmg / 2) + 5):
            p_type = random.choice(["debris", "spark"])
            px = random.randint(self.rect.left, self.rect.right)
            py = random.randint(self.rect.top, self.rect.bottom)
            particles.append(Particle(px, py, p_type, self.color))
        
        floating_texts.append(FloatingText(hit_pos[0], hit_pos[1], f"-{actual_dmg}", RED if dmg > 20 else WHITE, 24 if dmg < 50 else 36))

        if self.hp <= 0:
            self.hp = 0
            self.destroyed = True
            self.explode()
            return self.scrap_value
            
        return 0

    def explode(self):
        global shake_trauma
        shake_trauma = min(1.0, shake_trauma + 0.6)
        floating_texts.append(FloatingText(self.rect.centerx - 50, self.rect.centery, f"SCRAPPED! +{self.scrap_value}", GREEN, 36))
        
        # Взрыв
        for _ in range(80):
            px = random.randint(self.rect.left, self.rect.right)
            py = random.randint(self.rect.top, self.rect.bottom)
            particles.append(Particle(px, py, "spark"))
            particles.append(Particle(px, py, "debris", self.color))
            particles.append(Particle(px, py, "smoke", SMOKE))

    def update(self, dt):
        if self.flash_timer > 0:
            self.flash_timer -= dt * 60

    def draw(self, surface):
        if not self.destroyed:
            color = WHITE if self.flash_timer > 0 else self.color
            pygame.draw.rect(surface, color, self.rect, border_radius=4)
            
            # Отрисовка деталей
            if self.name == "Monitor":
                pygame.draw.rect(surface, BLACK, (self.rect.x + 10, self.rect.y + 10, self.rect.w - 20, self.rect.h - 40))
                pygame.draw.rect(surface, DARK_GREY, (self.rect.centerx - 25, self.rect.bottom - 30, 50, 30))
                pygame.draw.circle(surface, WHITE, (self.rect.centerx, self.rect.bottom - 15), 3) # Кнопка
            elif self.name == "Tower":
                pygame.draw.rect(surface, (20, 0, 30), (self.rect.x + 10, self.rect.y + 10, self.rect.w - 20, self.rect.h - 20))
                pygame.draw.circle(surface, METAL, (self.rect.centerx, self.rect.top + 80), 40)
                pygame.draw.circle(surface, BLACK, (self.rect.centerx, self.rect.top + 80), 35)
                pygame.draw.line(surface, PURPLE_LIGHT, (self.rect.x + 10, self.rect.centery), (self.rect.right - 10, self.rect.centery), 4) # Подсветка
            elif self.name == "Keyboard":
                for i in range(3):
                    pygame.draw.line(surface, DARK_GREY, (self.rect.x + 10, self.rect.y + 20 + i*15), (self.rect.right - 10, self.rect.y + 20 + i*15), 2)
            elif self.name == "Mouse":
                pygame.draw.line(surface, DARK_GREY, (self.rect.centerx, self.rect.y), (self.rect.centerx, self.rect.centery), 2)
            
            # Трещины
            for cx, cy, dx, dy in self.cracks:
                pygame.draw.line(surface, BLACK, (cx, cy), (cx + dx, cy + dy), 2)
            
            # Полоска HP
            hp_ratio = self.hp / self.max_hp
            pygame.draw.rect(surface, RED, (self.rect.x, self.rect.y - 12, self.rect.w, 6))
            pygame.draw.rect(surface, GREEN, (self.rect.x, self.rect.y - 12, self.rect.w * hp_ratio, 6))
        else:
            # Отрисовка металлолома
            pygame.draw.rect(surface, DARK_GREY, (self.rect.x, self.rect.bottom - 15, self.rect.w, 15), border_radius=3)
            for _ in range(8):
                px = random.randint(self.rect.x, self.rect.right)
                py = random.randint(self.rect.bottom - 25, self.rect.bottom)
                pygame.draw.rect(surface, self.color, (px, py, random.randint(5, 15), random.randint(3, 8)))

# --- ИНИЦИАЛИЗАЦИЯ ОБЪЕКТОВ ---
def create_components():
    return [
        PCComponent(440, 220, 350, 220, "Monitor", 200, BLACK, 500),
        PCComponent(850, 150, 220, 380, "Tower", 350, DARK_GREY, 1000),
        PCComponent(380, 490, 320, 90, "Keyboard", 100, WHITE, 250),
        PCComponent(800, 560, 70, 50, "Mouse", 60, DARK_GREY, 150)
    ]

# --- ОРУЖИЕ ---
WEAPONS = {
    1: {"name": "Кулак", "dmg": 15, "cooldown": 15, "shake": 0.1, "color": (200, 150, 100)},
    2: {"name": "Молоток", "dmg": 45, "cooldown": 30, "shake": 0.3, "color": (150, 150, 150)},
    3: {"name": "Кувалда", "dmg": 120, "cooldown": 60, "shake": 0.8, "color": (80, 80, 80)}
}

# --- ГЛАВНАЯ ИГРА ---
def main():
    global score, combo, combo_timer, max_combo, shake_trauma, game_state, current_weapon, mouse_click_timer, particles, floating_texts
    components = create_components()
    
    while True:
        dt = clock.tick(144) / 1000.0 # Высокий FPS
        
        # Ввод
        mouse_x, mouse_y = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r and game_state != "PLAYING":
                    components = create_components()
                    score, combo, max_combo = 0, 0, 0
                    game_state = "PLAYING"
                    particles.clear()
                    floating_texts.clear()
                if event.key == pygame.K_1: current_weapon = 1
                if event.key == pygame.K_2: current_weapon = 2
                if event.key == pygame.K_3: current_weapon = 3
                
            if event.type == pygame.MOUSEBUTTONDOWN and game_state == "PLAYING":
                if event.button == 1 and mouse_click_timer <= 0:
                    w = WEAPONS[current_weapon]
                    mouse_click_timer = w["cooldown"]
                    shake_trauma = min(1.0, shake_trauma + w["shake"])
                    
                    hit_something = False
                    for comp in components:
                        if not comp.destroyed and comp.rect.collidepoint(mouse_x, mouse_y):
                            hit_something = True
                            combo += 1
                            combo_timer = 60 # 1 секунда на поддержание комбо
                            if combo > max_combo: max_combo = combo
                            
                            # Множитель урона от комбо
                            dmg_multiplier = 1.0 + (combo * 0.05)
                            final_dmg = int(w["dmg"] * dmg_multiplier)
                            
                            scrap = comp.take_damage(final_dmg, (mouse_x, mouse_y))
                            score += final_dmg * combo
                            
                            if scrap > 0:
                                score += scrap
                                # Спавн металлолома на полу
                                for _ in range(5):
                                    particles.append(Particle(comp.rect.centerx, comp.rect.bottom, "debris", METAL))
                            break
                    
                    if not hit_something:
                        combo = 0 # Сброс комбо при промахе

        # Обновление таймеров
        if mouse_click_timer > 0: mouse_click_timer -= dt * 60
        if combo_timer > 0:
            combo_timer -= dt * 60
            if combo_timer <= 0: combo = 0
        if shake_trauma > 0: shake_trauma = max(0.0, shake_trauma - dt * 2)

        # Проверка на победу
        if all(c.destroyed for c in components) and game_state == "PLAYING":
            game_state = "GAMEOVER"

        # Обновление объектов
        for c in components: c.update(dt)
        for p in particles[:]:
            p.update(dt)
            if p.life <= 0: particles.remove(p)
        for ft in floating_texts[:]:
            ft.update(dt)
            if ft.life <= 0: floating_texts.remove(ft)

        # --- ОТРИСОВКА ---
        # Тряска экрана
        shake_x = random.randint(-int(shake_trauma * 20), int(shake_trauma * 20))
        shake_y = random.randint(-int(shake_trauma * 20), int(shake_trauma * 20))
        
        screen.fill(BG_TOP)
        # Градиентный фон
        for i in range(HEIGHT // 2):
            color = (BG_TOP[0] - i//4, BG_TOP[1] - i//4, BG_TOP[2] - i//4)
            pygame.draw.line(screen, color, (0, i), (WIDTH, i))
            
        # Отрисовка комнаты (смещение от тряски)
        offset = (shake_x, shake_y)
        
        # Стол
        pygame.draw.rect(screen, DESK_COLOR, (0 + offset[0], 450 + offset[1], WIDTH, 300))
        # Коврик
        pygame.draw.rect(screen, MAT_COLOR, (250 + offset[0], 470 + offset[1], 800, 250), border_radius=15)
        pygame.draw.rect(screen, MAT_DARK, (260 + offset[0], 480 + offset[1], 780, 230), border_radius=10, width=3)
        
        # Гантель на столе (декор)
        pygame.draw.rect(screen, BLACK, (100 + offset[0], 500 + offset[1], 150, 20))
        pygame.draw.circle(screen, BLACK, (100 + offset[0], 510 + offset[1]), 40)
        pygame.draw.circle(screen, BLACK, (250 + offset[0], 510 + offset[1]), 40)

        if game_state == "PLAYING" or game_state == "GAMEOVER":
            # Детали
            for c in components:
                # Применяем тряску к рект
                old_x, old_y = c.rect.x, c.rect.y
                c.rect.x += offset[0]
                c.rect.y += offset[1]
                c.draw(screen)
                c.rect.x, c.rect.y = old_x, old_y # Возвращаем
                
            # Частицы
            for p in particles: p.draw(screen)
            for ft in floating_texts: ft.draw(screen)

        # --- UI ---
        if game_state == "MENU":
            title = FONT_LARGE.render("SMASH PC: DELUXE", True, PURPLE_LIGHT)
            sub = FONT_MED.render("Нажми R, чтобы начать вакханалию", True, WHITE)
            screen.blit(title, (WIDTH//2 - title.get_width()//2, HEIGHT//2 - 100))
            screen.blit(sub, (WIDTH//2 - sub.get_width()//2, HEIGHT//2 + 20))
            
        elif game_state == "PLAYING":
            # Счет
            score_text = FONT_MED.render(f"SCORE: {score}", True, WHITE)
            screen.blit(score_text, (30, 30))
            
            # Комбо
            if combo > 1:
                combo_text = FONT_MED.render(f"COMBO x{combo}!", True, SPARK)
                screen.blit(combo_text, (30, 80))
                
                # Полоска комбо
                pygame.draw.rect(screen, RED, (30, 120, 200, 10))
                pygame.draw.rect(screen, GREEN, (30, 120, 200 * (combo_timer / 60), 10))

            # Выбор оружия
            w_y = HEIGHT - 80
            for k, v in WEAPONS.items():
                color = SPARK if current_weapon == k else WHITE
                w_text = FONT_SMALL.render(f"[{k}] {v['name']}", True, color)
                screen.blit(w_text, (30, w_y + (k-1)*30))
                
            # Индикатор кулдауна
            if mouse_click_timer > 0:
                cd_ratio = mouse_click_timer / WEAPONS[current_weapon]["cooldown"]
                pygame.draw.rect(screen, RED, (WIDTH//2 - 50, HEIGHT - 50, 100, 10))
                pygame.draw.rect(screen, GREEN, (WIDTH//2 - 50, HEIGHT - 50, 100 * (1-cd_ratio), 10))

        elif game_state == "GAMEOVER":
            over = FONT_LARGE.render("ВСЕ РАЗДОЛБАНО! 💥", True, RED)
            score_final = FONT_MED.render(f"Итоговый счет: {score}", True, WHITE)
            combo_final = FONT_MED.render(f"Максимальное комбо: x{max_combo}", True, SPARK)
            restart = FONT_SMALL.render("Нажми R для перезапуска", True, WHITE)
            
            screen.blit(over, (WIDTH//2 - over.get_width()//2, HEIGHT//2 - 150))
            screen.blit(score_final, (WIDTH//2 - score_final.get_width()//2, HEIGHT//2))
            screen.blit(combo_final, (WIDTH//2 - combo_final.get_width()//2, HEIGHT//2 + 50))
            screen.blit(restart, (WIDTH//2 - restart.get_width()//2, HEIGHT//2 + 120))

        # Курсор-прицел (рисуем поверх всего)
        pygame.draw.circle(screen, WHITE, (mouse_x, mouse_y), 10, 2)
        pygame.draw.circle(screen, RED, (mouse_x, mouse_y), 3)
        
        pygame.display.flip()

if __name__ == "__main__":
    main()
