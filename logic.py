"""منطق تولید هزارتو، دشمن‌ها و قوانین بازی."""
import math
import random
from collections import deque
from config import *
# ============================================================ maze logic
def generate(n, braid):
    """Random perfect maze (depth-first), plus a few extra openings so there are loops."""
    cells = [15] * (n * n)
    seen = [False] * (n * n)
    stack = [0]
    seen[0] = True
    while stack:
        i = stack[-1]
        x, y = i % n, i // n
        opts = [d for d in DIRS
                if 0 <= x + DX[d] < n and 0 <= y + DY[d] < n and not seen[(y + DY[d]) * n + x + DX[d]]]
        if not opts:
            stack.pop()
            continue
        d = random.choice(opts)
        j = (y + DY[d]) * n + x + DX[d]
        cells[i] &= ~d
        cells[j] &= ~OPP[d]
        seen[j] = True
        stack.append(j)
    for _ in range(int(n * n * braid)):
        x, y, d = random.randrange(n), random.randrange(n), random.choice(DIRS)
        tx, ty = x + DX[d], y + DY[d]
        if 0 <= tx < n and 0 <= ty < n and cells[y * n + x] & d:
            cells[y * n + x] &= ~d
            cells[ty * n + tx] &= ~OPP[d]
    return cells


def bfs(cells, n, start):
    dist = [-1] * (n * n)
    dist[start] = 0
    q = deque([start])
    while q:
        i = q.popleft()
        x, y = i % n, i // n
        for d in DIRS:
            if cells[i] & d:
                continue
            j = (y + DY[d]) * n + x + DX[d]
            if dist[j] < 0:
                dist[j] = dist[i] + 1
                q.append(j)
    return dist


def path_to(cells, n, start, goal):
    dist = bfs(cells, n, goal)
    i, path = start, [start]
    while i != goal:
        x, y = i % n, i // n
        nxt = None
        for d in DIRS:
            if cells[i] & d:
                continue
            j = (y + DY[d]) * n + x + DX[d]
            if dist[j] == dist[i] - 1:
                nxt = j
                break
        if nxt is None:
            break
        i = nxt
        path.append(i)
    return path


def open_sides(cells, i):
    return sum(1 for d in DIRS if not cells[i] & d)


class Enemy:
    def __init__(self, kind, cell, n, interval):
        self.kind = kind
        self.x, self.y = cell % n, cell // n
        self.ax, self.ay = float(self.x), float(self.y)
        self.interval = interval
        self.acc = random.random() * interval
        self.last = 0


class Game:
    """All rules of one level. It knows nothing about drawing."""

    def __init__(self, idx, base_score, speed_mul):
        self.idx = idx
        self.cfg = cfg = LEVELS[idx]
        self.difficulty = cfg["difficulty"]
        self.stage = cfg["stage"]
        self.n = n = cfg["n"]
        self.cells = generate(n, cfg["braid"])
        self.door = n * n - 1
        d_start = bfs(self.cells, n, 0)
        d_door = bfs(self.cells, n, self.door)
        max_s, max_d = max(d_start), max(d_door)

        # key: far from both the start and the door, preferably in a dead end
        self.key = None
        for ratio, dead_end in ((0.45, True), (0.35, False), (0.2, False), (0.0, False)):
            cand = [i for i in range(1, n * n - 1)
                    if d_start[i] >= max_s * ratio and d_door[i] >= max_d * ratio
                    and (not dead_end or open_sides(self.cells, i) == 1)]
            if cand:
                self.key = random.choice(cand)
                break

        taken = {0, self.door, self.key}
        pool = [i for i in range(n * n) if i not in taken]
        random.shuffle(pool)
        self.coins = set(pool[:cfg["coins"]])
        self.coins_total = len(self.coins)
        far = [i for i in pool if d_start[i] >= max_s * 0.35 and i not in self.coins]
        random.shuffle(far)
        kinds = ["wand"] * cfg["wand"] + ["hunter"] * cfg["hunt"]
        self.enemies = []
        for q, kind in enumerate(kinds):
            cell = far[q] if q < len(far) else pool[q]
            interval = cfg["speed"] * speed_mul * (1.15 if kind == "hunter" else 1.0)
            self.enemies.append(Enemy(kind, cell, n, interval))

        self.px = self.py = 0
        self.ax = self.ay = 0.0
        # مسیری که بازیکن دیده است: سبز تا وقتی که بن‌بست بودن شاخه مشخص شود.
        self.trail_colors = {0: "green"}
        self.branch_path = [0]
        self.facing = RIGHT
        self.has_key = False
        self.coins_got = 0
        self.lives = 3
        self.time = float(cfg["time"])
        self.elapsed = 0.0
        self.score = base_score
        self.base_score = base_score
        self.inv = 0.0
        self.shake = 0.0
        self.state = "ready"        # ready, play, pause, won, lost
        self.prev_state = "ready"
        self.reason = ""
        self.end_t = 0.0
        self.toast_text = ""
        self.toast_t = 0.0
        self.events = []             # sound names for the app to play
        self.result = {}
        self._pd = None
        self._pd_at = -1

    # ---- actions
    def toast(self, key, secs=1.8):
        self.toast_text, self.toast_t = key, secs

    def try_move(self, d):
        if self.state not in ("ready", "play"):
            return
        if self.cells[self.py * self.n + self.px] & d:
            return
        previous_cell = self.py * self.n + self.px
        self.px += DX[d]
        self.py += DY[d]
        current_cell = self.py * self.n + self.px
        self.facing = d
        self._mark_trail(previous_cell, current_cell)
        if self.state == "ready":
            self.state = "play"
        self._enter()

    def _mark_trail(self, previous_cell, current_cell):
        """Paint explored tiles green; recolor a branch red when it ends in a dead end."""
        self.trail_colors.setdefault(current_cell, "green")

        # Leaving a junction starts a fresh branch to evaluate.
        if open_sides(self.cells, previous_cell) >= 3:
            self.branch_path = [previous_cell, current_cell]
        elif current_cell in self.branch_path:
            # The player is backtracking through a branch already explored.
            self.branch_path = self.branch_path[:self.branch_path.index(current_cell) + 1]
        else:
            self.branch_path.append(current_cell)

        # A dead end is a visited tile with only one open side (excluding special tiles).
        if (open_sides(self.cells, current_cell) == 1
                and current_cell not in (0, self.door, self.key)):
            for cell_index in self.branch_path:
                if cell_index not in (0, self.door, self.key):
                    self.trail_colors[cell_index] = "red"

        # Junctions are decision points; begin the next branch from here.
        if open_sides(self.cells, current_cell) >= 3:
            self.branch_path = [current_cell]

    def _enter(self):
        i = self.py * self.n + self.px
        if i in self.coins:
            self.coins.discard(i)
            self.coins_got += 1
            self.score += 100
            self.events.append("coin")
        if i == self.key and not self.has_key:
            self.has_key = True
            self.score += 250
            self.events.append("key")
            self.toast("got_key", 2.6)
        self._hit_check()
        if self.state != "play":
            return
        if i == self.door:
            if self.has_key:
                self._complete()
            elif self.toast_t <= 0:
                self.toast("door_locked")
                self.events.append("locked")

    def _hit_check(self):
        if self.inv > 0 or self.state != "play":
            return
        for e in self.enemies:
            if e.x == self.px and e.y == self.py:
                self.lives -= 1
                self.inv = 2.0
                self.shake = 0.25
                self.events.append("hit")
                if self.lives <= 0:
                    self.state, self.reason = "lost", "hit"
                    self.events.append("lose")
                return

    def _complete(self):
        self.state = "won"
        bonus_time = int(math.ceil(self.time)) * 5
        bonus_lives = self.lives * 100
        self.score += 500 + bonus_time + bonus_lives
        self.result = dict(level=500, time=bonus_time, lives=bonus_lives,
                           level_score=self.score - self.base_score, elapsed=int(self.elapsed))
        self.events.append("win")

    def _step_enemy(self, e):
        n = self.n
        i = e.y * n + e.x
        opts = [d for d in DIRS if not self.cells[i] & d]
        choice = None
        if e.kind == "hunter":
            pi = self.py * n + self.px
            if self._pd_at != pi:
                self._pd, self._pd_at = bfs(self.cells, n, pi), pi
            if 0 <= self._pd[i] <= 10 and random.random() < 0.7:
                best = 10 ** 9
                for d in opts:
                    v = self._pd[(e.y + DY[d]) * n + e.x + DX[d]]
                    if 0 <= v < best:
                        best, choice = v, d
        if choice is None:
            forward = [d for d in opts if d != OPP.get(e.last)]
            choice = random.choice(forward or opts)
        e.x += DX[choice]
        e.y += DY[choice]
        e.last = choice

    def pause(self):
        if self.state in ("ready", "play"):
            self.prev_state, self.state = self.state, "pause"
            return True
        return False

    def resume(self):
        if self.state == "pause":
            self.state = self.prev_state

    def update(self, dt):
        self.toast_t = max(0.0, self.toast_t - dt)
        self.shake = max(0.0, self.shake - dt)
        if self.state == "play":
            self.time -= dt
            self.elapsed += dt
            self.inv = max(0.0, self.inv - dt)
            for e in self.enemies:
                e.acc += dt
                while e.acc >= e.interval and self.state == "play":
                    e.acc -= e.interval
                    self._step_enemy(e)
                    self._hit_check()
            if self.state == "play" and self.time <= 0:
                self.time = 0.0
                self.state, self.reason = "lost", "time"
                self.events.append("lose")
        if self.state in ("won", "lost"):
            self.end_t += dt
        k = 1 - math.exp(-dt * 20)
        self.ax += (self.px - self.ax) * k
        self.ay += (self.py - self.ay) * k
        for e in self.enemies:
            e.ax += (e.x - e.ax) * k
            e.ay += (e.y - e.ay) * k
