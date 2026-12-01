
"""تنظیمات و متن‌های بازی هزارتو."""
import math
import os
import pygame

try:
    import arabic_reshaper
    try:
        from bidi import get_display
    except ImportError:
        from bidi.algorithm import get_display
    HAS_BIDI = True
except Exception:
    arabic_reshaper = None
    get_display = None
    HAS_BIDI = False

HERE = os.path.dirname(os.path.abspath(__file__))
SAVE_PATH = os.path.join(HERE, "hezartoo_save.json")

WIN_W, WIN_H = 960, 720
BOARD = 600
BOARD_X, BOARD_Y = (WIN_W - BOARD) // 2, 98
FPS = 60

# wall bits for each cell
UP, RIGHT, DOWN, LEFT = 1, 2, 4, 8
DIRS = (UP, RIGHT, DOWN, LEFT)
DX = {UP: 0, RIGHT: 1, DOWN: 0, LEFT: -1}
DY = {UP: -1, RIGHT: 0, DOWN: 1, LEFT: 0}
OPP = {UP: DOWN, RIGHT: LEFT, DOWN: UP, LEFT: RIGHT}

# ----------------------------------------------------------------- colours
BG = (231, 235, 239)
SURFACE = (245, 247, 249)
INK = (23, 32, 43)
MUTED = (86, 99, 115)
LINE = (198, 207, 216)
ACCENT = (40, 72, 232)
ON_ACCENT = (255, 255, 255)
COIN = (229, 161, 0)
KEY = (14, 143, 156)
OK = (28, 155, 87)
DANGER = (214, 47, 73)
HUNTER = (122, 63, 208)

# ----------------------------------------------------------------- levels
# چهار درجه سختی، هر کدام با پنج مرحله مستقل (در مجموع ۲۰ مرحله)
DIFFICULTIES = [
    dict(name_fa="آسان", name_en="Easy", base_n=8, wand=0, hunt=0, speed=0.78, coins=4, time=150, braid=0.10),
    dict(name_fa="متوسط", name_en="Medium", base_n=12, wand=1, hunt=0, speed=0.62, coins=6, time=165, braid=0.07),
    dict(name_fa="سخت", name_en="Hard", base_n=16, wand=1, hunt=1, speed=0.50, coins=8, time=190, braid=0.04),
    dict(name_fa="خیلی سخت", name_en="Very Hard", base_n=18, wand=2, hunt=1, speed=0.42, coins=10, time=220, braid=0.025),
]

LEVELS = []
for difficulty_index, difficulty in enumerate(DIFFICULTIES):
    for stage_index in range(5):
        LEVELS.append(dict(
            difficulty=difficulty_index,
            stage=stage_index + 1,
            n=min(22, difficulty["base_n"] + stage_index),
            wand=difficulty["wand"] + (stage_index // 2),
            hunt=difficulty["hunt"] + (1 if stage_index >= 3 and difficulty_index >= 2 else 0),
            speed=max(0.28, difficulty["speed"] - stage_index * 0.035),
            coins=difficulty["coins"] + stage_index * 2,
            time=max(75, difficulty["time"] - stage_index * 8),
            braid=max(0.01, difficulty["braid"] - stage_index * 0.008),
        ))

# ----------------------------------------------------------------- strings
STR = {
    "fa": {
        "title": "هزارتو",
        "tagline": "کلید را پیدا کن، از دست دشمن‌ها فرار کن و به در خروج برس.",
        "play": "شروع بازی", "tutorial": "آموزش", "settings": "تنظیمات",
        "records": "رکوردها", "quit": "خروج", "back": "بازگشت",
        "levels_title": "انتخاب درجه سختی", "stages_title": "انتخاب مرحله - {name}", "level": "مرحله {n}",
        "names": ["آسان", "متوسط", "سخت", "خیلی سخت"], "stage_name": "مرحله {n}",
        "size": "اندازه: {n}×{n}", "enemies": "دشمن: {n}", "timelim": "زمان: {t}",
        "locked": "اول مرحله‌ی قبلی را تمام کن.", "best": "بهترین امتیاز: {n}",
        "difficulty_hint": ["برای شروع و آشنایی با بازی", "چالش متعادل‌تر", "هزارتوی پیچیده و دشمن بیشتر", "ویژه‌ی بازیکن‌های حرفه‌ای"],
        "stage_locked": "قفل", "stage_open": "قابل بازی", "difficulty": "درجه سختی",
        "unplayed": "هنوز بازی نشده",
        "h_lives": "جان", "h_coins": "سکه", "h_key": "کلید", "h_time": "زمان", "h_score": "امتیاز",
        "key_no": "پیدا نشده", "key_yes": "داری",
        "ready": "برای شروع حرکت کن. زمان با اولین حرکت شروع می‌شود.",
        "got_key": "کلید را برداشتی. به در خروج برس.",
        "door_locked": "در قفل است. اول کلید را پیدا کن.",
        "pause": "توقف", "pause_text": "زمان و دشمن‌ها ایستاده‌اند.", "resume": "ادامه",
        "restart": "شروع دوباره‌ی مرحله", "menu": "منو", "next": "مرحله بعد",
        "retry": "تلاش دوباره", "again": "بازی دوباره",
        "won": "از در خروج رد شدی", "won_all": "همه‌ی مرحله‌های این درجه را گذراندی",
        "lost_time": "زمانت تمام شد", "lost_hit": "جان‌هایت تمام شد",
        "score_so_far": "امتیاز تا اینجا: {n}",
        "b_level": "تمام کردن مرحله", "b_time": "جایزه‌ی زمان", "b_lives": "جایزه‌ی جان‌ها",
        "b_score": "امتیاز این مرحله", "b_total": "امتیاز کل", "new_rec": "رکورد تازه برای این مرحله",
        "s_sound": "صدا", "s_fog": "حالت مه", "s_speed": "سرعت دشمن‌ها", "s_language": "زبان بازی",
        "on": "روشن", "off": "خاموش", "slow": "آهسته", "normal": "عادی", "fast": "تند",
        "s_reset": "پاک کردن رکوردها", "reset_btn": "پاک کن", "sure": "مطمئنی؟ دوباره بزن", "done": "پاک شد",
        "rec_levels": "بهترین هر مرحله", "rec_runs": "بهترین بازی‌ها",
        "c_level": "مرحله", "c_score": "امتیاز", "c_time": "زمان", "c_upto": "تا مرحله", "c_date": "تاریخ",
        "none": "هنوز چیزی ثبت نشده.",
        "leg": [
            ("player", "شخصیت تو", "با کلیدهای جهت‌دار یا W A S D حرکت کن."),
            ("wall", "دیوار", "از دیوار نمی‌شود رد شد."),
            ("key", "کلید", "بدون کلید، در خروج باز نمی‌شود."),
            ("door", "در خروج", "گوشه‌ی پایین سمت راست است."),
            ("coin", "سکه", "هر سکه ۱۰۰ امتیاز دارد."),
            ("heart", "جان", "برخورد با دشمن یک جان کم می‌کند."),
            ("wand", "دشمن سرگردان", "بی‌هدف توی هزارتو می‌گردد."),
            ("hunter", "دشمن شکارچی", "نزدیکش که بشوی دنبالت می‌کند."),
        ],
        "rules_title": "امتیازها و قانون‌ها",
        "rules": [
            "کلید ۲۵۰ ، سکه ۱۰۰ ، تمام کردن مرحله ۵۰۰ امتیاز دارد.",
            "هر ثانیه‌ی باقی‌مانده ۵ و هر جان باقی‌مانده ۱۰۰ امتیاز می‌دهد.",
            "هر مرحله سه جان و زمان محدود دارد. زمان با اولین حرکت شروع می‌شود.",
        ],
    },
    "en": {
        "title": "Hezartoo",
        "tagline": "Find the key, dodge the enemies and reach the exit door.",
        "play": "Start Game", "tutorial": "Tutorial", "settings": "Settings",
        "records": "Records", "quit": "Quit", "back": "Back",
        "levels_title": "Choose Difficulty", "stages_title": "Choose a Stage - {name}", "level": "Stage {n}",
        "names": ["Easy", "Medium", "Hard", "Very Hard"], "stage_name": "Stage {n}",
        "size": "Size: {n}x{n}", "enemies": "Enemies: {n}", "timelim": "Time: {t}",
        "locked": "Finish the previous stage first.", "best": "Best score: {n}",
        "difficulty_hint": ["Great for learning", "A balanced challenge", "Complex maze and more enemies", "For experienced players"],
        "stage_locked": "Locked", "stage_open": "Ready to play", "difficulty": "Difficulty",
        "unplayed": "Not played yet",
        "h_lives": "LIVES", "h_coins": "COINS", "h_key": "KEY", "h_time": "TIME", "h_score": "SCORE",
        "key_no": "not found", "key_yes": "got it",
        "ready": "Move to start. The clock starts with your first step.",
        "got_key": "You have the key. Head for the exit door.",
        "door_locked": "The door is locked. Find the key first.",
        "pause": "Paused", "pause_text": "The clock and enemies are stopped.", "resume": "Resume",
        "restart": "Restart level", "menu": "Menu", "next": "Next level",
        "retry": "Try again", "again": "Play again",
        "won": "You made it out!", "won_all": "You beat every stage in this difficulty!",
        "lost_time": "Time is up", "lost_hit": "Out of lives",
        "score_so_far": "Score so far: {n}",
        "b_level": "Level complete", "b_time": "Time bonus", "b_lives": "Lives bonus",
        "b_score": "Level score", "b_total": "Total score", "new_rec": "New record for this level",
        "s_sound": "Sound", "s_fog": "Fog mode", "s_speed": "Enemy speed", "s_language": "Game language",
        "on": "On", "off": "Off", "slow": "Slow", "normal": "Normal", "fast": "Fast",
        "s_reset": "Clear records", "reset_btn": "Clear", "sure": "Sure? Press again", "done": "Cleared",
        "rec_levels": "Best per level", "rec_runs": "Best runs",
        "c_level": "Level", "c_score": "Score", "c_time": "Time", "c_upto": "Reached", "c_date": "Date",
        "none": "Nothing recorded yet.",
        "leg": [
            ("player", "You", "Move with the arrow keys or W A S D."),
            ("wall", "Wall", "You cannot pass through walls."),
            ("key", "Key", "The exit door stays shut without it."),
            ("door", "Exit door", "Bottom-right corner of the maze."),
            ("coin", "Coin", "Every coin is worth 100 points."),
            ("heart", "Life", "An enemy hit costs one life."),
            ("wand", "Wanderer", "Roams the maze at random."),
            ("hunter", "Hunter", "Chases you when you get close."),
        ],
        "rules_title": "Scoring and rules",
        "rules": [
            "Key 250, coin 100, finishing a level 500 points.",
            "Each second left gives 5 points and each life left gives 100.",
            "Every level has three lives and a time limit that starts at your first move.",
        ],
    },
}

LANG = "fa"
DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def find_font():
    for name in ("Vazirmatn-Regular.ttf", "Vazirmatn.ttf", "Vazir.ttf", "Vazir-Regular.ttf"):
        p = os.path.join(HERE, name)
        if os.path.exists(p):
            return p
    for name in ("vazirmatn", "vazir", "tahoma", "segoeui", "dejavusans", "arial"):
        p = pygame.font.match_font(name)
        if p:
            return p
    return None


def tr(key, **kw):
    s = STR[LANG][key]
    return s.format(**kw) if kw else s


def shape(s):
    """Prepare text for drawing: Persian digits, letter joining and RTL order."""
    s = str(s)

    # تبدیل اعداد به فارسی فقط در حالت زبان فارسی
    if LANG == "fa":
        s = s.translate(DIGITS)

    # شکل‌دهی هر متنی که دارای حروف فارسی یا عربی باشد،
    # حتی اگر زبان فعلی بازی انگلیسی باشد.
    if HAS_BIDI and any("\u0600" <= ch <= "\u06FF" for ch in s):
        s = get_display(arabic_reshaper.reshape(s))

    return s


def fmt_time(sec, ceil=False):
    sec = int(math.ceil(sec) if ceil else sec)
    sec = max(0, sec)
    return "%02d:%02d" % (sec // 60, sec % 60)
