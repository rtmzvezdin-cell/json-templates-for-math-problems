"""
Сложные шаблоны — требуют Python-логики (random.choice, условия).
Загружаются вместе с JSON-шаблонами из templates/.
"""
import random, math
from fractions import Fraction
from decimal import Decimal

def register_complex():
    """Возвращает словарь {имя: функция-генератор} для сложных шаблонов."""
    funcs = {}

    # ── Арифметика ──
    def tpl_order_ops(x, y, d):
        a, b, c = x % 20 + 1, y % 15 + 1, (x + y) % 10 + 2
        return f"{a} + ({b} - {c}) * 2 =", str(a + (b - c) * 2)
    funcs["Порядок действий"] = tpl_order_ops

    # ── Дроби ──
    def tpl_frac_add(x, y, d):
        a, b = (x % 8) + 1, (y % 7) + 2
        c, d2 = ((x + 3) % 8) + 1, ((y + 2) % 7) + 2
        return f"{a}/{b} + {c}/{d2} =", str(Fraction(a, b) + Fraction(c, d2))
    funcs["Дроби: сложение"] = tpl_frac_add

    def tpl_frac_simplify(x, y, d):
        num, den = x % 15 + 2, y % 15 + 2
        if num == den: return None
        return f"Сократите дробь: {num}/{den}", f"{num // math.gcd(num, den)}/{den // math.gcd(num, den)}"
    funcs["Дроби: сокращение"] = tpl_frac_simplify

    # ── Уравнения ──
    def tpl_prop(x, y, d):
        a, b = x % 10 + 2, y % 8 + 3
        c = (a * b) % 15 + 5
        if b == 0: return None
        return f"Решите пропорцию: {a}/x = {b}/{c}", f"x = {a * c / b:g}"
    funcs["Пропорция"] = tpl_prop

    def tpl_linear(x, y, d):
        a = random.choice([i for i in range(-5, 6) if i != 0])
        b, c = x % 10 - 5, y % 20 - 10
        return f"Решите: {a}x {b:+d} = {c}", f"x = {(c - b) / a:g}"
    funcs["Линейное уравнение"] = tpl_linear

    def tpl_quadratic(x, y, d):
        r1, r2 = x % 8 - 4, y % 8 - 4
        r2 += 1 if r1 == r2 else 0
        b, c = -(r1 + r2), r1 * r2
        return f"Решите: x² {b:+d}x {c:+d} = 0", f"x₁={min(r1, r2)}, x₂={max(r1, r2)}"
    funcs["Квадратное (Виет)"] = tpl_quadratic

    def tpl_system(x, y, d):
        x0, y0 = x % 7 - 3, y % 7 - 3
        a1, b1 = x % 4 + 1, y % 4 + 1
        a2, b2 = (x + 2) % 4 + 1, (y + 3) % 4 + 1
        return (f"Решите систему:\n{a1}x {b1:+d}y = {a1*x0 + b1*y0}\n{a2}x {b2:+d}y = {a2*x0 + b2*y0}",
                f"x={x0}, y={y0}")
    funcs["Система линейных"] = tpl_system

    def tpl_ineq_linear(x, y, d):
        a = random.choice([2, 3, 4, -2, -3, -4])
        b = x % 10 - 5
        bound = round(-b / a, 2)
        sign = ">" if a > 0 else "<"
        return f"Решите неравенство: {a}x + {b} > 0", f"x {sign} {bound}"
    funcs["Неравенство линейное"] = tpl_ineq_linear

    # ── Геометрия ──
    def tpl_pythagoras_leg(x, y, d):
        c, a = abs(x) % 15 + 5, abs(y) % 12 + 3
        c = a + 5 if c <= a else c
        b = round(math.sqrt(c**2 - a**2), 2)
        return f"Гипотенуза: {c}, катет: {a}. Второй катет:", str(b)
    funcs["Катет по Пифагору"] = tpl_pythagoras_leg

    # ── Логика ──
    def tpl_logic_boxes(x, y, d):
        N = (abs(x) % 50) + 10
        a = (abs(y) % 10) + 1
        N = N + 1 if (N - a) % 2 != 0 else N
        x2 = (N - a) // 2
        x1 = x2 + a
        return f"Всего {N} яблок, в первой на {a} больше. Сколько в каждой?", f"{x1} и {x2}"
    funcs["Логика: две коробки"] = tpl_logic_boxes

    def tpl_logic_age(x, y, d):
        k = (abs(x) % 4) + 2
        son = (abs(y) % 10) + 3
        father = k * son
        t = (abs(x + y) % 10) + 1
        return f"Отцу {father}, сыну {son}. Сколько будет через {t} лет?", f"Сын: {son + t}, отец: {father + t}"
    funcs["Логика: возраст"] = tpl_logic_age

    # ── Тригонометрия ──
    def tpl_trig_value(x, y, d):
        angles = {0: (0, 1), 30: (0.5, "√3/2"), 45: ("√2/2", "√2/2"),
                  60: ("√3/2", 0.5), 90: (1, 0)}
        ang = random.choice([0, 30, 45, 60, 90])
        func = random.choice(["sin", "cos"])
        val = angles[ang][0] if func == "sin" else angles[ang][1]
        return f"Вычислите: {func}({ang}°):", str(val)
    funcs["Триг: значение угла"] = tpl_trig_value

    def tpl_trig_eq(x, y, d):
        a_vals = [0, 0.5, 1, -1]
        a = random.choice(a_vals)
        if a == 0: ans = "πk"
        elif a == 1: ans = "π/2 + 2πk"
        elif a == -1: ans = "-π/2 + 2πk"
        else: ans = "(-1)^n * π/6 + πn"
        return f"Решите: sin(x) = {a}:", ans
    funcs["Триг: уравнение"] = tpl_trig_eq

    # ── Логарифмы ──
    def tpl_log_calc(x, y, d):
        base = random.choice([2, 3, 5, 10])
        exp = abs(x) % 4 + 2
        return f"Вычислите: log_{base}({base**exp}):", str(exp)
    funcs["Логарифм: вычисление"] = tpl_log_calc

    def tpl_log_eq(x, y, d):
        base = random.choice([2, 3, 5, 10])
        exp = abs(x) % 4 + 2
        return f"Решите: log_{base}(x) = {exp}:", str(base**exp)
    funcs["Логарифм: уравнение"] = tpl_log_eq

    # ── Производная ──
    def tpl_deriv_trig(x, y, d):
        func = random.choice(["sin", "cos"])
        return (("Найдите производную: y = sin(x):", "y' = cos(x)") if func == "sin"
                else ("Найдите производную: y = cos(x):", "y' = -sin(x)"))
    funcs["Производная триг"] = tpl_deriv_trig

    return funcs
