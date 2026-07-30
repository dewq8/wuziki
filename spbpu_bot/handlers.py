# -*- coding: utf-8 -*-
from aiogram import Router, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from db import add_user, get_user, update_last_data
from parser import fetch_all

router = Router()


class Registration(StatesGroup):
    waiting_for_code = State()


def _chance_bar(position: int, places: int) -> str:
    """Визуальная шкала шанса."""
    if not places or places <= 0:
        return ""
    ratio = position / places
    if ratio <= 0.5:
        return "🟢 Высокий"
    elif ratio <= 0.8:
        return "🟡 Средний"
    elif ratio <= 1.0:
        return "🟠 Низкий"
    else:
        return "🔴 Очень низкий (вне мест)"


def format_results(data: dict[str, list[dict]]) -> str:
    """Форматирует результаты по программам."""
    if not data:
        return "❌ Код не найден. Возможно, списки ещё не опубликованы."

    lines = []
    items = list(data.values())
    if items:
        programs = items[0]
    else:
        return "❌ Нет данных."

    for p in programs:
        name = p["target_name"] or p["program_name"]
        pos = p["position"]
        total = p["total_applicants"]
        score = p.get("score")
        priority = p.get("priority")
        status = p.get("comment_status", "")
        agreement = p.get("agreement", "")
        places = p.get("places")
        consent_pos = p.get("consent_position")
        consent_total = p.get("consent_total")
        status_pos = p.get("status_position")
        status_total = p.get("status_total")
        status_direct_pos = p.get("status_direct_position")
        status_direct_total = p.get("status_direct_total")
        date_info = p.get("date_info", "")

        chance = _chance_bar(pos, places) if places else ""

        lines.append(f"🎓 <b>{name}</b>")
        if chance:
            lines.append(f"   {chance}")
        lines.append(f"   📍 Место: <b>{pos}</b> / {total}")

        if places:
            lines.append(f"   💰 Бюджетных мест: {places}")
        if score:
            lines.append(f"   📊 Баллы: {score}")

        lines.append(f"   🔢 Приоритет: {priority}")
        lines.append(f"   🏷 Статус: {status}")
        lines.append(f"   ✅ Согласие: {agreement}")

        if consent_pos is not None and consent_total:
            lines.append(f"   📋 Позиция среди подавших согласие: <b>{consent_pos}</b> / {consent_total}")
        if status_pos is not None and status_total:
            lines.append(f"   🏅 Позиция среди «К зачислению» (все): <b>{status_pos}</b> / {status_total}")
        if status_direct_pos is not None and status_direct_total:
            lines.append(f"   🏅 Позиция среди «К зачислению» (прямой): <b>{status_direct_pos}</b> / {status_direct_total}")
        if date_info:
            lines.append(f"   ⏱ Обновлено: {date_info}")

        lines.append("")

    return "\n".join(lines)


def build_change_message(program_name: str, old: dict, new: dict) -> str:
    diff = new["position"] - old["position"]
    arrow = "🔻" if diff > 0 else "🔺"
    msg = (
        f"⚠️ <b>Внимание! Изменилась позиция!</b>\n"
        f"🎓 {new.get('target_name', program_name)}\n"
        f"{arrow} <b>{old['position']} → {new['position']}</b>"
    )

    old_score = old.get("score")
    new_score = new.get("score")
    if old_score != new_score:
        msg += f"\n📊 Баллы: {old_score or '—'} → {new_score or '—'}"

    old_consent = old.get("consent_position")
    new_consent = new.get("consent_position")
    if old_consent != new_consent:
        msg += f"\n📋 Согласие: {old_consent or '—'} → {new_consent or '—'} место"

    old_status = old.get("status_position")
    new_status = new.get("status_position")
    if old_status != new_status:
        msg += f"\n🏅 К зачислению: {old_status or '—'} → {new_status or '—'} место"

    return msg


def make_check_keyboard():
    return types.InlineKeyboardMarkup(
        inline_keyboard=[
            [types.InlineKeyboardButton(
                text="🔍 Проверить позиции сейчас",
                callback_data="check_positions"
            )]
        ]
    )


@router.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    user = await get_user(message.from_user.id)
    if user:
        await message.answer(
            f"👋 С возвращением! Ваш код: <code>{user['user_code']}</code>\n"
            "Используйте /status для проверки позиций.",
            reply_markup=make_check_keyboard(),
        )
        return

    await message.answer(
        "👋 Добро пожаловать в бот мониторинга конкурсных списков СПбПУ (Политех)!\n\n"
        "Отслеживаются направления:\n"
        "• Мехатроника и робототехника\n"
        "• Механика и математическое моделирование\n"
        "• Математика и компьютерные науки\n"
        "• Прикладные математика и физика\n"
        "• Программная инженерия\n\n"
        "Введите ваш уникальный код поступающего (6-8 цифр):"
    )
    await state.set_state(Registration.waiting_for_code)


@router.message(Registration.waiting_for_code)
async def process_code(message: types.Message, state: FSMContext):
    code = message.text.strip().replace(" ", "")
    if not code.isdigit() or not (4 <= len(code) <= 12):
        await message.answer("❌ Введите код цифрами (6-8 цифр, обычно).")
        return

    await add_user(message.from_user.id, code)
    await state.clear()

    await message.answer(
        f"✅ Код <code>{code}</code> сохранён!\n"
        "Нажмите кнопку для проверки.",
        reply_markup=make_check_keyboard(),
    )


@router.message(Command("status"))
@router.message(Command("my_status"))
async def cmd_status(message: types.Message):
    user = await get_user(message.from_user.id)
    if not user:
        await message.answer("❌ Вы не зарегистрированы. Отправьте /start")
        return

    msg = await message.answer("⏳ Запрашиваю данные с сайта СПбПУ...")

    try:
        data = await fetch_all(user["user_code"])
    except Exception as e:
        await msg.edit_text(f"⚠️ Ошибка: {e}")
        return

    if not data:
        await msg.edit_text("❌ Ваш код не найден ни на одном направлении.")
        return

    await update_last_data(message.from_user.id, data)
    await msg.edit_text(
        format_results(data),
        parse_mode="HTML",
        reply_markup=make_check_keyboard(),
    )


@router.callback_query(lambda c: c.data == "check_positions")
async def callback_check(callback: types.CallbackQuery):
    await callback.answer()
    user = await get_user(callback.from_user.id)
    if not user:
        await callback.message.edit_text("❌ Вы не зарегистрированы. Отправьте /start")
        return

    await callback.message.edit_text("⏳ Запрашиваю данные с сайта СПбПУ...")

    try:
        data = await fetch_all(user["user_code"])
    except Exception as e:
        await callback.message.edit_text(f"⚠️ Ошибка: {e}")
        return

    if not data:
        await callback.message.edit_text("❌ Код не найден ни на одном направлении.")
        return

    await update_last_data(callback.from_user.id, data)
    await callback.message.edit_text(
        format_results(data),
        parse_mode="HTML",
        reply_markup=make_check_keyboard(),
    )


@router.message(Command("help"))
async def cmd_help(message: types.Message):
    await message.answer(
        "ℹ️ <b>Команды:</b>\n"
        "/start — регистрация\n"
        "/status — проверить позиции\n"
        "/help — справка\n\n"
        "Отслеживаются 5 направлений СПбПУ (Политех):\n"
        "• Мехатроника и робототехника\n"
        "• Механика и математическое моделирование\n"
        "• Математика и компьютерные науки\n"
        "• Прикладные математика и физика\n"
        "• Программная инженерия\n\n"
        "Автоматический мониторинг — каждые 30 мин.",
        parse_mode="HTML",
    )
