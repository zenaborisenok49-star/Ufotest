import math, pygame

pygame.init()
info = pygame.display.Info()
NW, NH = info.current_w or 1920, info.current_h or 1080
MODES = [(NW, NH, "Полный экран", True), (1920, 1080, "1920x1080", False), (1280, 720, "1280x720", False), (800, 600, "800x600", False), (640, 480, "640x480", False), (340, 220, "340x220", False)]
LANES = [(20, "20 FPS"), (60, "60 FPS"), (120, "120 FPS"), (240, "240 FPS"), (0, "Без лимита")]
BG, LINE, CARD, BDR, TXT = (16, 20, 30), (35, 45, 65), (235, 240, 250), (70, 90, 120), (20, 25, 35)

def make_ufo(w):
    h = max(12, int(w * 0.52))
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (120, 220, 255), (int(w*0.28), int(h*0.05), int(w*0.44), int(h*0.55)))
    pygame.draw.ellipse(s, (190, 245, 255), (int(w*0.35), int(h*0.12), int(w*0.22), int(h*0.25)))
    pygame.draw.ellipse(s, (160, 175, 195), (0, int(h*0.35), w, int(h*0.52)))
    pygame.draw.ellipse(s, (90, 105, 125), (0, int(h*0.35), w, int(h*0.52)), max(1, w // 45))
    for i, col in enumerate(((255, 80, 80), (80, 255, 120), (255, 230, 70), (80, 200, 255))):
        pygame.draw.circle(s, col, (int(w * (0.2 + i * 0.2)), int(h * 0.61)), max(1, w // 22))
    return s

class App:
    def __init__(self):
        self.ri, self.spd, self.paused, self.t = 0, 960.0, False, 0.0
        self.xs, self.acc = [0.0]*5, [0.0]*5
        self.setup()

    def setup(self):
        self.w, self.h, _, fs = MODES[self.ri]
        flags = (pygame.DOUBLEBUF | pygame.HWSURFACE | pygame.FULLSCREEN) if fs else (pygame.DOUBLEBUF | pygame.HWSURFACE)
        self.scr = pygame.display.set_mode((self.w, self.h), flags, vsync=0)
        pygame.display.set_caption("UFO FPS Test PC")
        sc = min(self.w / 640.0, self.h / 480.0); self.sc = sc
        self.f_fps = pygame.font.SysFont("Consolas", max(8, int(15*sc)), bold=True)
        self.f_ui = pygame.font.SysFont("Arial", max(7, int(11.5*sc)), bold=True)
        ty, bh = int(10*sc), max(13, int(25*sc))
        self.r_fps = pygame.Rect(int(12*sc), ty, int(145*sc), bh)
        self.r_spd = pygame.Rect(int(164*sc), ty, int(105*sc), bh)
        self.r_exit = pygame.Rect(self.w - int(70*sc), ty, int(58*sc), bh)
        self.r_res = pygame.Rect(self.w - int(196*sc), ty, int(120*sc), bh)
        uw = max(22, int(50 * sc))
        self.ufo = make_ufo(uw); self.uw = uw

    def box(self, r, col, txt, f, tc=TXT):
        pygame.draw.rect(self.scr, col, r, border_radius=max(2, int(5*self.sc)))
        pygame.draw.rect(self.scr, BDR, r, max(1, int(1.5*self.sc)), border_radius=max(2, int(5*self.sc)))
        t = f.render(txt, True, tc); self.scr.blit(t, t.get_rect(center=r.center))

    def run(self):
        clk, run = pygame.time.Clock(), True
        while run:
            dt = clk.tick(0) / 1000.0
            for e in pygame.event.get():
                if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE): run = False
                elif e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_F11: self.ri = 0 if self.ri != 0 else 2; self.setup()
                    elif e.key == pygame.K_SPACE: self.paused = not self.paused
                    elif e.key == pygame.K_UP: self.spd = min(3840.0, self.spd + 240.0)
                    elif e.key == pygame.K_DOWN: self.spd = max(120.0, self.spd - 240.0)
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    p = e.pos
                    if self.r_res.collidepoint(p): self.ri = (self.ri + 1) % len(MODES); self.setup()
                    elif self.r_spd.collidepoint(p): self.spd = 240.0 if self.spd >= 1920.0 else self.spd + 240.0
                    elif self.r_exit.collidepoint(p): run = False

            if not self.paused:
                self.t += dt
                span = self.w + self.uw
                for i, (cap, _) in enumerate(LANES):
                    if cap == 0: self.xs[i] = (self.spd * self.t) % span
                    else:
                        step = 1.0 / cap
                        self.acc[i] += dt
                        if self.acc[i] >= step:
                            self.acc[i] %= step
                            self.xs[i] = (self.spd * self.t) % span

            rf = clk.get_fps(); fps = int(rf) if math.isfinite(rf) else 0
            ms = (1000.0 / fps) if fps > 0 else 0.0
            self.scr.fill(BG)
            th = max(20, int(44 * self.sc))
            for i, (cap, name) in enumerate(LANES):
                y = int(self.h * (0.20 + i * 0.165))
                pygame.draw.rect(self.scr, (22, 28, 42), (0, y - th//2, self.w, th))
                pygame.draw.line(self.scr, LINE, (0, y - th//2), (self.w, y - th//2), 1)
                pygame.draw.line(self.scr, LINE, (0, y + th//2), (self.w, y + th//2), 1)
                self.scr.blit(self.ufo, (int(self.xs[i] - self.uw), y - self.ufo.get_height()//2))
                tag = f"{fps} FPS (Без лимита)" if cap == 0 else name
                lbl = self.f_ui.render(tag, True, (150, 180, 220))
                self.scr.blit(lbl, (int(12*self.sc), y - th//2 + int(3*self.sc)))

            self.box(self.r_fps, CARD, f"{fps} FPS | {ms:.1f}ms", self.f_fps)
            self.box(self.r_spd, CARD, f"{int(self.spd)} px/s", self.f_ui)
            self.box(self.r_res, CARD, MODES[self.ri][2], self.f_ui)
            self.box(self.r_exit, (220, 75, 75), "ВЫХОД", self.f_ui, (255, 255, 255))
            pygame.display.flip()
        pygame.quit()

App().run()
