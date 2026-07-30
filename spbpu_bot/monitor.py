import logging

from aiogram import Bot

from db import get_all_users, get_last_data, update_last_data
from parser import fetch_all
from handlers import build_change_message

logger = logging.getLogger(__name__)


def _program_key(item: dict) -> str:
    return f"{item.get('target_name', '')}||{item.get('program_name', '')}"


async def monitor_users(bot: Bot):
    logger.info("Запуск мониторинга...")
    users = await get_all_users()

    for user in users:
        telegram_id = user["telegram_id"]
        user_code = user["user_code"]

        try:
            new_data = await fetch_all(user_code)
        except Exception as e:
            logger.error("Ошибка парсинга для %s: %s", telegram_id, e)
            continue

        if not new_data:
            continue

        old_data = await get_last_data(telegram_id)

        new_flat: dict[str, dict] = {}
        for uni, items in new_data.items():
            for item in items:
                new_flat[_program_key(item)] = item

        old_flat: dict[str, dict] = {}
        for uni, items in old_data.items():
            for item in items:
                old_flat[_program_key(item)] = item

        changes_detected = False
        for key, item in new_flat.items():
            old = old_flat.get(key)
            if old and (
                old["position"] != item["position"]
                or old.get("score") != item.get("score")
                or old.get("consent_position") != item.get("consent_position")
                or old.get("status_position") != item.get("status_position")
            ):
                changes_detected = True
                try:
                    await bot.send_message(
                        telegram_id,
                        build_change_message(item.get("program_name", ""), old, item),
                        parse_mode="HTML",
                    )
                except Exception as e:
                    logger.error("Ошибка уведомления %s: %s", telegram_id, e)

        if changes_detected or not old_data:
            await update_last_data(telegram_id, new_data)

    logger.info("Мониторинг завершён.")
