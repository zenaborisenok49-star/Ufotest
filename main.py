import math
import array
import pygame
import sys
import random
import json
import os
import pygame.gfxdraw

pygame.init()
try:
    pygame.mixer.init(44100, -16, 1, 512)
    SND_OK = True
except Exception:
    SND_OK = False

# --- COLORS ---
BG_DARK = (12, 14, 20)
CARD_BG = (24, 28, 40)
CARD_BORDER = (60, 70, 90)
TXT_MAIN = (240, 240, 255)
TXT_SUB = (150, 160, 180)

NEON_CYAN = (0, 255, 255)
NEON_PINK = (255, 0, 128)
NEON_GOLD = (255, 200, 50)
NEON_PURPLE = (180, 50, 255)
BTN_BUY = (40, 200, 120)
BTN_DISABLED = (50, 55, 70)
BTN_ACTIVE = (80, 120, 200)

# --- SAVE FILE PATH ---
if getattr(sys, 'frozen', False):
    SAVE_FILE = os.path.join(os.path.dirname(sys.executable), "save.json")
else:
    SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "save.json")

# --- OPTIMIZATION ---
_FONTS = {}
_TEXT_CACHE = {}

def F(size, bold=True):
    size = max(8, int(size))
    key = (size, bold)
    if key not in _FONTS:
        try:
            font = pygame.font.SysFont("segoeui", size, bold=bold)
        except Exception:
            font = pygame.font.Font(None, size)
            font.set_bold(bold)
        _FONTS[key] = font
    return _FONTS[key]

def get_text(text, size, color, bold=True):
    size = max(8, int(size))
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
    n = int(44100 * 0.6)
    buf = array.array("h")
    for i in range(n):
        t = i / 44100
        freq = 440 + (t * 880)
        val = math.sin(2 * math.pi * freq * t) * math.exp(-t * 4)
        buf.append(int(max(-1, min(1, val)) * 15000))
    return pygame.mixer.Sound(buffer=buf)

snd_click_base = make_click_sound(1.0)
snd_buy = make_buy_sound()
snd_prestige = make_prestige_sound()

# --- EFFECTS ---
class FloatingText:
    def __init__(self, x, y, text, color, size=24, speed=3.0):
        self.x, self.y = x, y
        self.text, self.color, self.size = text, color, size
        self.speed = speed
        self.life = 40.0

    def update(self, dt):
        self.y -= self.speed * dt
        self.life -= dt

    def draw(self, surf, sc=1.0):
        if self.life <= 0: return
        img = get_text(self.text, self.size * sc, self.color)
        surf.blit(img, (int(self.x - img.get_width()//2), int(self.y)))

class Particle:
    def __init__(self, x, y, color):
        self.x, self.y = x, y
        ang = random.uniform(0, math.pi * 2)
        spd = random.uniform(3, 8)
        self.vx = math.cos(ang) * spd
        self.vy = math.sin(ang) * spd
        self.color = color
        self.size = random.randint(2, 5)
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

def draw_aa_circle(surf, color, center, radius, width=0):
    try:
        if width == 0:
            pygame.gfxdraw.filled_circle(surf, center[0], center[1], radius, color)
            pygame.gfxdraw.aacircle(surf, center[0], center[1], radius, color)
        else:
            for w in range(width):
                pygame.gfxdraw.aacircle(surf, center[0], center[1], radius - w, color)
    except Exception:
        pygame.draw.circle(surf, color, center, radius, width)


class Game:
    def __init__(self):
        self.state = "playing"
        self.score, self.clicks, self.pwr, self.cps = 0, 0, 1, 0
        self.p_cost, self.a_cost = 15, 50
        self.snd_on = True

        self.prestige_cores = 0
        self.prestige_mult = 1.0

        self.fps_limit = 60
        self.gfx_level = 2

        self.combo = 1
        self.combo_timer = 0
        self.last_click_time = 0

        self.golden_active = False
        self.golden_rect = pygame.Rect(0, 0, 0, 0)
        self.golden_timer = 0
        # Жёлтый бонус реже: 40-80 секунд
        self.next_golden = pygame.time.get_ticks() + random.randint(40000, 80000)
        self.buff_mult = 1
        self.buff_timer = 0

        self.floating_texts = []
        self.particles = []
        self.core_pulse = 0.0
        self.is_fullscreen = False

        info = pygame.display.Info()
        init_w = min(1280, info.current_w) if info.current_w > 0 else 1280
        init_h = min(720, info.current_h) if info.current_h > 0 else 720
        self.screen = pygame.display.set_mode((init_w, init_h), pygame.RESIZABLE)
        pygame.display.set_caption("Neon Token Clicker HD")

        self.load_game()
        self.update_resolution()

        self.save_timer = pygame.time.get_ticks()

    def fs(self, base_size):
        return max(8, int(base_size * self.sc))

    def update_resolution(self):
        screen_w, screen_h = self.screen.get_size()
        if screen_h <= 720:
            self.vh = max(180, screen_h)
            self.vw = max(200, screen_w)
        else:
            self.vh = 720
            self.vw = int(720 * screen_w / max(1, screen_h))

        self.sc = self.vh / 720.0
        self.canvas = pygame.Surface((self.vw, self.vh))
        self.setup_ui()
        self.create_bg()
        self.create_glow()

    def save_game(self):
        data = {
            "score": self.score, "clicks": self.clicks, "pwr": self.pwr,
            "cps": self.cps, "p_cost": self.p_cost, "a_cost": self.a_cost,
            "prestige_cores": self.prestige_cores
        }
        try:
            with open(SAVE_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4)
        except Exception as e:
            print(f"Ошибка сохранения: {e}")

    def load_game(self):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.score = data.get("score", 0)
                self.clicks = data.get("clicks", 0)
                self.pwr = data.get("pwr", 1)
                self.cps = data.get("cps", 0)
                self.p_cost = data.get("p_cost", 15)
                self.a_cost = data.get("a_cost", 50)
                self.prestige_cores = data.get("prestige_cores", 0)
                self.prestige_mult = 1.0 + self.prestige_cores
        except FileNotFoundError:
            pass
        except Exception as e:
            print(f"Ошибка загрузки: {e}")

    def reset_progress(self):
        self.score, self.clicks, self.pwr, self.cps = 0, 0, 1, 0
        self.p_cost, self.a_cost = 15, 50
        self.prestige_cores = 0
        self.prestige_mult = 1.0
        self.save_game()

    def create_bg(self):
        self.bg_surface = pygame.Surface((self.vw, self.vh))
        self.bg_surface.fill(BG_DARK)
        if self.gfx_level > 0:
            for x in range(0, self.vw, 50):
                pygame.draw.line(self.bg_surface, (22, 26, 38), (x, 0), (x, self.vh))
            for y in range(0, self.vh, 50):
                pygame.draw.line(self.bg_surface, (22, 26, 38), (0, y), (self.vw, y))

    def create_glow(self):
        gs = max(260, int(500 * self.sc))
        self.glow_surf = pygame.Surface((gs, gs), pygame.SRCALPHA)
        for i in range(4, 0, -1):
            pygame.draw.circle(self.glow_surf, (*NEON_CYAN, 12), (gs//2, gs//2), (gs//2) - int(i * 12 * self.sc))

        self.glow_surf_gold = pygame.Surface((gs, gs), pygame.SRCALPHA)
        for i in range(4, 0, -1):
            pygame.draw.circle(self.glow_surf_gold, (*NEON_GOLD, 12), (gs//2, gs//2), (gs//2) - int(i * 12 * self.sc))

        self.glow_surf_purple = pygame.Surface((gs, gs), pygame.SRCALPHA)
        for i in range(4, 0, -1):
            pygame.draw.circle(self.glow_surf_purple, (*NEON_PURPLE, 12), (gs//2, gs//2), (gs//2) - int(i * 12 * self.sc))

    def setup_ui(self):
        sc = self.sc
        cx = self.vw // 2

        self.r_fps = pygame.Rect(int(15*sc), int(15*sc), int(80*sc), int(30*sc))
        self.r_snd = pygame.Rect(int(105*sc), int(15*sc), int(130*sc), int(30*sc))
        self.r_fs = pygame.Rect(self.vw - int(225*sc), int(15*sc), int(170*sc), int(30*sc))
        self.r_gear = pygame.Rect(self.vw - int(45*sc), int(15*sc), int(30*sc), int(30*sc))

        bs = int(220 * sc)
        self.core_center = (cx, int(330 * sc))
        self.r_core = pygame.Rect(0, 0, bs, bs)
        self.r_core.center = self.core_center

        pw, ph = int(520*sc), int(140*sc)
        px, py = (self.vw - pw)//2, self.vh - ph - int(25*sc)
        self.r_panel = pygame.Rect(px, py, pw, ph)

        bw, bh = (pw - int(50*sc))//2, int(55*sc)
        by = py + ph - bh - int(20*sc)
        self.b_pwr = pygame.Rect(px + int(20*sc), by, bw, bh)
        self.b_aut = pygame.Rect(px + pw - bw - int(20*sc), by, bw, bh)

        self.b_prestige = pygame.Rect((self.vw - int(320*sc))//2, int(445*sc), int(320*sc), int(45*sc))

        # Настройки
        bg_w = min(self.vw - int(40*sc), int(880*sc))
        bg_h = int(520*sc)
        bg_x = (self.vw - bg_w) // 2
        bg_y = (self.vh - bg_h) // 2
        self.r_settings_bg = pygame.Rect(bg_x, bg_y, bg_w, bg_h)

        fw, fh, fgap = int(100*sc), int(45*sc), int(20*sc)
        f_total = fw * 4 + fgap * 3
        fx = cx - f_total // 2
        fy = bg_y + int(120*sc)
        self.b_fps_30 = pygame.Rect(fx, fy, fw, fh)
        self.b_fps_60 = pygame.Rect(fx + (fw + fgap), fy, fw, fh)
        self.b_fps_120 = pygame.Rect(fx + (fw + fgap)*2, fy, fw, fh)
        self.b_fps_inf = pygame.Rect(fx + (fw + fgap)*3, fy, fw, fh)

        gw, gh, ggap = int(130*sc), int(45*sc), int(20*sc)
        g_total = gw * 3 + ggap * 2
        gx = cx - g_total // 2
        gy = bg_y + int(240*sc)
        self.b_gfx_low = pygame.Rect(gx, gy, gw, gh)
        self.b_gfx_med = pygame.Rect(gx + (gw + ggap), gy, gw, gh)
        self.b_gfx_high = pygame.Rect(gx + (gw + ggap)*2, gy, gw, gh)

        rw, cw, b_gap = int(200*sc), int(150*sc), int(30*sc)
        total_bw = rw + cw + b_gap
        bx = cx - total_bw // 2
        by_btn = bg_y + bg_h - int(90*sc)
        self.b_reset = pygame.Rect(bx, by_btn, rw, fh)
        self.b_close = pygame.Rect(bx + rw + b_gap, by_btn, cw, fh)

    def toggle_fullscreen(self):
        self.is_fullscreen = not self.is_fullscreen
        if self.is_fullscreen:
            # (0, 0) — берём реальное разрешение дисплея, без сжатия в угол
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            info = pygame.display.Info()
            init_w = min(1280, info.current_w) if info.current_w > 0 else 1280
            init_h = min(720, info.current_h) if info.current_h > 0 else 720
            self.screen = pygame.display.set_mode((init_w, init_h), pygame.RESIZABLE)
        self.update_resolution()

    def get_prestige_cost(self):
        return int(10000 * ((self.prestige_cores + 1) ** 2))

    def do_prestige(self):
        cost = self.get_prestige_cost()
        if self.score >= cost:
            self.prestige_cores += 1
            self.prestige_mult = 1.0 + self.prestige_cores

            self.score = 0
            self.clicks = 0
            self.pwr = 1
            self.cps = 0
            self.p_cost = 15
            self.a_cost = 50
            self.combo = 1.0
            self.combo_timer = 0
            self.buff_mult = 1
            self.buff_timer = 0
            self.golden_active = False

            self.particles.clear()
            self.floating_texts.clear()

            if self.snd_on and snd_prestige: snd_prestige.play()
            self.floating_texts.append(FloatingText(self.vw//2, self.vh//2, f"PRESTIGE! x{self.prestige_mult:.0f} MULT", NEON_PURPLE, 42, speed=1.5))
            self.save_game()

    def spawn_golden(self):
        """Спавнит золотой бонус только слева или справа от ядра"""
        sc = self.sc
        gr_sz = int(40 * sc)
        cx = self.core_center[0]
        min_gap = int(250 * sc)

        left_min = int(40 * sc)
        left_max = max(left_min + 10, cx - min_gap)
        right_min = min(self.vw - int(40 * sc) - gr_sz, cx + min_gap)
        right_max = max(right_min + 10, self.vw - int(40 * sc) - gr_sz)

        if random.choice([True, False]):
            gx = random.randint(left_min, left_max)
        else:
            gx = random.randint(right_min, right_max)

        gy = random.randint(int(140 * sc), max(int(160 * sc), self.vh - int(220 * sc)))
        self.golden_rect = pygame.Rect(gx, gy, gr_sz, gr_sz)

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

            elif self.b_reset.collidepoint(mx, my):
                self.reset_progress()
                self.state = "playing"
                self.floating_texts.append(FloatingText(self.vw//2, self.vh//2, "PROGRESS RESET", NEON_PINK, 36))
                if self.snd_on and snd_buy: snd_buy.play()

            elif self.b_close.collidepoint(mx, my):
                self.state = "playing"
            return

        if self.r_gear.collidepoint(mx, my):
            self.state = "settings"
            return

        if self.b_prestige.collidepoint(mx, my):
            self.do_prestige()
            return

        # Приоритет: сначала проверяем клик по жёлтому бонусу
        if self.golden_active and self.golden_rect.collidepoint(mx, my):
            self.golden_active = False
            self.buff_mult = 7
            self.buff_timer = 10000
            self.floating_texts.append(FloatingText(mx, my, "x7 BONUS!", NEON_GOLD, 36))
            if self.gfx_level > 0 and len(self.particles) < 40:
                for _ in range(20):
                    self.particles.append(Particle(mx, my, NEON_GOLD))
            if self.snd_on and snd_buy: snd_buy.play()
            return

        if self.r_core.collidepoint(mx, my):
            now = pygame.time.get_ticks()

            # Комбо теперь растёт ТОЛЬКО при клике по ядру, шаг +0.05
            if now - self.last_click_time < 600:
                self.combo = min(self.combo + 0.05, 5.0)
            else:
                self.combo = 1.0
            self.combo_timer = 1200
            self.last_click_time = now

            self.core_pulse = 1.0
            dmg = int(self.pwr * self.combo * self.buff_mult * self.prestige_mult)
            self.score += dmg
            self.clicks += 1

            if self.gfx_level > 0 and len(self.particles) < (20 if self.gfx_level == 1 else 40):
                for _ in range(6):
                    self.particles.append(Particle(mx, my, NEON_PURPLE if self.prestige_cores > 0 else NEON_CYAN))

            self.floating_texts.append(FloatingText(mx, my, f"+{fmt(dmg)}", NEON_PURPLE if self.prestige_cores > 0 else NEON_CYAN, 28))

            if self.snd_on and snd_click_base:
                pitch = min(2.0, 0.8 + (self.combo * 0.2))
                make_click_sound(pitch).play()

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
        r = max(4, rect.width // 2 - int(5 * self.sc))
        draw_aa_circle(surf, TXT_MAIN, (cx, cy), r, max(1, int(3*self.sc)))
        draw_aa_circle(surf, TXT_MAIN, (cx, cy), max(2, r//2), max(1, int(3*self.sc)))
        for i in range(8):
            ang = i * (math.pi / 4)
            ex = cx + math.cos(ang) * (r + 2)
            ey = cy + math.sin(ang) * (r + 2)
            draw_aa_circle(surf, TXT_MAIN, (int(ex), int(ey)), max(1, int(4*self.sc)))

    def draw_settings(self, mx, my):
        sc = self.sc
        overlay = pygame.Surface((self.vw, self.vh))
        overlay.set_alpha(220)
        overlay.fill((5, 5, 8))
        self.canvas.blit(overlay, (0, 0))

        pygame.draw.rect(self.canvas, CARD_BG, self.r_settings_bg, border_radius=16)
        pygame.draw.rect(self.canvas, CARD_BORDER, self.r_settings_bg, 2, border_radius=16)

        t = get_text("SETTINGS", self.fs(46), TXT_MAIN)
        self.canvas.blit(t, t.get_rect(center=(self.r_settings_bg.centerx, self.r_settings_bg.top + int(50*sc))))

        fps_lbl = get_text("FPS LIMIT", self.fs(22), TXT_SUB)
        self.canvas.blit(fps_lbl, (self.b_fps_30.left, self.b_fps_30.top - int(32*sc)))

        fps_btns = [(self.b_fps_30, "30", 30), (self.b_fps_60, "60", 60), (self.b_fps_120, "120", 120), (self.b_fps_inf, "MAX", 0)]
        for r, txt, val in fps_btns:
            col = BTN_ACTIVE if self.fps_limit == val else CARD_BG
            pygame.draw.rect(self.canvas, col, r, border_radius=8)
            pygame.draw.rect(self.canvas, TXT_MAIN, r, 2, border_radius=8)
            t = get_text(txt, self.fs(20), TXT_MAIN)
            self.canvas.blit(t, t.get_rect(center=r.center))

        gfx_lbl = get_text("GRAPHICS", self.fs(22), TXT_SUB)
        self.canvas.blit(gfx_lbl, (self.b_gfx_low.left, self.b_gfx_low.top - int(32*sc)))

        gfx_btns = [(self.b_gfx_low, "LOW", 0), (self.b_gfx_med, "MEDIUM", 1), (self.b_gfx_high, "HIGH", 2)]
        for r, txt, val in gfx_btns:
            col = BTN_ACTIVE if self.gfx_level == val else CARD_BG
            pygame.draw.rect(self.canvas, col, r, border_radius=8)
            pygame.draw.rect(self.canvas, TXT_MAIN, r, 2, border_radius=8)
            t = get_text(txt, self.fs(18), TXT_MAIN)
            self.canvas.blit(t, t.get_rect(center=r.center))

        p_txt = get_text(f"PRESTIGE CORES: {self.prestige_cores}", self.fs(20), NEON_PURPLE)
        self.canvas.blit(p_txt, p_txt.get_rect(center=(self.r_settings_bg.centerx, self.b_reset.top - int(70*sc))))
        m_txt = get_text(f"INCOME MULTIPLIER: x{self.prestige_mult:.1f}", self.fs(20), NEON_PURPLE)
        self.canvas.blit(m_txt, m_txt.get_rect(center=(self.r_settings_bg.centerx, self.b_reset.top - int(38*sc))))

        pygame.draw.rect(self.canvas, (180, 50, 50), self.b_reset, border_radius=8)
        t = get_text("RESET DATA", self.fs(18), TXT_MAIN)
        self.canvas.blit(t, t.get_rect(center=self.b_reset.center))

        pygame.draw.rect(self.canvas, NEON_PINK, self.b_close, border_radius=8)
        t = get_text("BACK", self.fs(20), TXT_MAIN)
        self.canvas.blit(t, t.get_rect(center=self.b_close.center))

    def draw_ui(self, fps, mx, my, dt):
        sc = self.sc
        self.canvas.blit(self.bg_surface, (0, 0))

        # --- Top Bar ---
        pygame.draw.rect(self.canvas, CARD_BG, self.r_fps, border_radius=8)
        self.canvas.blit(get_text(fps, self.fs(20), TXT_SUB), get_text(fps, self.fs(20), TXT_SUB).get_rect(center=self.r_fps.center))

        pygame.draw.rect(self.canvas, CARD_BG, self.r_snd, border_radius=8)
        st = get_text("SOUND: ON" if self.snd_on else "SOUND: OFF", self.fs(18), NEON_CYAN if self.snd_on else TXT_SUB)
        self.canvas.blit(st, st.get_rect(center=self.r_snd.center))

        pygame.draw.rect(self.canvas, CARD_BG, self.r_fs, border_radius=8)
        fs_text = "FULLSCREEN" if not self.is_fullscreen else "WINDOWED"
        rt = get_text(fs_text, self.fs(17), TXT_MAIN)
        self.canvas.blit(rt, rt.get_rect(center=self.r_fs.center))

        self.draw_gear(self.canvas, self.r_gear)

        # --- Game UI ---
        sc_t = get_text(fmt(self.score), self.fs(64), TXT_MAIN)
        self.canvas.blit(sc_t, sc_t.get_rect(center=(self.vw//2, int(80*sc))))

        if self.combo > 1.0:
            c_col = NEON_PINK if self.combo > 3.0 else NEON_CYAN
            c_txt = get_text(f"COMBO x{self.combo:.2f}", self.fs(30), c_col)
            self.canvas.blit(c_txt, c_txt.get_rect(center=(self.vw//2, int(140*sc))))

        if self.buff_timer > 0:
            b_txt = get_text(f"BONUS x{self.buff_mult} ({self.buff_timer//1000}s)", self.fs(26), NEON_GOLD)
            self.canvas.blit(b_txt, b_txt.get_rect(center=(self.vw//2, int(180*sc))))

        # Core
        if self.core_pulse > 0:
            self.core_pulse = max(0.0, self.core_pulse - 0.1 * dt)

        pulse_size = int(220 * sc * (1 + self.core_pulse * 0.05))
        draw_r = self.r_core.copy()
        draw_r.inflate_ip(pulse_size - self.r_core.width, pulse_size - self.r_core.height)

        if self.gfx_level > 0:
            glow_img = self.glow_surf_gold if self.buff_timer > 0 else (self.glow_surf_purple if self.prestige_cores > 0 else self.glow_surf)
            self.canvas.blit(glow_img, glow_img.get_rect(center=self.core_center))

        main_col = NEON_GOLD if self.buff_timer > 0 else (NEON_PURPLE if self.prestige_cores > 0 else NEON_CYAN)

        draw_aa_circle(self.canvas, CARD_BG, self.core_center, draw_r.width//2, 0)
        draw_aa_circle(self.canvas, main_col, self.core_center, draw_r.width//2, max(2, int(5*sc)))

        f_img = get_text("F", self.fs(90), main_col)
        self.canvas.blit(f_img, f_img.get_rect(center=self.core_center))
        f_sub = get_text("+ " + fmt(self.pwr * self.combo * self.buff_mult * self.prestige_mult), self.fs(22), TXT_SUB)
        self.canvas.blit(f_sub, f_sub.get_rect(center=(self.core_center[0], self.core_center[1] + int(70*sc))))

        # Golden
        if self.golden_active:
            gr = max(10, int(25*sc))
            draw_aa_circle(self.canvas, NEON_GOLD, self.golden_rect.center, gr, 0)
            draw_aa_circle(self.canvas, (255, 255, 255), self.golden_rect.center, gr//2, 0)

        # Bottom Panel
        pygame.draw.rect(self.canvas, CARD_BG, self.r_panel, border_radius=12)
        pygame.draw.rect(self.canvas, CARD_BORDER, self.r_panel, 2, border_radius=12)

        p_ok = self.score >= self.p_cost
        p_col = BTN_BUY if p_ok else BTN_DISABLED
        if self.b_pwr.collidepoint(mx, my) and p_ok: p_col = (60, 255, 150)
        pygame.draw.rect(self.canvas, p_col, self.b_pwr, border_radius=10)

        a_ok = self.score >= self.a_cost
        a_col = BTN_BUY if a_ok else BTN_DISABLED
        if self.b_aut.collidepoint(mx, my) and a_ok: a_col = (60, 255, 150)
        pygame.draw.rect(self.canvas, a_col, self.b_aut, border_radius=10)

        # Тексты кнопок
        t1 = get_text("UPGRADE CLICK", self.fs(19), TXT_MAIN)
        self.canvas.blit(t1, t1.get_rect(center=(self.b_pwr.centerx, self.b_pwr.top + int(17*sc))))
        t2 = get_text(f"Cost: {fmt(self.p_cost)}", self.fs(16), BG_DARK)
        self.canvas.blit(t2, t2.get_rect(center=(self.b_pwr.centerx, self.b_pwr.top + int(38*sc))))

        t3 = get_text("AUTO-CLICKER", self.fs(19), TXT_MAIN)
        self.canvas.blit(t3, t3.get_rect(center=(self.b_aut.centerx, self.b_aut.top + int(17*sc))))
        t4 = get_text(f"Cost: {fmt(self.a_cost)}", self.fs(16), BG_DARK)
        self.canvas.blit(t4, t4.get_rect(center=(self.b_aut.centerx, self.b_aut.top + int(38*sc))))

        stats_y = self.r_panel.top + int(18*sc)
        st1 = get_text(f"Clicks: {fmt(self.clicks)}", self.fs(17), TXT_SUB)
        st2 = get_text(f"Auto: {fmt(self.cps)}/sec", self.fs(17), TXT_SUB)
        self.canvas.blit(st1, (self.r_panel.left + int(25*sc), stats_y))
        self.canvas.blit(st2, (self.r_panel.right - st2.get_width() - int(25*sc), stats_y))

        # Prestige Button
        cost = self.get_prestige_cost()
        pygame.draw.rect(self.canvas, CARD_BG, self.b_prestige, border_radius=8)

        if self.score >= cost:
            p_col = NEON_PURPLE
            if self.b_prestige.collidepoint(mx, my): p_col = (220, 100, 255)
            pygame.draw.rect(self.canvas, p_col, self.b_prestige, border_radius=8)
            pt = get_text(f"PRESTIGE (+1 CORE) x{self.prestige_mult:.0f}", self.fs(19), TXT_MAIN)
            self.canvas.blit(pt, pt.get_rect(center=self.b_prestige.center))
        else:
            need = cost - self.score
            pt = get_text(f"NEXT PRESTIGE IN {fmt(need)}", self.fs(17), TXT_SUB)
            self.canvas.blit(pt, pt.get_rect(center=self.b_prestige.center))

        mult_txt = get_text(f"MULT: x{self.prestige_mult:.1f}", self.fs(17), NEON_CYAN)
        self.canvas.blit(mult_txt, mult_txt.get_rect(center=(self.b_prestige.centerx, self.b_prestige.bottom + int(14*sc))))

        # Effects
        for p in self.particles:
            p.draw(self.canvas)
        for ft in self.floating_texts:
            ft.draw(self.canvas, sc)

        if self.state == "settings":
            self.draw_settings(mx, my)

        # Render
        screen_w, screen_h = self.screen.get_size()
        if screen_w == self.vw and screen_h == self.vh:
            self.screen.blit(self.canvas, (0, 0))
        else:
            if self.gfx_level > 0:
                scaled = pygame.transform.smoothscale(self.canvas, (screen_w, screen_h))
            else:
                scaled = pygame.transform.scale(self.canvas, (screen_w, screen_h))
            self.screen.blit(scaled, (0, 0))

        pygame.display.flip()

    def run(self):
        clk = pygame.time.Clock()
        la = pygame.time.get_ticks()
        last_time = pygame.time.get_ticks()

        while True:
            now = pygame.time.get_ticks()
            dt = (now - last_time) / 16.666
            last_time = now

            if now - self.save_timer > 10000:
                self.save_game()
                self.save_timer = now

            raw_mx, raw_my = pygame.mouse.get_pos()
            screen_w, screen_h = self.screen.get_size()
            if screen_w == self.vw and screen_h == self.vh:
                mx, my = raw_mx, raw_my
            else:
                mx = int(raw_mx * self.vw / max(1, screen_w))
                my = int(raw_my * self.vh / max(1, screen_h))

            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    self.save_game()
                    pygame.quit()
                    sys.exit()
                elif e.type == pygame.VIDEORESIZE:
                    if not self.is_fullscreen:
                        self.screen = pygame.display.set_mode((e.w, e.h), pygame.RESIZABLE)
                        self.update_resolution()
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

                if self.cps > 0 and now - la >= 1000:
                    self.score += int(self.cps * self.prestige_mult)
                    la = now

                if not self.golden_active and now > self.next_golden:
                    self.golden_active = True
                    self.golden_timer = 6000
                    self.spawn_golden()

                if self.golden_active:
                    self.golden_timer -= dt * 16.666
                    if self.golden_timer <= 0:
                        self.golden_active = False
                        # Жёлтый бонус реже: 40-80 секунд
                        self.next_golden = now + random.randint(40000, 80000)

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
