# -*- coding: utf-8 -*-
import logging
from typing import Optional

import aiohttp
from bs4 import BeautifulSoup

from config import SPBPU, HEADERS, TARGET_PROGRAMS

logger = logging.getLogger(__name__)


class ProgramInfo:
    def __init__(self, program_id: str, title: str, target_name: str):
        self.program_id = program_id
        self.title = title
        self.target_name = target_name


class ProgramResult:
    def __init__(
        self,
        program_id: str,
        program_name: str,
        target_name: str,
        position: int,
        total_applicants: int,
        score: Optional[int] = None,
        sum_vs: Optional[int] = None,
        priority: Optional[int] = None,
        comment_status: str = "",
        agreement: str = "",
        places: Optional[int] = None,
        total_applications: Optional[int] = None,
        count_agreement: Optional[int] = None,
        date_info: str = "",
        consent_position: Optional[int] = None,
        consent_total: int = 0,
        status_position: Optional[int] = None,
        status_total: int = 0,
        status_direct_position: Optional[int] = None,
        status_direct_total: int = 0,
    ):
        self.program_id = program_id
        self.program_name = program_name
        self.target_name = target_name
        self.position = position
        self.total_applicants = total_applicants
        self.score = score
        self.sum_vs = sum_vs
        self.priority = priority
        self.comment_status = comment_status
        self.agreement = agreement
        self.places = places
        self.total_applications = total_applications
        self.count_agreement = count_agreement
        self.date_info = date_info
        self.consent_position = consent_position
        self.consent_total = consent_total
        self.status_position = status_position
        self.status_total = status_total
        self.status_direct_position = status_direct_position
        self.status_direct_total = status_direct_total

    def to_dict(self) -> dict:
        return {
            "program_id": self.program_id,
            "program_name": self.program_name,
            "target_name": self.target_name,
            "position": self.position,
            "total_applicants": self.total_applicants,
            "score": self.score,
            "sum_vs": self.sum_vs,
            "priority": self.priority,
            "comment_status": self.comment_status,
            "agreement": self.agreement,
            "places": self.places,
            "total_applications": self.total_applications,
            "count_agreement": self.count_agreement,
            "date_info": self.date_info,
            "consent_position": self.consent_position,
            "consent_total": self.consent_total,
            "status_position": self.status_position,
            "status_total": self.status_total,
            "status_direct_position": self.status_direct_position,
            "status_direct_total": self.status_direct_total,
        }

    @staticmethod
    def from_dict(data: dict) -> "ProgramResult":
        return ProgramResult(**data)


def _clean_html(s: str) -> str:
    if not s:
        return ""
    soup = BeautifulSoup(s, "html.parser")
    return soup.get_text(" ", strip=True)


def _parse_agreement(val: str) -> str:
    val = _clean_html(val).lower()
    if "получ" in val:
        return "Получено"
    if "нет" in val:
        return "Нет"
    if val in ("да", "yes"):
        return "Получено"
    return val or "Нет"


def _parse_comment(val: str) -> str:
    return _clean_html(val)


async def load_programs() -> dict[str, ProgramInfo]:
    """Загружает список направлений и сопоставляет с TARGET_PROGRAMS."""
    result = {}
    target_names = {k.lower(): k for k in TARGET_PROGRAMS}

    async with aiohttp.ClientSession(headers=HEADERS) as session:
        for cond_id in ("1", "2", "3", "4", "6"):
            try:
                async with session.post(
                    SPBPU["get_code_list"],
                    json={
                        "id_1": SPBPU["education_form"],
                        "id_2": cond_id,
                        "education_level": SPBPU["education_level"],
                    },
                    timeout=aiohttp.ClientTimeout(total=30),
                ) as resp:
                    if resp.status != 200:
                        continue
                    data = await resp.json()
                    for item in data.get("code_list", []):
                        title = item["title"]
                        title_lower = title.lower()
                        for key_lower, key_orig in target_names.items():
                            if key_lower in title_lower:
                                pid = str(item["id"])
                                if key_orig not in result:
                                    result[key_orig] = ProgramInfo(pid, title, key_orig)
            except Exception as e:
                logger.warning("Ошибка при условии %s: %s", cond_id, e)

    return result


async def fetch_program(
    session: aiohttp.ClientSession,
    program: ProgramInfo,
    user_code: str,
) -> Optional[ProgramResult]:
    """Получает данные по одному направлению."""
    params = {
        "filter_1": SPBPU["education_form"],
        "filter_2": SPBPU["condition"],
        "filter_3": program.program_id,
        "education_level": SPBPU["education_level"],
    }

    try:
        async with session.get(
            SPBPU["get_abit_list"],
            params=params,
            timeout=aiohttp.ClientTimeout(total=30),
        ) as resp:
            if resp.status != 200:
                logger.warning("HTTP %d для program_id=%s", resp.status, program.program_id)
                return None
            data = await resp.json()
    except Exception as e:
        logger.error("Ошибка загрузки program_id=%s: %s", program.program_id, e)
        return None

    results = data.get("results", [])
    if not results:
        return None

    # Ищем пользователя и считаем статистику
    user_entry = None
    user_position = 0
    all_with_consent = []
    all_with_status = []
    all_with_status_direct = []

    for idx, entry in enumerate(results):
        code = str(entry.get("code", "")).strip()
        agreement_raw = str(entry.get("agreement", "") or "")
        comment_raw = str(entry.get("comment_status", "") or "")
        agreement_clean = _parse_agreement(agreement_raw)
        comment_clean = _parse_comment(comment_raw)
        entry_num = int(entry.get("num", 0) or idx + 1)

        if not entry_num:
            entry_num = idx + 1

        if code == user_code:
            user_entry = entry
            user_position = entry_num

        has_consent = "получ" in agreement_raw.lower()
        has_status = "к зачислению" in comment_raw.lower()
        has_status_direct = "к зачислению" in comment_raw.lower() and "по другому" not in comment_raw.lower()

        if has_consent:
            all_with_consent.append(entry_num)
        if has_status:
            all_with_status.append(entry_num)
        if has_status_direct:
            all_with_status_direct.append(entry_num)

    if user_entry is None:
        return None

    # Позиция среди согласий
    consent_position = None
    consent_total = len(all_with_consent)
    if consent_total:
        sorted_consent = sorted(all_with_consent)
        for i, pos in enumerate(sorted_consent, 1):
            if pos <= user_position:
                consent_position = i

    # Позиция среди К зачислению (все, включая "по другому приоритету")
    status_position = None
    status_total = len(all_with_status)
    if status_total:
        sorted_status = sorted(all_with_status)
        for i, pos in enumerate(sorted_status, 1):
            if pos <= user_position:
                status_position = i

    # Позиция среди К зачислению (только прямые, не по другому приоритету)
    status_direct_position = None
    status_direct_total = len(all_with_status_direct)
    if status_direct_total:
        sorted_direct = sorted(all_with_status_direct)
        for i, pos in enumerate(sorted_direct, 1):
            if pos <= user_position:
                status_direct_position = i

    # Инфо о направлении
    places = None
    total_apps = None
    count_agreement = None
    date_info = ""
    try:
        async with session.post(
            SPBPU["get_direction_info"],
            json={
                "id_3": program.program_id,
                "education_level": SPBPU["education_level"],
                "condition": SPBPU["condition"],
            },
            timeout=aiohttp.ClientTimeout(total=15),
        ) as resp:
            if resp.status == 200:
                info = await resp.json()
                if info and len(info) > 0:
                    places = _int_or_none(info[0].get("places"))
                    total_apps = _int_or_none(info[0].get("applications"))
                    count_agreement = _int_or_none(info[0].get("count_agreement"))
                    date_info = info[0].get("date_info", "")
    except Exception as e:
        logger.warning("Ошибка get-direction-info: %s", e)

    score = _int_or_none(user_entry.get("sum"))
    sum_vs = _int_or_none(user_entry.get("sum_vs"))
    priority = _int_or_none(user_entry.get("priority"))
    agreement_clean = _parse_agreement(str(user_entry.get("agreement", "") or ""))
    comment_clean = _parse_comment(str(user_entry.get("comment_status", "") or ""))

    return ProgramResult(
        program_id=program.program_id,
        program_name=program.title,
        target_name=program.target_name,
        position=user_position,
        total_applicants=len(results),
        score=score,
        sum_vs=sum_vs,
        priority=priority,
        comment_status=comment_clean,
        agreement=agreement_clean,
        places=places,
        total_applications=total_apps,
        count_agreement=count_agreement,
        date_info=date_info,
        consent_position=consent_position,
        consent_total=consent_total,
        status_position=status_position,
        status_total=status_total,
        status_direct_position=status_direct_position,
        status_direct_total=status_direct_total,
    )


async def fetch_all(user_code: str) -> dict[str, list[dict]]:
    programs = await load_programs()
    if not programs:
        logger.error("Не удалось загрузить список направлений")
        return {}

    found = {}
    async with aiohttp.ClientSession(headers=HEADERS) as session:
        for target_name, prog in programs.items():
            result = await fetch_program(session, prog, user_code)
            if result:
                found[target_name] = result.to_dict()

    return {"СПбПУ (Политех)": list(found.values())}


def _int_or_none(val) -> Optional[int]:
    if val is None:
        return None
    try:
        return int(val)
    except (ValueError, TypeError):
        return None
