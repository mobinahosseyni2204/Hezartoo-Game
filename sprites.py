"""توابع رسم شخصیت‌ها و اشیای بازی."""
import math
from array import array
import pygame
from config import *
# ============================================================ drawing helpers
def draw_walls(surf, cells, n, ox, oy, cell, lw, color):
    segs = []
    for y in range(n):
        for x in range(n):
            b = cells[y * n + x]
            x0, y0 = ox + x * cell, oy + y * cell
            if b & UP:
                segs.append(((x0, y0), (x0 + cell, y0)))
            if b & LEFT:
                segs.append(((x0, y0), (x0, y0 + cell)))
            if y == n - 1 and b & DOWN:
                segs.append(((x0, y0 + cell), (x0 + cell, y0 + cell)))
            if x == n - 1 and b & RIGHT:
                segs.append(((x0 + cell, y0), (x0 + cell, y0 + cell)))
    for a, b in segs:
        pygame.draw.line(surf, color, a, b, lw)
        pygame.draw.circle(surf, color, a, lw // 2)
        pygame.draw.circle(surf, color, b, lw // 2)


def spr_player(surf, cx, cy, s, facing, alpha=255, t=0.0):
    """A small animated adventurer in a blue outfit (not a simple blue dot)."""
    size = max(18, int(s))
    tmp = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size / 2
    # Slight walking animation for arms and legs.
    walk = math.sin(t * 12) * size * 0.055
    dx, dy = DX.get(facing, 0), DY.get(facing, 0)
    skin = (242, 190, 145)
    hair = (67, 43, 30)
    shirt = (40, 92, 225)
    shirt_dark = (25, 58, 155)
    pants = (42, 53, 78)
    shoes = (38, 35, 34)
    # legs and shoes
    leg_y = c + size * 0.12
    pygame.draw.line(tmp, pants, (int(c - size * .09), int(leg_y)),
                     (int(c - size * .12 + walk), int(c + size * .27)), max(2, int(size * .09)))
    pygame.draw.line(tmp, pants, (int(c + size * .09), int(leg_y)),
                     (int(c + size * .12 - walk), int(c + size * .27)), max(2, int(size * .09)))
    pygame.draw.ellipse(tmp, shoes, (int(c - size * .22 + walk), int(c + size * .20), max(4, int(size * .19)), max(3, int(size * .10))))
    pygame.draw.ellipse(tmp, shoes, (int(c + size * .03 - walk), int(c + size * .20), max(4, int(size * .19)), max(3, int(size * .10))))
    # arms behind the torso
    pygame.draw.line(tmp, skin, (int(c - size * .15), int(c - size * .04)),
                     (int(c - size * .25 - walk), int(c + size * .10)), max(2, int(size * .07)))
    pygame.draw.line(tmp, skin, (int(c + size * .15), int(c - size * .04)),
                     (int(c + size * .25 + walk), int(c + size * .10)), max(2, int(size * .07)))
    # blue jacket / torso
    body = pygame.Rect(int(c - size * .17), int(c - size * .10), max(7, int(size * .34)), max(8, int(size * .31)))
    pygame.draw.rect(tmp, shirt, body, border_radius=max(2, int(size * .07)))
    pygame.draw.line(tmp, shirt_dark, (int(c), body.y + 2), (int(c), body.bottom - 2), max(1, int(size * .025)))
    # head, hair and face
    head_r = max(3, int(size * .145))
    head_c = (int(c - dx * size * .015), int(c - size * .23 - dy * size * .015))
    pygame.draw.circle(tmp, skin, head_c, head_r)
    pygame.draw.arc(tmp, hair, (head_c[0] - head_r, head_c[1] - head_r, head_r * 2, head_r * 2),
                    math.pi, math.tau, max(2, int(size * .07)))
    # Eyes face the movement direction when moving horizontally/vertically.
    eye_y = head_c[1] - int(size * .015)
    if facing in (LEFT, RIGHT):
        eye_x = head_c[0] + int(dx * head_r * .38)
        pygame.draw.circle(tmp, (35, 35, 35), (eye_x, eye_y), max(1, int(size * .025)))
    else:
        pygame.draw.circle(tmp, (35, 35, 35), (head_c[0] - int(size * .045), eye_y), max(1, int(size * .022)))
        pygame.draw.circle(tmp, (35, 35, 35), (head_c[0] + int(size * .045), eye_y), max(1, int(size * .022)))
    # small backpack gives the character a little adventurer look
    pygame.draw.rect(tmp, (225, 151, 52), (int(c + size * .13), int(c - size * .08), max(2, int(size * .07)), max(5, int(size * .18))), border_radius=2)
    tmp.set_alpha(alpha)
    surf.blit(tmp, (int(cx - size / 2), int(cy - size / 2)))


def spr_wanderer(surf, cx, cy, s, t):
    pts = []
    for i in range(16):
        a = t * 1.2 + i * math.pi / 8
        r = s * (0.4 if i % 2 == 0 else 0.27)
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    pygame.draw.polygon(surf, DANGER, pts)
    for sign in (-1, 1):
        pygame.draw.circle(surf, SURFACE, (int(cx + sign * s * 0.08), int(cy - s * 0.02)), max(2, int(s * 0.065)))
        pygame.draw.circle(surf, INK, (int(cx + sign * s * 0.08), int(cy)), max(1, int(s * 0.03)))


def spr_hunter(surf, cx, cy, s, t):
    r = s * 0.4 + math.sin(t * 8) * s * 0.015
    pts = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
    pygame.draw.polygon(surf, HUNTER, pts)
    pygame.draw.polygon(surf, SURFACE, pts, max(2, int(s * 0.05)))
    for sign in (-1, 1):
        pygame.draw.circle(surf, SURFACE, (int(cx + sign * s * 0.1), int(cy - s * 0.02)), max(2, int(s * 0.06)))
        pygame.draw.line(surf, SURFACE, (cx + sign * s * 0.18, cy - s * 0.13),
                         (cx + sign * s * 0.04, cy - s * 0.08), max(2, int(s * 0.045)))


def rot(p, ang, cx, cy):
    c, s = math.cos(ang), math.sin(ang)
    return (cx + p[0] * c - p[1] * s, cy + p[0] * s + p[1] * c)


def spr_key(surf, cx, cy, s, t):
    cy += math.sin(t * 4) * s * 0.03
    ang, w = -0.6, max(2, int(s * 0.075))

    def P(x, y):
        return rot((x * s, y * s), ang, cx, cy)
    pygame.draw.circle(surf, KEY, P(-0.2, 0), int(s * 0.12), w)
    pygame.draw.line(surf, KEY, P(-0.08, 0), P(0.3, 0), w)
    pygame.draw.line(surf, KEY, P(0.18, 0), P(0.18, 0.12), w)
    pygame.draw.line(surf, KEY, P(0.3, 0), P(0.3, 0.1), w)


def spr_door(surf, cx, cy, s, is_open, t, stage=1):
    """Exit door evolves visually across the five stages of each difficulty."""
    stage = max(1, min(5, int(stage)))
    w, h = max(10, int(s * 0.72)), max(12, int(s * 0.88))
    rect = pygame.Rect(0, 0, w, h)
    rect.center = (int(cx), int(cy))
    styles = {
        1: ((116, 72, 42), (196, 143, 77), (239, 191, 88)),
        2: ((67, 79, 96), (164, 177, 193), (229, 177, 70)),
        3: ((39, 77, 135), (80, 164, 220), (132, 222, 255)),
        4: ((116, 77, 20), (231, 184, 63), (255, 226, 120)),
        5: ((54, 35, 113), (145, 94, 240), (106, 229, 255)),
    }
    base, trim, glow = styles[stage]
    if is_open:
        pulse = 100 + int(55 * math.sin(t * 6))
        halo = pygame.Surface((w + 18, h + 18), pygame.SRCALPHA)
        pygame.draw.ellipse(halo, glow + (min(130, pulse),), halo.get_rect())
        surf.blit(halo, halo.get_rect(center=rect.center))
    # frame and door slab
    frame = rect.inflate(max(3, int(s * .12)), max(3, int(s * .08)))
    pygame.draw.rect(surf, trim, frame, border_radius=max(2, int(s * .08)))
    pygame.draw.rect(surf, base if not is_open else (24, 35, 52), rect, border_radius=max(2, int(s * .07)))
    pygame.draw.rect(surf, trim, rect, max(1, int(s * .045)), border_radius=max(2, int(s * .07)))
    # decorative upgrade at every stage
    if stage >= 2:
        pygame.draw.line(surf, trim, (rect.left + 3, rect.top + 4), (rect.left + 3, rect.bottom - 4), max(1, int(s * .035)))
        pygame.draw.line(surf, trim, (rect.right - 3, rect.top + 4), (rect.right - 3, rect.bottom - 4), max(1, int(s * .035)))
    if stage >= 3:
        pygame.draw.circle(surf, glow, (rect.centerx, rect.centery - int(h * .12)), max(2, int(s * .09)), max(1, int(s * .025)))
        pygame.draw.line(surf, trim, (rect.centerx, rect.top + 4), (rect.centerx, rect.bottom - 4), max(1, int(s * .025)))
    if stage >= 4:
        for sign in (-1, 1):
            pygame.draw.circle(surf, glow, (rect.centerx + sign * int(w * .27), rect.centery + int(h * .22)), max(1, int(s * .035)))
        pygame.draw.polygon(surf, glow, [(rect.centerx, rect.top + 3), (rect.centerx + int(w * .12), rect.top + int(h * .20)), (rect.centerx, rect.top + int(h * .32)), (rect.centerx - int(w * .12), rect.top + int(h * .20))])
    if stage >= 5:
        for i in range(3):
            yy = rect.top + int(h * (.28 + i * .22))
            pygame.draw.arc(surf, glow, (rect.left + 3, yy - 2, max(4, w - 6), max(4, int(h * .16))), 0.2, 2.8, max(1, int(s * .025)))
        if is_open:
            for i in range(5):
                px = rect.left + 3 + ((i * 7 + int(t * 13)) % max(1, w - 6))
                py = rect.top + 3 + ((i * 11 + int(t * 17)) % max(1, h - 6))
                pygame.draw.circle(surf, glow, (px, py), max(1, int(s * .025)))
    # handle / lock
    if not is_open:
        hx, hy = rect.right - max(3, int(w * .22)), rect.centery
        pygame.draw.circle(surf, glow, (hx, hy), max(2, int(s * .045)))


def spr_coin(surf, cx, cy, s, t, phase=0.0):
    r = s * 0.2
    sx = max(0.22, abs(math.cos(t * 3 + phase)))
    rect = pygame.Rect(0, 0, max(3, int(r * 2 * sx)), int(r * 2))
    rect.center = (int(cx), int(cy))
    pygame.draw.ellipse(surf, COIN, rect)
    pygame.draw.ellipse(surf, (150, 105, 0), rect, max(1, int(s * 0.04)))
    inner = rect.inflate(-rect.w * 0.45, -rect.h * 0.45)
    if inner.w > 1 and inner.h > 1:
        pygame.draw.ellipse(surf, SURFACE, inner, 1)


def spr_heart(surf, cx, cy, s, filled=True):
    col = DANGER if filled else LINE
    w = 0 if filled else 2
    r = int(s * 0.2)
    pygame.draw.circle(surf, col, (int(cx - r), int(cy - r * 0.5)), r, w)
    pygame.draw.circle(surf, col, (int(cx + r), int(cy - r * 0.5)), r, w)
    pygame.draw.polygon(surf, col, [(cx - r * 1.88, cy - r * 0.1), (cx + r * 1.88, cy - r * 0.1), (cx, cy + r * 1.9)], w)


def spr_wall(surf, cx, cy, s):
    w = max(3, int(s * 0.1))
    pygame.draw.line(surf, INK, (cx - s * 0.36, cy - s * 0.2), (cx + s * 0.36, cy - s * 0.2), w)
    pygame.draw.line(surf, INK, (cx - s * 0.36, cy + s * 0.2), (cx + s * 0.36, cy + s * 0.2), w)
    pygame.draw.line(surf, INK, (cx + s * 0.1, cy - s * 0.2), (cx + s * 0.1, cy + s * 0.2), w)


def make_sound(seq):
    """seq: list of (frequency, seconds, wave) -> pygame Sound, or None if no mixer."""
    if not pygame.mixer.get_init():
        return None
    rate = pygame.mixer.get_init()[0]
    buf = array("h")
    for freq, dur, wave in seq:
        count = int(rate * dur)
        for i in range(count):
            v = math.sin(2 * math.pi * freq * i / rate)
            if wave == "square":
                v = 1.0 if v >= 0 else -1.0
            elif wave == "saw":
                v = 2 * ((freq * i / rate) % 1.0) - 1
            buf.append(int(32767 * 0.18 * (1 - i / count) * v))
    try:
        return pygame.mixer.Sound(buffer=buf.tobytes())
    except Exception:
        return None
