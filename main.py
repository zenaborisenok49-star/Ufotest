import math
import array
import pygame
import sys
import random

pygame.init()
try:
    pygame.mixer.init(44100, -16, 1, 256)
    SND_OK = True
except Exception:
    SND_OK = False

# --- КОНСТАНТЫ И ЦВЕТА (Современная тёмная тема) ---
BASE_W, BASE_H = 900, 650
BG_DARK = (12, 14, 20)
CARD_BG = (24, 28, 40)
CARD_BORDER = (60, 70, 90)
TXT_MAIN = (240, 240, 255)
TXT_SUB = (140, 150, 170)

NEON_CYAN = (0, 255, 255)
NEON_PINK = (255, 0, 128)
NEON_GOLD = (255, 200, 50)
BTN_BUY = (40, 200, 120)
BTN_DISABLED = (50, 55, 70)

# --- ОПТИМИЗАЦИЯ (Кэш шрифтов) ---
_FONTS = {}
_TEXT_CACHE = {}

def F(size, bold=True):
    key = (size, bold)
    if key not in _FONTS:
        try:
            font = pygame.font.SysFont("segoeui", size, bold=bold)
        except:
            font = pygame.font.Font(None, size)
            font.set_bold(bold)
        _FONTS[key] = font
    return _FONTS[key]

def get_text(text, size, color, bold=True):
    key = (str(text), size, color, bold)
    if key not in _TEXT_CACHE:
        _TEXT_CACHE[key] = F(size, bold).render(str(text), True, color)
    return _TEXT_CACHE[key]

def fmt(n):
    return f"{int(n):,}".replace(",", " ")

# --- ГЕНЕРАЦИЯ ЗВУКОВ ---
def make_click_sound(pitch=1.0):
    if not SND_OK: return None
    n = int(44100 * 0.05)
    freq = 880 * pitch
    buf = array.array("h")
    for i in range(n):
        t = i / 44100
        # Затухающий синус + немного шума для "щелчка"
        val = math.sin(2 * math.pi * freq * t) * math.exp(-t * 40)
        val += random.uniform(-0.2, 0.2) * math.exp(-t * 80)
        buf.append(int(max(-1, min(1, val)) * 12000))
    return pygame.mixer.Sound(buffer=buf)

def make_buy_sound():
    if not SND_OK: return None
    n = int(44100 * 0.15)
    buf = array.array("h")
    for i in range(n):
        t = i / 44100
        # Двойной тон (аккорд)
        val = math.sin(2 * math.pi * 440 * t) * math.exp(-t * 15)
        val += math.sin(2 * math.pi * 660 * t) * math.exp(-t * 15)
        buf.append(int(max(-1, min(1, val * 0.5)) * 15000))
    return pygame.mixer.Sound(buffer=buf)

snd_click_base = make_click_sound(1.0)
snd_buy = make_buy_sound()

# --- ИГРОВЫЕ ОБЪЕКТЫ (Эффекты) ---
class FloatingText:
    def __init__(self, x, y, text, color, size=20):
        self.x, self.y = x, y
        self.text, self.color, self.size = text, color, size
        self.life, self.max_life = 60.0, 60.0

    def update(self, dt):
        self.y -= 2.0 * dt
        self.life -= dt

    def draw(self, surf):
        if self.life <= 0: return
        alpha = max(0, int(255 * (self.life / self.max_life)))
        img = get_text(self.text, self.size, self.color)
        img.set_alpha(alpha)
        surf.blit(img, (int(self.x - img.get_width()//2), int(self.y)))

class Particle:
    def __init__(self, x, y, color):
        self.x, self.y = x, y
        ang = random.uniform(0, math.pi * 2)
        spd = random.uniform(3, 9)
        self.vx = math.cos(ang) * spd
        self.vy = math.sin(ang) * spd
        self.color = color
        self.size = random.randint(2, 5)
        self.life, self.max_life = 30.0, 30.0

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vx *= 0.95
        self.vy *= 0.95
        self.life -= dt

    def draw(self, surf):
        if self.life <= 0: return
        alpha = max(0, int(255 * (self.life / self.max_life)))
        s = pygame.Surface((self.size*2, self.size*2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*self.color, alpha), (self.size, self.size), self.size)
        surf.blit(s, (int(self.x - self.size), int(self.y - self.size)))


# --- ОСНОВНОЙ КЛАСС ИГРЫ ---
class Game:
    def __init__(self):
        self.score, self.clicks, self.pwr, self.cps = 0, 0, 1, 0
        self.p_cost, self.a_cost = 15, 50
        self.snd_on = True
        
        # Механика комбо
        self.combo = 1
        self.combo_timer = 0
        self.last_click_time = 0
        
        # Золотая шестерёнка (Бонус)
        self.golden_active = False
        self.golden_rect = pygame.Rect(0, 0, 0, 0)
        self.golden_timer = 0
        self.next_golden = pygame.time.get_ticks() + random.randint(15000, 30000)
        self.buff_mult = 1
        self.buff_timer = 0

        self.floating_texts = []
        self.particles = []
        self.core_pulse = 0.0
        
        self.is_fullscreen = False
        self.screen = pygame.display.set_mode((BASE_W, BASE_H), pygame.RESIZABLE)
        pygame.display.set_caption("Neon Token Clicker")
        self.canvas = pygame.Surface((BASE_W, BASE_H))
        
        self.setup_ui()

    def setup_ui(self):
        self.sc = BASE_H / 600.0
        sc = self.sc
        
        self.r_fps = pygame.Rect(int(12*sc), int(10*sc), int(60*sc), int(24*sc))
        self.r_snd = pygame.Rect(int(80*sc), int(10*sc), int(80*sc), int(24*sc))
        self.r_fs = pygame.Rect(BASE_W - int(160*sc), int(10*sc), int(148*sc), int(24*sc))
        
        # Центральное ядро (Монета)
        bs = int(180 * sc)
        self.core_center = (BASE_W // 2, int(280 * sc))
        self.r_core = pygame.Rect(0, 0, bs, bs)
        self.r_core.center = self.core_center
        
        # Панели
        pw, ph = int(400*sc), int(120*sc)
        px, py = (BASE_W - pw)//2, BASE_H - ph - int(20*sc)
        self.r_panel = pygame.Rect(px, py, pw, ph)
        
        bw, bh = (pw - int(40*sc))//2, int(45*sc)
        by = py + ph - bh - int(15*sc)
        self.b_pwr = pygame.Rect(px + int(15*sc), by, bw, bh)
        self.b_aut = pygame.Rect(px + pw - bw - int(15*sc), by, bw, bh)

    def toggle_fullscreen(self):
        self.is_fullscreen = not self.is_fullscreen
        if self.is_fullscreen:
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.screen = pygame.display.set_mode((BASE_W, BASE_H), pygame.RESIZABLE)

    def handle_click(self, mx, my):
        now = pygame.time.get_ticks()
        
        # Комбо
        if now - self.last_click_time < 600:
            self.combo = min(self.combo + 0.1, 5.0)
        else:
            self.combo = 1.0
        self.combo_timer = 1200 # 1.2 секунды до сброса
        self.last_click_time = now
        
        if self.r_core.collidepoint(mx, my):
            # Клик по ядру
            self.core_pulse = 1.0
            dmg = int(self.pwr * self.combo * self.buff_mult)
            self.score += dmg
            self.clicks += 1
            
            # Всплывающий текст и частицы
            self.floating_texts.append(FloatingText(mx, my, f"+{fmt(dmg)}", NEON_CYAN, 24))
            for _ in range(5):
                self.particles.append(Particle(mx, my, NEON_CYAN))
                
            if self.snd_on and snd_click_base:
                pitch = min(2.0, 0.8 + (self.combo * 0.2))
                make_click_sound(pitch).play()
                
        elif self.golden_active and self.golden_rect.collidepoint(mx, my):
            # Клик по бонусу
            self.golden_active = False
            self.buff_mult = 7
            self.buff_timer = 10000 # 10 секунд
            self.floating_texts.append(FloatingText(mx, my, "x7 БОНУС!", NEON_GOLD, 32))
            for _ in range(20):
                self.particles.append(Particle(mx, my, NEON_GOLD))
            if self.snd_on and snd_buy: snd_buy.play()

        elif self.b_pwr.collidepoint(mx, my) and self.score >= self.p_cost:
            self.score -= self.p_cost
            self.pwr += 1
            self.p_cost = int(self.p_cost * 1.35)
            if self.snd_on and snd_buy: snd_buy.play()

        elif self.b_aut.collidepoint(mx, my) and self.score >= self.a_cost:
            self.score -= self.a_cost
            self.cps += 1
            self.a_cost = int(self.a_cost * 1.4)
            if self.snd_on and snd_buy: snd_buy.play()

    def draw_ui(self, fps, mx, my, dt):
        self.canvas.fill(BG_DARK)
        
        # --- ФОН (Сетка) ---
        for x in range(0, BASE_W, 40):
            pygame.draw.line(self.canvas, (20, 24, 35), (x, 0), (x, BASE_H))
        for y in range(0, BASE_H, 40):
            pygame.draw.line(self.canvas, (20, 24, 35), (0, y), (BASE_W, y))

        # --- ВЕРХНЯЯ ПАНЕЛЬ ---
        pygame.draw.rect(self.canvas, CARD_BG, self.r_fps, border_radius=6)
        self.canvas.blit(get_text(fps, 18, TXT_SUB), get_text(fps, 18, TXT_SUB).get_rect(center=self.r_fps.center))
        
        pygame.draw.rect(self.canvas, CARD_BG, self.r_snd, border_radius=6)
        st = get_text("ЗВУК: ВКЛ" if self.snd_on else "ЗВУК: ВЫКЛ", 16, NEON_CYAN if self.snd_on else TXT_SUB)
        self.canvas.blit(st, st.get_rect(center=self.r_snd.center))
        
        pygame.draw.rect(self.canvas, CARD_BG, self.r_fs, border_radius=6)
        fs_text = "ЭКРАН: ПОЛНЫЙ" if not self.is_fullscreen else "ЭКРАН: ОКНО"
        rt = get_text(fs_text, 16, TXT_MAIN)
        self.canvas.blit(rt, rt.get_rect(center=self.r_fs.center))

        # --- ОЧКИ ---
        sc_t = get_text(fmt(self.score), 48, TXT_MAIN)
        self.canvas.blit(sc_t, sc_t.get_rect(center=(BASE_W//2, int(60*self.sc))))
        
        # Комбо
        if self.combo > 1.0:
            c_col = NEON_PINK if self.combo > 3.0 else NEON_CYAN
            c_txt = get_text(f"COMBO x{self.combo:.1f}", 28, c_col)
            self.canvas.blit(c_txt, c_txt.get_rect(center=(BASE_W//2, int(110*self.sc))))
        
        # Бафф
        if self.buff_timer > 0:
            b_txt = get_text(f"БОНУС x{self.buff_mult} ({self.buff_timer//1000}с)", 24, NEON_GOLD)
            self.canvas.blit(b_txt, b_txt.get_rect(center=(BASE_W//2, int(145*self.sc))))

        # --- ЯДРО (Кнопка) ---
        # Анимация пульсации
        if self.core_pulse > 0:
            self.core_pulse = max(0.0, self.core_pulse - 0.1 * dt)
        
        pulse_size = int(180 * self.sc * (1 + self.core_pulse * 0.1))
        draw_r = self.r_core.copy()
        draw_r.inflate_ip(pulse_size - self.r_core.width, pulse_size - self.r_core.height)
        
        # Свечение (рисуем несколько кругов с прозрачностью)
        glow_surf = pygame.Surface((pulse_size*2, pulse_size*2), pygame.SRCALPHA)
        glow_col = NEON_GOLD if self.buff_timer > 0 else NEON_CYAN
        for i in range(3, 0, -1):
            alpha = 30 + int(50 * self.core_pulse) if i == 1 else 10
            pygame.draw.circle(glow_surf, (*glow_col, alpha), (pulse_size, pulse_size), pulse_size - i*10)
        self.canvas.blit(glow_surf, (self.core_center[0] - pulse_size, self.core_center[1] - pulse_size))

        # Само ядро
        pygame.draw.circle(self.canvas, CARD_BG, self.core_center, draw_r.width//2)
        pygame.draw.circle(self.canvas, glow_col, self.core_center, draw_r.width//2, 4)
        
        # Иконка внутри
        f_img = get_text("F", 72, glow_col)
        self.canvas.blit(f_img, f_img.get_rect(center=self.core_center))
        f_sub = get_text("+ " + fmt(self.pwr * self.combo * self.buff_mult), 20, TXT_SUB)
        self.canvas.blit(f_sub, f_sub.get_rect(center=(self.core_center[0], self.core_center[1] + 60)))

        # --- ЗОЛОТАЯ ШЕСТЕРЁНКА ---
        if self.golden_active:
            pygame.draw.circle(self.canvas, NEON_GOLD, self.golden_rect.center, 20)
            pygame.draw.circle(self.canvas, (255, 255, 255), self.golden_rect.center, 10)

        # --- ПАНЕЛЬ УЛУЧШЕНИЙ ---
        pygame.draw.rect(self.canvas, CARD_BG, self.r_panel, border_radius=10)
        pygame.draw.rect(self.canvas, CARD_BORDER, self.r_panel, 2, border_radius=10)
        
        # Кнопки
        p_ok = self.score >= self.p_cost
        p_col = BTN_BUY if p_ok else BTN_DISABLED
        hover_p = self.b_pwr.collidepoint(mx, my) and p_ok
        if hover_p: p_col = (60, 255, 150)
        pygame.draw.rect(self.canvas, p_col, self.b_pwr, border_radius=8)
        
        a_ok = self.score >= self.a_cost
        a_col = BTN_BUY if a_ok else BTN_DISABLED
        hover_a = self.b_aut.collidepoint(mx, my) and a_ok
        if hover_a: a_col = (60, 255, 150)
        pygame.draw.rect(self.canvas, a_col, self.b_aut, border_radius=8)

        # Текст кнопок
        self.canvas.blit(get_text("Улучшить Клик", 18, TXT_MAIN), get_text("Улучшить Клик", 18, TXT_MAIN).get_rect(center=(self.b_pwr.centerx, self.b_pwr.top + 14)))
        self.canvas.blit(get_text(f"Цена: {fmt(self.p_cost)}", 16, BG_DARK), get_text(f"Цена: {fmt(self.p_cost)}", 16, BG_DARK).get_rect(center=(self.b_pwr.centerx, self.b_pwr.top + 32)))

        self.canvas.blit(get_text("Авто-кликер", 18, TXT_MAIN), get_text("Авто-кликер", 18, TXT_MAIN).get_rect(center=(self.b_aut.centerx, self.b_aut.top + 14)))
        self.canvas.blit(get_text(f"Цена: {fmt(self.a_cost)}", 16, BG_DARK), get_text(f"Цена: {fmt(self.a_cost)}", 16, BG_DARK).get_rect(center=(self.b_aut.centerx, self.b_aut.top + 32)))

        # Статистика
        stats_y = self.r_panel.top + 15
        self.canvas.blit(get_text(f"Клики: {fmt(self.clicks)}", 16, TXT_SUB), (self.r_panel.left + 20, stats_y))
        self.canvas.blit(get_text(f"Авто: {fmt(self.cps)}/сек", 16, TXT_SUB), (self.r_panel.right - 120, stats_y))

        # --- ЭФФЕКТЫ ---
        for p in self.particles:
            p.draw(self.canvas)
        for ft in self.floating_texts:
            ft.draw(self.canvas)

        # --- МАСШТАБИРОВАНИЕ ---
        screen_w, screen_h = self.screen.get_size()
        scale = min(screen_w / BASE_W, screen_h / BASE_H)
        new_w, new_h = int(BASE_W * scale), int(BASE_H * scale)
        
        scaled_canvas = pygame.transform.smoothscale(self.canvas, (new_w, new_h))
        self.screen.fill((0, 0, 0))
        offset_x = (screen_w - new_w) // 2
        offset_y = (screen_h - new_h) // 2
        self.screen.blit(scaled_canvas, (offset_x, offset_y))
        pygame.display.flip()

    def run(self):
        clk = pygame.time.Clock()
        la = pygame.time.get_ticks()
        last_time = pygame.time.get_ticks()
        
        while True:
            now = pygame.time.get_ticks()
            dt = (now - last_time) / 16.666 # Delta time (нормализовано к 60 fps)
            last_time = now
            
            # Позиция мыши (с учетом масштабирования)
            raw_mx, raw_my = pygame.mouse.get_pos()
            screen_w, screen_h = self.screen.get_size()
            scale = min(screen_w / BASE_W, screen_h / BASE_H)
            new_w, new_h = int(BASE_W * scale), int(BASE_H * scale)
            off_x, off_y = (screen_w - new_w) // 2, (screen_h - new_h) // 2
            mx = int((raw_mx - off_x) / scale) if scale > 0 else 0
            my = int((raw_my - off_y) / scale) if scale > 0 else 0

            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                elif e.type == pygame.VIDEORESIZE:
                    if not self.is_fullscreen:
                        self.screen = pygame.display.set_mode((e.w, e.h), pygame.RESIZABLE)
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    if self.r_snd.collidepoint(mx, my):
                        self.snd_on = not self.snd_on
                    elif self.r_fs.collidepoint(mx, my):
                        self.toggle_fullscreen()
                    else:
                        self.handle_click(mx, my)

            # Логика комбо
            if self.combo_timer > 0:
                self.combo_timer -= dt * 16.666
                if self.combo_timer <= 0:
                    self.combo = 1.0
                    
            # Логика баффа
            if self.buff_timer > 0:
                self.buff_timer -= dt * 16.666
                if self.buff_timer <= 0:
                    self.buff_mult = 1

            # Автоклик
            if self.cps > 0 and now - la >= 1000:
                self.score += self.cps
                la = now

            # Золотая шестерёнка (спавн)
            if not self.golden_active and now > self.next_golden:
                self.golden_active = True
                self.golden_timer = 6000 # Живет 6 секунд
                self.golden_rect = pygame.Rect(random.randint(100, BASE_W-100), random.randint(150, BASE_H-150), 40, 40)
            
            if self.golden_active:
                self.golden_timer -= dt * 16.666
                if self.golden_timer <= 0:
                    self.golden_active = False
                    self.next_golden = now + random.randint(15000, 30000)

            # Обновление эффектов
            for p in self.particles: p.update(dt)
            self.particles = [p for p in self.particles if p.life > 0]
            for ft in self.floating_texts: ft.update(dt)
            self.floating_texts = [ft for ft in self.floating_texts if ft.life > 0]

            self.draw_ui(int(clk.get_fps()), mx, my, dt)
            clk.tick(60)

if __name__ == "__main__":
    Game().run()
