#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверка JSON-шаблонов математических задач перед отправкой в репозиторий.

Запуск из корня репозитория (нужен только Python 3.8+, без библиотек):
    python tools/check_templates.py

Проверяет:
  • templates/index.json — ссылки на существующие файлы и количество шаблонов;
  • каждый templates/*.json — валидный JSON-массив, кодировка UTF-8 без BOM;
  • обязательные поля, уникальность имён, категории, классы, сложности;
  • простые шаблоны: имена переменных, подстановку в текст вопроса, синтаксис формулы ответа;
  • файлы, не указанные в index.json (предупреждение — программа их не скачает).
"""
import ast
import json
import keyword
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL_DIR = os.path.join(ROOT, "templates")

ALLOWED_CATEGORIES = [
    "Арифметика", "Дроби", "Проценты", "Уравнения", "Геометрия", "Движение",
    "Работа", "Вероятность", "Логика", "Тригонометрия", "Логарифмы",
    "Производная", "Прочее",
]
ALLOWED_GRADES = ["Все", "5", "6", "7", "8", "9", "10", "11"]
ALLOWED_DIFFS = ["Easy", "Medium", "Hard"]
RESERVED_NAMES = {
    "round", "abs", "min", "max", "sum", "int", "float", "str", "bool", "len",
    "pow", "floor", "ceil", "sqrt", "gcd", "comb", "pi", "math", "sin", "cos",
    "tan", "log", "log10", "exp", "Fraction", "Decimal",
}

errors = []
warnings = []


def err(msg):
    errors.append(msg)


def warn(msg):
    warnings.append(msg)


def read_json(path, label):
    raw = open(path, "rb").read()
    if raw.startswith(b"\xef\xbb\xbf"):
        err(f"{label}: файл сохранён с BOM — пересохраните в UTF-8 без BOM")
        raw = raw[3:]
    try:
        return json.loads(raw.decode("utf-8"))
    except UnicodeDecodeError as e:
        err(f"{label}: файл не в кодировке UTF-8 ({e})")
    except json.JSONDecodeError as e:
        err(f"{label}: ошибка JSON — {e.msg} (строка {e.lineno}, столбец {e.colno})")
    return None


def check_simple_item(item, where, fn):
    vars_list = item.get("vars")
    if not isinstance(vars_list, list) or not vars_list:
        err(f"{where}: поле vars должно быть непустым массивом имён переменных")
        return
    valid_vars = True
    for v in vars_list:
        if not isinstance(v, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", v):
            err(f"{where}: некорректное имя переменной {v!r} (латиница/цифры/_, с буквы или _)")
            valid_vars = False
        elif keyword.iskeyword(v):
            err(f"{where}: имя переменной {v!r} — служебное слово Python")
            valid_vars = False
        elif v in RESERVED_NAMES:
            err(f"{where}: имя переменной {v!r} совпадает со встроенной функцией/константой")
            valid_vars = False
    if not valid_vars:
        return

    qt = item.get("q_template")
    if not isinstance(qt, str) or not qt.strip():
        err(f"{where}: поле q_template должно быть непустой строкой")
        return
    if len(qt) > 2000:
        warn(f"{where}: q_template длиннее 2000 символов — программа отбросит такие задачи")

    samples = [
        {v: 3 for v in vars_list},
        {v: 7 + i for i, v in enumerate(vars_list)},
    ]
    for sample in samples:
        try:
            qt.format(**sample)
            break
        except KeyError as e:
            err(f"{where}: в тексте вопроса есть {{{e.args[0]}}}, но переменной нет в vars")
            break
        except Exception as e:
            err(f"{where}: ошибка в тексте вопроса при подстановке: {e}")
            break

    ae = item.get("answer_expr")
    if not isinstance(ae, str) or not ae.strip():
        err(f"{where}: поле answer_expr должно быть непустой строкой")
        return
    try:
        ast.parse(ae, mode="eval")
    except SyntaxError as e:
        err(f"{where}: ошибка в answer_expr — {e.msg}")


def check_template_item(item, fn, idx, seen_names):
    if not isinstance(item, dict):
        err(f"{fn} #{idx}: элемент должен быть объектом {{ ... }}")
        return
    name = item.get("name")
    if not isinstance(name, str) or not name.strip():
        err(f"{fn} #{idx}: нет поля name (или оно пустое)")
        return
    where = f"{fn} [{name}]"
    if name in seen_names:
        err(f"{where}: имя уже встречается в {seen_names[name]}")
    seen_names[name] = fn

    if "desc" in item and not isinstance(item["desc"], str):
        err(f"{where}: desc должно быть строкой")

    cat = item.get("category")
    if cat not in ALLOWED_CATEGORIES:
        warn(f"{where}: категория {cat!r} не из стандартного списка — в фильтре категорий может быть не видна")

    grades = item.get("grades")
    if not isinstance(grades, list) or not grades:
        err(f"{where}: grades должен быть непустым массивом, например [\"5\", \"6\"] или [\"Все\"]")
    else:
        for g in grades:
            if str(g) not in ALLOWED_GRADES:
                err(f"{where}: недопустимый класс {g!r} в grades (можно: {', '.join(ALLOWED_GRADES)})")

    diffs = item.get("difficulties")
    if not isinstance(diffs, list) or not diffs:
        err(f"{where}: difficulties должен быть непустым массивом Easy/Medium/Hard")
    else:
        for d in diffs:
            if d not in ALLOWED_DIFFS:
                err(f"{where}: недопустимая сложность {d!r} (можно: {', '.join(ALLOWED_DIFFS)})")

    if "func_name" in item:
        if not isinstance(item["func_name"], str) or not item["func_name"].strip():
            err(f"{where}: func_name должен быть непустой строкой")
        # сложный шаблон: логика живёт в appbeta.py (_COMPLEX_MAP), здесь проверять нечего
        return

    check_simple_item(item, where, fn)


def main():
    if not os.path.isdir(TPL_DIR):
        print(f"ОШИБКА: нет папки {TPL_DIR}")
        return 1

    json_files = sorted(f for f in os.listdir(TPL_DIR)
                        if f.endswith(".json") and f != "index.json")
    seen_names = {}
    total = 0
    counts = {}

    for fn in json_files:
        path = os.path.join(TPL_DIR, fn)
        data = read_json(path, fn)
        if data is None:
            continue
        if not isinstance(data, list) or not data:
            err(f"{fn}: должен быть непустой JSON-массив [ {{...}}, {{...}} ]")
            continue
        counts[fn] = len(data)
        total += len(data)
        for i, item in enumerate(data, 1):
            check_template_item(item, fn, i, seen_names)

    index_path = os.path.join(TPL_DIR, "index.json")
    if not os.path.exists(index_path):
        err("templates/index.json: файл не найден")
        index = None
    else:
        index = read_json(index_path, "index.json")
        if index is not None and not isinstance(index, dict):
            err("templates/index.json: должен быть объектом { \"ключ\": { \"file\": \"...\" } }")
            index = None

    if isinstance(index, dict):
        listed = set()
        for key, val in index.items():
            if not isinstance(val, dict) or not isinstance(val.get("file"), str):
                err(f"templates/index.json [{key}]: нужен объект с полем file (имя файла с .json)")
                continue
            fname = val["file"]
            listed.add(fname)
            fpath = os.path.join(TPL_DIR, fname)
            if not os.path.exists(fpath):
                err(f"templates/index.json [{key}]: файл {fname} не найден в templates/")
                continue
            if fname in counts and isinstance(val.get("count"), int) and val["count"] != counts[fname]:
                warn(f"templates/index.json [{key}]: count={val['count']}, а в {fname} {counts[fname]} шаблонов")
        for fn in json_files:
            if fn not in listed:
                warn(f"templates/{fn}: файл не указан в index.json — программа его не скачает при обновлении")

    print(f"Файлов JSON: {len(json_files)} | шаблонов: {total} | имён: {len(seen_names)}")
    if warnings:
        print(f"\nПредупреждения ({len(warnings)}):")
        for w in warnings:
            print("  ⚠", w)
    if errors:
        print(f"\nОшибки ({len(errors)}):")
        for e in errors:
            print("  ✗", e)
        print("\nПРОВЕРКА НЕ ПРОЙДЕНА — исправьте ошибки.")
        return 1
    print("\nОК — шаблоны в порядке." + (" (есть предупреждения — см. выше)" if warnings else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
