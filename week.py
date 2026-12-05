"""This week: a week of meals from recipe templates, with sliders and locks.  python3 week.py [--chain ah] [--profile avg_man]

Based on data from NEVO online version 2025/9.0, RIVM, Bilthoven and other data sources.

A recipe (data/recipes.tsv) is a template with slots (data/recipe_slots.tsv): carb, vegetables, protein, fat ... A slot
takes one food from its choices (foods, kinds and groups; the named sets are in data/recipe_sets.tsv) in an amount
between a low and a high portion (data/portions.tsv: RIVM Portie-online weights where it has them, the ranges are
Claude's estimates). Herbs and spices are free and not counted; salt is a slot of its own, so it counts towards sodium.
A recipe gives the main parts and amounts, not a method: the cook decides the rest.

A week is a typical day (breakfast, lunch, snacks, the same every day) and 7 dinners. Nutrients count as a weekly
average, so in the per-day totals the norms are written for a dinner weighs 1/7 and a daily meal 1. Each slot is a
variable of one LP on top of lp.load's model (the same requirement rows; your ✗'s, ticks, limits and supplements): a
locked amount is fixed, an unlocked one may move within its range, and top-ups fill what the meals leave: any food in any
amount, except the ones nobody eats as they are (flour, sugar, oil, salt ...: NOT_TOPUP). A slot 'per' another slot
(spread per slice of bread) has its range per slice: still linear, so still an LP. Amounts are grams as bought (dry
pasta, raw potatoes), like everywhere else in the model.

The suggestion is a MILP: which recipe on how many evenings, which food in each slot and how much, with at least
`variety` different dinners. Meals you changed (`mine`) stay as they are. To keep it fast each slot only considers the
`top` foods with the lowest reduced cost in the cheapest plain diet (lp.solve), plus the food it has now.
"""
import argparse
import copy
import csv
import re
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp
from scipy.sparse import csr_matrix

import kinds as K
import lp
import plan as P

FOODS = P.FOODS
SLICE_G = 35                    # RIVM Portie-online: a slice of bread; a 'per' slot is per this many grams
DAILY = ["breakfast", "lunch", "snacks"]
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
POSITIONS = DAILY + DAYS
LABEL = {"breakfast": "Breakfast", "lunch": "Lunch", "snacks": "Snacks", "mon": "Monday", "tue": "Tuesday",
         "wed": "Wednesday", "thu": "Thursday", "fri": "Friday", "sat": "Saturday", "sun": "Sunday"}
MEAL_OF = {"breakfast": "breakfast", "lunch": "lunch", "snacks": "snack", **{d: "dinner" for d in DAYS}}
WEIGHT = {p: (1.0 if p in DAILY else 1 / 7) for p in POSITIONS}     # share of the per-day totals
VARIETY = 3                     # different dinners in the suggestion, by default
TOP = 1                         # foods per slot the MILP considers (more: much slower, hardly cheaper; improve() swaps after)
# Model rule: in what the solvers minimise a top-up costs TOPUP_EXTRA x its price, so the meals carry the food and top-ups
# only fill what the meals can't (without it the cheapest week is every meal at its smallest portion plus 150 g of loose
# peanuts and oats a day). Supplements have no slot, so they're taken at their price. The cost shown is the real one.
TOPUP_EXTRA = 2.0
# Kinds nobody eats as they are: only as a recipe's ingredient, never as a top-up.
NOT_TOPUP = {"wheat flour", "other flour", "starch", "bakery mixes, doughs and wraps", "sugar, syrup and honey", "salt",
             "yeast", "oils and frying fats", "butter", "margarine"}
# Where a top-up fits, by catalog group (kinds first): shown next to the meal it goes with.
PLACE_KIND = {"oats and other flakes": "breakfast", "breakfast cereals and muesli": "breakfast", "bran": "breakfast",
              "juices": "snacks"}
PLACE_GROUP = {"fruit": "snacks", "nut": "snacks", "drink": "snacks", "snack": "snacks", "veg": "dinner",
               "legume": "dinner", "potato": "dinner", "meat": "dinner", "fish": "dinner", "egg": "dinner",
               "meat_sub": "dinner", "grain": "dinner", "dairy": "breakfast", "cheese": "lunch", "bread": "lunch",
               "spread": "lunch", "coldcut": "lunch", "sweet": "lunch", "supplement": "supplement"}


def _tsv(path):
    return list(csv.DictReader(open(path, encoding="utf-8"), delimiter="\t"))


SETS = {r["set"]: r["choices"] for r in _tsv("data/recipe_sets.tsv")}
RULES = [{**r, "lo": float(r["lo"]), "default": float(r["default"]), "hi": float(r["hi"]),
          "unit_g": float(r["unit_g"]) if r["unit_g"] else None, "rx": re.compile(r["match"]) if r["match"] else None}
         for r in _tsv("data/portions.tsv")]
RECIPES = {r["recipe"]: {**r, "meals": set(r["meals"].split(",")), "minutes": int(r["minutes"]), "slots": []}
           for r in _tsv("data/recipes.tsv")}
for _r in _tsv("data/recipe_slots.tsv"):
    RECIPES[_r["recipe"]]["slots"].append({"slot": _r["slot"], "role": _r["role"], "choices": _r["choices"],
                                           "optional": _r["optional"] == "yes", "per": _r["per"]})
SLOT = {(rid, s["slot"]): s for rid, r in RECIPES.items() for s in r["slots"]}


PLURAL = {"glass": "glasses", "potato": "potatoes", "tablespoon grated": "tablespoons grated"}


def plural(unit):
    """'slice' -> 'slices', 'glass' -> 'glasses', 'tablespoon grated' -> 'tablespoons grated'."""
    return PLURAL.get(unit, unit + "s")


def recipes_for(meal):
    """The recipes for a meal type ('breakfast', 'lunch', 'snack' or 'dinner'), in the order of the file."""
    return [rid for rid, r in RECIPES.items() if meal in r["meals"]]


@lru_cache(maxsize=None)
def expand(spec):
    """The catalog foods a choices spec names: 'kind:rice | @potato | n5072 | -kind:pickles' (a '-' takes away)."""
    keys, minus = set(), set()
    for tok in (t.strip() for t in spec.split("|")):
        if not tok:
            continue
        neg = tok.startswith("-")
        tok = tok.lstrip("-").strip()
        if tok.startswith("@"):
            got = expand(SETS[tok[1:]])
        elif tok.startswith("kind:"):
            got = {k for k, v in K.KIND.items() if v == tok[5:] and k in FOODS}
        elif tok.startswith("group:"):
            got = {k for k, f in FOODS.items() if f["group"] == tok[6:]}
        else:
            got = {tok} & FOODS.keys()
        (minus if neg else keys).update(got)
    return frozenset(keys - minus)


def check():
    """Every token of every spec names at least one food, and every slot food has a portion rule. For the tests."""
    bad = []
    for spec in list(SETS.values()) + [s["choices"] for s in SLOT.values()]:
        for tok in (t.strip().lstrip("-").strip() for t in spec.split("|")):
            if tok and not expand(tok):
                bad.append(tok)
    for (rid, _), s in SLOT.items():
        for k in expand(s["choices"]):
            portion(s["role"], k)
        if s["per"] and (rid, s["per"]) not in SLOT:
            bad.append(f"{rid}: per {s['per']}")
    return bad


@lru_cache(maxsize=None)
def portion(role, key):
    """The portion rule for this food in this role: lo, default, hi grams (per slice for a 'per' slot), unit, source."""
    f = FOODS[key]
    for r in RULES:
        if r["role"] == role and (not r["group"] or re.fullmatch(r["group"], f["group"])) \
                and (not r["rx"] or r["rx"].search(f["name"])):
            return r
    raise KeyError(f"no portion rule for {role} / {key}")


def span(rid, slot, key):
    """(lo, hi) grams per serving the solver may use for this food in this slot (per slice for a 'per' slot)."""
    s = SLOT[(rid, slot)]
    r = portion(s["role"], key)
    return (0.0 if s["optional"] else r["lo"]), r["hi"]


def choices(m, rid, slot):
    """The slot's foods this model has (sold at the chain, not ✗'d or ticked away), by name."""
    have = set(m.keys)
    return sorted((k for k in expand(SLOT[(rid, slot)]["choices"]) if k in have), key=lambda k: FOODS[k]["name"])


def topup_ok(m, i):
    k = m.keys[i]
    return not m.unit_g[i] or K.KIND.get(k) not in NOT_TOPUP


def place(m, i):
    if not m.unit_g[i]:
        return "supplement"
    k = m.keys[i]
    return PLACE_KIND.get(K.KIND.get(k)) or PLACE_GROUP.get(m.groups[i], "elsewhere")


# ---------------- the week as data ----------------
def new_meal(rid, foods, grams=None):
    """A meal: the recipe, and per slot the food, grams per serving (per slice for a 'per' slot) and a lock."""
    return {"recipe": rid, "mine": False,
            "slots": {s["slot"]: {"food": foods.get(s["slot"]),
                                  "g": float((grams or {}).get(s["slot"], portion(s["role"], foods[s["slot"]])["default"]
                                                               if foods.get(s["slot"]) else 0.0)),
                                  "lock": False}
                      for s in RECIPES[rid]["slots"]}}


def fix(m, week):
    """The week with every food this model doesn't have replaced (amount unlocked) by the slot's food with the lowest
    reduced cost in the plain cheapest diet, as the suggestion picks them: the cheapest per 100 g would often be a food
    that does little for the diet. Returns (week, notes): notes say what was replaced and why, for the page."""
    week = copy.deepcopy(week)
    notes = []
    rank = {}

    def best(ch):
        if not rank:                                    # one LP, only when something needs replacing
            res, G, _h, _lab = lp.solve(m)
            rc = (m.c - G.T @ res.ineqlin.marginals) if res.status == 0 else m.c
            rank.update({k: (rc[i], m.c[i]) for i, k in enumerate(m.keys)})
        return min(ch, key=lambda k: rank[k])
    for pos in POSITIONS:
        ml = week["meals"].get(pos)
        if not ml or ml["recipe"] not in RECIPES or MEAL_OF[pos] not in RECIPES[ml["recipe"]]["meals"]:
            rid = recipes_for(MEAL_OF[pos])[0]
            if ml:
                notes.append(f"{LABEL[pos]}: its recipe is gone (one of yours you deleted or changed); "
                             f"{RECIPES[rid]['name']} instead.")
            week["meals"][pos] = ml = new_meal(rid, {s["slot"]: None for s in RECIPES[rid]["slots"]})
        rid = ml["recipe"]
        for s in RECIPES[rid]["slots"]:
            st = ml["slots"].setdefault(s["slot"], {"food": None, "g": 0.0, "lock": False})
            if st["food"] in m.keys and st["food"] in expand(s["choices"]):
                continue
            ch = choices(m, rid, s["slot"])
            old = st["food"]
            st["food"] = best(ch) if ch else None
            st["lock"] = False
            st["g"] = portion(s["role"], st["food"])["default"] if st["food"] else 0.0
            if old:
                notes.append(f"{LABEL[pos]}, {s['slot'].lower()}: {FOODS[old]['name'] if old in FOODS else old} isn't "
                             f"available (✗, a tick, or not sold at this chain)" +
                             (f"; {FOODS[st['food']]['name']} instead." if st["food"] else "; left empty."))
        ml["slots"] = {s["slot"]: ml["slots"][s["slot"]] for s in RECIPES[rid]["slots"]}   # slots a recipe no longer has go
    return week, notes


# ---------------- one model for the LP and the MILP ----------------
# Model rule: an evening out still has a dinner, just not one the plan knows. It lowers the week's energy target (minimum
# and maximum) by OUT_SHARE of a day's per evening out (a typical dinner: Claude's estimate); every other limit is still
# met by the meals at home. A daily meal you switch off is simply not eaten: nothing is lowered.
OUT_SHARE = 1 / 3


def is_off(ml):
    return bool(ml.get("off"))


def overrides_for(m, week, extra=None):
    """lp.rows overrides for this week: `extra` (a limit loosened or pushed, for the Why page) and the energy target
    lowered for the evenings out."""
    out = dict(extra or {})
    n_out = sum(is_off(week["meals"][d]) for d in DAYS if d in week.get("meals", {}))
    if n_out:
        f = 1 - n_out * OUT_SHARE / 7
        r = next(r for r in m.reqs if r["name"] == "energy")
        lo, hi = out.get("energy", (r["lower"], r["upper"]))
        out["energy"] = tuple("" if v in ("", None) else float(v) * f for v in (lo, hi))
    return out


@dataclass
class Builder:
    """Variables and extra rows; matrices() turns them into the food totals x = S z and the requirement rows G S z <= h."""
    m: object
    overrides: dict = field(default_factory=dict)
    lo: list = field(default_factory=list)
    hi: list = field(default_factory=list)
    integ: list = field(default_factory=list)
    food: list = field(default_factory=list)     # food index or -1
    w: list = field(default_factory=list)        # weight in the per-day totals
    pen: list = field(default_factory=list)      # what the objective charges, x the price
    meta: list = field(default_factory=list)
    rows: list = field(default_factory=list)     # ({var: coef}, lo, hi)

    def var(self, lo, hi, food=-1, w=0.0, integ=0, meta=None, pen=1.0):
        self.lo.append(lo); self.hi.append(hi); self.integ.append(integ)
        self.food.append(food); self.w.append(w); self.meta.append(meta); self.pen.append(pen)
        return len(self.lo) - 1

    def row(self, coefs, lo=-np.inf, hi=np.inf):
        self.rows.append((coefs, lo, hi))

    def matrices(self):
        m, n = self.m, len(self.lo)
        js = [j for j in range(n) if self.food[j] >= 0]
        S = csr_matrix(([self.w[j] for j in js], ([self.food[j] for j in js], js)), shape=(len(m.keys), n))
        G, h, lab = lp.rows(m, self.overrides)
        A_nut = np.asarray((csr_matrix(G) @ S).todense())
        if self.rows:
            r, c, v = zip(*[(i, j, a) for i, (co, _, _) in enumerate(self.rows) for j, a in co.items()])
            A_x = csr_matrix((v, (r, c)), shape=(len(self.rows), n)).toarray()
        else:
            A_x = np.zeros((0, n))
        lo_x = np.array([r[1] for r in self.rows]); hi_x = np.array([r[2] for r in self.rows])
        c = S.T @ m.c
        return S, G, h, lab, A_nut, A_x, lo_x, hi_x, c * np.array(self.pen), c


def _meal_vars(b, m, pos, ml, idx):
    """One meal as it stands: a variable per slot that has a food (none for a meal that's off). {slot: var}."""
    if is_off(ml):
        return {}
    rid, w, js = ml["recipe"], WEIGHT[pos], {}
    for s in RECIPES[rid]["slots"]:
        st = ml["slots"].get(s["slot"])
        if not st or st["food"] not in idx:
            continue
        lo, hi = span(rid, s["slot"], st["food"])
        if s["per"]:
            lo, hi = 0.0, np.inf                    # set by the rows below
        elif st["lock"]:
            lo = hi = st["g"]
        js[s["slot"]] = b.var(lo / 100, hi / 100, idx[st["food"]], w, meta=("slot", pos, s["slot"]))
    for s in RECIPES[rid]["slots"]:
        if not s["per"] or s["slot"] not in js:
            continue
        j, jb = js[s["slot"]], js.get(s["per"])
        if jb is None:
            b.hi[j] = 0.0
            continue
        st = ml["slots"][s["slot"]]
        lo, hi = (st["g"], st["g"]) if st["lock"] else span(rid, s["slot"], st["food"])
        b.row({j: 1.0, jb: -hi / SLICE_G}, hi=0.0)
        b.row({j: 1.0, jb: -lo / SLICE_G}, lo=0.0)
    return js


def _all_meals(b, m, week, idx):
    """Every meal's variables, {pos: {slot: var}}. Evenings with the same dinner (same recipe, foods and locks) get the
    same amounts: the evenings are interchangeable, so their average is as cheap as any split, and a dinner cooked for
    two evenings is the same pan."""
    vars_ = {pos: _meal_vars(b, m, pos, week["meals"][pos], idx) for pos in POSITIONS}
    twins = {}
    for d in DAYS:
        ml = week["meals"][d]
        if is_off(ml):
            continue
        twins.setdefault(repr((ml["recipe"], sorted((s, st["food"], st["lock"], st["lock"] and st["g"])
                                                    for s, st in ml["slots"].items()))), []).append(d)
    for ds in twins.values():
        for a, b_ in zip(ds, ds[1:]):
            for slot, j in vars_[a].items():
                if slot in vars_[b_]:
                    b.row({j: 1.0, vars_[b_][slot]: -1.0}, lo=0.0, hi=0.0)
    return vars_


def _topups(b, m):
    """What comes on top of the meals: top-ups (any food eaten as it is, at TOPUP_EXTRA x its price in the objective);
    supplements, in units a week so that a whole number can be asked for; and My foods (lp.load's lb), eaten anyway
    outside the meals: a fixed amount, on top of which an 'at least' food may get top-ups and an 'exactly' one may not."""
    for i, k in enumerate(m.keys):
        if not m.unit_g[i]:
            b.var(7 * m.lb[i], 7 * m.cap[i], i, 1 / 7, meta=("pill", k))
            continue
        mine = m.lb[i] > 0
        if mine:
            b.var(m.lb[i], m.lb[i], i, 1.0, meta=("own", k))
        if topup_ok(m, i) and not (mine and m.cap[i] <= m.lb[i]):
            b.var(0.0, np.inf, i, 1.0, meta=("topup", k), pen=TOPUP_EXTRA)


# ---------------- the LP: amounts around your locks ----------------
@dataclass
class Result:
    ok: bool
    cost: float = None              # € a day
    x: np.ndarray = None            # food units (100 g, or tablets) a day
    amounts: dict = field(default_factory=dict)    # (pos, slot) -> grams per serving (per slice for a 'per' slot)
    topups: dict = field(default_factory=dict)     # food key -> units a day, supplements included
    shadow: dict = field(default_factory=dict)     # requirement -> € a day per unit (the duals, > 0 when it binds)
    rc: np.ndarray = None           # reduced cost per food, at this week's duals
    message: str = ""
    obj: float = None               # what the LP minimised: the cost with top-ups at TOPUP_EXTRA x their price
    own: dict = field(default_factory=dict)        # My foods: food key -> units a day, outside the meals
    meal_x: dict = field(default_factory=dict)     # pos -> food units a day that meal brings (its share of the week)
    lab: list = field(default_factory=list)        # the requirement rows (name, side), as lp.rows
    lam: np.ndarray = None          # their duals (<= 0)
    slack: np.ndarray = None        # h - G x per requirement row


@dataclass
class _Problem:
    b: Builder
    vars_: dict
    S: object
    G: np.ndarray
    h: np.ndarray
    lab: list
    A: np.ndarray
    rhs: np.ndarray
    c: np.ndarray
    c_real: np.ndarray


def _build(m, week, overrides=None):
    idx = {k: i for i, k in enumerate(m.keys)}
    b = Builder(m, overrides_for(m, week, overrides))
    vars_ = _all_meals(b, m, week, idx)
    _topups(b, m)
    S, G, h, lab, A_nut, A_x, lo_x, hi_x, c, c_real = b.matrices()
    up, dn = np.isfinite(hi_x), np.isfinite(lo_x)
    return _Problem(b, vars_, S, G, h, lab, np.vstack([A_nut, A_x[up], -A_x[dn]]), np.r_[h, hi_x[up], -lo_x[dn]], c,
                    c_real)


def _lp(P):
    return linprog(P.c, A_ub=P.A, b_ub=P.rhs, bounds=list(zip(P.b.lo, P.b.hi)), method="highs")


def solve(m, week, overrides=None, whole=False):
    """The cheapest amounts for this week: locked slots as they are, unlocked within their range, plus what comes on
    top. whole: supplements in whole units a week (a small MILP, then the LP again with those fixed, for the duals)."""
    P = _build(m, week, overrides)
    res = _lp(P)
    if res.status != 0:
        return Result(False, message=res.message)
    pills = [j for j, mt in enumerate(P.b.meta) if mt and mt[0] == "pill"]
    if whole and any(abs(res.x[j] - round(res.x[j])) > 1e-6 for j in pills):
        r2 = milp(P.c, constraints=LinearConstraint(P.A, -np.inf, P.rhs),
                  integrality=np.array([1 if j in pills else 0 for j in range(len(P.c))]),
                  bounds=Bounds(np.array(P.b.lo, float), np.array(P.b.hi, float)), options={"time_limit": 10})
        if r2.x is not None:
            for j in pills:
                P.b.lo[j] = P.b.hi[j] = float(round(r2.x[j]))
            fixed = _lp(P)
            if fixed.status == 0:
                res = fixed
    return _result(m, week, P, res)


def _result(m, week, P, res):
    z, b = res.x, P.b
    amounts, meal_x = {}, {}
    for pos, js in P.vars_.items():
        ml = week["meals"][pos]
        mx = {}
        for slot, j in js.items():
            per = SLOT[(ml["recipe"], slot)]["per"]
            if per:
                jb = js.get(per)
                slices = 100 * z[jb] / SLICE_G if jb is not None else 0.0
                amounts[(pos, slot)] = 100 * z[j] / slices if slices > 1e-9 else ml["slots"][slot]["g"]
            else:
                amounts[(pos, slot)] = 100 * z[j]
            mx[b.food[j]] = mx.get(b.food[j], 0.0) + b.w[j] * z[j]
        if mx:
            meal_x[pos] = mx
    topups, own = {}, {}
    for j, mt in enumerate(b.meta):
        if mt and mt[0] in ("topup", "pill") and z[j] > 1e-7:
            topups[mt[1]] = topups.get(mt[1], 0.0) + float(z[j] * b.w[j])
        elif mt and mt[0] == "own":
            own[mt[1]] = float(z[j])
    k = P.G.shape[0]
    lam = res.ineqlin.marginals[:k]
    shadow = {}
    for r, (name, _side) in enumerate(P.lab):
        if abs(lam[r]) > 1e-12:
            shadow[name] = shadow.get(name, 0.0) - float(lam[r])
    x = P.S @ z
    return Result(True, float(P.c_real @ z), x, amounts, topups, shadow, m.c - P.G.T @ lam, obj=float(res.fun),
                  own=own, meal_x=meal_x, lab=P.lab, lam=lam, slack=P.h - P.G @ x)


def parts(m, week, r):
    """{part: food units a day}: each meal that's on, 'My foods' and 'Still to add', for the charts by meal. They add
    up to the week's food totals r.x."""
    idx = {k: i for i, k in enumerate(m.keys)}
    out = {}
    for pos in POSITIONS:
        if pos in r.meal_x:
            v = np.zeros(len(m.keys))
            for i, u in r.meal_x[pos].items():
                v[i] += u
            ml = week["meals"][pos]
            out[f"{LABEL[pos]}: {RECIPES[ml['recipe']]['name']}"] = v
    for name, d in (("My foods", r.own), ("Still to add", r.topups)):
        if d:
            v = np.zeros(len(m.keys))
            for k, u in d.items():
                v[idx[k]] += u
            out[name] = v
    return out


def least_miss(m, week):
    """No week meets every limit with these locks: the food totals of the week that misses them by the least (each miss
    relative to its limit, as appcore.why_not does for the plan). None if even that fails."""
    P = _build(m, week)
    k, n = P.G.shape[0], len(P.c)
    energy = next((float(r["lower"]) for r in m.reqs if r["name"] == "energy" and r["lower"]), 2000.0)
    scale = np.where(np.abs(P.h) > 0, np.abs(P.h), energy)
    slack_cols = np.vstack([-np.eye(k), np.zeros((P.A.shape[0] - k, k))])
    res = linprog(np.r_[1e-6 * P.c, 1 / scale], A_ub=np.hstack([P.A, slack_cols]), b_ub=P.rhs,
                  bounds=list(zip(P.b.lo, P.b.hi)) + [(0, None)] * k, method="highs")
    return P.S @ res.x[:n] if res.status == 0 else None


def fixes(m, week, most=3):
    """The smallest changes that make the week possible again: each locked amount unlocked on its own, if that alone
    is enough, with the amount it then gets; the smallest change (relative to the locked amount) first."""
    out = []
    for pos in POSITIONS:
        if is_off(week["meals"][pos]):
            continue
        for slot, st in week["meals"][pos]["slots"].items():
            if not st["lock"] or not st["food"]:
                continue
            w2 = copy.deepcopy(week)
            w2["meals"][pos]["slots"][slot]["lock"] = False
            r = solve(m, w2)
            if r.ok:
                new = r.amounts.get((pos, slot), 0.0)
                out.append({"pos": pos, "slot": slot, "food": st["food"], "old": st["g"], "new": new,
                            "change": abs(new - st["g"]) / max(st["g"], 1.0), "cost": r.cost})
    return sorted(out, key=lambda f: f["change"])[:most]


# ---------------- the suggestion: a MILP ----------------
def _choice_vars(b, m, rid, ranked, idx, count, use, n_max, w, top, keep_food=None):
    """One recipe as a choice: per slot a binary per candidate food and its grams (summed over the evenings it's eaten
    on, `count` of them, at most n_max). Returns {slot: [(key, y, g)]}."""
    out, taken = {}, set()
    for s in RECIPES[rid]["slots"]:
        ranks = ranked(rid, s["slot"])
        cands = ([k for k in ranks if k not in taken] or list(ranks))[:top]     # two toppings: not the same one twice
        taken.update(cands)
        if keep_food and keep_food.get(s["slot"]) in idx and keep_food[s["slot"]] not in cands:
            cands.append(keep_food[s["slot"]])
        if not cands:
            continue
        trio = []
        for k in cands:
            y = b.var(0, 1, integ=1, meta=("y", rid, s["slot"], k))
            g = b.var(0, np.inf, idx[k], w, meta=("g", rid, s["slot"], k))
            trio.append((k, y, g))
        b.row({**{y: 1.0 for _, y, _ in trio}, use: -1.0}, lo=0.0, hi=0.0)
        out[s["slot"]] = trio
    for s in RECIPES[rid]["slots"]:
        if s["slot"] not in out:
            continue
        for k, y, g in out[s["slot"]]:
            lo, hi = span(rid, s["slot"], k)
            if not s["per"]:
                b.row({g: 1.0, count: -hi / 100}, hi=0.0)
                b.row({g: 1.0, y: -hi / 100 * n_max}, hi=0.0)
                if lo > 0:
                    b.row({count: lo / 100, g: -1.0, y: lo / 100 * n_max}, hi=lo / 100 * n_max)
                continue
            base = out.get(s["per"])
            if not base:
                b.hi[g] = 0.0
                continue
            most_base = max(span(rid, s["per"], kb)[1] for kb, _, _ in base) / 100 * n_max
            coef = {gb: 1.0 for _, _, gb in base}
            b.row({g: 1.0, **{gb: -hi / SLICE_G for gb in coef}}, hi=0.0)
            b.row({g: 1.0, y: -hi / SLICE_G * most_base}, hi=0.0)
            if lo > 0:
                big = lo / SLICE_G * most_base
                b.row({**{gb: lo / SLICE_G for gb in coef}, g: -1.0, y: big}, hi=big)
    return out


def suggest(m, variety=VARIETY, keep=None, top=TOP, limit=40, max_repeat=7):
    """The cheapest week of recipes: (week, € a day, status). keep: a week whose meals marked `mine` stay as they are
    (their locks too), and whose meals switched off stay off; everything else is chosen again. At least `variety`
    different dinners, none on more than `max_repeat` evenings."""
    idx = {k: i for i, k in enumerate(m.keys)}
    res0, G, h, lab = lp.solve(m)
    rc = (m.c - G.T @ res0.ineqlin.marginals) if res0.status == 0 else m.c.copy()

    @lru_cache(maxsize=None)
    def ranked(rid, slot):
        return sorted(choices(m, rid, slot), key=lambda k: (rc[idx[k]], m.c[idx[k]]))

    old = (keep or {}).get("meals") or {}
    off = {p for p, ml in old.items() if is_off(ml)}
    kept = {p: ml for p, ml in old.items() if ml.get("mine") and p not in off}
    b = Builder(m, overrides_for(m, {"meals": {p: old[p] for p in off}}))
    for p, ml in kept.items():
        _meal_vars(b, m, p, ml, idx)
    daily = {}
    for p in DAILY:
        if p in kept or p in off:
            continue
        pick = {}
        for rid in recipes_for(MEAL_OF[p]):
            use = b.var(0, 1, integ=1, meta=("use", p, rid))
            pick[rid] = (use, _choice_vars(b, m, rid, ranked, idx, use, use, 1, 1.0, top))
        b.row({u: 1.0 for u, _ in pick.values()}, lo=1.0, hi=1.0)
        daily[p] = pick
    free = [d for d in DAYS if d not in kept and d not in off]
    dinners = {}
    if free:
        E = len(free)
        have = [kept[d]["recipe"] for d in DAYS if d in kept]
        for rid in recipes_for("dinner"):
            most = max(0, min(E, max_repeat - have.count(rid)))
            n = b.var(0, most, integ=1, meta=("n", rid))
            u = b.var(0, 1 if most else 0, integ=1, meta=("u", rid))
            b.row({n: 1.0, u: -float(E)}, hi=0.0)
            b.row({u: 1.0, n: -1.0}, hi=0.0)
            dinners[rid] = (n, u, _choice_vars(b, m, rid, ranked, idx, n, u, E, 1 / 7, top))
        b.row({n: 1.0 for n, _, _ in dinners.values()}, lo=E, hi=E)
        need = min(variety - len(set(have)), E)
        if need > 0:
            b.row({u: 1.0 for rid, (_, u, _) in dinners.items() if rid not in have}, lo=float(need))
    _topups(b, m)
    S, G, h, lab, A_nut, A_x, lo_x, hi_x, c, c_real = b.matrices()
    A = np.vstack([A_nut, A_x])
    r = milp(c, constraints=LinearConstraint(csr_matrix(A), np.r_[np.full(len(h), -np.inf), lo_x], np.r_[h, hi_x]),
             integrality=np.array(b.integ), bounds=Bounds(np.array(b.lo, float), np.array(b.hi, float)),
             options={"time_limit": limit, "mip_rel_gap": 2e-3})
    if r.x is None:
        return None, None, r.message
    z = r.x
    week = {"meals": {p: copy.deepcopy(ml) for p, ml in kept.items()}}
    for p in off:
        week["meals"][p] = copy.deepcopy(old[p])

    def read(trios, count):
        foods, grams = {}, {}
        for slot, trio in trios.items():
            k, _y, g = max(trio, key=lambda t: z[t[1]])
            foods[slot], grams[slot] = k, 100 * z[g] / max(count, 1)
        return foods, grams

    for p, pick in daily.items():
        rid, (use, trios) = max(pick.items(), key=lambda t: z[t[1][0]])
        foods, grams = read(trios, 1)
        for s in RECIPES[rid]["slots"]:
            if s["per"] and s["slot"] in grams:
                slices = grams.get(s["per"], 0.0) / SLICE_G
                grams[s["slot"]] = grams[s["slot"]] / slices if slices > 1e-9 else 0.0
        week["meals"][p] = new_meal(rid, foods, grams)
    counts = {rid: int(round(z[n])) for rid, (n, _, _) in dinners.items() if z[n] > 0.5}
    meals = {rid: new_meal(rid, *read(dinners[rid][2], k)) for rid, k in counts.items()}
    for d, rid in zip(free, spread_out(counts)):
        week["meals"][d] = copy.deepcopy(meals[rid])
    week, best = improve(m, week, skip=set(kept) | off)
    return settle(week, best), best.cost, r.message


def improve(m, week, skip=(), k=3, rounds=2):
    """Local search after the MILP (which only had the best food per slot): in each meal, with the evenings that have
    the same dinner together, try the k foods of each slot with the lowest reduced cost at the week's duals, and keep a
    swap when the week gets cheaper. Meals in `skip` stay as they are. Returns (week, its Result)."""
    best = solve(m, week)
    if not best.ok:
        return week, best
    idx = {key: i for i, key in enumerate(m.keys)}
    for _ in range(rounds):
        changed = False
        groups = {}
        for p in POSITIONS:
            if p not in skip and not is_off(week["meals"][p]):
                groups.setdefault(repr(week["meals"][p]) if p in DAYS else p, []).append(p)
        for ps in groups.values():
            rid = week["meals"][ps[0]]["recipe"]
            for s in RECIPES[rid]["slots"]:
                cur = week["meals"][ps[0]]["slots"][s["slot"]]["food"]
                cands = [f for f in sorted(choices(m, rid, s["slot"]), key=lambda f: best.rc[idx[f]]) if f != cur][:k]
                for f in cands:
                    w2 = copy.deepcopy(week)
                    for p in ps:
                        st = w2["meals"][p]["slots"][s["slot"]]
                        st["food"], st["lock"] = f, False
                    r = solve(m, w2)
                    if r.ok and r.obj < best.obj - 1e-7:
                        week, best, changed = w2, r, True
        if not changed:
            break
    return week, best


def settle(week, r):
    """The week with the solver's amounts written into the unlocked slots (what the sliders show)."""
    week = copy.deepcopy(week)
    if r is None or not r.ok:
        return week
    for (pos, slot), g in r.amounts.items():
        st = week["meals"][pos]["slots"][slot]
        if not st["lock"]:
            st["g"] = round(float(g), 2)
    return week


def spread_out(counts):
    """An order for the evenings: the recipe with the most evenings left first, never the same one twice in a row if
    there's another one left."""
    left, out = dict(counts), []
    while any(left.values()):
        opts = sorted((k for k, v in left.items() if v > 0), key=lambda k: -left[k])
        k = next((o for o in opts if not out or o != out[-1]), opts[0])
        out.append(k)
        left[k] -= 1
    return out


# ---------------- what a change would cost ----------------
def alternatives(m, week, pos, slot):
    """Every food this slot could have, with what the week would cost with it (amount free in its range): [{key,
    cost (€ a day) or None, grams}], cheapest first."""
    rid = week["meals"][pos]["recipe"]
    out = []
    for k in choices(m, rid, slot):
        w2 = copy.deepcopy(week)
        st = w2["meals"][pos]["slots"][slot]
        st["food"], st["lock"] = k, False
        r = solve(m, w2)
        out.append({"key": k, "cost": r.cost if r.ok else None, "grams": r.amounts.get((pos, slot)) if r.ok else None})
    return sorted(out, key=lambda a: (a["cost"] is None, a["cost"] or 0))


def best_foods(m, rid, rc, keep=None):
    """Per slot the food with the lowest reduced cost (at the given duals); a food from `keep` if the slot has it."""
    idx = {k: i for i, k in enumerate(m.keys)}
    out = {}
    for s in RECIPES[rid]["slots"]:
        ch = choices(m, rid, s["slot"])
        mine = [k for k in (keep or {}).values() if k in ch and k not in out.values()]
        fresh = [k for k in ch if k not in out.values()] or ch          # not the same food in two slots, if possible
        out[s["slot"]] = mine[0] if mine else (min(fresh, key=lambda k: (rc[idx[k]], m.c[idx[k]])) if fresh else None)
    return out


def recipe_alternatives(m, week, pos):
    """Every recipe this meal could be, with its best foods at this week's prices and amounts free: [{recipe, cost}]."""
    base = solve(m, week)
    rc = base.rc if base.ok else m.c
    now = {s: st["food"] for s, st in week["meals"][pos]["slots"].items()}
    out = []
    for rid in recipes_for(MEAL_OF[pos]):
        w2 = copy.deepcopy(week)
        w2["meals"][pos] = new_meal(rid, best_foods(m, rid, rc, now))
        r = solve(m, w2)
        out.append({"recipe": rid, "cost": r.cost if r.ok else None, "meal": w2["meals"][pos]})
    return sorted(out, key=lambda a: (a["cost"] is None, a["cost"] or 0))


# ---------------- part 2: the combination grid and the "better changes" list ----------------
def _set_food(week, positions, slot, key, grams=None):
    """The week with this food in this slot at these meals: amount unlocked, or locked at `grams`."""
    w2 = copy.deepcopy(week)
    for p in positions:
        st = w2["meals"][p]["slots"][slot]
        st["food"], st["lock"] = key, grams is not None
        if grams is not None:
            st["g"] = float(grams)
    return w2


def pair_grid(m, week, pos, slot_a, slot_b, n=8):
    """What the week costs with each pair of foods in two slots of one meal, amounts left to the solver: the n foods of
    each slot that are cheapest on their own (alternatives), plus the ones it has now, crossed. Returns
    {"a": [keys], "b": [keys], "cost": [[€ a day or None per b] per a], "base": € a day now}."""
    ml = week["meals"][pos]
    now_a, now_b = ml["slots"][slot_a]["food"], ml["slots"][slot_b]["food"]

    def top(slot, now):
        keys = [x["key"] for x in alternatives(m, week, pos, slot) if x["cost"] is not None][:n]
        return keys if now in keys or now is None else keys[:n - 1] + [now]

    A_, B_ = top(slot_a, now_a), top(slot_b, now_b)
    base = solve(m, week)
    cost = []
    for ka in A_:
        row = []
        for kb in B_:
            r = solve(m, _set_food(_set_food(week, [pos], slot_a, ka), [pos], slot_b, kb))
            row.append(r.cost if r.ok else None)
        cost.append(row)
    return {"a": A_, "b": B_, "cost": cost, "base": base.cost if base.ok else None}


def _groups(week):
    """The meals to change together: each daily meal on its own, and the evenings with the same dinner (recipe and foods)."""
    out = {}
    for p in POSITIONS:
        ml = week["meals"][p]
        if is_off(ml):
            continue
        key = p if p in DAILY else repr((ml["recipe"], sorted((s, st["food"]) for s, st in ml["slots"].items())))
        out.setdefault(key, []).append(p)
    return list(out.values())


NICER = {"protein": ("meat", "fish"), "fruit": ("fruit",)}     # the "costs a bit more" ideas: role -> catalog groups


def better_changes(m, week, k=3, most=10):
    """Single changes worth a look, worked out for the week as it is: in every meal (the evenings with the same dinner
    together) and slot, the k foods with the lowest reduced cost at the week's duals, each solved; the ones that save
    money, most first. And a few that cost a bit more but people like: the cheapest meat and fish for a protein slot,
    the cheapest fresh fruit for a fruit slot, each at its usual portion (locked: an optional slot would otherwise get
    0 g). Returns {"savings": [...], "nicer": [...]}, each change {"positions", "slot", "from", "to", "grams" (None:
    left to the solver), "delta"} with delta in € a week."""
    base = solve(m, week)
    if not base.ok:
        return {"savings": [], "nicer": []}
    idx = {key: i for i, key in enumerate(m.keys)}
    savings, nicer = [], []
    for ps in _groups(week):
        ml = week["meals"][ps[0]]
        rid = ml["recipe"]
        for s in RECIPES[rid]["slots"]:
            cur = ml["slots"][s["slot"]]["food"]
            ch = [f for f in choices(m, rid, s["slot"]) if f != cur]
            if not ch:
                continue
            tried = set()
            for f in sorted(ch, key=lambda f: base.rc[idx[f]])[:k]:
                tried.add(f)
                r = solve(m, _set_food(week, ps, s["slot"], f))
                if r.ok and 7 * (r.cost - base.cost) < -0.005:
                    savings.append({"positions": ps, "slot": s["slot"], "from": cur, "to": f, "grams": None,
                                    "delta": 7 * (r.cost - base.cost)})
            for grp in NICER.get(s["role"], ()):
                fresh = [f for f in ch if FOODS[f]["group"] == grp and f not in tried
                         and not (grp == "fruit" and re.search(r"dried|Prunes", FOODS[f]["name"]))]
                for f in sorted(fresh, key=lambda f: m.c[idx[f]])[:2]:
                    g = portion(s["role"], f)["default"]
                    r = solve(m, _set_food(week, ps, s["slot"], f, g))
                    if r.ok:
                        nicer.append({"positions": ps, "slot": s["slot"], "from": cur, "to": f, "grams": g,
                                      "delta": 7 * (r.cost - base.cost)})
    savings.sort(key=lambda c: c["delta"])
    nicer = sorted((c for c in nicer if c["delta"] >= -0.005), key=lambda c: c["delta"])
    seen, few = set(), []
    for c in nicer:                                      # one idea per meal and slot
        if (tuple(c["positions"]), c["slot"]) not in seen:
            seen.add((tuple(c["positions"]), c["slot"]))
            few.append(c)
    return {"savings": savings[:most], "nicer": few[:5]}


# ---------------- part 2: your own recipes ----------------
MINE = "my_"                    # the id prefix of your own recipes
MEAL_TYPES = ["breakfast", "lunch", "snack", "dinner"]
ROLES = list(dict.fromkeys(r["role"] for r in RULES))


def set_user_recipes(rows):
    """Your own recipes (appcore keeps them in ~/.config/nevo-diet/recipes.json), added to RECIPES and SLOT in place of
    the ones from before. A row is a recipe as in data/recipes.tsv, with its slots as in data/recipe_slots.tsv."""
    for rid in [r for r in RECIPES if r.startswith(MINE)]:
        del RECIPES[rid]
    for key in [k for k in SLOT if k[0].startswith(MINE)]:
        del SLOT[key]
    for r in rows:
        if check_recipe(r):
            continue                                    # a broken recipe is shown in the editor, not used
        rid = r["recipe"]
        RECIPES[rid] = {**r, "meals": set(r["meals"]), "minutes": int(r.get("minutes") or 0),
                        "slots": [dict(s, optional=bool(s.get("optional")), per=s.get("per") or "") for s in r["slots"]]}
        for s in RECIPES[rid]["slots"]:
            SLOT[(rid, s["slot"])] = s


def check_recipe(r):
    """What's wrong with a recipe of yours, in words (empty: nothing)."""
    bad = []
    if not str(r.get("name", "")).strip():
        bad.append("it needs a name")
    if not set(r.get("meals") or ()) & set(MEAL_TYPES):
        bad.append("pick at least one meal it's for")
    names = [str(s.get("slot", "")).strip() for s in r.get("slots") or ()]
    if not names:
        bad.append("it needs at least one part")
    if any(not n for n in names) or len(set(names)) < len(names):
        bad.append("every part needs a name of its own")
    for s in r.get("slots") or ():
        n = s.get("slot") or "?"
        if s.get("role") not in ROLES:
            bad.append(f"'{n}': pick a kind of part")
            continue
        spec = s.get("choices") or ""
        foods = expand(spec) if spec else frozenset()
        if not foods:
            bad.append(f"'{n}': pick at least one food or group")
            continue
        missing = [FOODS[k]["name"] for k in foods if _no_portion(s["role"], k)]
        if missing:
            bad.append(f"'{n}': no portion size for {', '.join(missing[:3])} as {s['role']}")
        if s.get("per") and s["per"] not in names:
            bad.append(f"'{n}': 'per' names a part the recipe doesn't have")
    return bad


def _no_portion(role, key):
    try:
        portion(role, key)
        return False
    except KeyError:
        return True


def copy_recipe(rid, taken=()):
    """A copy of a recipe as one of yours: 'My <name>', with a fresh id."""
    r = RECIPES[rid]
    base = MINE + re.sub(r"\W+", "_", r["name"].lower()).strip("_")
    new, i = base, 2
    while new in RECIPES or new in taken:
        new, i = f"{base}_{i}", i + 1
    return {"recipe": new, "name": "My " + r["name"][0].lower() + r["name"][1:], "meals": sorted(r["meals"]),
            "cuisine": r["cuisine"], "minutes": r["minutes"], "how": r["how"], "spices": r["spices"],
            "slots": [{"slot": s["slot"], "role": s["role"], "choices": s["choices"], "optional": s["optional"],
                       "per": s["per"]} for s in r["slots"]]}


@lru_cache(maxsize=1)
def choice_options():
    """What a part of your recipe can hold, for the editor: (token, label) for the named groups, the kinds and the foods."""
    out = [(f"@{k}", f"{k}: {n}") for k, n in ((r["set"], r["note"]) for r in _tsv("data/recipe_sets.tsv"))]
    out += [(f"kind:{k}", f"{k} (kind, {K.COUNT[k]} foods)") for k in K.KINDS if k != "supplements"]
    out += [(k, f["name"]) for k, f in sorted(FOODS.items(), key=lambda t: t[1]["name"])]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chain", default="ah")
    ap.add_argument("--profile", default="avg_man")
    ap.add_argument("--variety", type=int, default=VARIETY)
    a = ap.parse_args()
    import time
    m = lp.load(chain=a.chain, profile=a.profile)
    print("bad specs:", check())
    t = time.time()
    week, cost, msg = suggest(m, a.variety)
    print(f"suggestion: €{cost:.2f}/day ({time.time() - t:.1f} s, {msg}); plain LP €{lp.solve(m)[0].fun:.2f}/day")
    r = solve(m, week)
    print(f"LP on it: €{r.cost:.2f}/day")
    for p in POSITIONS:
        ml = week["meals"][p]
        print(f"{LABEL[p]:<10} {RECIPES[ml['recipe']]['name']}: " +
              ", ".join(f"{FOODS[st['food']]['name'][:22]} {r.amounts.get((p, s), 0):.0f} g"
                        for s, st in ml["slots"].items() if st["food"] and r.amounts.get((p, s), 0) > 0.5))
    print("top-ups:", ", ".join(f"{k} {100 * v:.0f} g" if m.unit_g[m.keys.index(k)] else f"{k} {v:.2f}"
                                for k, v in sorted(r.topups.items(), key=lambda t: -t[1])))


if __name__ == "__main__":
    main()
