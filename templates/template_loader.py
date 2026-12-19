"""
Загрузчик шаблонов из JSON-файлов + сложных Python-функций.
Использование:
    from template_loader import load_all_templates
    templates = load_all_templates()

    # templates — словарь {имя: {desc, category, grades, difficulties, func}}
"""
import json, os, re, random, math
from fractions import Fraction
from decimal import Decimal, getcontext
from complex_functions import register_complex

getcontext().prec = 40

ALLOWED = {"Fraction": Fraction, "Decimal": Decimal, "round": round,
           "sqrt": math.sqrt, "pi": math.pi, "gcd": math.gcd,
           "math": math, "random": random}
ALLOWED.update({k: getattr(math, k) for k in dir(math) if not k.startswith("_")})


def safe_eval(expr, vars_dict):
    """Безопасное вычисление выражения с переменными."""
    import ast
    tree = ast.parse(expr, mode='eval')
    def _eval(node):
        if isinstance(node, ast.Constant): return node.value
        if isinstance(node, ast.BinOp):
            ops = {ast.Add: lambda a,b:a+b, ast.Sub: lambda a,b:a-b,
                   ast.Mult: lambda a,b:a*b, ast.Div: lambda a,b:a/b,
                   ast.FloorDiv: lambda a,b:a//b, ast.Mod: lambda a,b:a%b,
                   ast.Pow: lambda a,b:a**b}
            return ops[type(node.op)](_eval(node.left), _eval(node.right))
        if isinstance(node, ast.UnaryOp):
            return +_eval(node.operand) if isinstance(node.op, ast.UAdd) else -_eval(node.operand)
        if isinstance(node, ast.Name):
            return vars_dict.get(node.id, ALLOWED.get(node.id))
        if isinstance(node, ast.Call):
            return _eval(node.func)(*[_eval(a) for a in node.args])
        if isinstance(node, ast.JoinedStr):
            parts = []
            for v in node.values:
                if isinstance(v, ast.Constant): parts.append(str(v.value))
                elif isinstance(v, ast.FormattedValue): parts.append(str(_eval(v.value)))
            return "".join(parts)
        if isinstance(node, ast.Attribute):
            obj = _eval(node.value)
            return getattr(obj, node.attr)
        raise ValueError(f"Unsupported: {type(node).__name__}")
    return _eval(tree.body)


def load_all_templates(template_dir=None):
    """
    Загружает все шаблоны: JSON-файлы + сложные Python-функции.
    Возвращает словарь {имя: {desc, category, grades, difficulties, func}}.
    """
    if template_dir is None:
        template_dir = os.path.join(os.path.dirname(__file__), "templates")
    
    templates = {}
    
    # 1. Загружаем JSON-шаблоны
    for filename in sorted(os.listdir(template_dir)):
        if not filename.endswith(".json") or filename == "index.json":
            continue
        path = os.path.join(template_dir, filename)
        with open(path, "r", encoding="utf-8") as f:
            items = json.load(f)
        for item in items:
            name = item["name"]
            if "func_name" in item:
                continue  # Будет загружен из complex_functions
            # Создаём функцию-генератор из шаблона
            def make_gen(qt, ae, vs):
                def gen(x, y, d):
                    vals = {v: random.randint(0, 100) for v in vs}
                    try: q = qt.format(**vals)
                    except: return None
                    sv = {k: Decimal(v) for k, v in vals.items()}
                    try: a = safe_eval(ae, sv)
                    except: return None
                    return q, str(a)
                return gen
            templates[name] = {
                "desc": item.get("desc", ""),
                "category": item.get("category", "Прочее"),
                "grades": item.get("grades", ["Все"]),
                "difficulties": item.get("difficulties", ["Easy", "Medium", "Hard"]),
                "func": make_gen(item["q_template"], item["answer_expr"], item.get("vars", ["a", "b"])),
            }
    
    # 2. Загружаем сложные Python-функции
    complex_funcs = register_complex()
    for filename in sorted(os.listdir(template_dir)):
        if not filename.endswith(".json") or filename == "index.json":
            continue
        path = os.path.join(template_dir, filename)
        with open(path, "r", encoding="utf-8") as f:
            items = json.load(f)
        for item in items:
            name = item["name"]
            if "func_name" in item and item["func_name"] in complex_funcs:
                templates[name] = {
                    "desc": item.get("desc", ""),
                    "category": item.get("category", "Прочее"),
                    "grades": item.get("grades", ["Все"]),
                    "difficulties": item.get("difficulties", ["Easy", "Medium", "Hard"]),
                    "func": complex_funcs[item["func_name"]],
                }
    
    return templates
