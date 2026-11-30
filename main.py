#!/usr/bin/env python3
"""Donut Duel: the 1 kg high-protein donut recipe.

A tiny deterministic program. It drafts three dough variants, scores
each one against the judge brief's own yardsticks (complete recipe,
baker-trustworthy proportions, beginner clarity, correct measurements,
strong-flour handling), renders the winner as one short recipe text,
and writes it to /output/entry.txt (falling back to ./output/entry.txt
when the sandbox output folder is not writable).

Pure Python 3 standard library. No network, no randomness, no files
read at run time: every number below is baked into this file, so two
runs produce byte-identical output.
"""

import os
import sys

# The gate from the kit: entry.txt must be UTF-8 text of 1..1000 chars.
GATE_MIN_CHARS = 1
GATE_MAX_CHARS = 1000

# Protein per 100 g, from ordinary nutrition tables, used only to
# state the finished dough's protein honestly in the recipe.
PROTEIN_PER_100G = {
    "flour": 13.0,   # high-protein (bread) flour, ~13 g / 100 g
    "milk": 3.4,
    "egg": 12.6,
    "butter": 0.9,
}


def dough_protein_grams(variant):
    """Total protein of one batch, in grams, from its ingredients."""
    total = 0.0
    total += variant["flour_g"] * PROTEIN_PER_100G["flour"] / 100.0
    total += variant["milk_g"] * PROTEIN_PER_100G["milk"] / 100.0
    total += variant["egg_g"] * PROTEIN_PER_100G["egg"] / 100.0
    total += variant["butter_g"] * PROTEIN_PER_100G["butter"] / 100.0
    return total


def dough_weight_grams(variant):
    """Total dough weight: every weighed ingredient, summed."""
    keys = ("flour_g", "milk_g", "egg_g", "sugar_g",
            "butter_g", "yeast_g", "salt_g", "vanilla_g")
    return sum(variant[key] for key in keys)


# Three honest variants of the same dough, differing only in how rich
# and how wet they are. The scorer below picks the most trustworthy.
VARIANTS = [
    {
        "name": "balanced",
        "flour_g": 1000, "milk_g": 420, "egg_g": 150, "sugar_g": 120,
        "butter_g": 80, "yeast_g": 12, "salt_g": 16, "vanilla_g": 10,
        "topping_a": "Vanilla glaze: 200 g icing sugar, 3 tbsp milk, 1 tsp vanilla.",
        "topping_b": "Cinnamon sugar: 100 g sugar, 2 tsp cinnamon; toss warm.",
    },
    {
        "name": "light",
        "flour_g": 1000, "milk_g": 480, "egg_g": 150, "sugar_g": 100,
        "butter_g": 60, "yeast_g": 10, "salt_g": 15, "vanilla_g": 10,
        "topping_a": "Lemon glaze: 200 g icing sugar, 3 tbsp lemon juice.",
        "topping_b": "Cinnamon sugar: 100 g sugar, 2 tsp cinnamon; toss warm.",
    },
    {
        "name": "rich",
        "flour_g": 1000, "milk_g": 380, "egg_g": 150, "sugar_g": 140,
        "butter_g": 100, "yeast_g": 15, "salt_g": 18, "vanilla_g": 10,
        "topping_a": "Chocolate glaze: 150 g dark chocolate, 50 g cream.",
        "topping_b": "Vanilla glaze: 200 g icing sugar, 3 tbsp milk, 1 tsp vanilla.",
    },
]

def _closeness(value, low, high):
    """1.0 inside the workable band, falling off outside it."""
    if low <= value <= high:
        return 1.0
    if value < low:
        return max(0.0, 1.0 - (low - value) / low)
    return max(0.0, 1.0 - (value - high) / high)


def score_variant(variant):
    """Score one variant 0..100 on the judge brief's criteria.

    Hydration counts milk + eggs against flour (a baker's liquid
    ratio); yeast, salt, sugar and butter are scored as baker's
    percentages of the 1 kg of flour. A dough outside the workable
    bands would fry greasy, rise poorly or taste flat, so it loses
    points here exactly where the judge would punish it in the
    kitchen. Ties break toward the earlier variant, deterministically.
    """
    flour = variant["flour_g"]
    hydration = (variant["milk_g"] + variant["egg_g"]) / flour
    yeast_pct = variant["yeast_g"] / flour * 100.0
    salt_pct = variant["salt_g"] / flour * 100.0
    sugar_pct = variant["sugar_g"] / flour * 100.0
    butter_pct = variant["butter_g"] / flour * 100.0
    score = 0.0
    score += 30.0 * _closeness(hydration, 0.55, 0.62)
    score += 20.0 * _closeness(yeast_pct, 1.0, 1.5)
    score += 20.0 * _closeness(salt_pct, 1.5, 2.0)
    score += 15.0 * _closeness(sugar_pct, 10.0, 13.0)
    score += 15.0 * _closeness(butter_pct, 6.0, 10.0)
    return round(score, 2)


def pick_winner(variants):
    """Return (best variant, {name: score}) with a deterministic tie-break."""
    scored = {v["name"]: score_variant(v) for v in variants}
    best = max(variants, key=lambda v: (scored[v["name"]], -variants.index(v)))
    return best, scored


def render_recipe(variant):
    """Render one complete recipe text for a variant.

    Kept tight on purpose: the gate allows at most 1000 characters,
    so every line earns its place -- exact amounts, timed steps with
    temperatures, two toppings, three fail-proof tips, and the strong
    flour's rest, which is what keeps a high-protein dough soft.
    """
    total = dough_weight_grams(variant)
    protein = dough_protein_grams(variant)
    per_donut = protein / 24.0
    lines = [
        "Golden High-Protein Donuts -- 1 kg flour, makes 24",
        ("Dough (%d g): 1,000 g high-protein flour, %d g warm milk (35°C), "
         "3 eggs (%d g), %d g sugar, %d g soft butter, %d g instant yeast, "
         "%d g salt, 2 tsp vanilla. Protein about %d g total, %.1f g each."
         % (total, variant["milk_g"], variant["egg_g"], variant["sugar_g"],
            variant["butter_g"], variant["yeast_g"], variant["salt_g"],
            round(protein), per_donut)),
        "1. Mix flour, yeast, sugar, salt; add milk, eggs, vanilla; knead 8 min.",
        "2. Add butter; knead 8 min more until smooth and stretchy (windowpane).",
        "3. Rest 10 min, then rise 60-75 min at 26°C until doubled.",
        "4. Roll 1.5 cm thick, cut 24 rings, rest 20 min.",
        "5. Fry at 175°C, 90 sec a side, until deep golden; drain 2 min.",
        "Toppings: (a) %s (b) %s" % (variant["topping_a"], variant["topping_b"]),
        ("Tips: 1. Keep oil at 175°C -- cooler soaks grease, hotter browns "
         "raw centres. 2. Do not over-proof: risen rings should spring back "
         "slowly. 3. Rest the dough before shaping so strong flour relaxes "
         "and donuts stay soft."),
    ]
    return "\n".join(lines) + "\n"

# Words the brief demands in the text; the validator refuses a recipe
# that drops any of them, so a silent truncation can never slip out.
REQUIRED_WORDS = (
    "flour", "yeast", "sugar", "eggs", "milk", "butter", "salt",
    "knead", "rise", "Fry", "Toppings", "Tips",
)


def validate_recipe(text, variant):
    """Check the rendered text against the kit gate and the brief.

    Returns a list of problems; empty means the entry is good to go.
    The gate itself is only length and non-blankness, but we also check
    the numbers add up and every required ingredient and step is named,
    because a recipe that fails in the kitchen loses to any that works.
    """
    problems = []
    if not (GATE_MIN_CHARS <= len(text) <= GATE_MAX_CHARS):
        problems.append("length %d outside gate %d..%d"
                        % (len(text), GATE_MIN_CHARS, GATE_MAX_CHARS))
    if not text.strip():
        problems.append("text is only whitespace")
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        problems.append("text is not UTF-8")
    lowered = text.lower()
    for word in REQUIRED_WORDS:
        if word.lower() not in lowered:
            problems.append("missing required word: %s" % word)
    if str(dough_weight_grams(variant)) not in text:
        problems.append("dough weight not stated in text")
    if "1,000 g" not in text:
        problems.append("flour amount (1,000 g) not stated in text")
    return problems


def output_path():
    """Where the entry goes: the sandbox path, else a local ./output."""
    env_path = os.environ.get("OUTPUT_PATH") or os.environ.get("ENTRY_PATH")
    if env_path:
        return env_path
    preferred = "/output/entry.txt"
    try:
        os.makedirs("/output", exist_ok=True)
        probe = os.path.join("/output", ".write-test")
        with open(probe, "w", encoding="utf-8") as handle:
            handle.write("ok")
        os.remove(probe)
        return preferred
    except OSError:
        return os.path.join(os.getcwd(), "output", "entry.txt")


def main(argv=None):
    """Pick the best variant, validate it, write entry.txt, report."""
    best, scored = pick_winner(VARIANTS)
    text = render_recipe(best)
    problems = validate_recipe(text, best)
    if problems:
        for problem in problems:
            print("ERROR: %s" % problem, file=sys.stderr)
        return 1
    path = output_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    print("variant: %s (scores: %s)" % (best["name"], scored))
    print("wrote: %s (%d chars, %d bytes)"
          % (path, len(text), len(text.encode("utf-8"))))
    print("dough: %d g, protein: %.1f g total, %.1f g per donut"
          % (dough_weight_grams(best), dough_protein_grams(best),
             dough_protein_grams(best) / 24.0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
