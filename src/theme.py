"""The project's colors, shared by the site build and the notebook figures.

No plotting imports here: `scripts/build_static.py` bakes these into the site's
manifest and must run without matplotlib; `src/figures/site_figures.py` uses the
same lists for the notebooks.
"""

# Fixed archetype palette: slot i = Archetype i of the main run, never cycled
# (the front-end falls back to a neutral gray past the last slot). The 7th slot
# is for sweep archetypes with no counterpart in the main run (see
# lineage_color_slots). Blue, tomato, shamrock, orange first (p <= 4, the
# common views): shamrock is the green that stays apart from the other three
# under simulated deutan vision; olive, the weakest match against tomato, comes
# last. Three slots (orange, olive, tomato) are under 3:1 on white, so every
# colored mark carries a label.
ARCH_PALETTE = [
    "#3c73e1", "#fe654f", "#169873", "#ffae03", "#6b4b3e", "#9ebd6e", "#993955",
]  # fmt: skip
# Sequential ramp (light -> dark) for the abundance and turnout maps.
SEQUENTIAL_RAMP = [
    "#e8f1fc", "#cde2fb", "#9ec5f4", "#6da7ec",
    "#3987e5", "#256abf", "#184f95", "#0d366b",
]  # fmt: skip
# Diverging ramp (negative -> zero -> positive) for summed-loading tables.
DIVERGING_RAMP = ["#a3302f", "#f0efec", "#184f95"]
