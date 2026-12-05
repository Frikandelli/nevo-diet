"""Plan mode on the Plan page: your week of recipes, with sliders, locks and what every change costs.

week.py does the maths; appcore.week_* caches it; ui.Ctx.W is the week as every page sees it. The week is saved on this
computer (~/.config/nevo-diet/week.json), on every change."""
import copy

import pandas as pd
import streamlit as st

import appcore as A
import ui

W = A.W


def eur(v, sign=False):
    if v is None:
        return ""
    return (("+" if v >= 0.005 else "−" if v <= -0.005 else "±") if sign else "") + f"€{abs(v):.2f}"


def render(c):
    ss, chain = c.ss, c.chain
    if not c.week_kw:
        st.info("Pick a chain in the sidebar: a week of meals is bought at one chain.")
        return
    if c.W is None:
        st.error("No week of recipes meets every limit with these settings. Check the pure plan (sidebar: *pure*): if "
                 "there's none there either, a ✗, tick or limit stands in the way.")
        return
    kw, V = c.week_kw, c.W
    week = V["week"]
    ss["_week_shown"] = week
    variety, max_repeat = A.week_rules(ss.week)
    units = bool(ss.week.get("units", True))

    def save(w):
        ss.week = w
        A.save_week(w)

    def shown():
        """The week as the page shows it (unavailable foods replaced): what a change starts from."""
        return copy.deepcopy(ss["_week_shown"])

    def options(w):
        return {k: ss.week[k] for k in ("variety", "max_repeat", "units") if k in ss.week} | {
            k: w[k] for k in ("variety", "max_repeat", "units") if k in w}

    # ---------------- callbacks: each change marks the meal as yours and is saved at once ----------------
    def resuggest(keep, var=None, rep=None):
        var = variety if var is None else var
        rep = max_repeat if rep is None else rep
        s = A.week_suggest(**kw, variety=var, max_repeat=rep, keep=keep)
        if s["ok"]:
            save({**s["week"], **options(keep), "variety": var, "max_repeat": rep})
        else:
            ss.wk_msg = f"No week found with these rules around your changes ({s['message']})."

    def on_rules():
        resuggest(shown(), int(ss.wk_variety), int(ss.wk_repeat))

    def on_units():
        w = shown()
        w.update(options(w), units=bool(ss.wk_units))
        save(w)

    def edit(pos, fn):
        w = shown()
        w.update(options(w))
        fn(w["meals"][pos])
        w["meals"][pos]["mine"] = True
        save(w)

    def on_food(pos, slot):
        def f(ml):
            ml["slots"][slot]["food"], ml["slots"][slot]["lock"] = ss[f"wk_food_{pos}_{slot}"], False
        edit(pos, f)

    def on_amount(pos, slot, scale):
        def f(ml):
            ml["slots"][slot]["g"], ml["slots"][slot]["lock"] = float(ss[f"wk_g_{pos}_{slot}"]) * scale, True
        edit(pos, f)

    def on_lock(pos, slot, g):
        def f(ml):
            ml["slots"][slot]["lock"], ml["slots"][slot]["g"] = bool(ss[f"wk_lock_{pos}_{slot}"]), g
        edit(pos, f)

    def on_off(pos):
        def f(ml):
            ml["off"] = not ss[f"wk_on_{pos}"]
        edit(pos, f)

    def on_portion(pos, amounts):
        k = ss[f"wk_portion_{pos}"] / 100

        def f(ml):
            for slot, g in amounts.items():
                ml["slots"][slot]["g"], ml["slots"][slot]["lock"] = g * k, True
        edit(pos, f)

    def on_recipe(pos):
        w = shown()
        rid = ss[f"wk_recipe_{pos}"]
        m = A.week_model(**kw)
        r = W.solve(m, w)
        now = {s_: st_["food"] for s_, st_ in w["meals"][pos]["slots"].items()}
        edit(pos, lambda ml: ml.update(W.new_meal(rid, W.best_foods(m, rid, r.rc if r.ok else m.c, now))))

    def use_food(pos, slot, key):
        def f(ml):
            ml["slots"][slot]["food"], ml["slots"][slot]["lock"] = key, False
        edit(pos, f)
        ss.wk_alt = None

    def use_meal(pos, meal):
        edit(pos, lambda ml: ml.update(copy.deepcopy(meal)))
        ss.wk_cmp = None

    def unlock(pos, slot):
        w = shown()
        w["meals"][pos]["slots"][slot]["lock"] = False
        save(w)

    def unlock_all():
        w = shown()
        for ml in w["meals"].values():
            for st_ in ml["slots"].values():
                st_["lock"] = False
        save(w)

    def start_again():
        s = A.week_suggest(**kw, variety=variety, max_repeat=max_repeat)
        if s["ok"]:
            save({**s["week"], "variety": variety, "max_repeat": max_repeat, "units": units})
        ss.wk_alt = ss.wk_cmp = None

    def pick_row():
        rows_ = ss.wk_overview.selection.rows
        if rows_:
            ss.wk_pos = W.POSITIONS[rows_[0]]

    def use_pair(pos, slot_a, key_a, slot_b, key_b):
        def f(ml):
            for slot, key in ((slot_a, key_a), (slot_b, key_b)):
                ml["slots"][slot]["food"], ml["slots"][slot]["lock"] = key, False
        edit(pos, f)

    def apply_change(ch):
        w = shown()
        for p in ch["positions"]:
            st_ = w["meals"][p]["slots"][ch["slot"]]
            st_["food"], st_["lock"] = ch["to"], ch["grams"] is not None
            if ch["grams"] is not None:
                st_["g"] = float(ch["grams"])
            w["meals"][p]["mine"] = True
        save(w)

    def copy_mine(rid):
        rows_ = A.load_recipes()
        new = W.copy_recipe(rid, taken=[r["recipe"] for r in rows_])
        A.save_recipes(rows_ + [new])
        ss.rec_pick, ss.rec_v = new["recipe"], ss.get("rec_v", 0) + 1

    cb = {"food": on_food, "amount": on_amount, "lock": on_lock, "portion": on_portion, "use_food": use_food,
          "use_meal": use_meal, "use_pair": use_pair}

    for n in V["notes"]:
        st.info(n, icon=":material/swap_horiz:")
    if ss.get("wk_msg"):
        st.warning(ss.pop("wk_msg"))

    # ---------------- the price, and how it compares with the raw cheapest diet ----------------
    if V["ok"]:
        t = st.columns(4)
        ui.tile(t[0], "This week", eur(V["cost_week"]), f"{eur(V['cost'])} a day, what you eat",
                help="What the food in your meals, My foods, the still-to-add list and the supplements costs: the grams "
                     "you eat at the chain's price per 100 g.")
        ui.tile(t[1], "At the till", eur(V["till_week"]), "a week, in whole packs",
                help="Whole packs: fresh food bought every week (every 2 or 4 weeks if it keeps), pantry food one pack "
                     "every so many weeks (spread over those weeks). The rest of a pack stays for next week.")
        over = V["cost_week"] - 7 * ss.budget
        ui.tile(t[2], "Budget", "within budget" if over <= 0 else f"€{over:.2f} over", f"budget €{7 * ss.budget:.2f} a week")
        missed = [r for r in V["reqs"] if not r["ok"]]
        ui.tile(t[3], "Limits met", f"{len(V['reqs']) - len(missed)} of {len(V['reqs'])}",
                f"{V['out']} evening{'s' if V['out'] != 1 else ''} out" if V["out"] else "")
        if V["free_pills"]:
            st.warning("⚠ This price assumes free supplement(s): " + ", ".join(V["free_pills"]) +
                       ". Give them a price on the Supplements page.")
    else:
        st.error("**No week meets every limit with your locks.** The week below misses: " +
                 "; ".join(f"{x['nutrient']} {x['intake']:,.4g} {x['unit']} ({x['side']} {x['limit']:,.4g})"
                           for x in V["misses"]) + ".")
        if V["fixes"]:
            st.markdown("**The smallest fix:** unlock one of these amounts (the solver then sets it):")
            for f in V["fixes"]:
                st.button(f"Unlock {A.label(f['food'])} at {W.LABEL[f['pos']].lower()} ({f['old']:.0f} g → "
                          f"{f['new']:.0f} g)", key=f"wk_fix_{f['pos']}_{f['slot']}", on_click=unlock,
                          args=(f["pos"], f["slot"]))
        else:
            st.markdown("Unlocking a single amount isn't enough: unlock more (**Unlock all amounts** below), switch a "
                        "meal back on, or change a food.")

    with st.container(border=True):
        st.markdown("**How this week compares with the raw cheapest diet**")
        with st.spinner("Comparing with the cheapest week without the variety rules (about 10 s, only once) ..."):
            cmp = A.week_compare(**kw, variety=variety, max_repeat=max_repeat)
        if cmp["raw"] is not None and cmp["recipes"] is not None and cmp["variety"] is not None:
            now = V["cost"] if V["ok"] else None
            rec = max(cmp["recipes"], cmp["raw"])
            var = max(cmp["variety"], rec)
            rule = f"at least {variety} different dinners" + (f", none more than {max_repeat}×" if max_repeat < 7 else "")
            rows_ = [("Raw cheapest diet: any food in any amount (pure mode)", eur(7 * cmp["raw"])),
                     ("+ eaten as meals from recipes, in normal portions", eur(7 * (rec - cmp["raw"]), True)),
                     (f"+ {rule}", eur(7 * (var - rec), True)),
                     ("+ your changes (recipes, foods, amounts, meals off)",
                      eur(7 * (now - var), True) if now is not None else "no week"),
                     ("= this week, what you eat", eur(7 * now) if now is not None else "no week")]
            st.table(pd.DataFrame(rows_, columns=["", "€ a week"]).set_index(""))
            st.caption("What the suggestion chose to get there: every meal is a recipe, each amount within its portion "
                       "range (RIVM Portie-online weights, ranges estimated), herbs and spices free; foods on top of the "
                       "meals ('still to add') count double for the solver, so the meals carry the food; and the "
                       "dinner rules below. Your changes are everything you set yourself.")
        b = st.columns([1, 1, 1, 1])
        ss.wk_variety, ss.wk_repeat = variety, max_repeat
        b[0].number_input("Different dinners, at least", min_value=1, max_value=7, step=1, key="wk_variety",
                          on_change=on_rules,
                          help="The suggestion has at least this many different dinners a week. Changing it suggests "
                               "the meals you haven't changed again. You can always pick the same dinner every evening "
                               "yourself.")
        b[1].number_input("No dinner more than … evenings", min_value=1, max_value=7, step=1, key="wk_repeat",
                          on_change=on_rules, help="7 = no limit. Changing it suggests the meals you haven't changed again.")
        ss.wk_units = units
        b[2].toggle("Slide in slices, eggs, glasses ...", key="wk_units", on_change=on_units,
                    help="Off: every slider in grams.")
        with b[3].popover("Start again", icon=":material/restart_alt:", width="stretch"):
            st.markdown("Back to the cheapest suggestion: forgets every change you made to this week.")
            st.button("Yes, start again", on_click=start_again, type="primary")
        b2 = st.columns(2)
        b2[0].button("Suggest the meals I haven't changed again", on_click=resuggest, args=(shown(),),
                     width="stretch", help="Keeps every meal you changed (and its locks) and the meals you switched "
                                            "off; chooses the rest again around them, as cheaply as possible.")
        b2[1].button("Unlock all amounts", on_click=unlock_all, width="stretch",
                     help="Every amount back to the solver. Your recipes and foods stay.")

    # ---------------- the week at a glance: click a meal to change it ----------------
    st.subheader("Your week", anchor="week")
    over = []
    for ml in V["meals"]:
        what = "eating out" if ml["off"] and ml["pos"] in W.DAYS else "skipped" if ml["off"] else \
            " · ".join(f"{s['name']} {s['total']:.0f} g" for s in ml["slots"] if s["food"] and s["total"] >= 0.5)
        over.append({"meal": ml["label"], "recipe": "" if ml["off"] else ml["name"], "what's in it (a serving)": what,
                     "€ a week": None if ml["off"] else ml["eur_week"], "yours": "✎" if ml["mine"] else ""})
    st.dataframe(pd.DataFrame(over), hide_index=True, width="stretch", on_select=pick_row, selection_mode="single-row",
                 key="wk_overview", row_height=38,
                 column_config={"meal": st.column_config.TextColumn(width="small"),
                                "recipe": st.column_config.TextColumn(width="medium"),
                                "what's in it (a serving)": st.column_config.TextColumn(width="large"),
                                "€ a week": st.column_config.NumberColumn(format="€%.2f", width="small",
                                                                          help="Breakfast, lunch and snacks: 7 times"),
                                "yours": st.column_config.TextColumn(width="small", help="✎: a meal you changed")})
    st.caption("**Click a meal** to open it below, with every food and amount in full.")

    # ---------------- change one meal ----------------
    if ss.get("wk_pos") not in W.POSITIONS:
        ss.wk_pos = "mon"
    st.radio("Meal", W.POSITIONS, format_func=lambda p: W.LABEL[p][:3] if p in W.DAYS else W.LABEL[p], key="wk_pos",
             horizontal=True, label_visibility="collapsed")
    pos = ss.wk_pos
    ml = next(x for x in V["meals"] if x["pos"] == pos)
    m = A.week_model(**kw)
    with st.container(border=True):
        h = st.columns([3, 1, 1, 1], vertical_alignment="bottom")
        ss[f"wk_on_{pos}"] = not ml["off"]
        h[1].toggle("At home" if pos in W.DAYS else "I eat this", key=f"wk_on_{pos}", on_change=on_off, args=(pos,),
                    help=("Off: eating out. That evening's calories (a third of a day) come off the week's target; "
                          "every vitamin and mineral is still covered by the meals at home.") if pos in W.DAYS else
                    "Off: you skip this meal every day; the other meals cover what it gave.")
        if ml["off"]:
            h[0].markdown(f"**{ml['label']}:** " + ("eating out." if pos in W.DAYS else "skipped."))
        else:
            opts = W.recipes_for(W.MEAL_OF[pos])
            ss[f"wk_recipe_{pos}"] = ml["recipe"]
            h[0].selectbox(f"{ml['label']}: recipe", opts, format_func=lambda r: W.RECIPES[r]["name"],
                           key=f"wk_recipe_{pos}", on_change=on_recipe, args=(pos,))
            if h[2].button("Compare recipes", key=f"wk_cmpbtn_{pos}", width="stretch"):
                ss.wk_cmp = pos
            h[3].button("Copy as my recipe", key=f"wk_copy_{pos}", on_click=copy_mine, args=(ml["recipe"],),
                        width="stretch", help="A copy of this recipe under *My recipes* below, to change as you like.")
        if not ml["off"]:
            meal_editor(c, kw, V, week, ml, pos, m, units, cb)

    better_block(c, kw, week, apply_change)
    recipes_block(c)

    # ---------------- still to add, My foods, every chain, nutrients, shopping ----------------
    if V["ok"]:
        st.subheader("Still to add", anchor="still-to-add")
        if V["topups"]:
            st.caption("What the meals don't cover, on top of them: the solver's cheapest way to close the gap. 'Goes "
                       "with' says where it fits. Move a slider or change a food and this list changes.")
            ui.table(pd.DataFrame([{"food": x["food"], "amount": x["amount"], "goes with": x["where"],
                                    "€ a week": x["eur_week"]} for x in V["topups"]]), "week_topups",
                     fmt={"€ a week": lambda v: f"€{v:.2f}"},
                     column_config={"food": st.column_config.TextColumn(width="large")})
        else:
            st.caption("Nothing: the meals cover every limit.")
        if V["own"]:
            st.markdown("**My foods** · eaten anyway, outside the meals (set them above):")
            ui.table(pd.DataFrame(V["own"]), "week_my_foods", fmt={"€ a week": lambda v: f"€{v:.2f}"})
        with st.expander("Your week at every chain"):
            with st.spinner("Pricing your week at every chain ..."):
                # The saved week, not the one fixed for this chain: what "cheapest chain" ranks too (same cache entry).
                CH = A.week_chains(**ui.week_chain_kw(kw), week=c.week())
            rows_ = [{"chain": ui.chain_name(r["chain"]) + (" ← now" if r["chain"] == chain else ""),
                      "€ a week (what you eat)": r["cost"], "€ a week at the till": r["till"],
                      "foods swapped": r["swapped"]}
                     for r in sorted(CH["rows"], key=A._till_order)]
            money = lambda v: f"€{v:.2f}"
            ui.table(pd.DataFrame(rows_), "week_chains", fmt={"€ a week (what you eat)": money,
                                                              "€ a week at the till": money})
            st.caption("Your week as it is, at each chain's prices, cheapest at the till first: whole packs differ per "
                       "chain, so the order can differ from what you eat. A food a chain doesn't sell is swapped for that "
                       "chain's cheapest food for the same part of the recipe ('foods swapped'). " +
                       ("*Cheapest chain* (sidebar) takes the top row and follows your changes."
                        if ss.chain == A.CHEAPEST else
                        "Pick a chain in the sidebar to move your week there, or *cheapest chain (automatic)* to take "
                        "the top row and follow your changes."))
        ui.nutrient_summary(V["reqs"], V["binding"])
        with st.expander("Every limit, per day on average"):
            ui.nutrient_table(V["reqs"], "week_nutrients", V["binding"])
        st.page_link("views/nutrients.py", label="Charts: what each meal and each food gives", icon=":material/nutrition:")
        st.subheader("Shopping list", anchor="shopping-list")
        st.caption(f"At {ui.chain_name(chain)}. The till price per week counts fresh packs as bought and spreads pantry "
                   "packs over the weeks they last.")
        ui.table(pd.DataFrame(V["shopping"]), "week_shopping",
                 fmt={"€ a week at the till": lambda v: f"€{v:.2f}", "€ a week eaten": lambda v: f"€{v:.2f}"},
                 column_config={"product": st.column_config.TextColumn(width="large")})
        st.download_button("The whole plan (ZIP)", data=ui.plan_zip(c), file_name="nevo-diet-week.zip",
                           mime="application/zip", key="dl_week_zip", on_click="ignore", icon=":material/folder_zip:",
                           type="tertiary", help="Your meals, still to add, the shopping list, the nutrients by food and "
                                                 "by meal as CSV, your week file, the settings, and a README with the "
                                                 "sources.")
    elif V["reqs"]:
        with st.expander("Every limit in the closest week"):
            ui.nutrient_table(V["reqs"], "week_nutrients")
    ui.sources("nevo", "prices", "limits", "portions")


def meal_editor(c, kw, V, week, ml, pos, m, units, cb):
    ss = c.ss
    st.caption(f"**How:** {ml['how']}" + (f" **Spices (free):** {ml['spices']}." if ml["spices"] else "") +
               (f" About {ml['minutes']} minutes hands-on." if ml["minutes"] else "") +
               (" Amounts are per evening." if pos in W.DAYS else " Amounts are per day."))
    if ss.get("wk_cmp") == pos:
        with st.spinner("Pricing every recipe for this meal ..."):
            R = A.week_recipes(**kw, week=week, pos=pos)
        rows_ = [{"recipe": r["name"], "+€ a week": 7 * (r["cost"] - R["base"]) if r["cost"] is not None and
                  R["base"] is not None else None} for r in R["rows"]]
        st.caption("Each recipe with its best foods at this week's prices, amounts left to the solver. **Click a row** "
                   "to see what's in it, then use it.")
        sel = st.dataframe(pd.DataFrame(rows_), hide_index=True, width="stretch", on_select="rerun",
                           selection_mode="single-row", key=f"wk_cmp_table_{pos}",
                           column_config={"recipe": st.column_config.TextColumn(width="large"),
                                          "+€ a week": st.column_config.NumberColumn(format="%+.2f")})
        if sel.selection.rows:
            pick = R["rows"][sel.selection.rows[0]]
            st.markdown(f"**{pick['name']}:** " + ", ".join(
                A.label(s_["food"]) for s_ in pick["meal"]["slots"].values() if s_["food"]))
            st.button(f"Use {pick['name']}", on_click=cb["use_meal"], args=(pos, pick["meal"]), type="primary",
                      key=f"wk_use_meal_{pos}")
        if st.button("Close", key=f"wk_cmp_close_{pos}"):
            ss.wk_cmp = None
            st.rerun()

    cols = [3, 4, 1, 1]
    hd = st.columns(cols)
    hd[0].caption("food")
    hd[1].caption("amount")
    hd[2].caption("🔒", help="Locked: the solver keeps this amount. Moving a slider locks it.")
    hd[3].caption("other foods")
    for s in ml["slots"]:
        slot = s["slot"]
        r = st.columns(cols, vertical_alignment="center")
        ch = W.choices(m, ml["recipe"], slot)
        if not s["food"] or s["food"] not in ch:
            r[0].markdown(f"**{slot}:** nothing available")
            continue
        ss[f"wk_food_{pos}_{slot}"] = s["food"]
        r[0].selectbox(slot + (" (optional)" if s["optional"] else ""), ch, format_func=A.label,
                       key=f"wk_food_{pos}_{slot}", on_change=cb["food"], args=(pos, slot), help=A.label(s["food"]))
        unit_g = s["unit_g"] if (units and s["unit_g"] and not s["per"]) else None
        scale = unit_g or 1.0
        top = max(s["hi"] * 1.5, s["g"] * 1.2, 1.0)
        step = 0.1 if unit_g or top <= 15 else 0.5 if top <= 60 else 1.0
        val = min(max(round(s["g"] / scale / step) * step, 0.0), top / scale)
        ss[f"wk_g_{pos}_{slot}"] = round(float(val), 2)
        what = (W.plural(s["unit"]) if unit_g else "g per slice" if s["per"] else "g")
        r[1].slider(what, min_value=0.0, max_value=float(round(top / scale / step) * step + step), step=step,
                    key=f"wk_g_{pos}_{slot}", on_change=cb["amount"], args=(pos, slot, scale),
                    format=f"%.{1 if step < 1 else 0}f",
                    help=(f"Range the solver uses: {s['lo']:.0f}-{s['hi']:.0f} g" + (" per slice" if s["per"] else "")
                          + f". {s['source']}." + (" Thin 3 g, normal 6 g, thick 9 g a slice." if s["role"] == "spread"
                                                   else "")))
        if unit_g:
            r[1].caption(f"= {s['g']:.0f} g")
        elif s["per"]:
            r[1].caption(f"= {s['total']:.0f} g in all")
        ss[f"wk_lock_{pos}_{slot}"] = s["lock"]
        r[2].checkbox("🔒", key=f"wk_lock_{pos}_{slot}", on_change=cb["lock"], args=(pos, slot, s["g"]),
                      label_visibility="collapsed")
        if r[3].button("⇄", key=f"wk_altbtn_{pos}_{slot}", help=f"Every food for '{slot}' and what it costs"):
            ss.wk_alt = [pos, slot]
    if pos in W.DAYS:
        amounts = {s["slot"]: s["g"] for s in ml["slots"] if s["food"] and not s["per"]}
        ss[f"wk_portion_{pos}"] = 100
        st.slider(f"Make the whole dinner bigger or smaller (now {sum(amounts.values()):.0f} g)", 50, 200, step=5,
                  key=f"wk_portion_{pos}", on_change=cb["portion"], args=(pos, amounts), format="%d%%",
                  help="Scales every amount of this dinner and locks them.")

    # ---- the combination grid: two parts of this meal, every pair of foods ----
    parts = [s_["slot"] for s_ in ml["slots"] if s_["food"]]
    if len(parts) >= 2:
        if ss.get("wk_grid") != pos:
            if st.button("Combination grid: which foods go best together", key=f"wk_gridbtn_{pos}",
                         icon=":material/grid_on:"):
                ss.wk_grid = pos
                st.rerun()
        else:
            main = [s_["slot"] for s_ in ml["slots"] if s_["food"] and s_["role"] in ("carb", "veg", "protein", "sauce")]
            first = (main + parts)[:2]
            g = st.columns([1, 1, 1], vertical_alignment="bottom")
            sa = g[0].selectbox("Down", parts, index=parts.index(first[0]), key=f"wk_grid_a_{pos}")
            others = [x for x in parts if x != sa]
            sb = g[1].selectbox("Across", others, index=others.index(first[1]) if first[1] in others else 0,
                                key=f"wk_grid_b_{pos}")
            if g[2].button("Close the grid", key=f"wk_grid_close_{pos}"):
                ss.wk_grid = None
                st.rerun()
            with st.spinner("Pricing every pair (a second or two) ..."):
                PG = A.week_pairs(**kw, week=week, pos=pos, slot_a=sa, slot_b=sb)
            rows_ = PG["rows"]
            ui.chart_block(ui.C.pair_grid(rows_, sa, sb, c.theme),
                           [{k: r_[k] for k in ("a", "b", "extra", "vs_now")} for r_ in rows_], "combination_grid",
                           f"The week's price with each pair of foods for '{sa}' and '{sb}', amounts left to the solver: "
                           "the foods that are cheapest on their own for each part, crossed. Pale is the cheapest pair, "
                           "the outline is what this meal has now, grey means no week is possible with that pair. Hover "
                           "for the difference with now.", ("nevo", "prices", "week"))
            pairs_ = sorted((r_ for r_ in rows_ if r_["extra"] is not None and not r_["now"]), key=lambda r_: r_["extra"])
            if pairs_:
                u = st.columns([3, 1], vertical_alignment="bottom")
                pick = u[0].selectbox("Use a pair", range(len(pairs_)), key=f"wk_grid_pick_{pos}",
                                      format_func=lambda i: f"{pairs_[i]['a']} + {pairs_[i]['b']} "
                                                            f"({'+' if pairs_[i]['vs_now'] >= 0 else '−'}"
                                                            f"€{abs(pairs_[i]['vs_now']):.2f} a week)")
                pr = pairs_[pick]
                u[1].button("Use this pair", key=f"wk_grid_use_{pos}", type="primary", on_click=cb["use_pair"],
                            args=(pos, sa, pr["key_a"], sb, pr["key_b"]))

    alt = ss.get("wk_alt")
    if alt and alt[0] == pos and any(s["slot"] == alt[1] for s in ml["slots"]):
        slot = alt[1]
        with st.spinner("Pricing every food for this part ..."):
            R = A.week_alternatives(**kw, week=week, pos=pos, slot=slot)
        now = next(s["food"] for s in ml["slots"] if s["slot"] == slot)
        col = "+€ a week" if R["base"] is not None else "€ a week"     # no week now: the price itself
        rows_ = [{"food": r["food"] + ("  (now)" if r["key"] == now else ""),
                  col: None if r["cost"] is None else 7 * (r["cost"] - (R["base"] or 0.0)),
                  "amount (g)": r["grams"]} for r in R["rows"]]
        st.markdown(f"**Every food for '{slot}'**, with what the week would cost with it (the amount left to the "
                    "solver). **Click a row**, then use it.")
        sel = st.dataframe(pd.DataFrame(rows_), hide_index=True, width="stretch", on_select="rerun",
                           selection_mode="single-row", key=f"wk_alt_table_{pos}_{slot}", height=320,
                           column_config={"food": st.column_config.TextColumn(width="large"),
                                          col: st.column_config.NumberColumn(format="%+.2f" if R["base"] is not None
                                                                             else "€%.2f",
                                                                             help="Blank: no week possible with it"),
                                          "amount (g)": st.column_config.NumberColumn(format="%.0f")})
        b = st.columns(2)
        if sel.selection.rows:
            pick = R["rows"][sel.selection.rows[0]]
            b[0].button(f"Use {pick['food']}", on_click=cb["use_food"], args=(pos, slot, pick["key"]), type="primary",
                        key=f"wk_use_{pos}_{slot}")
        if b[1].button("Close", key=f"wk_alt_close_{pos}_{slot}"):
            ss.wk_alt = None
            st.rerun()


def better_block(c, kw, week, apply_change):
    """Single changes worth a look for the week as it is: the ones that save money, and a few that cost a bit more."""
    st.subheader("Better changes", anchor="better-changes")
    if not st.toggle("Look for better changes", key="wk_better_on",
                     help="Tries the most promising other foods in every part of every meal (the evenings with the same "
                          "dinner together): a second or two, again after each change you make."):
        st.caption("Single changes that make the week cheaper, and a few that cost a bit more but you may like (meat, "
                   "fish, fresh fruit), each with what it does to the week's price.")
        return
    with st.spinner("Trying the most promising change in every part of every meal ..."):
        B = A.week_better(**kw, week=week)
    for title, rows_, empty in (
            ("**Saves money**", B["savings"], "Nothing: no single change of food makes this week cheaper."),
            ("**Costs a bit more**, but you may like it", B["nicer"], "Nothing to suggest here.")):
        st.markdown(title)
        if not rows_:
            st.caption(empty)
            continue
        for i, ch in enumerate(rows_):
            r = st.columns([3, 4, 1, 1], vertical_alignment="center")
            r[0].markdown(ch["meal"])
            r[1].markdown(ch["change"])
            r[2].markdown(f"{'+' if ch['delta'] >= 0 else '−'}€{abs(ch['delta']):.2f} a week")
            r[3].button("Use", key=f"wk_better_{title[:6]}_{i}", on_click=apply_change, args=(ch,))
    st.caption("A change to a meal you eat on several evenings changes all of them. 'Costs a bit more' puts in a usual "
               "portion, locked; you can slide it after.")


def recipes_block(c):
    """Your own recipes: copy one (the button next to a meal's recipe), change it, save it. Saved on this computer."""
    ss = c.ss
    rows_ = A.load_recipes()
    with st.expander(f"My recipes ({len(rows_)})", expanded=bool(ss.get("rec_pick"))):
        if not rows_:
            st.caption("None yet. **Copy as my recipe** next to a meal's recipe makes one to change: its name, what it's "
                       "for, its parts and the foods each part may hold.")
            return
        ids = [r["recipe"] for r in rows_]
        if ss.get("rec_pick") not in ids:
            ss.rec_pick = ids[0]
        v = ss.get("rec_v", 0)
        st.selectbox("Recipe", ids, format_func=lambda i: next(r["name"] for r in rows_ if r["recipe"] == i),
                     key="rec_pick")
        r = next(x for x in rows_ if x["recipe"] == ss.rec_pick)
        f = st.columns([2, 2, 1, 1])
        name = f[0].text_input("Name", r["name"], key=f"rec_name_{r['recipe']}_{v}")
        meals = f[1].multiselect("For", W.MEAL_TYPES, [x for x in r["meals"] if x in W.MEAL_TYPES],
                                 key=f"rec_meals_{r['recipe']}_{v}")
        cuisine = f[2].text_input("Cuisine", r.get("cuisine", ""), key=f"rec_cuisine_{r['recipe']}_{v}")
        minutes = f[3].number_input("Minutes", 0, 600, int(r.get("minutes") or 0), key=f"rec_min_{r['recipe']}_{v}")
        how = st.text_area("How", r.get("how", ""), key=f"rec_how_{r['recipe']}_{v}", height=70)
        spices = st.text_input("Herbs and spices (free, not counted)", r.get("spices", ""),
                               key=f"rec_spices_{r['recipe']}_{v}")
        opts = dict(W.choice_options())
        for s_ in r["slots"]:                     # a token the list doesn't have (an exclusion, say) stays selectable
            for tok in (t_.strip() for t_ in s_["choices"].split("|")):
                opts.setdefault(tok, tok)
        df = pd.DataFrame([{"part": s_["slot"], "kind of part": s_["role"],
                            "foods it may hold": [t_.strip() for t_ in s_["choices"].split("|") if t_.strip()],
                            "optional": bool(s_.get("optional")), "per slice of": s_.get("per") or ""}
                           for s_ in r["slots"]])
        st.caption("**Parts:** one row per part. *Kind of part* sets the portion sizes (carb, veg, protein ...); *foods "
                   "it may hold* takes groups (any vegetable, pulses ...), kinds (pasta and noodles ...) and single foods. "
                   "*Optional* parts may be left at 0 g; *per slice of* makes a spread or topping go per slice of the "
                   "bread part. Add a row at the bottom, delete one with its checkbox.")
        ed = st.data_editor(
            df, num_rows="dynamic", hide_index=True, width="stretch", key=f"rec_slots_{r['recipe']}_{v}",
            column_config={
                "part": st.column_config.TextColumn(width="small", required=True),
                "kind of part": st.column_config.SelectboxColumn(options=W.ROLES, required=True, width="small"),
                "foods it may hold": st.column_config.MultiselectColumn(options=list(opts), format_func=opts.get,
                                                                        width="large"),
                "optional": st.column_config.CheckboxColumn(width="small"),
                "per slice of": st.column_config.SelectboxColumn(options=[""] + [s_["slot"] for s_ in r["slots"]],
                                                                 width="small")})
        new = {**r, "name": name.strip(), "meals": meals, "cuisine": cuisine, "minutes": int(minutes), "how": how,
               "spices": spices,
               "slots": [{"slot": str(x["part"] or "").strip(), "role": x["kind of part"],
                          "choices": " | ".join(x["foods it may hold"] or []), "optional": bool(x["optional"]),
                          "per": x["per slice of"] or ""} for x in ed.to_dict("records")]}
        bad = W.check_recipe(new)

        def save_it(new_):
            A.save_recipes([new_ if x["recipe"] == new_["recipe"] else x for x in A.load_recipes()])
            ss.rec_v = ss.get("rec_v", 0) + 1

        def delete_it(rid):
            A.save_recipes([x for x in A.load_recipes() if x["recipe"] != rid])
            ss.rec_pick, ss.rec_v = None, ss.get("rec_v", 0) + 1

        b = st.columns([1, 1, 3])
        b[0].button("Save", type="primary", key=f"rec_save_{r['recipe']}_{v}", disabled=bool(bad), on_click=save_it,
                    args=(new,))
        b[1].button("Delete", key=f"rec_del_{r['recipe']}_{v}", on_click=delete_it, args=(r["recipe"],))
        if bad:
            st.warning("To save it: " + "; ".join(bad) + ".")
        else:
            b[2].caption("Saved recipes show up in the recipe list of the meals they're for, and the suggestion may "
                         "use them.")
