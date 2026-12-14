import math
import array
import pygame
import sys
import random

pygame.init()
try:
    pygame.mixer.init(44100, -16, 1, 512)
    SND_OK = True
except Exception:
    SND_OK = False

# --- CONSTANTS ---
BASE_W, BASE_H = 900, 650
BG_DARK = (12, 14, 20)
CARD_BG = (24, 28, 40)
CARD_BORDER = (60, 70, 90)
TXT_MAIN = (240, 240, 255)
TXT_SUB = (140, 150, 170)

NEON_CYAN = (0, 255, 255)
NEON_PINK = (255, 0, 128)
NEON_GOLD = (255, 200, 50)
NEON_PURPLE = (180, 50, 255) # Цвет престижа
BTN_BUY = (40, 200, 120)
BTN_DISABLED = (50, 55, 70)
BTN_ACTIVE = (80, 120, 200)

# --- OPTIMIZATION ---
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

# --- SOUNDS ---
def make_click_sound(pitch=1.0):
    if not SND_OK: return None
    n = int(44100 * 0.05)
    freq = 880 * pitch
    buf = array.array("h")
    for i in range(n):
        t = i / 44100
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
        val = math.sin(2 * math.pi * 440 * t) * math.exp(-t * 15)
        val += math.sin(2 * math.pi * 660 * t) * math.exp(-t * 15)
        buf.append(int(max(-1, min(1, val * 0.5)) * 15000))
    return pygame.mixer.Sound(buffer=buf)

def make_prestige_sound():
    if not SND_OK: return None
    n = int(44100 * 0.5)
    buf = array.array("h")
    for i in range(n):
        t = i / 44100
        # Нисходящий/восходящий синт
        freq = 440 + (t * 880)
        val = math.sin(2 * math.pi * freq * t) * math.exp(-t * 4)
        buf.append(int(max(-1, min(1, val)) * 15000))
    return pygame.mixer.Sound(buffer=buf)

snd_click_base = make_click_sound(1.0)
snd_buy = make_buy_sound()
snd_prestige = make_prestige_sound()

# --- EFFECTS ---
class FloatingText:
    def __init__(self, x, y, text, color, size=20):
        self.x, self.y = x, y
        self.text, self.color, self.size = text, color, size
        self.life = 40.0

    def update(self, dt):
        self.y -= 2.5 * dt
        self.life -= dt

    def draw(self, surf):
        if self.life <= 0: return
        img = get_text(self.text, self.size, self.color)
        surf.blit(img, (int(self.x - img.get_width()//2), int(self.y)))

class Particle:
    def __init__(self, x, y, color):
        self.x, self.y = x, y
        ang = random.uniform(0, math.pi * 2)
        spd = random.uniform(2, 6)
        self.vx = math.cos(ang) * spd
        self.vy = math.sin(ang) * spd
        self.color = color
        self.size = random.randint(2, 4)
        self.life, self.max_life = 20.0, 20.0

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vx *= 0.92
        self.vy *= 0.92
        self.life -= dt

    def draw(self, surf):
        if self.life <= 0: return
        pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), self.size)


class Game:
    def __init__(self):
        self.state = "playing" 
        self.score, self.clicks, self.pwr, self.cps = 0, 0, 1, 0
        self.p_cost, self.a_cost = 15, 50
        self.snd_on = True
        
        # PRESTIGE SYSTEM
        self.prestige_cores = 0
        self.prestige_mult = 1.0 # Множитель (1.0 = x1)
        
        # Settings
        self.fps_limit = 60
        self.gfx_level = 2 
        
        self.combo = 1
        self.combo_timer = 0
        self.last_click_time = 0
        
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
        pygame.display.set_caption("Neon Token Clicker (Turbo)")
        self.canvas = pygame.Surface((BASE_W, BASE_H))
        
        self.setup_ui()
        self.create_bg()
        self.create_glow()

    def create_bg(self):
        self.bg_surface = pygame.Surface((BASE_W, BASE_H))
        self.bg_surface.fill(BG_DARK)
        if self.gfx_level > 0:
            for x in range(0, BASE_W, 40):
                pygame.draw.line(self.bg_surface, (20, 24, 35), (x, 0), (x, BASE_H))
            for y in range(0, BASE_H, 40):
                pygame.draw.line(self.bg_surface, (20, 24, 35), (0, y), (BASE_W, y))

    def create_glow(self):
        self.glow_surf = pygame.Surface((400, 400), pygame.SRCALPHA)
        for i in range(3, 0, -1):
            pygame.draw.circle(self.glow_surf, (*NEON_CYAN, 15), (200, 200), 180 - i*10)
        
        self.glow_surf_gold = pygame.Surface((400, 400), pygame.SRCALPHA)
        for i in range(3, 0, -1):
            pygame.draw.circle(self.glow_surf_gold, (*NEON_GOLD, 15), (200, 200), 180 - i*10)

        self.glow_surf_purple = pygame.Surface((400, 400), pygame.SRCALPHA)
        for i in range(3, 0, -1):
            pygame.draw.circle(self.glow_surf_purple, (*NEON_PURPLE, 15), (200, 200), 180 - i*10)

    def setup_ui(self):
        self.sc = BASE_H / 600.0
        sc = self.sc
        
        self.r_fps = pygame.Rect(int(12*sc), int(10*sc), int(60*sc), int(24*sc))
        self.r_snd = pygame.Rect(int(80*sc), int(10*sc), int(90*sc), int(24*sc))
        self.r_fs = pygame.Rect(BASE_W - int(160*sc), int(10*sc), int(110*sc), int(24*sc))
        self.r_gear = pygame.Rect(BASE_W - int(40*sc), int(10*sc), int(28*sc), int(28*sc))
        
        bs = int(180 * sc)
        self.core_center = (BASE_W // 2, int(280 * sc))
        self.r_core = pygame.Rect(0, 0, bs, bs)
        self.r_core.center = self.core_center
        
        pw, ph = int(400*sc), int(120*sc)
        px, py = (BASE_W - pw)//2, BASE_H - ph - int(20*sc)
        self.r_panel = pygame.Rect(px, py, pw, ph)
        
        bw, bh = (pw - int(40*sc))//2, int(45*sc)
        by = py + ph - bh - int(15*sc)
        self.b_pwr = pygame.Rect(px + int(15*sc), by, bw, bh)
        self.b_aut = pygame.Rect(px + pw - bw - int(15*sc), by, bw, bh)

        # Кнопка Престижа (в самом низу по центру)
        self.b_prestige = pygame.Rect((BASE_W - int(200*sc))//2, BASE_H - int(40*sc), int(200*sc), int(30*sc))

        # Settings UI
        self.r_settings_bg = pygame.Rect(int(150*sc), int(80*sc), int(600*sc), int(460*sc))
        
        self.b_fps_30 = pygame.Rect(int(250*sc), int(180*sc), int(80*sc), int(40*sc))
        self.b_fps_60 = pygame.Rect(int(350*sc), int(180*sc), int(80*sc), int(40*sc))
        self.b_fps_120 = pygame.Rect(int(450*sc), int(180*sc), int(80*sc), int(40*sc))
        self.b_fps_inf = pygame.Rect(int(550*sc), int(180*sc), int(80*sc), int(40*sc))
        
        self.b_gfx_low = pygame.Rect(int(250*sc), int(280*sc), int(110*sc), int(40*sc))
        self.b_gfx_med = pygame.Rect(int(375*sc), int(280*sc), int(110*sc), int(40*sc))
        self.b_gfx_high = pygame.Rect(int(500*sc), int(280*sc), int(110*sc), int(40*sc))
        
        self.b_close = pygame.Rect(int(400*sc), int(450*sc), int(100*sc), int(40*sc))

    def toggle_fullscreen(self):
        self.is_fullscreen = not self.is_fullscreen
        if self.is_fullscreen:
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.screen = pygame.display.set_mode((BASE_W, BASE_H), pygame.RESIZABLE)

    def get_prestige_gain(self):
        # Формула: корень из (очки / 10000)
        if self.score < 10000:
            return 0
        return int(math.sqrt(self.score / 10000))

    def do_prestige(self):
        cores_gain = self.get_prestige_gain()
        if cores_gain > 0:
            self.prestige_cores += cores_gain
            self.prestige_mult = 1.0 + (self.prestige_cores * 0.5) # Каждое ядро +50%
            
            # СБРОС ПРОГРЕССА
            self.score = 0
            self.clicks = 0
            self.pwr = 1
            self.cps = 0
            self.p_cost = 15
            self.a_cost = 50
            self.combo = 1.0
            self.combo_timer = 0
            
            # Очистка экрана
            self.particles.clear()
            self.floating_texts.clear()
            
            if self.snd_on and snd_prestige: snd_prestige.play()
            
            self.floating_texts.append(FloatingText(BASE_W//2, 300, f"PRESTIGE! +{cores_gain} CORES", NEON_PURPLE, 32))

    def handle_click(self, mx, my):
        if self.state == "settings":
            if self.b_fps_30.collidepoint(mx, my): self.fps_limit = 30
            elif self.b_fps_60.collidepoint(mx, my): self.fps_limit = 60
            elif self.b_fps_120.collidepoint(mx, my): self.fps_limit = 120
            elif self.b_fps_inf.collidepoint(mx, my): self.fps_limit = 0
            
            elif self.b_gfx_low.collidepoint(mx, my): 
                self.gfx_level = 0; self.create_bg()
            elif self.b_gfx_med.collidepoint(mx, my): 
                self.gfx_level = 1; self.create_bg()
            elif self.b_gfx_high.collidepoint(mx, my): 
                self.gfx_level = 2; self.create_bg()
                
            elif self.b_close.collidepoint(mx, my):
                self.state = "playing"
            return

        if self.r_gear.collidepoint(mx, my):
            self.state = "settings"
            return

        # Кнопка престижа
        if self.b_prestige.collidepoint(mx, my):
            self.do_prestige()
            return

        now = pygame.time.get_ticks()
        
        if now - self.last_click_time < 600:
            self.combo = min(self.combo + 0.1, 5.0)
        else:
            self.combo = 1.0
        self.combo_timer = 1200
        self.last_click_time = now
        
        if self.r_core.collidepoint(mx, my):
            self.core_pulse = 1.0
            # Урон теперь умножается на престиж!
            dmg = int(self.pwr * self.combo * self.buff_mult * self.prestige_mult)
            self.score += dmg
            self.clicks += 1
            
            if self.gfx_level > 0 and len(self.particles) < (15 if self.gfx_level == 1 else 30):
                for _ in range(4):
                    self.particles.append(Particle(mx, my, NEON_PURPLE if self.prestige_cores > 0 else NEON_CYAN))
                    
            self.floating_texts.append(FloatingText(mx, my, f"+{fmt(dmg)}", NEON_PURPLE if self.prestige_cores > 0 else NEON_CYAN, 24))
                
            if self.snd_on and snd_click_base:
                pitch = min(2.0, 0.8 + (self.combo * 0.2))
                make_click_sound(pitch).play()
                
        elif self.golden_active and self.golden_rect.collidepoint(mx, my):
            self.golden_active = False
            self.buff_mult = 7
            self.buff_timer = 10000
            self.floating_texts.append(FloatingText(mx, my, "x7 BONUS!", NEON_GOLD, 32))
            if self.gfx_level > 0 and len(self.particles) < 30:
                for _ in range(15):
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
            
        elif self.r_snd.collidepoint(mx, my):
            self.snd_on = not self.snd_on
        elif self.r_fs.collidepoint(mx, my):
            self.toggle_fullscreen()

    def draw_gear(self, surf, rect):
        cx, cy = rect.center
        pygame.draw.circle(surf, TXT_MAIN, (cx, cy), rect.width // 2 - 4, 2)
        pygame.draw.circle(surf, TXT_MAIN, (cx, cy), rect.width // 4, 2)
        for i in range(8):
            ang = i * (math.pi / 4)
            ex = cx + math.cos(ang) * (rect.width // 2 - 2)
            ey = cy + math.sin(ang) * (rect.width // 2 - 2)
            pygame.draw.circle(surf, TXT_MAIN, (int(ex), int(ey)), 2)

    def draw_settings(self, mx, my):
        overlay = pygame.Surface((BASE_W, BASE_H))
        overlay.set_alpha(200)
        overlay.fill((0, 0, 0))
        self.canvas.blit(overlay, (0, 0))
        
        pygame.draw.rect(self.canvas, CARD_BG, self.r_settings_bg, border_radius=12)
        pygame.draw.rect(self.canvas, CARD_BORDER, self.r_settings_bg, 2, border_radius=12)
        
        t = get_text("SETTINGS", 36, TXT_MAIN)
        self.canvas.blit(t, t.get_rect(center=(self.r_settings_bg.centerx, self.r_settings_bg.top + 40)))
        
        fps_lbl = get_text("FPS LIMIT", 20, TXT_SUB)
        self.canvas.blit(fps_lbl, (self.b_fps_30.left, self.b_fps_30.top - 30))
        
        fps_btns = [(self.b_fps_30, "30", 30), (self.b_fps_60, "60", 60), (self.b_fps_120, "120", 120), (self.b_fps_inf, "MAX", 0)]
        for r, txt, val in fps_btns:
            col = BTN_ACTIVE if self.fps_limit == val else CARD_BG
            pygame.draw.rect(self.canvas, col, r, border_radius=6)
            pygame.draw.rect(self.canvas, TXT_MAIN, r, 1, border_radius=6)
            t = get_text(txt, 18, TXT_MAIN)
            self.canvas.blit(t, t.get_rect(center=r.center))

        gfx_lbl = get_text("GRAPHICS", 20, TXT_SUB)
        self.canvas.blit(gfx_lbl, (self.b_gfx_low.left, self.b_gfx_low.top - 30))
        
        gfx_btns = [(self.b_gfx_low, "LOW", 0), (self.b_gfx_med, "MEDIUM", 1), (self.b_gfx_high, "HIGH", 2)]
        for r, txt, val in gfx_btns:
            col = BTN_ACTIVE if self.gfx_level == val else CARD_BG
            pygame.draw.rect(self.canvas, col, r, border_radius=6)
            pygame.draw.rect(self.canvas, TXT_MAIN, r, 1, border_radius=6)
            t = get_text(txt, 16, TXT_MAIN)
            self.canvas.blit(t, t.get_rect(center=r.center))

        # Информация о Престиже в настройках
        p_txt = get_text(f"PRESTIGE CORES: {self.prestige_cores}", 18, NEON_PURPLE)
        self.canvas.blit(p_txt, p_txt.get_rect(center=(self.r_settings_bg.centerx, self.r_settings_bg.bottom - 90)))
        m_txt = get_text(f"INCOME MULTIPLIER: x{self.prestige_mult:.1f}", 18, NEON_PURPLE)
        self.canvas.blit(m_txt, m_txt.get_rect(center=(self.r_settings_bg.centerx, self.r_settings_bg.bottom - 65)))
            
        pygame.draw.rect(self.canvas, NEON_PINK, self.b_close, border_radius=6)
        t = get_text("BACK", 20, TXT_MAIN)
        self.canvas.blit(t, t.get_rect(center=self.b_close.center))


    def draw_ui(self, fps, mx, my, dt):
        self.canvas.blit(self.bg_surface, (0, 0))
        
        # --- Top Bar ---
        pygame.draw.rect(self.canvas, CARD_BG, self.r_fps, border_radius=6)
        self.canvas.blit(get_text(fps, 18, TXT_SUB), get_text(fps, 18, TXT_SUB).get_rect(center=self.r_fps.center))
        
        pygame.draw.rect(self.canvas, CARD_BG, self.r_snd, border_radius=6)
        st = get_text("SOUND: ON" if self.snd_on else "SOUND: OFF", 16, NEON_CYAN if self.snd_on else TXT_SUB)
        self.canvas.blit(st, st.get_rect(center=self.r_snd.center))
        
        pygame.draw.rect(self.canvas, CARD_BG, self.r_fs, border_radius=6)
        fs_text = "FULLSCREEN" if not self.is_fullscreen else "WINDOWED"
        rt = get_text(fs_text, 16, TXT_MAIN)
        self.canvas.blit(rt, rt.get_rect(center=self.r_fs.center))
        
        self.draw_gear(self.canvas, self.r_gear)
        
        # --- Game UI ---
        sc_t = get_text(fmt(self.score), 48, TXT_MAIN)
        self.canvas.blit(sc_t, sc_t.get_rect(center=(BASE_W//2, int(60*self.sc))))
        
        if self.combo > 1.0:
            c_col = NEON_PINK if self.combo > 3.0 else NEON_CYAN
            c_txt = get_text(f"COMBO x{self.combo:.1f}", 28, c_col)
            self.canvas.blit(c_txt, c_txt.get_rect(center=(BASE_W//2, int(110*self.sc))))
        
        if self.buff_timer > 0:
            b_txt = get_text(f"BONUS x{self.buff_mult} ({self.buff_timer//1000}s)", 24, NEON_GOLD)
            self.canvas.blit(b_txt, b_txt.get_rect(center=(BASE_W//2, int(145*self.sc))))

        # Core
        if self.core_pulse > 0:
            self.core_pulse = max(0.0, self.core_pulse - 0.1 * dt)
        
        pulse_size = int(180 * self.sc * (1 + self.core_pulse * 0.05))
        draw_r = self.r_core.copy()
        draw_r.inflate_ip(pulse_size - self.r_core.width, pulse_size - self.r_core.height)
        
        if self.gfx_level > 0:
            glow_img = self.glow_surf_gold if self.buff_timer > 0 else (self.glow_surf_purple if self.prestige_cores > 0 else self.glow_surf)
            self.canvas.blit(glow_img, glow_img.get_rect(center=self.core_center))

        main_col = NEON_GOLD if self.buff_timer > 0 else (NEON_PURPLE if self.prestige_cores > 0 else NEON_CYAN)
        pygame.draw.circle(self.canvas, CARD_BG, self.core_center, draw_r.width//2)
        pygame.draw.circle(self.canvas, main_col, self.core_center, draw_r.width//2, 4)
        
        f_img = get_text("F", 72, main_col)
        self.canvas.blit(f_img, f_img.get_rect(center=self.core_center))
        f_sub = get_text("+ " + fmt(self.pwr * self.combo * self.buff_mult * self.prestige_mult), 20, TXT_SUB)
        self.canvas.blit(f_sub, f_sub.get_rect(center=(self.core_center[0], self.core_center[1] + 60)))

        # Golden
        if self.golden_active:
            pygame.draw.circle(self.canvas, NEON_GOLD, self.golden_rect.center, 20)
            pygame.draw.circle(self.canvas, (255, 255, 255), self.golden_rect.center, 10)

        # Bottom Panel
        pygame.draw.rect(self.canvas, CARD_BG, self.r_panel, border_radius=10)
        pygame.draw.rect(self.canvas, CARD_BORDER, self.r_panel, 2, border_radius=10)
        
        p_ok = self.score >= self.p_cost
        p_col = BTN_BUY if p_ok else BTN_DISABLED
        if self.b_pwr.collidepoint(mx, my) and p_ok: p_col = (60, 255, 150)
        pygame.draw.rect(self.canvas, p_col, self.b_pwr, border_radius=8)
        
        a_ok = self.score >= self.a_cost
        a_col = BTN_BUY if a_ok else BTN_DISABLED
        if self.b_aut.collidepoint(mx, my) and a_ok: a_col = (60, 255, 150)
        pygame.draw.rect(self.canvas, a_col, self.b_aut, border_radius=8)

        self.canvas.blit(get_text("UPGRADE CLICK", 18, TXT_MAIN), get_text("UPGRADE CLICK", 18, TXT_MAIN).get_rect(center=(self.b_pwr.centerx, self.b_pwr.top + 14)))
        self.canvas.blit(get_text(f"Cost: {fmt(self.p_cost)}", 16, BG_DARK), get_text(f"Cost: {fmt(self.p_cost)}", 16, BG_DARK).get_rect(center=(self.b_pwr.centerx, self.b_pwr.top + 32)))

        self.canvas.blit(get_text("AUTO-CLICKER", 18, TXT_MAIN), get_text("AUTO-CLICKER", 18, TXT_MAIN).get_rect(center=(self.b_aut.centerx, self.b_aut.top + 14)))
        self.canvas.blit(get_text(f"Cost: {fmt(self.a_cost)}", 16, BG_DARK), get_text(f"Cost: {fmt(self.a_cost)}", 16, BG_DARK).get_rect(center=(self.b_aut.centerx, self.b_aut.top + 32)))

        stats_y = self.r_panel.top + 15
        self.canvas.blit(get_text(f"Clicks: {fmt(self.clicks)}", 16, TXT_SUB), (self.r_panel.left + 20, stats_y))
        self.canvas.blit(get_text(f"Auto: {fmt(self.cps)}/sec", 16, TXT_SUB), (self.r_panel.right - 120, stats_y))

        # --- Prestige Button ---
        gain = self.get_prestige_gain()
        if gain > 0:
            p_col = NEON_PURPLE
            if self.b_prestige.collidepoint(mx, my): p_col = (220, 100, 255)
            pygame.draw.rect(self.canvas, p_col, self.b_prestige, border_radius=8)
            pt = get_text(f"PRESTIGE (+{gain} CORES)", 18, TXT_MAIN)
            self.canvas.blit(pt, pt.get_rect(center=self.b_prestige.center))
        else:
            # Показываем, сколько осталось до престижа
            need = 10000 - self.score
            pt = get_text(f"PRESTIGE IN {fmt(need)}", 16, TXT_SUB)
            self.canvas.blit(pt, pt.get_rect(center=self.b_prestige.center))

        # Effects
        for p in self.particles:
            p.draw(self.canvas)
        for ft in self.floating_texts:
            ft.draw(self.canvas)

        if self.state == "settings":
            self.draw_settings(mx, my)

        # Render to screen
        screen_w, screen_h = self.screen.get_size()
        if screen_w == BASE_W and screen_h == BASE_H:
            self.screen.blit(self.canvas, (0, 0))
        else:
            scale = min(screen_w / BASE_W, screen_h / BASE_H)
            new_w, new_h = int(BASE_W * scale), int(BASE_H * scale)
            scaled_canvas = pygame.transform.scale(self.canvas, (new_w, new_h))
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
            dt = (now - last_time) / 16.666
            last_time = now
            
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
                    self.handle_click(mx, my)

            if self.state == "playing":
                if self.combo_timer > 0:
                    self.combo_timer -= dt * 16.666
                    if self.combo_timer <= 0:
                        self.combo = 1.0
                        
                if self.buff_timer > 0:
                    self.buff_timer -= dt * 16.666
                    if self.buff_timer <= 0:
                        self.buff_mult = 1

                # Автоклик тоже получает бонус от престижа!
                if self.cps > 0 and now - la >= 1000:
                    self.score += int(self.cps * self.prestige_mult)
                    la = now

                if not self.golden_active and now > self.next_golden:
                    self.golden_active = True
                    self.golden_timer = 6000
                    self.golden_rect = pygame.Rect(random.randint(100, BASE_W-100), random.randint(150, BASE_H-150), 40, 40)
                
                if self.golden_active:
                    self.golden_timer -= dt * 16.666
                    if self.golden_timer <= 0:
                        self.golden_active = False
                        self.next_golden = now + random.randint(15000, 30000)

            for p in self.particles: p.update(dt)
            self.particles = [p for p in self.particles if p.life > 0]
            for ft in self.floating_texts: ft.update(dt)
            self.floating_texts = [ft for ft in self.floating_texts if ft.life > 0]

            self.draw_ui(int(clk.get_fps()), mx, my, dt)
            
            if self.fps_limit > 0:
                clk.tick(self.fps_limit)
            else:
                clk.tick()

if __name__ == "__main__":
    Game().run()
