# How to use nevo-diet

## The screen

- **The sidebar on the left** is what to solve. Work down it from 1 to 6 (1 to 5 in plan mode); the most important settings are at the top,
  the optional ones folded away at the bottom. Hover over the small (?) next to a setting for what it does.
- **The pages along the top** show the result. Start on **Plan**.
- **Two modes:** *pure* is the mathematical minimum; *plan* is your week of meals from recipes, which you change
  yourself. Both update as soon as you change something.
- Tick boxes in tables (✗, ✗ kind, cook, the category ticks) wait for **Apply**, so you can tick several in a row.

## In six steps

1. **Who eats.** Pick a profile: average or active, man or woman. It sets every nutrient limit and the estimates
   of calories and protein. Make your own on **Profile & limits**.
2. **Calories and protein.** The two numbers that shape the diet most. Leave them blank to use the estimate (in grey),
   or type your own. *Your body* underneath (weight and height) only feeds those estimates.
3. **Where you shop.** Pick a chain, or *cheapest chain* to let the app find it.
4. **Kind of plan.** *Pure* is the mathematical minimum; *plan* is your week of meals from recipes, with a shopping list.
5. **Fewer foods** (pure mode). Keep the *cost per food* at €0.05: it stops the plan from using a gram of this and a
   gram of that.
6. **Supplements.** Only the vitamin D tablet unless you change it on the **Supplements** page.

Then read the **Plan** page: the price, the foods (or your meals, in plan mode), and whether every nutrient limit is met.

## What every setting does

| Setting | What it does | Default | Change it when |
|---|---|---|---|
| **Profile** | Sex, age, body and activity of the person eating. Sets every nutrient limit (women need more iron, men more zinc ...) and the calorie and protein estimates. | Average man | Always: pick the one closest to you, or make your own on Profile & limits. |
| **Calories** (kcal/day) | The energy target. The diet lands between this number and 4% above it. Blank: estimated as resting energy (from weight, height, sex and age) × activity level. | the estimate | You know what you need, or want to eat less (lose weight) or more. |
| **Protein** (g/day) | The least protein a day; the diet may have more. Blank: the profile's grams per kg × weight (0.83 g/kg, the Dutch norm; 1.2 for the active profiles). | the estimate | You train (1.4-2.0 g/kg is common), or follow a diet that says otherwise. More protein is the most expensive change you can make. |
| **Weight** (kg) | Only for estimates: calories and protein when those are blank, and the amino acid needs (in mg per kg). | the profile's | Your weight differs from the profile's. |
| **Height** (cm) | Only for the calorie estimate (the Henry equation behind the Dutch norms). | the profile's | Your height differs from the profile's. |
| **Chain** | Whose prices are used: the cheapest product of each food at that chain. *Cheapest chain* tries them all and picks the one where your plan costs least; in plan mode, the chain where your week as it is costs least at the till, again after every change you make. *Every chain* (pure mode only) takes each food from wherever it's cheapest, which no single shop can match: a week is bought at one chain. | Albert Heijn | You shop elsewhere, or want to know where it's cheapest. |
| **Kind of plan** | *Pure*: the bare linear program, grams per day of any food. *Plan*: your week of meals from recipes at one chain, which you change with sliders, with a shopping list in whole packs (see *Plan mode* below). | pure | You want something to cook and shop from: plan. |
| **Cost per food** (€/day, pure mode) | A small charge for every food in the plan, so a food only comes in if it saves at least that much. It isn't in the price shown. | €0.05 | 0 for the textbook answer; 0.10 or more for a shorter shopping list. |
| **Whole fruit** (optional) | A minimum of whole fruit in grams a day (not juice, jam or dried fruit). The cheapest diet has none: other foods give the same vitamins for less. | 0 | You want fruit in the plan (the Dutch guideline is 200 g). |
| **Vegetables** (optional) | A minimum of vegetables in grams a day (fresh, frozen or tinned; not pickles). | 0 | You want more vegetables (the Gezondheidsraad says at least 200 g, the Voedingscentrum 250 g). |
| **Budget** (optional) | Only a check: the Plan page says whether the plan fits, the cost curves draw it as a line. It never changes the plan. | €3.00 | You want to see how far below your budget the plan is. |
| **Only foods sold at ≥ 3 chains** (optional) | Leaves out foods that few chains sell: often matching errors, or hard to find. | off | A plan uses something odd or rare. |

### Why the cost per food saves money

The pure plan pays per gram, so 1 g of kale a day costs a fraction of a cent on paper. In the shop it is a whole bag,
most of which you throw away. The cost per food makes every extra food "cost" €0.05 a day, so the plan only keeps foods
that are worth it. The food itself gets a few cents dearer on paper (the Plan page says how much), but the shopping list
gets shorter and real shopping cheaper.

## Leaving foods out, and putting them back

| You want to leave out | Where |
|---|---|
| **One food** | Tick **✗** in the plan table (Plan page) or the foods table (Foods page), then **Apply**. |
| **A whole kind**: all pasta, all rice, all wheat flour, oily fish, cabbages ... | Tick **✗ kind** in the plan table, or pick it under *Leave out or put back foods and kinds* (Plan page) or *Leave out whole kinds* (Foods page), then **Apply**. |
| **A whole category**: no meat, no fish, no dairy, no grain products ... | The category ticks on the Foods page. |
| **An allergy or intolerance**: gluten, lactose, milk, egg, nuts, soy ... | The allergy ticks on the Foods page. Worked out from names and typical recipes: still read every label. |

**To put something back:** remove it from the lists in *Leave out or put back* (Plan page), untick it on the Foods
page, or use **Put back all foods** there. The sidebar says how many foods are left out.

A kind is finer than a category: *no grain products* removes flour, pasta, rice, oats and bread together; the kind
*pasta and noodles* only the pasta. In plan mode, leaving a food or kind out also takes it out of your recipes. Foods you put in **My foods** always stay in.

## Limits: at most so much of a food or a kind

There are **no limits on foods by default**: the plan may use any food in any amount, so a cheap one can end up at
400 g a day (wholemeal flour, often). To cap it, go to the Plan page → **Limits** → type a food or a kind (*pasta and
noodles*, *bread*, *cheese* ...) → set *at most* so many grams, per day or per week.

- **A kind's limit is for all its foods together:** *bread at most 150 g a day* is 150 g of all breads, not 150 g each.
- **It counts everything you eat of it,** in grams as bought (dry pasta, raw meat): on its own and, in plan mode, in
  your meals. A potato limit also limits the stamppot.
- **0 g means none at all,** in your meals too: the same as ✗ kind.
- **In the plan:** a food at its limit says *at your limit*; the nutrient check lists your limits under *your limits on
  foods*, and says when one sets the price. *Why this diet* → *What each limit costs* shows what a limit costs you.
- **Too tight?** If no diet fits, the Plan page names the limit in the way. A limit below what you ask for in **My
  foods** can't be met either; the message says so.

Minimums are **My foods** (*at least* or *exactly*); maximums are **Limits**. Both are saved on your computer and stay
when you switch profile. *Reset everything* (Settings) removes them.

## Supplements: pills next to food

The **Supplements** page lists 28 vitamin and mineral pills, multivitamins, fish and algae oil and psyllium, each with
its cheapest price and what it would save. **By default the plan only uses the vitamin D tablet**; the sidebar's step 6
says what it may use now.

- **Which ones the plan may use:** *only the ticked ones* (tick **use**), *every supplement with a price*, or *every
  supplement*, where one without a price counts as free. Press **Apply** after changing anything.
- **Prices:** each supplement's cheapest product. *Buy supplements at any shop* (on by default) includes drugstores and
  every chain, because pills keep for a year; off, only your chain counts. A supplement without a price shows **€0 ⚠**.
  Type a price in *€ per unit* (pack price ÷ tablets) to use your own; *Forget my prices* undoes that.
- **Exactly:** give a supplement an exact amount, per day or per week (*1 per week* of B12 1000 µg), and the plan
  takes exactly that whatever it costs, as with *exactly* in My foods.
- **saves €/day:** what a supplement is worth to the plan: for one it may not use yet, what ticking it alone would
  save; for one it may use, what it saves now.
- **Counted as the norms count it,** not as the label says: folic acid ×1.7, synthetic vitamin E ×0.67, and a big B12
  tablet only for what the gut takes up (1000 µg counts as 22 µg). *How a label is counted* on that page has every rule.
- **On the Plan page** a supplement is a row like a food, in tablets a day (pure) or whole tablets a week (plan mode),
  with its shop. If the price includes a free one, the Plan page warns.

## Plan mode: your week of meals

Switch the sidebar's *Kind of plan* to **plan** and the Plan page becomes your week: a typical day (breakfast, lunch and
snacks, the same every day) and seven dinners, each from a recipe: carbs, vegetables, protein and fat, with herbs and
spices free. A recipe gives the main parts and amounts and one line on how; the cooking is up to you. Every other page
follows: the Nutrients charts, Why this diet, the Supplements page and the ZIP download describe your week.

- **It starts from a suggestion:** the cheapest week of recipes with at least 3 different dinners. The box at the top
  shows what that costs next to the raw cheapest diet (pure mode), what the dinner rules add and what your changes add.
  *Different dinners, at least* and *No dinner more than … evenings* sit there; changing them chooses the meals you
  haven't changed again.
- **Two prices:** *this week* is what you eat (the grams at the chain's price per 100 g, the number that compares with
  pure mode); *at the till* is whole packs: fresh food bought every week (every 2 or 4 weeks if it keeps), pantry food
  one pack every so many weeks.
- **Change anything:** click a meal in *Your week* (or pick it above the editor), then its recipe, the food in each
  part, or an amount. Moving a slider locks that amount 🔒; untick 🔒 to give it back to the solver. Every amount you
  don't lock, the solver sets as cheaply as it can, within a normal portion. A meal you changed gets ✎.
- **Leave a meal out:** untick *I eat this* (breakfast, lunch, snacks) and the other meals cover what it gave; untick
  *At home* on an evening for eating out: that evening's calories (a third of a day) come off the week's target, and
  every vitamin and mineral is still covered by the meals at home.
- **Sliders** are in slices, eggs, glasses, potatoes ... where that makes sense, with the grams under them, or in grams
  (switch *Slide in slices, eggs, glasses* off). A spread or topping is per slice: 3 g of margarine is thin, 6 g normal,
  9 g thick. *Make the whole dinner bigger or smaller* scales one dinner.
- **⇄ next to a food:** every food that part could have, with what the whole week would cost with it (*+€ a week*).
  That's the cost of the combination, not the price at the till: a vegetable that costs more in the shop can still make
  the week cheaper when it saves buying something else. Click a row, then **Use**. *Compare recipes* does the same for
  the whole meal.
- **Combination grid** (in a meal): pick two parts, say the carb and the vegetables, and every pair of their foods
  gets a cell with what the week would cost with it, pale for the cheapest pair; the outline is what you have now.
  *Use a pair* puts one in. Rice goes best with one vegetable and pasta with another: this is where you see it.
- **Better changes** (under the meal): switch *Look for better changes* on for single changes that make the week
  cheaper, and a few that cost a bit more but you may like (meat, fish, fresh fruit, at a usual portion), each with
  what it does to the price. **Use** puts it in; a dinner you eat on several evenings changes on all of them.
- **+€ a week is what you eat,** in ⇄, the grid and better changes: a change can still cost more at the till (fresh
  milk is bought every week, a carton of soy drink lasts), so keep an eye on the *at the till* tile.
- **My recipes:** **Copy as my recipe** next to a meal's recipe makes a copy under *My recipes* (below the meals) to
  change: the name, which meals it's for, how, the herbs and spices, and its parts in a table: each part's name, kind
  (sets the portion sizes: carb, veg, protein ...), the foods it may hold (groups such as *any vegetable*, kinds such as
  *pasta and noodles*, or single foods), whether it's optional, and for a spread or topping the bread part it goes per
  slice of. **Save** (it says what's missing if it can't), and the recipe is in the list of the meals it's for; the
  suggestion may use it too. Saved on your computer.
- **Still to add:** what the meals don't cover (the vitamin D tablet, a little linseed or fruit ...), with the meal it
  goes with. The solver counts these at double their price, so the meals do most of the work. Supplements come in whole
  tablets a week.
- **My foods** (above the week) are eaten anyway, outside the meals: the milk in your coffee, a daily apple. The week is
  planned around them.
- **Too much of something?** If your locks make a complete week impossible (a lot of liver sausage is too much vitamin
  A), the page still shows the week, with the limits it misses and the smallest fix: unlock one amount.
- **Start again** goes back to the suggestion; **Suggest the meals I haven't changed again** keeps your meals and plans
  the rest around them; **Unlock all amounts** gives every amount back to the solver.
- **Your week at every chain** (under the meals) prices the week as it is at each chain, what you eat and at the
  till, cheapest at the till first; pick a chain in the sidebar to move it there, or *cheapest chain (automatic)* to
  always take the top row. The sidebar then names the chain under the box. Whole packs differ per chain, so the chain
  where what you eat costs least isn't always the one where you pay least. Your week is saved on your computer.

## Common tasks

- **"I eat 500 g of yoghurt a day anyway."** Plan page → *My foods* → add yoghurt, 500 g per day, *exactly* (or *at
  least*, if more is fine). The plan fills in the rest and shows what your yoghurt changed.
- **"No pasta for me."** Tick **✗ kind** on the pasta row, then **Apply**. The price tile shows what it costs.
- **"Not 400 g of flour a day."** Plan page → *Limits* → add *wheat flour* (the kind) → at most 50 g per day.
- **"At most 3 eggs a week."** *Limits* → add the egg → at most 180 g per week (about 60 g an egg).
- **"I'm vegetarian."** Foods page → tick *No meat* and *No fish* → **Apply**. If no diet is possible, the Plan page
  names the limit in the way; you can change that limit on Profile & limits.
- **"I want a shopping list."** Sidebar → *plan*. The Plan page then has your week of meals and, under it, the
  shopping list in whole packs.
- **"Where is it cheapest?"** Sidebar → Chain → *cheapest chain*. The *Every chain compared* section on the Plan page
  (plan mode: *Your week at every chain*) has the others; *Why this diet* has them as a chart.
- **"Why is this food in my plan?"** Why this diet → *What each food pays for*: its first colour is the main reason.
- **"What if I drop the biggest food?"** Why this diet → *What replaces what*.
- **"How much would more protein cost?"** Why this diet → *Cost curves*, or type a higher protein target and watch
  the price.
- **"Save my plan."** Plan page → *The whole plan (ZIP)*: every table as a spreadsheet file, the settings, and the
  sources. Every table also has its own *Download CSV*.
- **"My own body and needs."** Type your calories and protein in the sidebar, or make a full profile on Profile &
  limits (sex, age, weight, height, activity, protein per kg, and any limit you want to change).
- **"Fresh prices."** Settings → *Fetch new prices* (about 2 minutes). Supermarket supplement prices refresh too.
- **"Would a multivitamin make it cheaper?"** Supplements page → *saves €/day* column, or *every supplement with a
  price* → **Apply**, and compare the price on the Plan page.
- **"I take B12 once a week."** Supplements page → the B12 1000 µg row → *exactly* 1 per *week* → **Apply**.
- **"I mostly eat peanut butter sandwiches. What am I missing?"** Plan mode → *Lunch* → recipe *Sandwiches* →
  topping *Peanut butter* → slide the slices to what you eat. The nutrients and *Still to add* show what the rest of
  the week has to make up, and the other meals are re-planned around it.
- **"I bought full-fat yoghurt. How do I use it?"** Plan mode → *Breakfast* → *Yoghurt or quark bowl* → *Yoghurt
  full fat* → set the amount. A curry's sauce, a burrito bowl or a pita can take yoghurt too.
- **"Which vegetable goes best with my pasta?"** Plan mode → the dinner → ⇄ next to *Vegetables*: every vegetable
  with what the week would cost with it. Or *Combination grid* with the pasta and the vegetables: every pair at once.
- **"My own dish."** Plan mode → a meal with a recipe close to it → **Copy as my recipe** → change it under *My
  recipes* → **Save** → pick it as the meal's recipe.
- **"Chicken instead of lentils, what does that cost?"** Plan mode → the dinner → ⇄ next to *Protein*.
- **"Which meal gives me my iron?"** Plan mode → Nutrients page → *by meal*.
- **"I eat out on Fridays."** Plan mode → Friday → untick *At home*.

## Reading the plan

- **€ per day / week / month.** What the food costs at the chain. With your own foods or ticks, the small arrow says
  what they changed against the plan without them.
- **Amounts are as bought:** dry pasta, raw meat, peeled banana. *cook* says whether a food counts as cooked (its
  vitamins after boiling) or raw.
- **The nutrient line** says whether every limit is met and which ones *set the price*: those limits are met exactly,
  and relaxing them would make the diet cheaper. The Nutrients page has the charts.
- **Something odd in the plan?** About 10% of the automatic product matches are wrong, and the optimiser finds every
  one of them. Tick ✗ on the food; *Data & sources* says how the data was made.
- **No plan at all?** The Plan page names the limit in the way (a nutrient, or one of your limits on foods), and for
  your own foods how much would still work.
