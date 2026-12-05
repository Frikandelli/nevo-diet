"""Nutrients: what is in the diet, and where it comes from. Follows the mode: your week in plan mode (by food or by
meal), else the pure LP. Every chart has its numbers and downloads under it; the full table is at the bottom."""
import streamlit as st

import ui

c = ui.ctx()
C, src, theme, ss = ui.C, c.src, c.theme, c.ss

st.title("Nutrients")
st.caption(f"{c.describe()} · the charts describe **{c.src_tag}**")
if c.plan and src is not c.W:
    st.info("Your week doesn't meet every limit right now (the Plan page says why), so these charts show the pure LP.")

if not src["ok"]:
    st.error("No adequate diet with these settings, so there is nothing to chart. The Plan page says what's in the way.")
else:
    week = src is c.W
    by_meal = False
    if week:
        by_meal = st.radio("Show where it comes from", ["by food", "by meal"], horizontal=True, key="nutrients_by",
                           help="By meal: breakfast, lunch, snacks, each dinner, My foods and what's still to add, so "
                                "you see which meal gives your iron. Nutrients are per day on average over the week; "
                                "money is per week.") == "by meal"
    who = "meal" if by_meal else "food"
    ui.contents([("Minimums", "minimums"), ("Maximums", "maximums"), (f"Vitamins and minerals per {who}", "per-food"),
                 (f"Energy and macros per {who}", "macros"), ("Where the money goes", "money"), ("Every nutrient", "table")])
    binding = ui.limit_state_binding(src)

    ui.heading("Minimums: how much of each is met", "minimums")
    ui.chart_block(C.coverage(src["reqs"], theme, binding),
                   [{k: r[k] for k in ("nutrient", "intake", "unit", "lower", "upper", "pct_lower", "ok")} for r in src["reqs"] if r["lower"]],
                   "minimums", "Blue bars sit on the 100% line: those minimums set the price (they bind). Grey: met with room to "
                               "spare. Red ✗: missed. Bars stop at 400%." +
                               (" Per day, on average over your week." if week else ""), ("nevo", "limits"))

    ui.heading("Maximums: how close the diet comes to each upper limit", "maximums")
    ui.chart_block(C.maximums(src["reqs"], theme, binding),
                   [{k: r[k] for k in ("nutrient", "intake", "unit", "upper", "pct_upper", "ok")} for r in src["reqs"] if r["upper"]],
                   "maximums", "Upper limits: salt, saturated fat, free sugars, trans fat, the safe upper levels of vitamins "
                               "and minerals, and your own limits on foods ('limit: ...', if you set any). Blue: the maximum "
                               "sets the price. Red ✗: over it. A full bar here is not a goal.",
                   ("nevo", "limits"))

    cov = src["by_meal"] if by_meal else src["by_food"]
    ui.heading(f"Which {who} gives which vitamin and mineral", "per-food")
    ui.chart_block(C.food_coverage(cov, theme), cov, f"{who}_x_vitamins_minerals",
                   f"Each cell: how much of that vitamin or mineral this {who} gives, as % of the daily minimum"
                   + (" (per day, on average over the week: a dinner counts for a seventh)" if week else "") +
                   ". Hover for the amounts. Columns marked (max) only have an upper limit, so there a full cell is not a "
                   "good thing. Every limited nutrient has a column, also one the diet has (almost) none of.",
                   ("nevo", "limits"))

    mac = src["macros_meal"] if by_meal else src["macros"]
    ui.heading("Where the energy and macros come from", "macros")
    ui.chart_block(C.macro_split(mac, theme), mac, f"{who}_x_macros",
                   f"Each column is the day's total (in its header) split over the {who}s, so a column adds up to 100%. "
                   "Every macro keeps its column, also at 0 g (free sugars are often 0: the cheapest diet has no sugar, "
                   f"honey or juice). Sorted by how much energy each {who} gives. Hover for the grams and, for protein, "
                   "carbohydrate and fat, the % of the day's energy (4 kcal/g, fat 9).", ("nevo",))

    ui.heading("Where the money goes", "money")
    if week:
        items = src["money_meal"] if by_meal else src["money_food"]
        note = (f"Your week, € per week per {who}, as eaten (the till price, in whole packs, is on the Plan page: "
                f"€{src['till_week']:.2f} a week).")
    else:
        items = [{"item": b["food"], "eur": b["eur_day"]} for b in c.pure["basket"]]
        note = "The basket per day. Labels: each food's share of the total."
    ui.chart_block(C.money(items, theme, per=c.per), items, "money", note, ("prices",))

    ui.heading("Every nutrient", "table")
    ui.nutrient_summary(src["reqs"], src.get("binding", ()))
    ui.nutrient_table(src["reqs"], "nutrients", src.get("binding", ()))
    ui.sources("nevo", "limits", "amino", "cooking", *(["week"] if week else []))
