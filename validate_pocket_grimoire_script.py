#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Валидатор сценария «Пока смерть не разлучит нас» для Pocket Grimoire.

Проверяет:
  * JSON валиден;
  * присутствует объект _meta;
  * всего ровно 25 ролей (без учёта _meta);
  * нет роли «Патриарх» / "patriarh";
  * нет роли «Свадебный аферист» / "svadebnyy_aferist";
  * есть роль «Фальшивый родственник» / "falshivyy_rodstvennik";
  * все id уникальны;
  * у каждой роли есть id, name, team, ability, image;
  * команды распределены как 13 townsfolk, 4 outsider, 4 minion, 4 demon;
  * все встроенные (embedded) image начинаются с "data:image/svg+xml";
  * все SVG имеют viewBox="0 0 100 100".

Использование:
    python3 validate_pocket_grimoire_script.py
    python3 validate_pocket_grimoire_script.py путь/к/script.json
"""

import json
import os
import sys
from urllib.parse import unquote

DEFAULT_FILE = "poka_smert_ne_razluchit_nas_pocket_grimoire_with_icons.json"

REQUIRED_FIELDS = ("id", "name", "team", "ability", "image")
EXPECTED_TEAMS = {"townsfolk": 13, "outsider": 4, "minion": 4, "demon": 4}
EXPECTED_TOTAL = 25
EXPECTED_VIEWBOX = 'viewBox="0 0 100 100"'

FORBIDDEN_IDS = ("patriarh", "svadebnyy_aferist")
FORBIDDEN_NAMES = ("Патриарх", "Свадебный аферист")
REQUIRED_ID = "falshivyy_rodstvennik"
REQUIRED_NAME = "Фальшивый родственник"


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), DEFAULT_FILE
    )

    # JSON валиден
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"ОШИБКА: невалидный JSON ({path}): {e}")
        return 1

    if not isinstance(data, list):
        print("ОШИБКА: корень JSON должен быть массивом.")
        return 1

    errors = []

    # _meta
    if not any(isinstance(x, dict) and x.get("id") == "_meta" for x in data):
        errors.append("отсутствует объект _meta.")

    roles = [x for x in data if isinstance(x, dict) and x.get("id") != "_meta"]

    # всего 25 ролей
    if len(roles) != EXPECTED_TOTAL:
        errors.append(f"ролей {len(roles)}, ожидается {EXPECTED_TOTAL}.")

    ids = [r.get("id") for r in roles]
    names = [r.get("name") for r in roles]

    # запрещённые роли
    for bad_id in FORBIDDEN_IDS:
        if bad_id in ids:
            errors.append(f'найден запрещённый id "{bad_id}".')
    for bad_name in FORBIDDEN_NAMES:
        if bad_name in names:
            errors.append(f'найдена запрещённая роль «{bad_name}».')

    # обязательная роль
    if REQUIRED_ID not in ids:
        errors.append(f'отсутствует id "{REQUIRED_ID}".')
    if REQUIRED_NAME not in names:
        errors.append(f'отсутствует роль «{REQUIRED_NAME}».')

    # обязательные поля
    for r in roles:
        rid = r.get("id", "<без id>")
        for field in REQUIRED_FIELDS:
            value = r.get(field)
            if value is None or (isinstance(value, str) and value.strip() == ""):
                errors.append(f'роль "{rid}": отсутствует или пусто поле "{field}".')

    # уникальность id
    seen, dup = set(), set()
    for rid in ids:
        if rid in seen:
            dup.add(rid)
        seen.add(rid)
    if dup:
        errors.append(f"повторяющиеся id: {sorted(dup)}.")

    # распределение команд
    counts = {}
    for r in roles:
        counts[r.get("team")] = counts.get(r.get("team"), 0) + 1
    if counts != EXPECTED_TEAMS:
        errors.append(f"распределение команд {counts}, ожидается {EXPECTED_TEAMS}.")

    # embedded image начинается с data:image/svg+xml
    embedded = [r for r in roles if isinstance(r.get("image"), str)
                and r["image"].startswith("data:")]
    bad_prefix = [r.get("id") for r in embedded
                  if not r["image"].startswith("data:image/svg+xml")]
    if bad_prefix:
        errors.append(f"data-URI не начинается с data:image/svg+xml: {bad_prefix}.")

    # viewBox="0 0 100 100" во всех SVG (встроенных и/или внешних файлах)
    here = os.path.dirname(os.path.abspath(path))
    for r in roles:
        rid = r.get("id", "<без id>")
        img = r.get("image", "")
        svg = None
        if isinstance(img, str) and img.startswith("data:image/svg+xml"):
            # часть после первой запятой — URL-encoded SVG
            svg = unquote(img.split(",", 1)[1]) if "," in img else ""
        else:
            # внешний путь/URL — пробуем найти локальный файл icons/<id>.svg
            local = os.path.join(here, "icons", rid + ".svg")
            if os.path.exists(local):
                with open(local, "r", encoding="utf-8") as f:
                    svg = f.read()
        if svg is None:
            errors.append(f'роль "{rid}": не удалось получить SVG для проверки viewBox.')
        elif EXPECTED_VIEWBOX not in svg:
            errors.append(f'роль "{rid}": нет {EXPECTED_VIEWBOX} в SVG.')

    if errors:
        print(f"ВАЛИДАЦИЯ НЕ ПРОЙДЕНА ({path}):")
        for e in errors:
            print("  -", e)
        return 1

    print(f"OK: {path}")
    print(f"  ролей: {len(roles)} (+ _meta)")
    print(f"  команды: {counts}")
    print(f"  embedded data-URI иконок: {len(embedded)}")
    print(f"  «Фальшивый родственник» присутствует, «Свадебный аферист»/«Патриарх» отсутствуют")
    print(f"  все SVG имеют {EXPECTED_VIEWBOX}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
