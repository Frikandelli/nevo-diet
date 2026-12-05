"""Why this diet: the linear program behind the plan, through its dual. What each food is worth, what each food pays for,
what each limit costs, how the cost grows, how much room there is, what replaces what, and every chain. In plan mode the
charts explain your week (its own LP: the same limits, foods in recipe slots), except wiggle room and what replaces what,
which stay about the pure diet and say so."""
import streamlit as st

import appcore as A
import ui

c = ui.ctx()
C, ss, theme, pure = ui.C, c.ss, c.theme, c.pure
week = c.plan and c.W is not None and c.W["ok"]

st.title("Why this diet")
st.caption(c.describe() + (" · the charts explain **your week**, except the two that say they're about the pure diet"
                           if week else " · every chart here explains the pure linear program"))
st.markdown(
    "The plan is the optimum of a linear program: choose grams $x \\ge 0$ of each food to minimise the cost $c \\cdot x$ "
    "subject to every limit, $G x \\le h$ (a minimum is a row with a minus sign). Its **dual** gives every limit a "
    "**shadow price** $y_j \\ge 0$: what the cheapest diet would save per unit if that limit were relaxed. "
    "At the optimum each food in the diet is worth exactly its price at those shadow prices, and no food is worth more "
    "than its price. The charts below read the diet off that duality.")
if week:
    st.info("**Your week is a linear program too:** the same limits, but every food sits in a slot of a recipe with a "
            "portion range, and your locks fix amounts. So a food can be in your week although it's worth less than it "
            "costs (a recipe or a lock keeps it in), or stay below what would pay (a portion maximum holds it back): "
            "that difference is its own colour in *What each food pays for*. Money is per week here.")
elif c.plan:
    st.info("Your week doesn't meet every limit right now (the Plan page says why), so these charts explain the pure LP.")
if ss.food_cost and not week:
    st.caption(f"The cost per food (€{ss.food_cost:.2f}) only picks which foods are in. 'Why each food is in the basket' "
               "uses the plan's basket; the other charts use the plain LP without that cost, so they can show a few more foods.")
if c.own:
    st.caption("Your own foods are fixed amounts, not choices of the LP: the price split leaves them out (pure) or shows "
               "them as kept in by My foods (your week), and the removal tree never removes them.")

if not pure["ok"] and not week:
    st.error("No adequate diet with these settings, so there is nothing to explain. The Plan page says what's in the way.")
else:
    PURE = " (the pure diet)" if week else ""
    ui.contents([("What each food is worth", "worth"), ("What each food pays for", "price-split"),
                 ("What each limit costs", "limit-costs"), ("Cost curves", "cost-curves"), ("Wiggle room" + PURE, "wiggle"),
                 ("What replaces what" + PURE, "removal"), ("Every chain", "chains")])
    X = A.week_explain(**c.week_kw, week=c.W["week"]) if week else None
    if week and not X["ok"]:
        week, X = False, None

    ui.heading("What each food is worth to " + ("your week" if week else "this diet"), "worth")
    rows_w = X["worth"] if week else A.worth(**c.lp_kw)["rows"]
    shown = [r for r in rows_w if r["worth"] > 1e-4]
    ui.chart_block(C.worth(rows_w, theme), rows_w, "food_worth",
                   "Every food at this chain: its price (across) against its worth (up), both per 100 g. Worth = Σ shadow "
                   "price × the food's content of that nutrient, so it is what the food's nutrients would cost bought "
                   "elsewhere in the diet. The foods in the diet sit on the dashed line (worth = price); every other food "
                   "sits below it, by its reduced cost: the price drop it needs before it would enter. That no point is above "
                   "the line is exactly what makes this diet the cheapest (dual feasibility)."
                   + (" In your week a food in a recipe can sit off the line: a minimum portion or a lock keeps it in "
                      "below it, a portion maximum holds it back above it." if week else "")
                   + (f" {len(rows_w) - len(shown)} foods are worth nothing to this diet and aren't drawn." if len(shown) < len(rows_w) else ""),
                   ("nevo", "prices", "limits", "model"))

    ui.heading("What each food pays for", "price-split")
    shares = X["shares"] if week else pure["shares"]
    if shares:
        ch3, agg = C.price_split(shares, theme)
        ui.chart_block(ch3, agg.drop(columns=["order"]), "price_split",
                       "At the optimum a food's price splits exactly over the limits it helps meet: price = Σ shadow price × "
                       "content. So each bar is the food's price, divided by what it pays for: its first colour is the "
                       "main reason it's in the diet. The seven limits that pay for the most get a colour, the rest is "
                       "'other' (the tooltip names them). "
                       + ("These are the foods in your week; 'your recipe, lock or My foods' is the part of a price "
                          "that nothing in the diet pays for, and 'portion maximum' what a food would be worth beyond its "
                          "price if its portion could grow." if week else "These are the plan's basket foods."),
                       ("nevo", "prices", "limits", "model"))
    else:
        st.caption("Your own foods are the whole basket, so there's nothing for the LP to explain.")

    ui.heading("What each limit costs", "limit-costs")
    L = X["limit_costs"] if week else A.limit_costs(**c.lp_kw)["rows"]
    if L:
        ui.chart_block(C.limit_costs(L, theme, per=c.per), L, "limit_costs",
                       "Only the limits that set the price (the binding ones) are here: every other limit could move 10% "
                       "without changing anything. Each one is solved again 10% looser (blue, what it saves) and 10% stricter "
                       "(orange, what it costs)" + (", with everything you set in your week staying as it is" if week else "")
                       + ". The two differ when the basket changes on the way; the tooltip has the shadow-price estimate, "
                       "which assumes it doesn't.", ("limits", "model"))

    ui.heading("Cost curves: what pushing one minimum up costs", "cost-curves")
    reqs = c.W["reqs"] if week else pure["reqs"]
    lows = [r for r in reqs if r["lower"] and r["kind"] == "abs"]
    names = {r["name"]: r["nutrient"] for r in lows}
    pick = st.multiselect("Minimums to push up (at most 4)", list(names), format_func=names.get,
                          default=[n for n in ("protein", "calcium", "vitC", "fibre") if n in names],
                          max_selections=4, key="curve_pick")
    pts = []
    for n in pick:
        pts += (A.week_cost_curve(**c.week_kw, week=c.W["week"], req=n) if week else A.cost_curve(**c.lp_kw, req=n))["points"]
    if pts:
        ui.chart_block(C.cost_curves(pts, theme, ss.budget * (7 if week else 1), per=c.per), pts, "cost_curves",
                       ("Your week's" if week else "The cheapest diet's") + " price as one minimum is raised to 125%, 150% "
                       "... 400% of the norm. The slope at 100% is that minimum's shadow price; flat means it doesn't bind "
                       "yet. Each curve is piecewise linear and convex: every kink is a new basket. The dashed line is your "
                       "budget.", ("limits", "model"))

    if pure["ok"]:
        ui.heading("Wiggle room: how much each food can vary for at most 5% more" + PURE, "wiggle")
        Wg = A.wiggle(**c.lp_kw)
        n_in = sum(r["in_diet"] for r in Wg["rows"])
        ui.chart_block(C.wiggle(Wg["rows"], theme), Wg["rows"], "wiggle_room",
                       ("About the pure diet, not your week: your week's room is in the ⇄ lists on the Plan page. " if week
                        else "") +
                       f"Grey bar: the grams a food can take in some adequate diet costing at most 5% more than the cheapest "
                       f"(the near-optimal part of the polytope, one or two LPs per food). Dot: the cheapest diet. "
                       f"{len(Wg['rows'])} foods can be part of such a diet; shown are the {n_in} in the cheapest diet and the "
                       "25 others that can go furthest. The table has all of them.", ("model",))

        ui.heading("What replaces what" + PURE, "removal")
        RM = A.removal(**c.lp_kw)
        ch5, df5 = C.removal(RM["nodes"], theme)
        bad = [" / ".join(n_["path"]) for n_ in RM["nodes"] if n_["infeasible"]]
        ui.chart_block(ch5, df5.drop(columns=["row"]), "removal_tree",
                       ("About the pure diet, not your week. " if week else "") +
                       "Take the biggest food out of the cheapest diet and solve again; then do the same in the new diet: three "
                       "levels, three branches each. Each bar is how much dearer that diet is than the cheapest. Hover for what "
                       "replaced the removed food." + (f" No adequate diet is left after removing: {'; '.join(bad)}." if bad else ""),
                       ("model",))

    ui.heading("The same " + ("week" if week else "diet") + " at every chain", "chains")
    if week:
        rows_ = A.week_chains(**ui.week_chain_kw(c.week_kw), week=c.week())["rows"]
        what, mixed = "your week as it is (a food a chain doesn't sell swapped for its cheapest alternative)", None
    else:
        rows_ = (c.ranking or A.chain_prices(**c.pure_rank_kw))["rows"]
        what = "the pure LP" + (" with the cost per food" if ss.food_cost else "")
        mixed = A.pure(**{**c.pure_kw, "chain": A.ALL_CHAINS})
    rows_ = [{**r, "name": ui.chain_name(r["chain"])} for r in rows_]
    big = [r for r in rows_ if r["chain"] not in ("poiesz", "vomar")]
    ui.chart_block(C.chain_costs(big, c.chain, theme, mixed["cost"] if mixed and mixed["ok"] else None, per=c.per), rows_,
                   "chains", f"Your settings at each chain, as {what}. Poiesz and Vomar sell few products online, so "
                   "they're only in the table. A missing chain has no adequate " + ("week" if week else "diet") +
                   " with these settings." + ("" if week else " The dashed line takes every food from the chain that sells "
                                                              "it cheapest: no single shop gets there."),
                   ("prices",))
    ui.sources("nevo", "prices", "limits", "model", *(["week"] if week else []))
