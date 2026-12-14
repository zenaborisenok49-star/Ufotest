import math
import array
import pygame
import sys

pygame.init()
try:
    pygame.mixer.init(44100, -16, 1, 256)
    SND_OK = True
except Exception:
    SND_OK = False

# Цвета
BG, CARD, BDR, TXT = (204, 132, 0), (245, 238, 220), (90, 55, 0), (40, 25, 0)
BTN_ON, BTN_OFF = (235, 175, 45), (180, 160, 130)
BTN_HOVER = (255, 200, 80) # Новый цвет для наведения

# Базовое логическое разрешение (4:3)
BASE_W, BASE_H = 800, 600

# Кэш шрифтов и текста (ОПТИМИЗАЦИЯ)
_FONTS = {}
_TEXT_CACHE = {}

def F(size, bold=True, font_name=None):
    """Кэширует шрифты"""
    key = (size, bold, font_name)
    if key not in _FONTS:
        font = pygame.font.Font(None, size) if not font_name else pygame.font.SysFont(font_name, size, bold=bold)
        if not font_name:
            font.set_bold(bold)
        _FONTS[key] = font
    return _FONTS[key]

def get_text(text, size, color, bold=True, font_name=None):
    """Кэширует отрендеренный текст. Огромный буст FPS."""
    key = (text, size, color, bold, font_name)
    if key not in _TEXT_CACHE:
        _TEXT_CACHE[key] = F(size, bold, font_name).render(str(text), True, color)
    return _TEXT_CACHE[key]

def make_snd():
    if not SND_OK: return None
    n = int(44100 * 0.035)
    buf = array.array("h", (int(12000 * (1 - i / n) * math.sin(6.28318 * 880 * i / 44100)) for i in range(n)))
    return pygame.mixer.Sound(buffer=buf)

def make_coin(size, k=1.0):
    s = int(size * k)
    surf = pygame.Surface((s, s), pygame.SRCALPHA)
    c = s // 2
    for deg in (0, 90, 180, 270):
        r, p = math.radians(deg), math.radians(deg + 90)
        pts = [(c + math.cos(r)*s*0.46, c + math.sin(r)*s*0.46), 
               (c + math.cos(p)*s*0.055, c + math.sin(p)*s*0.055), 
               (c - math.cos(p)*s*0.055, c - math.sin(p)*s*0.055)]
        pygame.draw.polygon(surf, (230, 160, 20), pts)
        pygame.draw.polygon(surf, BDR, pts, max(2, s // 110))
    for rad, col in [(0.34, (218, 145, 10)), (0.25, (255, 200, 30)), (0.19, (255, 225, 70))]:
        pygame.draw.circle(surf, col, (c, c), int(s * rad))
        pygame.draw.circle(surf, BDR, (c, c), int(s * rad), max(2, s // 100))
    
    # ОПТИМИЗАЦИЯ: используем встроенный шрифт вместо Arial
    font = pygame.font.Font(None, max(16, int(s * 0.35)))
    font.set_bold(True)
    
    f_shadow = font.render("F", True, (150, 95, 0))
    f_main = font.render("F", True, (255, 255, 255))
    
    surf.blit(f_shadow, f_shadow.get_rect(center=(c + 2, c + 2)))
    surf.blit(f_main, f_main.get_rect(center=(c, c)))
    return surf

fmt = lambda n: f"{int(n):,}".replace(",", " ")

class Game:
    def __init__(self):
        self.ri, self.score, self.clicks, self.pwr, self.cps = 0, 0, 0, 1, 0
        self.p_cost, self.a_cost, self.snd_on, self.press_t = 15, 50, True, 0
        self.snd = make_snd()
        
        self.res_list = [(640, 480, "640x480"), (800, 600, "800x600"), (1024, 768, "1024x768"), (1280, 960, "1280x960")]
        self.setup()

    def setup(self):
        # Используем SCALED для идеального масштабирования под любое разрешение
        flags = pygame.SCALED | pygame.RESIZABLE
        self.scr = pygame.display.set_mode((BASE_W, BASE_H), flags)
        pygame.display.set_caption("F-Token Clicker 4:3 (Optimized)")
        
        # Масштаб для UI (привязан к BASE_H)
        self.sc = BASE_H / 480.0
        sc = self.sc
        
        # Инициализация прямоугольников
        self.r_fps = pygame.Rect(int(12*sc), int(10*sc), int(58*sc), int(24*sc))
        self.r_snd = pygame.Rect(int(76*sc), int(10*sc), int(64*sc), int(24*sc))
        self.r_res = pygame.Rect(BASE_W - int(155*sc), int(10*sc), int(143*sc), int(24*sc))
        
        bs = int(210 * sc)
        self.r_coin = pygame.Rect((BASE_W - bs)//2, int(130*sc), bs, bs)
        self.c_norm, self.c_sm = make_coin(bs, 1.0), make_coin(bs, 0.93)
        
        pw, ph = int(310*sc), int(102*sc)
        px, py = (BASE_W - pw)//2, BASE_H - ph - int(14*sc)
        self.r_pan = pygame.Rect(px, py, pw, ph)
        
        bw, bh = (pw - int(30*sc))//2, int(34*sc)
        by = py + ph - bh - int(10*sc)
        self.b_pwr = pygame.Rect(px + int(10*sc), by, bw, bh)
        self.b_aut = pygame.Rect(px + pw - bw - int(10*sc), by, bw, bh)

    def lvl(self):
        l = 1 + self.clicks // 25
        return l, 2 ** min(l - 1, 20), self.clicks % 25

    def box(self, r, col, rad=4, hover=False):
        if hover:
            col = BTN_HOVER
        pygame.draw.rect(self.scr, col, r, border_radius=rad)
        pygame.draw.rect(self.scr, BDR, r, max(1, int(1.5*self.sc)), border_radius=rad)

    def draw(self, fps, mx, my):
        sc = self.sc
        self.scr.fill(BG)
        
        # --- ВЕРХНЯЯ ПАНЕЛЬ ---
        self.box(self.r_fps, CARD)
        self.scr.blit(get_text(fps, int(20*sc), TXT), get_text(fps, int(20*sc), TXT).get_rect(center=self.r_fps.center))
        
        self.box(self.r_snd, CARD if self.snd_on else BTN_OFF, hover=self.r_snd.collidepoint(mx, my))
        st = get_text("ЗВУК: ВКЛ" if self.snd_on else "ЗВУК: ВЫКЛ", int(14*sc), TXT)
        self.scr.blit(st, st.get_rect(center=self.r_snd.center))
        
        self.box(self.r_res, CARD, hover=self.r_res.collidepoint(mx, my))
        rt = get_text(self.res_list[self.ri][2], int(14*sc), TXT)
        self.scr.blit(rt, rt.get_rect(center=self.r_res.center))

        # --- ОЧКИ И УРОВЕНЬ ---
        sc_t = get_text(fmt(self.score), int(32*sc), TXT)
        self.scr.blit(sc_t, sc_t.get_rect(center=(BASE_W//2, int(62*sc))))
        
        l, m, pr = self.lvl()
        bw, bh, bx, by = int(280*sc), int(8*sc), (BASE_W - int(280*sc))//2, int(98*sc)
        self.scr.blit(get_text(f"Уровень {l} (x{fmt(m)})", int(14*sc), TXT), (bx, by - int(16*sc)))
        
        pt = get_text(f"{pr} / 25 кликов", int(14*sc), TXT)
        self.scr.blit(pt, (bx + bw - pt.get_width(), by - int(16*sc)))
        
        pygame.draw.rect(self.scr, (140, 85, 0), (bx, by, bw, bh), border_radius=4)
        if pr > 0:
            pygame.draw.rect(self.scr, (255, 225, 90), (bx, by, int(bw * pr / 25), bh), border_radius=4)
        pygame.draw.rect(self.scr, BDR, (bx, by, bw, bh), 1, border_radius=4)

        # --- МОНЕТА ---
        self.box(self.r_coin, (224, 150, 0), 6, hover=self.r_coin.collidepoint(mx, my))
        ci = self.c_sm if pygame.time.get_ticks() < self.press_t else self.c_norm
        self.scr.blit(ci, ci.get_rect(center=self.r_coin.center))

        # --- НИЖНЯЯ ПАНЕЛЬ ---
        self.box(self.r_pan, CARD, 6)
        cw = self.r_pan.width // 3
        stats = [("Кликов", fmt(self.clicks)), ("За клик", f"+{fmt(self.pwr*m)}"), ("Автоклик", f"{fmt(self.cps)} /с")]
        
        for i, (k, v) in enumerate(stats):
            cx = self.r_pan.left + cw*i + cw//2
            k_txt = get_text(k, int(14*sc), (110, 75, 20))
            v_txt = get_text(v, int(18*sc), TXT)
            self.scr.blit(k_txt, k_txt.get_rect(center=(cx, self.r_pan.top + int(16*sc))))
            self.scr.blit(v_txt, v_txt.get_rect(center=(cx, self.r_pan.top + int(34*sc))))

        # Кнопки магазина
        p_ok = self.score >= self.p_cost
        a_ok = self.score >= self.a_cost
        
        self.box(self.b_pwr, BTN_ON if p_ok else BTN_OFF, hover=self.b_pwr.collidepoint(mx, my) and p_ok)
        self.scr.blit(get_text("Сила +1", int(14*sc), TXT), get_text("Сила +1", int(14*sc), TXT).get_rect(center=(self.b_pwr.centerx, self.b_pwr.top + int(11*sc))))
        self.scr.blit(get_text(f"Цена: {fmt(self.p_cost)}", int(14*sc), TXT), get_text(f"Цена: {fmt(self.p_cost)}", int(14*sc), TXT).get_rect(center=(self.b_pwr.centerx, self.b_pwr.top + int(24*sc))))

        self.box(self.b_aut, BTN_ON if a_ok else BTN_OFF, hover=self.b_aut.collidepoint(mx, my) and a_ok)
        self.scr.blit(get_text("Авто +1/с", int(14*sc), TXT), get_text("Авто +1/с", int(14*sc), TXT).get_rect(center=(self.b_aut.centerx, self.b_aut.top + int(11*sc))))
        self.scr.blit(get_text(f"Цена: {fmt(self.a_cost)}", int(14*sc), TXT), get_text(f"Цена: {fmt(self.a_cost)}", int(14*sc), TXT).get_rect(center=(self.b_aut.centerx, self.b_aut.top + int(24*sc))))

        pygame.display.flip()

    def run(self):
        clk = pygame.time.Clock()
        la = pygame.time.get_ticks()
        run = True
        
        while run:
            now = pygame.time.get_ticks()
            mx, my = pygame.mouse.get_pos() # Получаем позицию мыши для ховер-эффектов
            
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    run = False
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    p = e.pos
                    # Координаты клика нужно перевести в логические из-за SCALED
                    # В pygame.SCALED позиция мыши возвращается уже в логических координатах, так что всё ок
                    if self.r_coin.collidepoint(p):
                        self.score += self.pwr * self.lvl()[1]
                        self.clicks += 1
                        self.press_t = now + 65
                        if self.snd_on and self.snd: self.snd.play()
                    elif self.r_snd.collidepoint(p):
                        self.snd_on = not self.snd_on
                    elif self.r_res.collidepoint(p):
                        self.ri = (self.ri + 1) % len(self.res_list)
                        # Меняем размер окна
                        self.scr = pygame.display.set_mode((self.res_list[self.ri][0], self.res_list[self.ri][1]), pygame.SCALED | pygame.RESIZABLE)
                    elif self.b_pwr.collidepoint(p) and self.score >= self.p_cost:
                        self.score -= self.p_cost
                        self.pwr += 1
                        self.p_cost = int(self.p_cost * 1.45)
                    elif self.b_aut.collidepoint(p) and self.score >= self.a_cost:
                        self.score -= self.a_cost
                        self.cps += 1
                        self.a_cost = int(self.a_cost * 1.55)

            # Автоклик
            if self.cps > 0 and now - la >= 1000:
                self.score += self.cps * self.lvl()[1]
                la = now

            # Отрисовка (теперь каждый кадр, но с кэшем это БЕЗУМНО быстро)
            self.draw(int(clk.get_fps()), mx, my)
            clk.tick(60) # Стабильные 60 FPS

        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    Game().run()
