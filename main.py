import pygame
import sys
import random
import math

# Инициализация
pygame.init()
WIDTH, HEIGHT = 1200, 700
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Smash PC to Scrap Metal 💥")
clock = pygame.time.Clock()

# Цвета
BG_COLOR = (30, 20, 40) # Фиолетовый фон как на фото
DESK_COLOR = (200, 180, 160)
MAT_COLOR = (30, 100, 200)
BLACK = (20, 20, 20)
DARK_GREY = (50, 50, 50)
WHITE = (240, 240, 240)
RED = (200, 50, 50)
METAL = (150, 150, 160)
SPARK_COLOR = (255, 200, 50)

# Шрифты
font = pygame.font.SysFont("Arial", 24, bold=True)
big_font = pygame.font.SysFont("Arial", 48, bold=True)

class Particle:
    def __init__(self, x, y, color, is_spark=False):
        self.x = x
        self.y = y
        self.vx = random.uniform(-8, 8)
        self.vy = random.uniform(-15, -2)
        self.color = color
        self.size = random.randint(2, 6) if not is_spark else random.randint(1, 3)
        self.life = random.randint(30, 60)
        self.gravity = 0.5
        self.is_spark = is_spark

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += self.gravity
        self.life -= 1
        if self.is_spark:
            self.vx *= 0.95
            self.vy *= 0.95

    def draw(self, surface, offset_x, offset_y):
        if self.life > 0:
            alpha = min(255, self.life * 5)
            if self.is_spark:
                pygame.draw.circle(surface, SPARK_COLOR, (int(self.x + offset_x), int(self.y + offset_y)), self.size)
            else:
                pygame.draw.rect(surface, self.color, (int(self.x + offset_x), int(self.y + offset_y), self.size, self.size))

class ComputerPart:
    def __init__(self, x, y, w, h, name, max_hp, color):
        self.rect = pygame.Rect(x, y, w, h)
        self.name = name
        self.max_hp = max_hp
        self.hp = max_hp
        self.color = color
        self.cracks = []
        self.destroyed = False

    def hit(self, damage):
        if self.destroyed: return False
        self.hp -= damage
        # Добавляем трещины
        if self.hp > 0:
            cx = random.randint(self.rect.left + 10, self.rect.right - 10)
            cy = random.randint(self.rect.top + 10, self.rect.bottom - 10)
            self.cracks.append((cx, cy, random.randint(-20, 20), random.randint(-20, 20)))
        else:
            self.hp = 0
            self.destroyed = True
        return True

    def draw(self, surface, offset_x, offset_y):
        draw_rect = self.rect.move(offset_x, offset_y)
        
        # Рисуем основную часть
        if not self.destroyed:
            pygame.draw.rect(surface, self.color, draw_rect, border_radius=5)
            
            # Отрисовка специфичных деталей (как на фото)
            if self.name == "Monitor":
                pygame.draw.rect(surface, BLACK, (draw_rect.x + 10, draw_rect.y + 10, draw_rect.w - 20, draw_rect.h - 40)) # Экран
                pygame.draw.rect(surface, DARK_GREY, (draw_rect.centerx - 20, draw_rect.bottom - 30, 40, 30)) # Подставка
            elif self.name == "PC Tower":
                pygame.draw.rect(surface, (40, 0, 60), (draw_rect.x + 10, draw_rect.y + 10, draw_rect.w - 20, draw_rect.h - 20)) # Стекло
                pygame.draw.circle(surface, METAL, (draw_rect.centerx, draw_rect.top + 80), 40) # Кулер
                pygame.draw.circle(surface, BLACK, (draw_rect.centerx, draw_rect.top + 80), 35)
            elif self.name == "Keyboard":
                for i in range(4):
                    pygame.draw.line(surface, (200, 200, 200), (draw_rect.x + 10, draw_rect.y + 15 + i*10), (draw_rect.right - 10, draw_rect.y + 15 + i*10), 2)
            
            # Полоска здоровья
            hp_ratio = self.hp / self.max_hp
            pygame.draw.rect(surface, RED, (draw_rect.x, draw_rect.y - 10, draw_rect.w, 5))
            pygame.draw.rect(surface, (50, 255, 50), (draw_rect.x, draw_rect.y - 10, draw_rect.w * hp_ratio, 5))

            # Рисуем трещины
            for cx, cy, dx, dy in self.cracks:
                pygame.draw.line(surface, BLACK, (cx + offset_x, cy + offset_y), (cx + dx + offset_x, cy + dy + offset_y), 2)
        
        else:
            # Если разбит, рисуем кучу металлолома
            pygame.draw.rect(surface, DARK_GREY, (draw_rect.x, draw_rect.bottom - 20, draw_rect.w, 20))
            for _ in range(5):
                px = random.randint(draw_rect.x, draw_rect.right)
                py = random.randint(draw_rect.bottom - 30, draw_rect.bottom)
                pygame.draw.rect(surface, self.color, (px + offset_x, py + offset_y, random.randint(10, 20), random.randint(5, 15)))

def main():
    parts = [
        ComputerPart(400, 200, 300, 200, "Monitor", 100, BLACK),
        ComputerPart(800, 150, 200, 350, "PC Tower", 150, (30, 30, 30)),
        ComputerPart(350, 450, 300, 80, "Keyboard", 70, WHITE),
        ComputerPart(750, 520, 60, 40, "Mouse", 30, DARK_GREY)
    ]
    
    particles = []
    score = 0
    shake_time = 0
    hammer_cooldown = 0
    clock_tick = 0

    while True:
        # Тряска экрана
        offset_x = random.randint(-shake_time, shake_time) if shake_time > 0 else 0
        offset_y = random.randint(-shake_time, shake_time) if shake_time > 0 else 0
        if shake_time > 0: shake_time -= 1
        if hammer_cooldown > 0: hammer_cooldown -= 1
        clock_tick += 1

        mouse_x, mouse_y = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r: # Рестарт
                    main()
                    return

            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1: # ЛКМ - обычный удар
                    damage = random.randint(5, 15)
                    shake_time = 5
                    for part in parts:
                        if part.rect.collidepoint(mouse_x - offset_x, mouse_y - offset_y):
                            if part.hit(damage):
                                score += damage
                                # Спавн крошек
                                for _ in range(10):
                                    px = random.randint(part.rect.left, part.rect.right)
                                    py = random.randint(part.rect.top, part.rect.bottom)
                                    particles.append(Particle(px, py, part.color))
                                
                                # Если разбился - взрыв
                                if part.destroyed:
                                    shake_time = 25
                                    score += 500
                                    for _ in range(50):
                                        particles.append(Particle(part.rect.centerx, part.rect.centery, METAL, is_spark=True))
                                        particles.append(Particle(part.rect.centerx, part.rect.centery, part.color))
                                    break

                if event.button == 3 and hammer_cooldown == 0: # ПКМ - Мега-удар
                    hammer_cooldown = 30
                    shake_time = 20
                    for part in parts:
                        if part.rect.collidepoint(mouse_x - offset_x, mouse_y - offset_y):
                            if part.hit(50): # 50 урона
                                score += 50
                                for _ in range(30):
                                    px = random.randint(part.rect.left, part.rect.right)
                                    py = random.randint(part.rect.top, part.rect.bottom)
                                    particles.append(Particle(px, py, SPARK_COLOR, is_spark=True))
                                    particles.append(Particle(px, py, part.color))

        # Обновление частиц
        for p in particles[:]:
            p.update()
            if p.life <= 0:
                particles.remove(p)

        # --- Отрисовка ---
        screen.fill(BG_COLOR)
        
        # Стол (с учетом тряски)
        pygame.draw.rect(screen, DESK_COLOR, (0, 400 + offset_y, WIDTH, 300))
        # Коврик
        pygame.draw.rect(screen, MAT_COLOR, (200 + offset_x, 420 + offset_y, 800, 280), border_radius=20)
        # Гантель (просто для декора, как на фото)
        pygame.draw.rect(screen, BLACK, (100 + offset_x, 450 + offset_y, 150, 20))
        pygame.draw.circle(screen, BLACK, (100 + offset_x, 460 + offset_y), 40)
        pygame.draw.circle(screen, BLACK, (250 + offset_x, 460 + offset_y), 40)

        # Детали компьютера
        for part in parts:
            part.draw(screen, offset_x, offset_y)

        # Частицы (крошки)
        for p in particles:
            p.draw(screen, offset_x, offset_y)

        # UI
        score_text = big_font.render(f"Scrap Score: {score}", True, WHITE)
        screen.blit(score_text, (20, 20))
        
        hint_text = font.render("ЛКМ - бить | ПКМ - тяжелый удар (Кулдаун) | R - Рестарт", True, (200, 200, 200))
        screen.blit(hint_text, (20, HEIGHT - 40))

        if hammer_cooldown > 0:
            cd_text = font.render(f"Мега-удар перезаряжается: {hammer_cooldown//10 + 1}с", True, RED)
            screen.blit(cd_text, (WIDTH - 350, 20))

        # Курсор-молоток
        pygame.draw.circle(screen, (100, 100, 100), (mouse_x, mouse_y), 15, 3)
        
        pygame.display.flip()
        clock.tick(60) # 60 FPS

if __name__ == "__main__":
    main()
