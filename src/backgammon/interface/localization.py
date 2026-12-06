"""Small offline English/Persian string catalog and RTL-aware font helpers."""

from __future__ import annotations

import unicodedata
from pathlib import Path

import pygame

from backgammon import __file__ as package_file

_EN = {
    "title": "BACKGAMMON",
    "subtitle": "Offline play  ·  Local agents  ·  No network required",
    "start": "Start a new match",
    "resume": "Resume saved match",
    "mode": "Game mode",
    "human_human": "Human vs Human",
    "human_agent": "Human vs Agent",
    "agent_agent": "Agent vs Agent",
    "match_length": "Match length: {score} points",
    "white_agent": "White agent",
    "black_agent": "Black agent",
    "random": "Random",
    "heuristic": "Heuristic",
    "neural": "Neural",
    "sound_on": "Sound: On",
    "sound_off": "Sound: Off",
    "language": "Language",
    "english": "English",
    "persian": "Persian",
    "move_speed": "Agent move speed",
    "slow": "Slow",
    "normal": "Normal",
    "fast": "Fast",
    "footer": "Esc closes  ·  Space rolls  ·  P pauses",
    "level": "L{level}",
    "offline": "OFFLINE",
    "match_game": "Match to {target}  ·  Game {game}",
    "game_only": "Game {game}",
    "bar_off": "Bar  White {white_bar}  ·  Black {black_bar}     Off  White {white_off}  ·  Black {black_off}",
    "agent_analysis": "Agent analysis: {score} score · {count} options · {ms} ms",
    "history": "Move history",
    "roll": "Roll dice",
    "pause": "Pause",
    "resume_game": "Resume",
    "save": "Save match",
    "main_menu": "Main menu",
    "next_game": "Start next game",
    "match_complete": "Match complete",
    "bear_off": "Bear off",
    "restart_match": "Restart match",
    "paused": "PAUSED",
    "choose_match": "Choose a match to begin.",
    "choose_destination": "Choose a highlighted destination.",
    "checker_no_move": "That checker has no legal move.",
    "selection_cleared": "Checker selection cleared.",
    "selection_changed": "Checker selection changed.",
    "destination_illegal": "That destination is not legal. Select a highlighted point.",
    "agent_turn": "The agent controls this turn.",
    "dice_left": "Use the available dice before rolling again.",
    "new_game_started": "New game started.",
    "match_restarted": "Match restarted.",
    "saved_restored": "Saved match restored.",
    "game_resumed": "Game resumed.",
    "game_paused": "Game paused.",
    "no_legal_move": "No legal move. Turn passed.",
    "agent_no_move": "Agent had no legal move; turn passed.",
    "thinking": "{name} is thinking...",
    "to_move": "{name} to move",
    "wins": "{name} wins",
    "match_wins": "MATCH COMPLETE",
    "select_checker": "{name}, select a checker to move.",
    "selected_die": "Selected die {die}.",
    "roll_history": "{name} rolled {first}-{second}.",
    "opening_roll": "Opening roll: White {white}, Black {black}.",
    "game_opening": "Game {game} opening: {first}-{second}.",
    "agent_missing": "No agent is configured for {name}.",
    "wins_points": "{name} wins for {points} point(s).",
    "played_move": "{name} played {move}.",
    "roll_tag": "OFFLINE  ·  {mode}",
    "saved": "Match saved.",
    "higher_opening": "Higher opening die goes first; play both dice.",
    "score_line": "{white}: {white_score}     {black}: {black_score}",
    "agent_decision": "{name}: {moves} (score {score}, {count} options, {ms} ms)",
}

_FA = {
    "title": "تخته‌نرد",
    "subtitle": "بازی آفلاین  ·  ایجنت‌های محلی  ·  بدون نیاز به اینترنت",
    "start": "شروع مسابقهٔ جدید",
    "resume": "ادامهٔ مسابقهٔ ذخیره‌شده",
    "mode": "حالت بازی",
    "human_human": "انسان در برابر انسان",
    "human_agent": "انسان در برابر ایجنت",
    "agent_agent": "ایجنت در برابر ایجنت",
    "match_length": "امتیاز مسابقه: {score}",
    "white_agent": "ایجنت سفید",
    "black_agent": "ایجنت سیاه",
    "random": "تصادفی",
    "heuristic": "راهبردی",
    "neural": "عصبی",
    "sound_on": "صدا: روشن",
    "sound_off": "صدا: خاموش",
    "language": "زبان",
    "english": "انگلیسی",
    "persian": "فارسی",
    "move_speed": "سرعت حرکت ایجنت",
    "slow": "آهسته",
    "normal": "عادی",
    "fast": "سریع",
    "footer": "Esc خروج  ·  تاس Space  ·  مکث P",
    "level": "L{level}",
    "offline": "آفلاین",
    "match_game": "تا {target} امتیاز  ·  بازی {game}",
    "game_only": "بازی {game}",
    "bar_off": "بار  سفید {white_bar}  ·  سیاه {black_bar}     خارج  سفید {white_off}  ·  سیاه {black_off}",
    "agent_analysis": "تحلیل ایجنت: امتیاز {score} · {count} حالت · {ms} میلی‌ثانیه",
    "history": "تاریخچهٔ حرکت‌ها",
    "roll": "ریختن تاس",
    "pause": "مکث",
    "resume_game": "ادامه",
    "save": "ذخیرهٔ مسابقه",
    "main_menu": "منوی اصلی",
    "next_game": "شروع بازی بعدی",
    "match_complete": "پایان مسابقه",
    "bear_off": "خارج‌کردن",
    "restart_match": "شروع دوبارهٔ مسابقه",
    "paused": "بازی متوقف است",
    "choose_match": "برای شروع، یک مسابقه انتخاب کنید.",
    "choose_destination": "یکی از خانه‌های مشخص‌شده را انتخاب کنید.",
    "checker_no_move": "این مهره حرکت قانونی ندارد.",
    "selection_cleared": "انتخاب مهره لغو شد.",
    "selection_changed": "مهرهٔ انتخاب‌شده عوض شد.",
    "destination_illegal": "این مقصد قانونی نیست؛ یک خانهٔ مشخص‌شده را انتخاب کنید.",
    "agent_turn": "نوبت ایجنت است.",
    "dice_left": "پیش از تاس دوباره، تاس‌های باقی‌مانده را بازی کنید.",
    "new_game_started": "بازی جدید شروع شد.",
    "match_restarted": "مسابقه از نو شروع شد.",
    "saved_restored": "مسابقهٔ ذخیره‌شده بازیابی شد.",
    "game_resumed": "بازی ادامه یافت.",
    "game_paused": "بازی مکث شد.",
    "no_legal_move": "حرکت قانونی نیست؛ نوبت رد شد.",
    "agent_no_move": "ایجنت حرکت قانونی نداشت؛ نوبت رد شد.",
    "thinking": "{name} در حال تصمیم‌گیری است...",
    "to_move": "نوبت {name}",
    "wins": "{name} برنده شد",
    "match_wins": "مسابقه پایان یافت",
    "select_checker": "{name}، مهره‌ای برای حرکت بردارید.",
    "selected_die": "تاس {die} انتخاب شد.",
    "roll_history": "{name} تاس {first}-{second} آورد.",
    "opening_roll": "تاس آغازین: سفید {white}، سیاه {black}.",
    "game_opening": "آغاز بازی {game}: {first}-{second}.",
    "agent_missing": "ایجنت {name} تنظیم نشده است.",
    "wins_points": "{name} با {points} امتیاز برنده شد.",
    "played_move": "{name} حرکت {move} را انجام داد.",
    "roll_tag": "{mode}  ·  {offline}",
    "saved": "مسابقه ذخیره شد.",
    "higher_opening": "تاس آغازین بالاتر شروع می‌کند؛ هر دو تاس را بازی کنید.",
    "score_line": "{white}: {white_score}     {black}: {black_score}",
    "agent_decision": "{name}: {moves} (امتیاز {score}، {count} حالت، {ms} میلی‌ثانیه)",
}

_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
_FONT_CACHE: dict[tuple[int, str], pygame.font.Font] = {}


def tr(key: str, language: str = "en", **values: object) -> str:
    """Translate a catalog key and localize digits for Persian UI text."""
    catalog = _FA if language == "fa" else _EN
    template = catalog.get(key, _EN.get(key, key))
    rendered = template.format(**values) if values else template
    return rendered.translate(_DIGITS) if language == "fa" else rendered


def localize_digits(value: object, language: str = "en") -> str:
    """Convert numeric glyphs without changing move notation or punctuation."""
    rendered = str(value)
    return rendered.translate(_DIGITS) if language == "fa" else rendered


def render_text(
    font: pygame.font.Font,
    text: str,
    antialias: bool,
    color: pygame.Color | tuple[int, int, int],
    language: str,
) -> pygame.Surface:
    """Render Persian RTL text and keep Latin/numeric islands in LTR order."""
    if language != "fa" or not text:
        return font.render(text, antialias, color)

    runs: list[tuple[str, str]] = []
    active_direction: str | None = None
    active_chars: list[str] = []
    previous_direction = "rtl"
    for character in text:
        bidi_class = unicodedata.bidirectional(character)
        if bidi_class in {"R", "AL"}:
            direction = "rtl"
            previous_direction = direction
        elif bidi_class in {"L", "EN", "AN"}:
            direction = "ltr"
            previous_direction = direction
        elif bidi_class == "NSM":
            direction = previous_direction
        else:
            direction = previous_direction
        if active_direction is not None and direction != active_direction:
            runs.append((active_direction, "".join(active_chars)))
            active_chars = []
        active_direction = direction
        active_chars.append(character)
    if active_chars and active_direction is not None:
        runs.append((active_direction, "".join(active_chars)))

    rendered_runs: list[pygame.Surface] = []
    for direction, run in runs:
        font.set_direction(pygame.DIRECTION_RTL if direction == "rtl" else pygame.DIRECTION_LTR)
        font.set_script("Arab" if direction == "rtl" else "Latn")
        rendered_runs.append(font.render(run, antialias, color))
    font.set_direction(pygame.DIRECTION_RTL)
    font.set_script("Arab")

    visual_runs = list(reversed(rendered_runs))
    width = sum(run.get_width() for run in visual_runs)
    height = max(run.get_height() for run in visual_runs)
    result = pygame.Surface((max(1, width), max(1, height)), pygame.SRCALPHA)
    cursor = 0
    for run in visual_runs:
        result.blit(run, (cursor, 0))
        cursor += run.get_width()
    return result


def make_font(size: int, language: str = "en") -> pygame.font.Font:
    """Load the bundled Arabic-script font and enable HarfBuzz RTL shaping."""
    key = (size, language)
    cached = _FONT_CACHE.get(key)
    if cached is not None:
        try:
            cached.get_height()
            return cached
        except pygame.error:
            _FONT_CACHE.pop(key, None)
    if language != "fa":
        font = pygame.font.Font(None, size)
        _FONT_CACHE[key] = font
        return font
    import sys

    root = Path(getattr(sys, "_MEIPASS", Path(package_file).parent.parent.parent))
    font_path = root / "assets" / "fonts" / "NotoSansArabic.ttf"
    font = pygame.font.Font(str(font_path), size)
    font.set_script("Arab")
    font.set_direction(pygame.DIRECTION_RTL)
    _FONT_CACHE[key] = font
    return font


def player_name(name: str, language: str) -> str:
    """Translate standard seat names while preserving custom participant names."""
    if language == "fa":
        names = {
            "White": "سفید",
            "Black": "سیاه",
            "Human": "بازیکن",
            "Agent": "ایجنت",
            "White Agent": "ایجنت سفید",
            "Black Agent": "ایجنت سیاه",
        }
        return names.get(name, name)
    return name
