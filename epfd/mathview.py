import base64
import io
import json
import re

from django.http import Http404, JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST, require_GET

import numpy as np
import sympy as sp
from matplotlib.figure import Figure  
from sympy.parsing.sympy_parser import (
    parse_expr, standard_transformations,
    implicit_multiplication_application, convert_xor,
)


RULES = standard_transformations + (implicit_multiplication_application, convert_xor)

NAMES = """Symbol Integer Float Rational Function factorial sin cos tan cot sec csc
asin acos atan acot sinh cosh tanh exp log sqrt cbrt Abs gamma pi E I oo""".split()
SAFE = {name: getattr(sp, name) for name in NAMES}
SAFE.update(ln=sp.log, e=sp.E, inf=sp.oo, __builtins__={})


def parse(text, extra=None):    
    text = text.strip()
    if not text:
        return Http404("Input is empty")
    if len(text) > 300 or re.search(r"__|[\[\]{}\"'\\#:@]|lambda|\.(?!\d)", text):
        return  Http404("Input not allowed")
    return parse_expr(text, local_dict=dict(extra or {}), global_dict=dict(SAFE),
                      transformations=RULES)


def equation(text, extra=None):    
    left, _, right = text.partition("=")
    return sp.Eq(parse(left, extra), parse(right or "0", extra), evaluate=False)


# ---------- Function ----------

def simplify(d):
    expr = parse(d["expr"])
    result = sp.simplify(expr)
    if result.is_number and not result.is_Integer:
        return sp.latex(result) + r" \approx " + sp.latex(sp.N(result, 10))
    return sp.latex(result)


def derivative(d):
    x = sp.Symbol(d["var"] or "x")
    order = int(d["order"] or 1)
    return sp.latex(sp.simplify(sp.diff(parse(d["expr"]), x, order)))


def integral(d):
    x = sp.Symbol(d["var"] or "x")
    f = parse(d["expr"])
    if d["a"] and d["b"]: 
        area = sp.Integral(f, (x, parse(d["a"]), parse(d["b"])))
        value = area.doit()
        text = sp.latex(area) + " = " + sp.latex(value)
        if value.is_number and value.is_finite:
            text += r" \approx " + sp.latex(sp.N(value, 10))
        return text
    result = sp.integrate(f, x)  
    return sp.latex(result) + ("" if result.has(sp.Integral) else " + C")


def limit(d):
    x = sp.Symbol(d["var"] or "x")
    f, point = parse(d["expr"]), parse(d["point"] or "0")
    side = d["side"]
    if point in (sp.oo, -sp.oo):
        side = "-" if point == sp.oo else "+"
    return sp.latex(sp.limit(f, x, point, dir=side))


def solve(d):
    
    eqs = [equation(part) for part in d["expr"].split(";") if part.strip()]
    solutions = sp.solve(eqs, dict=True)
    if not solutions:
        return r"\text{No solution}"
    return r" \quad \text{or} \quad ".join(
        r",\; ".join(f"{sp.latex(k)} = {sp.latex(v)}" for k, v in s.items())
        for s in solutions)


def ode(d):
    
    x = sp.Symbol("x")
    y = sp.Function("y")(x)
    names = {f"Yd{n}": (y.diff(x, n) if n else y) for n in range(5)}

    text = re.sub(r"y('*)(\(x\))?", lambda m: f" Yd{len(m[1])} ", d["expr"])
    eq = equation(text, names)

    ics = {}
    for cond in filter(str.strip, d["ics"].split(";")):
        m = re.fullmatch(r"\s*y('*)\((.+?)\)\s*=(.+)", cond)
        if not m:
            return  Http404("Initial condition must look like y(0)=1")
        n, x0, value = len(m[1]), parse(m[2]), parse(m[3])
        key = y.diff(x, n).subs(x, x0) if n else y.func(x0)
        ics[key] = value

    solution = sp.dsolve(eq, y, ics=ics or None)
    if isinstance(solution, list):
        return r" \quad \text{or} \quad ".join(map(sp.latex, solution))
    return sp.latex(solution)


def plot(d):
    
    x = sp.Symbol(d["var"] or "x")
    start, end = float(parse(d["xmin"] or "-10")), float(parse(d["xmax"] or "10"))
    if not (np.isfinite([start, end]).all() and start < end):
        return  Http404("x min must be less than x max")

    xs = np.linspace(start, end, 2000)
    fig = Figure(figsize=(7, 4.5), dpi=120)
    ax = fig.subplots()
    visible = []  

    for part in filter(str.strip, d["expr"].split(";")):
        f = parse(part)
        if f.free_symbols - {x}:
            return  Http404(f"Only the variable {x} is allowed")
        with np.errstate(all="ignore"):
            ys = np.asarray(sp.lambdify(x, f, "numpy")(xs.astype(complex)), dtype=complex)
        ys = ys * np.ones_like(xs)  
        
        ys = np.where(np.isfinite(ys) & (np.abs(ys.imag) < 1e-9), ys.real, np.nan)
        ax.plot(xs, ys, label=f"${sp.latex(f)}$")
        visible.extend(ys[np.isfinite(ys)])

    if not visible:
        return  Http404("Nothing to plot in this range")

    low, high = np.percentile(visible, [2, 98])
    if np.ptp(visible) > 10 * (high - low) > 0:
        pad = (high - low) / 2
        ax.set_ylim(low - pad, high + pad)
        
        for line in ax.lines:
            ys = np.array(line.get_ydata())
            jump = (np.abs(np.diff(ys)) > high - low) & (ys[:-1] * ys[1:] < 0)
            ys[:-1][jump] = np.nan
            line.set_ydata(ys)

    ax.axhline(0, color="gray", linewidth=0.8)
    ax.axvline(0, color="gray", linewidth=0.8)
    ax.set_xlim(start, end)
    ax.set_xlabel(str(x))
    ax.grid(alpha=0.3)
    ax.legend()

    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", bbox_inches="tight")
    return base64.b64encode(buffer.getvalue()).decode()


OPERATIONS = {f.__name__: f for f in (simplify, derivative, integral, limit, solve, ode, plot)}


# ---------- Django views ----------

@require_GET
def index(request):
    return render(request, "math.html")


@require_POST
def calculate(request):
    try:
        if not request.content_type == "application/json":
            return  Http404("Invalid request")

        data = json.loads(request.body.decode("utf-8"))
        operation = data.get("op")
        if operation not in OPERATIONS:
            return  Http404("Invalid operation")

        kind = "image" if operation == "plot" else "latex"
        answer = {kind: OPERATIONS[operation](data)}
    except Exception as error:
        answer = {"error": str(error) or type(error).__name__}

    return JsonResponse(answer)
