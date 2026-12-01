"""صفحه‌ها و مدیریت رابط کاربری بازی."""
import json
import os
import pygame
import config
from config import *
from logic import *
from sprites import *
from ui import Button


class App:
    def __init__(self, language_override=None):
        global LANG
        pygame.init()
        try:
            pygame.mixer.init(22050, -16, 1, 512)
        except pygame.error:
            pass

        self.screen = pygame.display.set_mode((WIN_W, WIN_H))
        self.clock = pygame.time.Clock()
        self.store = self.load()

        preferred_language = language_override or self.store["settings"].get("language", "fa")
        if preferred_language not in ("fa", "en"):
            preferred_language = "fa"

        # Persian needs shaping and right-to-left support from arabic-reshaper/python-bidi.
        if preferred_language == "fa" and not HAS_BIDI:
            preferred_language = "en"
            print("Persian UI needs: py -m pip install arabic-reshaper python-bidi. Using English.")

        LANG = preferred_language
        config.LANG = preferred_language
        self.store["settings"]["language"] = preferred_language

        pygame.display.set_caption("هزارتو - Hezartoo" if LANG == "fa" else "Hezartoo")

        path = find_font()
        mk = (lambda size, bold=False: pygame.font.Font(path, size)) if path else \
             (lambda size, bold=False: pygame.font.SysFont("arial", size, bold))

        self.f_big, self.f_h1, self.f_h2 = mk(84), mk(40), mk(28)
        self.f_body, self.f_small = mk(21), mk(17)

        self.snd = self.build_sounds()

        # شروع موسیقی پس‌زمینه
        self.start_music()

        self.running = True
        self.state = "menu"
        self.buttons, self.focus, self.cols = [], 0, 1
        self.game = None
        self.selected_difficulty = 0
        self.run_score = 0
        self.ov = None
        self.reset_armed = False
        self.t = 0.0
        self.deco = None

        self.goto("menu")

    # ---- storage
    def load(self):
        data = {
            "settings": {
                "sound": True,
                "music": True,
                "fog": False,
                "speed": 1.0
            },
            "levels": {},
            "runs": [],
            "unlocks": {str(i): 1 for i in range(4)},
        }

        try:
            with open(SAVE_PATH, "r", encoding="utf-8") as f:
                saved = json.load(f)

            data["settings"].update(saved.get("settings", {}))
            data["levels"] = saved.get("levels", {})
            data["runs"] = saved.get("runs", [])

            # Older save files used one global unlock counter; keep that progress in Easy.
            if isinstance(saved.get("unlocks"), dict):
                data["unlocks"].update({
                    str(i): min(5, max(1, int(saved["unlocks"].get(str(i), 1))))
                    for i in range(4)
                })
            elif "unlocked" in saved:
                data["unlocks"]["0"] = min(5, max(1, int(saved.get("unlocked", 1))))

        except (OSError, ValueError, TypeError):
            pass

        return data

    def save(self):
        try:
            with open(SAVE_PATH, "w", encoding="utf-8") as f:
                json.dump(self.store, f, ensure_ascii=False, indent=1)
        except OSError:
            pass

    # ---- sound
    def build_sounds(self):
        return {
            "coin": make_sound([(880, 0.07, "square"), (1320, 0.1, "square")]),
            "key": make_sound([(520, 0.09, "sine"), (780, 0.09, "sine"), (1040, 0.16, "sine")]),
            "hit": make_sound([(160, 0.18, "saw"), (110, 0.22, "saw")]),
            "win": make_sound([(523, 0.15, "sine"), (659, 0.15, "sine"), (784, 0.15, "sine"), (1046, 0.25, "sine")]),
            "lose": make_sound([(392, 0.2, "saw"), (330, 0.2, "saw"), (262, 0.2, "saw"), (196, 0.3, "saw")]),
            "locked": make_sound([(200, 0.1, "square")]),
            "click": make_sound([(660, 0.04, "square")]),
        }

    def start_music(self):
        """پخش موسیقی پس‌زمینه بازی."""

        if not self.store["settings"].get("music", True):
            return

        if not pygame.mixer.get_init():
            return

        music_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "background.wav"
        )

        if not os.path.isfile(music_path):
            print("فایل background.wav پیدا نشد.")
            return

        try:
            pygame.mixer.music.load(music_path)
            pygame.mixer.music.set_volume(0.35)
            pygame.mixer.music.play(-1)

        except pygame.error as error:
            print("خطا در پخش موسیقی:", error)

    def toggle_music(self):
        """روشن و خاموش کردن موسیقی از تنظیمات."""

        current = self.store["settings"].get("music", True)
        self.store["settings"]["music"] = not current

        if self.store["settings"]["music"]:
            self.start_music()
        else:
            if pygame.mixer.get_init():
                pygame.mixer.music.stop()

        self.save()
        self.refresh()

    def play(self, name):
        s = self.snd.get(name)
        if s and self.store["settings"]["sound"]:
            s.play()

    # ---- text
    def text(self, s, font, color, x, y, anchor="c"):
        img = font.render(shape(s), True, color)
        r = img.get_rect()
        setattr(r, {"c": "center", "r": "midright", "l": "midleft"}[anchor], (int(x), int(y)))
        self.screen.blit(img, r)
        return r

    def start_anchor(self):
        return "r" if LANG == "fa" else "l"

    def wrap(self, s, font, width):
        words, lines, cur = s.split(" "), [], ""
        for w in words:
            test = (cur + " " + w).strip()
            if font.size(shape(test))[0] <= width or not cur:
                cur = test
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        return lines

    # ---- navigation
    def goto(self, state):
        self.state = state
        self.ov = None
        self.focus, self.cols = 0, 1
        self.reset_armed = False
        pygame.key.set_repeat(0)

        build = getattr(self, "build_" + state)
        build()

        for i, b in enumerate(self.buttons):
            if b.enabled:
                self.focus = i
                break

    def center_x(self):
        return WIN_W // 2

    def back_button(self):
        x = WIN_W - 40 - 140 if LANG == "fa" else 40
        return Button((x, 30, 140, 44), tr("back"), lambda: self.goto("menu"))

    def build_menu(self):
        cx = 650 if LANG == "fa" else 310

        items = [
            ("play", lambda: self.goto("difficulties"), True),
            ("tutorial", lambda: self.goto("tutorial"), False),
            ("settings", lambda: self.goto("settings"), False),
            ("records", lambda: self.goto("records"), False),
            ("quit", self.quit, False)
        ]

        self.buttons = []
        y = 300

        for key, fn, primary in items:
            h = 62 if primary else 52
            self.buttons.append(Button((cx - 170, y, 340, h), tr(key), fn, primary))
            y += h + 10

        n = 12
        cells = generate(n, 0.03)
        self.deco = dict(
            n=n,
            cells=cells,
            path=path_to(cells, n, 0, n * n - 1),
            t=0.0,
            wait=0.0
        )

    def build_difficulties(self):
        self.buttons = [self.back_button()]
        cw, ch, gap = 390, 178, 24
        x0 = (WIN_W - (cw * 2 + gap)) // 2

        for i, difficulty in enumerate(DIFFICULTIES):
            col, row = i % 2, i // 2

            if LANG == "fa":
                col = 1 - col

            rect = (
                x0 + col * (cw + gap),
                145 + row * (ch + gap),
                cw,
                ch
            )

            card = dict(
                type="difficulty",
                n=i,
                name=difficulty["name_fa"] if LANG == "fa" else difficulty["name_en"],
                hint=STR[LANG]["difficulty_hint"][i],
                cfg=difficulty
            )

            self.buttons.append(
                Button(
                    rect,
                    "",
                    (lambda k=i: self.choose_difficulty(k)),
                    card=card
                )
            )

        self.cols = 2

    def choose_difficulty(self, idx):
        self.selected_difficulty = idx
        self.goto("levels")

    def build_levels(self):
        back_x = WIN_W - 40 - 140 if LANG == "fa" else 40

        self.buttons = [
            Button(
                (back_x, 30, 140, 44),
                tr("back"),
                lambda: self.goto("difficulties")
            )
        ]

        cw, ch, gap = 390, 138, 16
        x0 = (WIN_W - (cw * 2 + gap)) // 2
        unlocked = self.store["unlocks"].get(str(self.selected_difficulty), 1)

        for stage in range(1, 6):
            global_idx = self.selected_difficulty * 5 + stage - 1
            cfg = LEVELS[global_idx]

            col, row = (stage - 1) % 2, (stage - 1) // 2

            if LANG == "fa":
                col = 1 - col

            rect = (
                x0 + col * (cw + gap),
                108 + row * (ch + gap),
                cw,
                ch
            )

            locked = stage > unlocked
            rec = self.store["levels"].get(str(global_idx + 1))

            card = dict(
                type="stage",
                n=stage,
                locked=locked,
                rec=rec,
                cfg=cfg,
                difficulty=self.selected_difficulty
            )

            self.buttons.append(
                Button(
                    rect,
                    "",
                    (lambda k=global_idx: self.start_run(k)),
                    enabled=not locked,
                    card=card
                )
            )

        self.cols = 2

    def build_tutorial(self):
        self.buttons = [self.back_button()]

    def build_records(self):
        self.buttons = [self.back_button()]

    def build_settings(self):
        st = self.store["settings"]
        self.buttons = [self.back_button()]

        fa = LANG == "fa"
        bx = 120 if fa else WIN_W - 120 - 130

        # صدای افکت‌های بازی
        self.buttons.append(
            Button(
                (bx, 135, 130, 46),
                tr("on") if st["sound"] else tr("off"),
                self.toggle_sound,
                pressed=st["sound"]
            )
        )

        # موسیقی پس‌زمینه بازی (ردیف جداگانه)
        music_enabled = st.get("music", True)
        music_label = ("موسیقی روشن" if music_enabled else "موسیقی خاموش") if fa else (
            "Music On" if music_enabled else "Music Off"
        )
        self.buttons.append(
            Button(
                (bx, 215, 180, 46),
                music_label,
                self.toggle_music,
                pressed=music_enabled
            )
        )

        # حالت مه
        self.buttons.append(
            Button(
                (bx, 295, 130, 46),
                tr("on") if st["fog"] else tr("off"),
                self.toggle_fog,
                pressed=st["fog"]
            )
        )

        # سرعت بازی
        sx = 120 if fa else WIN_W - 120 - 344
        for k, (name, val) in enumerate([
            ("slow", 1.35),
            ("normal", 1.0),
            ("fast", 0.75)
        ]):
            x = sx + ((2 - k) if fa else k) * 118
            self.buttons.append(
                Button(
                    (x, 375, 108, 46),
                    tr(name),
                    (lambda v=val: self.set_speed(v)),
                    pressed=abs(st["speed"] - val) < 0.01
                )
            )

        # زبان بازی
        next_language = "English" if fa else "فارسی"
        language_x = 120 if fa else WIN_W - 120 - 160
        self.buttons.append(
            Button(
                (language_x, 455, 160, 46),
                next_language,
                self.toggle_language,
                pressed=False
            )
        )

        # پاک کردن رکوردها
        label = tr("sure") if self.reset_armed else tr("reset_btn")
        self.buttons.append(
            Button(
                (120 if fa else WIN_W - 120 - 190, 535, 190, 46),
                label,
                self.reset_records
            )
        )

    def build_exit(self):
        self.buttons = []

    def toggle_sound(self):
        self.store["settings"]["sound"] = not self.store["settings"]["sound"]
        self.save()
        self.refresh()
        self.play("coin")

    def toggle_fog(self):
        self.store["settings"]["fog"] = not self.store["settings"]["fog"]
        self.save()
        self.refresh()

    def set_speed(self, v):
        self.store["settings"]["speed"] = v
        self.save()
        self.refresh()

    def toggle_language(self):
        global LANG

        target = "en" if LANG == "fa" else "fa"

        if target == "fa" and not HAS_BIDI:
            print("برای فعال کردن فارسی، در ترمینال اجرا کن: py -m pip install arabic-reshaper python-bidi")
            return

        LANG = target
        config.LANG = target
        self.store["settings"]["language"] = target

        pygame.display.set_caption("هزارتو - Hezartoo" if target == "fa" else "Hezartoo")

        self.save()
        self.refresh()

    def reset_records(self):
        if not self.reset_armed:
            self.reset_armed = True
        else:
            self.store["levels"], self.store["runs"] = {}, []
            self.store["unlocks"] = {str(i): 1 for i in range(4)}
            self.save()
            self.reset_armed = False

        self.refresh()

    def refresh(self):
        f = self.focus
        getattr(self, "build_" + self.state)()
        self.focus = min(f, len(self.buttons) - 1)

    def quit(self):
        self.running = False

    # ---- game flow
    def start_run(self, idx):
        self.run_score = 0
        self.selected_difficulty = idx // 5
        self.start_level(idx)

    def start_level(self, idx):
        self.selected_difficulty = idx // 5
        self.state = "game"
        self.game = Game(idx, self.run_score, self.store["settings"]["speed"])
        self.ov = None
        self.buttons, self.focus = [], 0
        pygame.key.set_repeat(170, 85)
        self.fog_img = None

    def open_pause(self):
        g = self.game

        if g.pause():
            self.show_overlay(
                tr("pause"),
                "",
                tr("pause_text"),
                [],
                [
                    (tr("resume"), self.resume, True),
                    (tr("restart"), lambda: self.start_level(g.idx), False),
                    (tr("menu"), lambda: self.goto("menu"), False)
                ]
            )

    def resume(self):
        self.game.resume()
        self.ov, self.buttons = None, []

    def record_run(self, score, level):
        if score <= 0:
            return

        import datetime

        self.store["runs"].append(
            dict(
                score=score,
                level=level,
                date=datetime.date.today().isoformat()
            )
        )

        self.store["runs"].sort(key=lambda r: -r["score"])
        self.store["runs"] = self.store["runs"][:5]

    def open_end_overlay(self):
        g = self.game

        if g.state == "won":
            res, record_no = g.result, g.idx + 1
            rec, new = self.store["levels"].get(str(record_no)), False

            if rec is None:
                self.store["levels"][str(record_no)] = dict(
                    score=res["level_score"],
                    time=res["elapsed"]
                )
                new = True
            else:
                if res["level_score"] > rec["score"]:
                    rec["score"], new = res["level_score"], True

                if res["elapsed"] < rec["time"]:
                    rec["time"], new = res["elapsed"], True

            diff_key = str(g.difficulty)

            self.store["unlocks"][diff_key] = max(
                self.store["unlocks"].get(diff_key, 1),
                min(5, g.stage + 1)
            )

            self.run_score = g.score
            last_in_difficulty = g.stage == 5

            lines = [
                (tr("b_level"), res["level"]),
                (tr("b_time"), res["time"]),
                (tr("b_lives"), res["lives"]),
                (tr("b_score"), res["level_score"])
            ]

            if last_in_difficulty:
                self.record_run(g.score, g.idx + 1)
                lines.append((tr("b_total"), g.score))
                btns = [(tr("again"), lambda: self.goto("levels"), True)]
            else:
                btns = [(tr("next"), lambda: self.start_level(g.idx + 1), True)]

            btns.append((tr("menu"), lambda: self.goto("menu"), False))

            self.save()

            self.show_overlay(
                tr("won_all") if last_in_difficulty else tr("won"),
                "win",
                tr("new_rec") if new else "",
                lines,
                btns
            )

        else:
            self.record_run(g.score, g.idx + 1)
            self.save()

            self.show_overlay(
                tr("lost_time") if g.reason == "time" else tr("lost_hit"),
                "lose",
                tr("score_so_far", n=g.score),
                [],
                [
                    (tr("retry"), lambda: self.start_level(g.idx), True),
                    (tr("menu"), lambda: self.goto("menu"), False)
                ]
            )

    def show_overlay(self, title, tone, text, lines, btns):
        card_h = 120 + (len(lines) * 34 if lines else 0) + (30 if text else 0) + len(btns) * 56
        card = pygame.Rect(0, 0, 440, card_h)
        card.center = (WIN_W // 2, BOARD_Y + BOARD // 2)

        self.ov = dict(
            title=title,
            tone=tone,
            text=text,
            lines=lines,
            card=card
        )

        self.buttons = []
        y = card.bottom - 20 - len(btns) * 56 + 6

        for label, fn, primary in btns:
            self.buttons.append(
                Button(
                    (card.x + 40, y, card.w - 80, 46),
                    label,
                    fn,
                    primary
                )
            )
            y += 56

        self.focus = 0

    # ---- events
    def activate(self, b):
        if b.enabled:
            self.play("click")
            b.fn()

    def handle(self, e):
        if e.type == pygame.QUIT:
            self.running = False

        elif e.type == getattr(pygame, "WINDOWFOCUSLOST", -1) and self.state == "game" and not self.ov:
            self.open_pause()

        elif e.type == pygame.MOUSEMOTION:
            for i, b in enumerate(self.buttons):
                if b.enabled and b.rect.collidepoint(e.pos):
                    self.focus = i

        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for b in list(self.buttons):
                if b.rect.collidepoint(e.pos):
                    self.activate(b)
                    break

        elif e.type == pygame.KEYDOWN:
            self.handle_key(e.key)

    KEYMAP = {
        pygame.K_UP: UP,
        pygame.K_w: UP,
        pygame.K_RIGHT: RIGHT,
        pygame.K_d: RIGHT,
        pygame.K_DOWN: DOWN,
        pygame.K_s: DOWN,
        pygame.K_LEFT: LEFT,
        pygame.K_a: LEFT
    }

    def handle_key(self, key):
        if self.state == "exit":
            return

        in_game = self.state == "game"

        if in_game and not self.ov:
            if key in (pygame.K_ESCAPE, pygame.K_p):
                self.open_pause()
            elif key in self.KEYMAP:
                self.game.try_move(self.KEYMAP[key])
            return

        if in_game and self.ov and key in (pygame.K_ESCAPE, pygame.K_p) and self.game.state == "pause":
            self.resume()
            return

        if key == pygame.K_ESCAPE and self.state != "menu" and not in_game:
            self.goto("menu")
            return

        if not self.buttons:
            return

        n = len(self.buttons)

        step = {
            pygame.K_UP: -1,
            pygame.K_w: -1,
            pygame.K_DOWN: 1,
            pygame.K_s: 1,
            pygame.K_LEFT: -1,
            pygame.K_RIGHT: 1
        }.get(key)

        if step is not None:
            for _ in range(n):
                self.focus = (self.focus + step) % n

                if self.buttons[self.focus].enabled:
                    break

        elif key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
            self.activate(self.buttons[self.focus])

    # ---- update
    def update(self, dt):
        self.t += dt

        if self.state == "menu" and self.deco:
            d = self.deco

            if d["t"] < len(d["path"]):
                d["t"] += dt * 11
            else:
                d["wait"] += dt

                if d["wait"] > 1.6:
                    self.build_menu_deco()

        elif self.state == "game":
            g = self.game
            g.update(dt)

            for ev in g.events:
                self.play(ev)

            g.events.clear()

            if g.state in ("won", "lost") and g.end_t > 0.4 and not self.ov:
                self.open_end_overlay()

    def build_menu_deco(self):
        n = 12
        cells = generate(n, 0.03)

        self.deco = dict(
            n=n,
            cells=cells,
            path=path_to(cells, n, 0, n * n - 1),
            t=0.0,
            wait=0.0
        )

    # ---- drawing
    def draw_button(self, b, focused):
        r = b.rect

        if b.card:
            return self.draw_card(b, focused)

        if not b.enabled:
            fill, border, fg = SURFACE, LINE, MUTED
        elif b.primary:
            fill, border, fg = ACCENT, ACCENT, ON_ACCENT
        elif b.pressed:
            fill, border, fg = INK, INK, BG
        else:
            fill, border, fg = SURFACE, LINE, INK

        pygame.draw.rect(self.screen, fill, r, border_radius=8)
        pygame.draw.rect(
            self.screen,
            ACCENT if focused else border,
            r,
            3 if focused else 1,
            border_radius=8
        )

        self.text(b.label, self.f_body, fg, r.centerx, r.centery)

    def draw_card(self, b, focused):
        r, c = b.rect, b.card

        pygame.draw.rect(self.screen, SURFACE, r, border_radius=10)
        pygame.draw.rect(
            self.screen,
            ACCENT if focused else LINE,
            r,
            3 if focused else 1,
            border_radius=10
        )

        if c.get("type") == "difficulty":
            col = [OK, (218, 166, 30), (226, 104, 48), DANGER][c["n"]]

            pygame.draw.rect(
                self.screen,
                col,
                (r.x + 16, r.y + 16, 8, r.h - 32),
                border_radius=4
            )

            self.text(c["name"], self.f_h2, INK, r.centerx, r.y + 49)

            for k, line in enumerate(self.wrap(c["hint"], self.f_small, r.w - 50)[:2]):
                self.text(line, self.f_small, MUTED, r.centerx, r.y + 83 + k * 22)

            cfg = c["cfg"]

            self.text(
                "5 " + ("مرحله" if LANG == "fa" else "stages"),
                self.f_small,
                col,
                r.centerx,
                r.bottom - 22
            )

            return

        a = self.start_anchor()
        col = MUTED if c["locked"] else INK
        x = r.right - 18 if a == "r" else r.x + 18

        self.text(
            tr("stage_name", n=c["n"]),
            self.f_h2,
            col,
            x,
            r.y + 28,
            a
        )

        cfg = c["cfg"]

        info = [
            tr("size", n=cfg["n"]),
            tr("enemies", n=cfg["wand"] + cfg["hunt"]),
            tr("timelim", t=fmt_time(cfg["time"]))
        ]

        ix = r.x + 18 if a == "r" else r.right - 18

        for k, line in enumerate(info):
            self.text(
                line,
                self.f_small,
                MUTED,
                ix,
                r.y + 22 + k * 22,
                "l" if a == "r" else "r"
            )

        if c["locked"]:
            foot = tr("stage_locked")
        else:
            foot = tr("best", n=c["rec"]["score"]) if c["rec"] else tr("stage_open")

        pygame.draw.line(
            self.screen,
            LINE,
            (r.x + 14, r.bottom - 32),
            (r.right - 14, r.bottom - 32)
        )

        self.text(foot, self.f_small, MUTED, r.centerx, r.bottom - 16)

    def draw_buttons(self):
        for i, b in enumerate(self.buttons):
            self.draw_button(b, i == self.focus)

    def draw(self):
        scr = self.screen
        scr.fill(BG)
        getattr(self, "draw_" + self.state)()

    def draw_menu(self):
        a = self.start_anchor()
        cx = 650 if LANG == "fa" else 310

        self.text(tr("title"), self.f_big, INK, cx, 130)

        for k, line in enumerate(self.wrap(tr("tagline"), self.f_body, 380)):
            self.text(line, self.f_body, MUTED, cx, 210 + k * 28)

        self.draw_buttons()

        # self-solving maze
        d, size = self.deco, 380
        mx = 60 if LANG == "fa" else 520
        my = (WIN_H - size) // 2

        pygame.draw.rect(self.screen, SURFACE, (mx, my, size, size), border_radius=6)
        pygame.draw.rect(self.screen, LINE, (mx, my, size, size), 1, border_radius=6)

        n = d["n"]
        cell = (size - 16) // n
        ox, oy = mx + (size - cell * n) // 2, my + (size - cell * n) // 2

        upto = min(len(d["path"]) - 1, int(d["t"]))

        pts = [
            (ox + (i % n + 0.5) * cell, oy + (i // n + 0.5) * cell)
            for i in d["path"][:upto + 1]
        ]

        if len(pts) > 1:
            pygame.draw.lines(self.screen, ACCENT, False, pts, max(3, cell // 5))

        draw_walls(self.screen, d["cells"], n, ox, oy, cell, 3, INK)

        hx, hy = pts[-1]
        spr_player(self.screen, hx, hy, cell, RIGHT, t=self.t)

        spr_door(
            self.screen,
            ox + (n - 0.5) * cell,
            oy + (n - 0.5) * cell,
            cell,
            upto >= len(d["path"]) - 1,
            self.t,
            1
        )

    def draw_title(self, key):
        self.text(tr(key), self.f_h1, INK, WIN_W // 2, 52)
        self.draw_buttons()

    def draw_difficulties(self):
        self.text(tr("levels_title"), self.f_h1, INK, WIN_W // 2, 58)
        self.draw_buttons()

    def draw_levels(self):
        name = STR[LANG]["names"][self.selected_difficulty]

        self.text(
            tr("stages_title", name=name),
            self.f_h1,
            INK,
            WIN_W // 2,
            58
        )

        self.draw_buttons()

    def draw_sprite(self, kind, cx, cy, s):
        if kind == "player":
            spr_player(self.screen, cx, cy, s, RIGHT)
        elif kind == "wall":
            spr_wall(self.screen, cx, cy, s)
        elif kind == "key":
            spr_key(self.screen, cx, cy, s, 0)
        elif kind == "door":
            spr_door(self.screen, cx, cy, s, False, 0, 1)
        elif kind == "coin":
            spr_coin(self.screen, cx, cy, s, 0)
        elif kind == "heart":
            spr_heart(self.screen, cx, cy, s)
        elif kind == "wand":
            spr_wanderer(self.screen, cx, cy, s, self.t)
        elif kind == "hunter":
            spr_hunter(self.screen, cx, cy, s, self.t)

    def draw_tutorial(self):
        self.text(tr("tutorial"), self.f_h1, INK, WIN_W // 2, 52)

        legend = STR[LANG]["leg"]
        colw, y0, rowh = 430, 120, 84

        for i, (kind, name, desc) in enumerate(legend):
            col, row = i % 2, i // 2

            if LANG == "fa":
                col = 1 - col

            x = 40 + col * (colw + 20)
            y = y0 + row * rowh

            box = pygame.Rect(x, y, colw, rowh - 10)

            pygame.draw.rect(self.screen, SURFACE, box, border_radius=6)
            pygame.draw.rect(self.screen, LINE, box, 1, border_radius=6)

            sx = box.right - 40 if LANG == "fa" else box.x + 40
            self.draw_sprite(kind, sx, box.centery, 46)

            tx = box.right - 80 if LANG == "fa" else box.x + 80
            a = self.start_anchor()

            self.text(name, self.f_body, INK, tx, box.y + 22, a)

            for k, line in enumerate(self.wrap(desc, self.f_small, colw - 110)[:2]):
                self.text(line, self.f_small, MUTED, tx, box.y + 46 + k * 20, a)

        y = y0 + 4 * rowh + 18
        a = self.start_anchor()
        x = WIN_W - 50 if LANG == "fa" else 50

        self.text(tr("rules_title"), self.f_h2, INK, x, y, a)

        for k, line in enumerate(STR[LANG]["rules"]):
            self.text(
                "• " + line if LANG == "en" else line + " •",
                self.f_small,
                MUTED,
                x,
                y + 38 + k * 28,
                a
            )

        self.draw_buttons()

    def draw_settings(self):
        self.text(tr("settings"), self.f_h1, INK, WIN_W // 2, 52)

        a = self.start_anchor()
        x = WIN_W - 120 if LANG == "fa" else 120

        rows = [
            (tr("s_sound"), 158),
            ("موسیقی" if LANG == "fa" else "Music", 238),
            (tr("s_fog"), 318),
            (tr("s_speed"), 398),
            (tr("s_language"), 478),
            (tr("s_reset"), 558)
        ]

        for label, y in rows:
            self.text(label, self.f_body, INK, x, y, a)
            pygame.draw.line(
                self.screen,
                LINE,
                (100, y + 34),
                (WIN_W - 100, y + 34)
            )

        self.draw_buttons()

    def draw_records(self):
        self.text(tr("records"), self.f_h1, INK, WIN_W // 2, 52)

        # Twenty records shown in two compact columns, grouped by difficulty.
        for diff in range(4):
            col = diff % 2

            if LANG == "fa":
                col = 1 - col

            x = 500 if col == 0 else 40
            y0 = 112 + (diff // 2) * 270
            name = STR[LANG]["names"][diff]

            self.text(name, self.f_h2, INK, x + 190, y0, "c")

            pygame.draw.line(
                self.screen,
                LINE,
                (x, y0 + 22),
                (x + 390, y0 + 22)
            )

            for stage in range(1, 6):
                global_no = diff * 5 + stage
                rec = self.store["levels"].get(str(global_no))
                y = y0 + 48 + (stage - 1) * 31

                value = (
                    str(rec["score"]) + "  |  " + fmt_time(rec["time"])
                ) if rec else "—"

                self.text(
                    tr("stage_name", n=stage),
                    self.f_small,
                    MUTED,
                    x + 10,
                    y,
                    "l"
                )

                self.text(
                    value,
                    self.f_small,
                    INK,
                    x + 380,
                    y,
                    "r"
                )

        self.draw_buttons()

    def draw_exit(self):
        pass

    # ---- game drawing
    def fog_sprite(self, cell):
        R = int(cell * 3.8)
        inner = cell * 1.5

        img = pygame.Surface((R * 2, R * 2), pygame.SRCALPHA)

        for r in range(R, 0, -2):
            t = min(1.0, max(0.0, (r - inner) / (R - inner)))
            pygame.draw.circle(
                img,
                SURFACE + (int(255 * t),),
                (R, R),
                r
            )

        return img

    def draw_game(self):
        g, scr = self.game, self.screen
        a = self.start_anchor()

        # header
        diff_name = STR[LANG]["names"][g.difficulty]

        self.text(
            diff_name + " - " + tr("level", n=g.stage),
            self.f_body,
            INK,
            WIN_W - 40 if LANG == "fa" else 40,
            24,
            a
        )

        self.text(
            "P / Esc",
            self.f_small,
            MUTED,
            40 if LANG == "fa" else WIN_W - 40,
            24,
            "l" if LANG == "fa" else "r"
        )

        stats = [
            ("h_lives", None),
            ("h_coins", "%d / %d" % (g.coins_got, g.coins_total)),
            ("h_key", tr("key_yes") if g.has_key else tr("key_no")),
            ("h_time", fmt_time(g.time, True)),
            ("h_score", str(g.score))
        ]

        colw = 168

        for i, (key, val) in enumerate(stats):
            x = (
                WIN_W - 40 - i * colw
            ) if LANG == "fa" else (
                40 + i * colw
            )

            pygame.draw.line(
                scr,
                LINE,
                (x + (4 if LANG == "fa" else -10), 44),
                (x + (4 if LANG == "fa" else -10), 88),
                2
            )

            xt = x - 10 if LANG == "fa" else x

            self.text(tr(key), self.f_small, MUTED, xt, 54, a)

            if key == "h_lives":
                for k in range(3):
                    hx = (
                        xt - 14 - k * 30
                    ) if LANG == "fa" else (
                        xt + 14 + k * 30
                    )

                    spr_heart(scr, hx, 77, 26, k < g.lives)
                continue

            color = INK

            if key == "h_key" and g.has_key:
                color = KEY

            if key == "h_time" and g.time <= 20 and g.state == "play":
                color = DANGER

            self.text(
                val,
                self.f_h2 if key != "h_key" else self.f_body,
                color,
                xt,
                78,
                a
            )

        # board
        n = g.n
        cell = BOARD // n

        ox = BOARD_X + (BOARD - cell * n) // 2
        oy = BOARD_Y + (BOARD - cell * n) // 2

        shake = int(math.sin(self.t * 80) * 3) if g.shake > 0 else 0

        pygame.draw.rect(scr, SURFACE, (BOARD_X, BOARD_Y, BOARD, BOARD))

        board_clip = pygame.Rect(BOARD_X, BOARD_Y, BOARD, BOARD)
        scr.set_clip(board_clip)

        ox += shake

        def cc(i):
            return (
                ox + (i % n + 0.5) * cell,
                oy + (i // n + 0.5) * cell
            )

        pygame.draw.circle(
            scr,
            (170, 184, 245),
            (int(ox + cell / 2), int(oy + cell / 2)),
            int(cell * 0.42),
            2
        )

        # مسیرهای پیموده‌شده: سبز برای مسیرهای بررسی‌شده، قرمز برای شاخه‌هایی که به بن‌بست رسیده‌اند.
        trail_fill = {
            "green": (190, 239, 205),
            "red": (255, 199, 205),
        }

        for tile_index, trail_kind in g.trail_colors.items():
            tx = ox + (tile_index % n) * cell
            ty = oy + (tile_index // n) * cell

            inset = max(2, cell // 9)

            trail_rect = pygame.Rect(
                tx + inset,
                ty + inset,
                max(1, cell - 2 * inset),
                max(1, cell - 2 * inset)
            )

            pygame.draw.rect(
                scr,
                trail_fill[trail_kind],
                trail_rect,
                border_radius=max(2, cell // 7)
            )

        draw_walls(
            scr,
            g.cells,
            n,
            ox,
            oy,
            cell,
            max(2, min(4, cell // 8)),
            INK
        )

        spr_door(scr, *cc(g.door), cell, g.has_key, self.t, g.stage)

        if not g.has_key:
            spr_key(scr, *cc(g.key), cell, self.t)

        for i in g.coins:
            spr_coin(scr, *cc(i), cell, self.t, i * 0.7)

        for e in g.enemies:
            x = ox + (e.ax + 0.5) * cell
            y = oy + (e.ay + 0.5) * cell

            (spr_hunter if e.kind == "hunter" else spr_wanderer)(
                scr,
                x,
                y,
                cell,
                self.t
            )

        px = ox + (g.ax + 0.5) * cell
        py = oy + (g.ay + 0.5) * cell

        alpha = 80 if g.inv > 0 and int(self.t * 11) % 2 else 255

        spr_player(
            scr,
            int(px),
            int(py),
            cell,
            g.facing,
            alpha,
            self.t
        )

        if g.has_key:
            spr_key(
                scr,
                px + cell * 0.3,
                py - cell * 0.32,
                cell * 0.55,
                self.t
            )

        if self.store["settings"]["fog"]:
            if self.fog_img is None or self.fog_cell != cell:
                self.fog_img, self.fog_cell = self.fog_sprite(cell), cell

            fr = self.fog_img.get_rect(center=(int(px), int(py)))
            scr.blit(self.fog_img, fr)

            b = board_clip

            for rect in (
                pygame.Rect(b.x, b.y, b.w, max(0, fr.y - b.y)),
                pygame.Rect(b.x, fr.bottom, b.w, max(0, b.bottom - fr.bottom)),
                pygame.Rect(b.x, fr.y, max(0, fr.x - b.x), fr.h),
                pygame.Rect(fr.right, fr.y, max(0, b.right - fr.right), fr.h)
            ):
                if rect.w > 0 and rect.h > 0:
                    pygame.draw.rect(scr, SURFACE, rect)

        scr.set_clip(None)
        pygame.draw.rect(scr, LINE, board_clip, 1)

        # hint / toast
        msg = None

        if g.state == "ready":
            msg = tr("ready")
        elif g.toast_t > 0:
            msg = tr(g.toast_text)

        if msg and not self.ov:
            img = self.f_small.render(shape(msg), True, BG)
            r = img.get_rect(center=(WIN_W // 2, BOARD_Y + BOARD - 28))

            pygame.draw.rect(scr, INK, r.inflate(28, 12), border_radius=6)
            scr.blit(img, r)

        if self.ov:
            self.draw_overlay()

    def draw_overlay(self):
        ov, scr = self.ov, self.screen

        veil = pygame.Surface((BOARD, BOARD), pygame.SRCALPHA)
        veil.fill(BG + (225,))
        scr.blit(veil, (BOARD_X, BOARD_Y))

        card = ov["card"]

        pygame.draw.rect(scr, SURFACE, card, border_radius=8)
        pygame.draw.rect(scr, LINE, card, 1, border_radius=8)

        color = {"win": OK, "lose": DANGER}.get(ov["tone"], INK)

        y = card.y + 44

        self.text(ov["title"], self.f_h1, color, card.centerx, y)

        y += 36

        if ov["text"]:
            self.text(ov["text"], self.f_small, MUTED, card.centerx, y + 8)
            y += 30

        y += 14

        for k, (label, val) in enumerate(ov["lines"]):
            last = k == len(ov["lines"]) - 1
            font = self.f_body

            lx, rx = card.x + 40, card.right - 40

            if LANG == "fa":
                lx, rx = rx, lx

            self.text(
                label,
                font,
                INK if last else MUTED,
                lx,
                y + 16,
                self.start_anchor()
            )

            self.text(
                str(val),
                font,
                INK,
                rx,
                y + 16,
                "l" if LANG == "fa" else "r"
            )

            pygame.draw.line(
                scr,
                LINE,
                (card.x + 40, y + 32),
                (card.right - 40, y + 32)
            )

            y += 34

        self.draw_buttons()

    # ---- main loop
    def run(self):
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.1)

            for e in pygame.event.get():
                self.handle(e)

            self.update(dt)
            self.draw()
            pygame.display.flip()

        pygame.quit()