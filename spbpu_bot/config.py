import os

BOT_TOKEN = "8399140736:AAEz-6gOI5XDX6HaeMiPJrNL3Q0rVezt6LY"

# --- СПбПУ (Политех) ---
SPBPU = {
    "name": "СПбПУ (Политех)",
    "main_page": "https://my.spbstu.ru/home/abit/list-applicants/bachelor_competition_lists",
    "get_abit_list": "https://my.spbstu.ru/home/get-abit-list",
    "get_code_list": "https://my.spbstu.ru/home/get-code-list",
    "get_direction_info": "https://my.spbstu.ru/home/get-direction-info",
    "education_form": "2",            # 2 = Очная
    "condition": "1",                 # 1 = Бюджетная основа
    "education_level": "bachelor_competition_lists",
    "conditions_map": {               # id -> название условия
        "1": "Бюджетная основа",
        "2": "Контракт",
        "3": "Особое право",
        "4": "Отдельная квота",
        "6": "Целевой прием",
    },
}

# --- Целевые программы (name => id) ---
# Заполняется при старте через get-code-list
TARGET_PROGRAMS = {
    "Мехатроника и робототехника": None,
    "Механика и математическое моделирование": None,
    "Математика и компьютерные науки": None,
    "Прикладные математика и физика": None,
    "Программная инженерия": None,
}

# --- Код пользователя ---
USER_CODE = "1156158"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/html, */*",
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
    "Content-Type": "application/json",
    "Origin": "https://my.spbstu.ru",
    "Referer": "https://my.spbstu.ru/home/abit/list-applicants/bachelor_competition_lists",
}

DB_PATH = os.path.join(os.path.dirname(__file__), "bot_data.db")
MONITOR_INTERVAL_MINUTES = 30
