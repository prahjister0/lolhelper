"""
Rune page and skill order data for the build advisor.
All rune images served from Data Dragon CDN (patch 16.9.1).

Rune tree changes vs earlier patches:
  - Predator removed (Domination keystones now 3)
  - Phase Rush renamed → Stormraider's Surge
  - Deathfire Touch added (Sorcery keystone)
  - Legend: Tenacity removed → Legend: Haste
  - Overheal removed → Absorb Life (Precision row 1)
  - Eyeball Collection / Zombie Ward / Ghost Poro removed
    → replaced by Sixth Sense / Grisly Mementos / Deep Ward
  - Nullifying Orb renamed → Axiom Arcanist
  - Perfect Timing renamed → Triple Tonic
  - Future's Market removed → Cash Back
  - Unsealed Spellbook re-added as Inspiration keystone
  - Shield Bash, Conditioning, Revitalize added to Resolve
  - Approach Velocity, Jack Of All Trades, Hextech Flashtraption added to Inspiration
"""

DDR = "https://ddragon.leagueoflegends.com/cdn/img/"


def r(name, path):
    return {"name": name, "image": DDR + path}


# ── Trees ─────────────────────────────────────────────────────────────────────

TREES = {
    "Precision":   r("Precision",   "perk-images/Styles/7201_Precision.png"),
    "Domination":  r("Domination",  "perk-images/Styles/7200_Domination.png"),
    "Sorcery":     r("Sorcery",     "perk-images/Styles/7202_Sorcery.png"),
    "Resolve":     r("Resolve",     "perk-images/Styles/7204_Resolve.png"),
    "Inspiration": r("Inspiration", "perk-images/Styles/7203_Whimsy.png"),
}

# ── All runes (patch 16.9.1) ──────────────────────────────────────────────────

RN = {
    # ── Precision keystones ──
    "Press the Attack":     r("Press the Attack",    "perk-images/Styles/Precision/PressTheAttack/PressTheAttack.png"),
    "Lethal Tempo":         r("Lethal Tempo",         "perk-images/Styles/Precision/LethalTempo/LethalTempoTemp.png"),
    "Fleet Footwork":       r("Fleet Footwork",       "perk-images/Styles/Precision/FleetFootwork/FleetFootwork.png"),
    "Conqueror":            r("Conqueror",             "perk-images/Styles/Precision/Conqueror/Conqueror.png"),

    # ── Precision row 1 ──
    "Absorb Life":          r("Absorb Life",           "perk-images/Styles/Precision/AbsorbLife/AbsorbLife.png"),
    "Triumph":              r("Triumph",               "perk-images/Styles/Precision/Triumph.png"),
    "Presence of Mind":     r("Presence of Mind",      "perk-images/Styles/Precision/PresenceOfMind/PresenceOfMind.png"),

    # ── Precision row 2 ──
    "Legend: Alacrity":     r("Legend: Alacrity",      "perk-images/Styles/Precision/LegendAlacrity/LegendAlacrity.png"),
    "Legend: Haste":        r("Legend: Haste",         "perk-images/Styles/Precision/LegendHaste/LegendHaste.png"),
    "Legend: Bloodline":    r("Legend: Bloodline",     "perk-images/Styles/Precision/LegendBloodline/LegendBloodline.png"),

    # ── Precision row 3 ──
    "Coup de Grace":        r("Coup de Grace",          "perk-images/Styles/Precision/CoupDeGrace/CoupDeGrace.png"),
    "Cut Down":             r("Cut Down",               "perk-images/Styles/Precision/CutDown/CutDown.png"),
    "Last Stand":           r("Last Stand",             "perk-images/Styles/Sorcery/LastStand/LastStand.png"),

    # ── Domination keystones ──
    "Electrocute":          r("Electrocute",            "perk-images/Styles/Domination/Electrocute/Electrocute.png"),
    "Dark Harvest":         r("Dark Harvest",           "perk-images/Styles/Domination/DarkHarvest/DarkHarvest.png"),
    "Hail of Blades":       r("Hail of Blades",        "perk-images/Styles/Domination/HailOfBlades/HailOfBlades.png"),

    # ── Domination row 1 ──
    "Cheap Shot":           r("Cheap Shot",             "perk-images/Styles/Domination/CheapShot/CheapShot.png"),
    "Taste of Blood":       r("Taste of Blood",         "perk-images/Styles/Domination/TasteOfBlood/GreenTerror_TasteOfBlood.png"),
    "Sudden Impact":        r("Sudden Impact",          "perk-images/Styles/Domination/SuddenImpact/SuddenImpact.png"),

    # ── Domination row 2 (new in 14+) ──
    "Sixth Sense":          r("Sixth Sense",            "perk-images/Styles/Domination/SixthSense/SixthSense.png"),
    "Grisly Mementos":      r("Grisly Mementos",        "perk-images/Styles/Domination/GrislyMementos/GrislyMementos.png"),
    "Deep Ward":            r("Deep Ward",              "perk-images/Styles/Domination/DeepWard/DeepWard.png"),

    # ── Domination row 3 ──
    "Treasure Hunter":      r("Treasure Hunter",        "perk-images/Styles/Domination/TreasureHunter/TreasureHunter.png"),
    "Relentless Hunter":    r("Relentless Hunter",      "perk-images/Styles/Domination/RelentlessHunter/RelentlessHunter.png"),
    "Ultimate Hunter":      r("Ultimate Hunter",        "perk-images/Styles/Domination/UltimateHunter/UltimateHunter.png"),

    # ── Sorcery keystones ──
    "Summon Aery":          r("Summon Aery",            "perk-images/Styles/Sorcery/SummonAery/SummonAery.png"),
    "Arcane Comet":         r("Arcane Comet",           "perk-images/Styles/Sorcery/ArcaneComet/ArcaneComet.png"),
    "Stormraider's Surge":  r("Stormraider's Surge",    "perk-images/Styles/Sorcery/PhaseRush/StormraidersSurgeRuneIcon2.png"),
    "Deathfire Touch":      r("Deathfire Touch",        "perk-images/Styles/Sorcery/DeathfireTouch/DEATHFIRE_TOUCH_KEYSTONE.png"),

    # ── Sorcery row 1 ──
    "Axiom Arcanist":       r("Axiom Arcanist",         "perk-images/Styles/Sorcery/NullifyingOrb/Axiom_Arcanist.png"),
    "Manaflow Band":        r("Manaflow Band",          "perk-images/Styles/Sorcery/ManaflowBand/ManaflowBand.png"),
    "Nimbus Cloak":         r("Nimbus Cloak",           "perk-images/Styles/Sorcery/NimbusCloak/6361.png"),

    # ── Sorcery row 2 ──
    "Transcendence":        r("Transcendence",          "perk-images/Styles/Sorcery/Transcendence/Transcendence.png"),
    "Celerity":             r("Celerity",               "perk-images/Styles/Sorcery/Celerity/CelerityTemp.png"),
    "Absolute Focus":       r("Absolute Focus",         "perk-images/Styles/Sorcery/AbsoluteFocus/AbsoluteFocus.png"),

    # ── Sorcery row 3 ──
    "Scorch":               r("Scorch",                 "perk-images/Styles/Sorcery/Scorch/Scorch.png"),
    "Waterwalking":         r("Waterwalking",           "perk-images/Styles/Sorcery/Waterwalking/Waterwalking.png"),
    "Gathering Storm":      r("Gathering Storm",        "perk-images/Styles/Sorcery/GatheringStorm/GatheringStorm.png"),

    # ── Resolve keystones ──
    "Grasp":                r("Grasp of the Undying",   "perk-images/Styles/Resolve/GraspOfTheUndying/GraspOfTheUndying.png"),
    "Aftershock":           r("Aftershock",             "perk-images/Styles/Resolve/VeteranAftershock/VeteranAftershock.png"),
    "Guardian":             r("Guardian",               "perk-images/Styles/Resolve/Guardian/Guardian.png"),

    # ── Resolve row 1 ──
    "Demolish":             r("Demolish",               "perk-images/Styles/Resolve/Demolish/Demolish.png"),
    "Font of Life":         r("Font of Life",           "perk-images/Styles/Resolve/FontOfLife/FontOfLife.png"),
    "Shield Bash":          r("Shield Bash",            "perk-images/Styles/Resolve/MirrorShell/MirrorShell.png"),

    # ── Resolve row 2 ──
    "Conditioning":         r("Conditioning",           "perk-images/Styles/Resolve/Conditioning/Conditioning.png"),
    "Second Wind":          r("Second Wind",            "perk-images/Styles/Resolve/SecondWind/SecondWind.png"),
    "Bone Plating":         r("Bone Plating",           "perk-images/Styles/Resolve/BonePlating/BonePlating.png"),

    # ── Resolve row 3 ──
    "Overgrowth":           r("Overgrowth",             "perk-images/Styles/Resolve/Overgrowth/Overgrowth.png"),
    "Revitalize":           r("Revitalize",             "perk-images/Styles/Resolve/Revitalize/Revitalize.png"),
    "Unflinching":          r("Unflinching",            "perk-images/Styles/Sorcery/Unflinching/Unflinching.png"),

    # ── Inspiration keystones ──
    "Glacial Augment":      r("Glacial Augment",        "perk-images/Styles/Inspiration/GlacialAugment/GlacialAugment.png"),
    "Unsealed Spellbook":   r("Unsealed Spellbook",     "perk-images/Styles/Inspiration/UnsealedSpellbook/UnsealedSpellbook.png"),
    "First Strike":         r("First Strike",           "perk-images/Styles/Inspiration/FirstStrike/FirstStrike.png"),

    # ── Inspiration row 1 ──
    "Hextech Flashtraption": r("Hextech Flashtraption", "perk-images/Styles/Inspiration/HextechFlashtraption/HextechFlashtraption.png"),
    "Magical Footwear":     r("Magical Footwear",       "perk-images/Styles/Inspiration/MagicalFootwear/MagicalFootwear.png"),
    "Cash Back":            r("Cash Back",              "perk-images/Styles/Inspiration/CashBack/CashBack2.png"),

    # ── Inspiration row 2 ──
    "Triple Tonic":         r("Triple Tonic",           "perk-images/Styles/Inspiration/PerfectTiming/AlchemistCabinet.png"),
    "Time Warp Tonic":      r("Time Warp Tonic",        "perk-images/Styles/Inspiration/TimeWarpTonic/TimeWarpTonic.png"),
    "Biscuit Delivery":     r("Biscuit Delivery",       "perk-images/Styles/Inspiration/BiscuitDelivery/BiscuitDelivery.png"),

    # ── Inspiration row 3 ──
    "Cosmic Insight":       r("Cosmic Insight",         "perk-images/Styles/Inspiration/CosmicInsight/CosmicInsight.png"),
    "Approach Velocity":    r("Approach Velocity",      "perk-images/Styles/Resolve/ApproachVelocity/ApproachVelocity.png"),
    "Jack Of All Trades":   r("Jack Of All Trades",     "perk-images/Styles/Inspiration/JackOfAllTrades/JackofAllTrades2.png"),
}

# ── Full slot structure per tree (all options per row, excluding keystones) ───
# Used by the frontend to display alternatives with the selected rune highlighted.

TREE_ROWS = {
    "Precision": [
        [RN["Absorb Life"],         RN["Triumph"],           RN["Presence of Mind"]],
        [RN["Legend: Alacrity"],    RN["Legend: Haste"],     RN["Legend: Bloodline"]],
        [RN["Coup de Grace"],       RN["Cut Down"],          RN["Last Stand"]],
    ],
    "Domination": [
        [RN["Cheap Shot"],          RN["Taste of Blood"],    RN["Sudden Impact"]],
        [RN["Sixth Sense"],         RN["Grisly Mementos"],   RN["Deep Ward"]],
        [RN["Treasure Hunter"],     RN["Relentless Hunter"], RN["Ultimate Hunter"]],
    ],
    "Sorcery": [
        [RN["Axiom Arcanist"],      RN["Manaflow Band"],     RN["Nimbus Cloak"]],
        [RN["Transcendence"],       RN["Celerity"],          RN["Absolute Focus"]],
        [RN["Scorch"],              RN["Waterwalking"],      RN["Gathering Storm"]],
    ],
    "Resolve": [
        [RN["Demolish"],            RN["Font of Life"],      RN["Shield Bash"]],
        [RN["Conditioning"],        RN["Second Wind"],       RN["Bone Plating"]],
        [RN["Overgrowth"],          RN["Revitalize"],        RN["Unflinching"]],
    ],
    "Inspiration": [
        [RN["Hextech Flashtraption"], RN["Magical Footwear"], RN["Cash Back"]],
        [RN["Triple Tonic"],        RN["Time Warp Tonic"],   RN["Biscuit Delivery"]],
        [RN["Cosmic Insight"],      RN["Approach Velocity"], RN["Jack Of All Trades"]],
    ],
}


# ── Page builder ──────────────────────────────────────────────────────────────

def page(keystone, pri_tree, pri_runes, sec_tree, sec_runes, shards):
    """
    Build a rune page dict.
    pri_runes: list of 3 runes — one from each minor row of pri_tree (recommended picks).
    sec_runes: list of 2 runes — one from each of 2 rows of sec_tree (recommended picks).
    primary_rows / secondary_rows: all options per row (for frontend to show alternatives).
    """
    # Mark which secondary rows have a selected rune (for display)
    sec_selected_names = {rn["name"] for rn in sec_runes}
    sec_rows_with_selection = [
        row for row in TREE_ROWS.get(sec_tree, [])
        if any(opt["name"] in sec_selected_names for opt in row)
    ]

    return {
        "keystone":          keystone,
        "primary_tree":      TREES[pri_tree],
        "primary_rows":      TREE_ROWS.get(pri_tree, []),
        "primary_runes":     pri_runes,
        "secondary_tree":    TREES[sec_tree],
        "secondary_rows":    sec_rows_with_selection,
        "secondary_runes":   sec_runes,
        "shards":            shards,
    }


# ── Default rune pages per (role, damage_type) ────────────────────────────────

ROLE_RUNE_PAGES = {
    ("JUNGLE", "AD"): page(
        RN["Conqueror"], "Precision",
        [RN["Triumph"], RN["Legend: Alacrity"], RN["Last Stand"]],
        "Domination", [RN["Grisly Mementos"], RN["Treasure Hunter"]],
        ["Adaptive Force", "Attack Speed", "Health"],
    ),
    ("JUNGLE", "AP"): page(
        RN["Dark Harvest"], "Domination",
        [RN["Cheap Shot"], RN["Grisly Mementos"], RN["Treasure Hunter"]],
        "Sorcery", [RN["Manaflow Band"], RN["Transcendence"]],
        ["Adaptive Force", "Adaptive Force", "Health"],
    ),
    ("MIDDLE", "AD"): page(
        RN["Electrocute"], "Domination",
        [RN["Sudden Impact"], RN["Grisly Mementos"], RN["Treasure Hunter"]],
        "Precision", [RN["Triumph"], RN["Legend: Haste"]],
        ["Adaptive Force", "Adaptive Force", "Armor"],
    ),
    ("MIDDLE", "AP"): page(
        RN["Electrocute"], "Domination",
        [RN["Cheap Shot"], RN["Grisly Mementos"], RN["Treasure Hunter"]],
        "Sorcery", [RN["Manaflow Band"], RN["Transcendence"]],
        ["Adaptive Force", "Adaptive Force", "Health"],
    ),
    ("TOP", "AD"): page(
        RN["Conqueror"], "Precision",
        [RN["Triumph"], RN["Legend: Alacrity"], RN["Last Stand"]],
        "Resolve", [RN["Bone Plating"], RN["Overgrowth"]],
        ["Adaptive Force", "Adaptive Force", "Health"],
    ),
    ("TOP", "AP"): page(
        RN["Conqueror"], "Precision",
        [RN["Triumph"], RN["Legend: Haste"], RN["Last Stand"]],
        "Sorcery", [RN["Manaflow Band"], RN["Transcendence"]],
        ["Adaptive Force", "Adaptive Force", "Health"],
    ),
    ("TOP", "TANK"): page(
        RN["Grasp"], "Resolve",
        [RN["Demolish"], RN["Bone Plating"], RN["Overgrowth"]],
        "Precision", [RN["Triumph"], RN["Legend: Haste"]],
        ["Ability Haste", "Armor", "Health"],
    ),
    ("BOTTOM", "AD"): page(
        RN["Lethal Tempo"], "Precision",
        [RN["Presence of Mind"], RN["Legend: Bloodline"], RN["Cut Down"]],
        "Domination", [RN["Taste of Blood"], RN["Treasure Hunter"]],
        ["Adaptive Force", "Attack Speed", "Health"],
    ),
    ("UTILITY", "AP"): page(
        RN["Summon Aery"], "Sorcery",
        [RN["Manaflow Band"], RN["Transcendence"], RN["Scorch"]],
        "Inspiration", [RN["Biscuit Delivery"], RN["Cosmic Insight"]],
        ["Ability Haste", "Adaptive Force", "Health"],
    ),
    ("UTILITY", "TANK"): page(
        RN["Aftershock"], "Resolve",
        [RN["Font of Life"], RN["Bone Plating"], RN["Overgrowth"]],
        "Inspiration", [RN["Biscuit Delivery"], RN["Cosmic Insight"]],
        ["Ability Haste", "Armor", "Health"],
    ),
}

# ── Per-champion overrides ────────────────────────────────────────────────────

CHAMPION_RUNE_OVERRIDES = {
    # ── Jungle ──
    "MasterYi": {
        "JUNGLE": page(
            RN["Lethal Tempo"], "Precision",
            [RN["Triumph"], RN["Legend: Alacrity"], RN["Last Stand"]],
            "Domination", [RN["Grisly Mementos"], RN["Treasure Hunter"]],
            ["Adaptive Force", "Attack Speed", "Health"],
        ),
    },
    "Warwick": {
        "JUNGLE": page(
            RN["Conqueror"], "Precision",
            [RN["Triumph"], RN["Legend: Alacrity"], RN["Last Stand"]],
            "Resolve", [RN["Bone Plating"], RN["Overgrowth"]],
            ["Adaptive Force", "Attack Speed", "Health"],
        ),
    },
    "Hecarim": {
        "JUNGLE": page(
            RN["Stormraider's Surge"], "Sorcery",
            [RN["Nimbus Cloak"], RN["Celerity"], RN["Gathering Storm"]],
            "Domination", [RN["Sudden Impact"], RN["Treasure Hunter"]],
            ["Adaptive Force", "Adaptive Force", "Health"],
        ),
    },
    "Shaco": {
        "JUNGLE": page(
            RN["Dark Harvest"], "Domination",
            [RN["Sudden Impact"], RN["Grisly Mementos"], RN["Treasure Hunter"]],
            "Precision", [RN["Triumph"], RN["Legend: Alacrity"]],
            ["Adaptive Force", "Adaptive Force", "Health"],
        ),
    },
    "Evelynn": {
        "JUNGLE": page(
            RN["Dark Harvest"], "Domination",
            [RN["Cheap Shot"], RN["Sixth Sense"], RN["Ultimate Hunter"]],
            "Sorcery", [RN["Transcendence"], RN["Gathering Storm"]],
            ["Adaptive Force", "Adaptive Force", "Health"],
        ),
    },
    "KhaZix": {
        "JUNGLE": page(
            RN["Dark Harvest"], "Domination",
            [RN["Sudden Impact"], RN["Grisly Mementos"], RN["Treasure Hunter"]],
            "Precision", [RN["Triumph"], RN["Legend: Alacrity"]],
            ["Adaptive Force", "Adaptive Force", "Health"],
        ),
    },
    "Rengar": {
        "JUNGLE": page(
            RN["Dark Harvest"], "Domination",
            [RN["Cheap Shot"], RN["Grisly Mementos"], RN["Ultimate Hunter"]],
            "Precision", [RN["Triumph"], RN["Legend: Alacrity"]],
            ["Adaptive Force", "Adaptive Force", "Health"],
        ),
    },
    "Graves": {
        "JUNGLE": page(
            RN["Conqueror"], "Precision",
            [RN["Triumph"], RN["Legend: Alacrity"], RN["Last Stand"]],
            "Domination", [RN["Grisly Mementos"], RN["Relentless Hunter"]],
            ["Adaptive Force", "Attack Speed", "Health"],
        ),
    },
    "Kindred": {
        "JUNGLE": page(
            RN["Press the Attack"], "Precision",
            [RN["Triumph"], RN["Legend: Alacrity"], RN["Cut Down"]],
            "Domination", [RN["Taste of Blood"], RN["Relentless Hunter"]],
            ["Adaptive Force", "Attack Speed", "Health"],
        ),
    },
    # ── Mid ──
    "Ahri": {
        "MIDDLE": page(
            RN["Electrocute"], "Domination",
            [RN["Cheap Shot"], RN["Grisly Mementos"], RN["Treasure Hunter"]],
            "Sorcery", [RN["Manaflow Band"], RN["Transcendence"]],
            ["Adaptive Force", "Adaptive Force", "Health"],
        ),
    },
    "Cassiopeia": {
        "MIDDLE": page(
            RN["Stormraider's Surge"], "Sorcery",
            [RN["Nimbus Cloak"], RN["Transcendence"], RN["Gathering Storm"]],
            "Resolve", [RN["Bone Plating"], RN["Overgrowth"]],
            ["Adaptive Force", "Adaptive Force", "Health"],
        ),
    },
    "Ryze": {
        "MIDDLE": page(
            RN["Stormraider's Surge"], "Sorcery",
            [RN["Manaflow Band"], RN["Transcendence"], RN["Gathering Storm"]],
            "Resolve", [RN["Bone Plating"], RN["Overgrowth"]],
            ["Adaptive Force", "Adaptive Force", "Health"],
        ),
    },
    "Veigar": {
        "MIDDLE": page(
            RN["Arcane Comet"], "Sorcery",
            [RN["Manaflow Band"], RN["Transcendence"], RN["Gathering Storm"]],
            "Inspiration", [RN["Biscuit Delivery"], RN["Cosmic Insight"]],
            ["Adaptive Force", "Adaptive Force", "Health"],
        ),
    },
    "Lux": {
        "MIDDLE": page(
            RN["Arcane Comet"], "Sorcery",
            [RN["Manaflow Band"], RN["Transcendence"], RN["Scorch"]],
            "Inspiration", [RN["Biscuit Delivery"], RN["Cosmic Insight"]],
            ["Adaptive Force", "Adaptive Force", "Health"],
        ),
        "UTILITY": page(
            RN["Arcane Comet"], "Sorcery",
            [RN["Manaflow Band"], RN["Transcendence"], RN["Scorch"]],
            "Inspiration", [RN["Biscuit Delivery"], RN["Cosmic Insight"]],
            ["Ability Haste", "Adaptive Force", "Health"],
        ),
    },
    "Yasuo": {
        "MIDDLE": page(
            RN["Lethal Tempo"], "Precision",
            [RN["Triumph"], RN["Legend: Alacrity"], RN["Last Stand"]],
            "Resolve", [RN["Bone Plating"], RN["Overgrowth"]],
            ["Adaptive Force", "Attack Speed", "Health"],
        ),
    },
    "Yone": {
        "MIDDLE": page(
            RN["Lethal Tempo"], "Precision",
            [RN["Triumph"], RN["Legend: Alacrity"], RN["Last Stand"]],
            "Resolve", [RN["Bone Plating"], RN["Overgrowth"]],
            ["Adaptive Force", "Attack Speed", "Health"],
        ),
    },
    "Zed": {
        "MIDDLE": page(
            RN["Electrocute"], "Domination",
            [RN["Sudden Impact"], RN["Grisly Mementos"], RN["Treasure Hunter"]],
            "Precision", [RN["Triumph"], RN["Legend: Alacrity"]],
            ["Adaptive Force", "Adaptive Force", "Armor"],
        ),
    },
    "Akali": {
        "MIDDLE": page(
            RN["Electrocute"], "Domination",
            [RN["Sudden Impact"], RN["Grisly Mementos"], RN["Treasure Hunter"]],
            "Precision", [RN["Triumph"], RN["Legend: Alacrity"]],
            ["Adaptive Force", "Adaptive Force", "Health"],
        ),
    },
    "Katarina": {
        "MIDDLE": page(
            RN["Conqueror"], "Precision",
            [RN["Triumph"], RN["Legend: Haste"], RN["Last Stand"]],
            "Domination", [RN["Sudden Impact"], RN["Relentless Hunter"]],
            ["Adaptive Force", "Adaptive Force", "Health"],
        ),
    },
    "Fizz": {
        "MIDDLE": page(
            RN["Electrocute"], "Domination",
            [RN["Sudden Impact"], RN["Grisly Mementos"], RN["Treasure Hunter"]],
            "Sorcery", [RN["Nimbus Cloak"], RN["Transcendence"]],
            ["Adaptive Force", "Adaptive Force", "Health"],
        ),
    },
    "Ezreal": {
        "BOTTOM": page(
            RN["Arcane Comet"], "Sorcery",
            [RN["Manaflow Band"], RN["Transcendence"], RN["Gathering Storm"]],
            "Inspiration", [RN["Magical Footwear"], RN["Biscuit Delivery"]],
            ["Adaptive Force", "Adaptive Force", "Health"],
        ),
    },
    # ── Bot ──
    "Jinx": {
        "BOTTOM": page(
            RN["Lethal Tempo"], "Precision",
            [RN["Triumph"], RN["Legend: Alacrity"], RN["Last Stand"]],
            "Domination", [RN["Taste of Blood"], RN["Treasure Hunter"]],
            ["Adaptive Force", "Attack Speed", "Health"],
        ),
    },
    "Caitlyn": {
        "BOTTOM": page(
            RN["Fleet Footwork"], "Precision",
            [RN["Presence of Mind"], RN["Legend: Bloodline"], RN["Cut Down"]],
            "Inspiration", [RN["Magical Footwear"], RN["Biscuit Delivery"]],
            ["Adaptive Force", "Attack Speed", "Health"],
        ),
    },
    "Vayne": {
        "BOTTOM": page(
            RN["Lethal Tempo"], "Precision",
            [RN["Triumph"], RN["Legend: Alacrity"], RN["Last Stand"]],
            "Domination", [RN["Taste of Blood"], RN["Relentless Hunter"]],
            ["Adaptive Force", "Attack Speed", "Health"],
        ),
    },
    "KaiSa": {
        "BOTTOM": page(
            RN["Press the Attack"], "Precision",
            [RN["Triumph"], RN["Legend: Alacrity"], RN["Cut Down"]],
            "Domination", [RN["Taste of Blood"], RN["Treasure Hunter"]],
            ["Adaptive Force", "Attack Speed", "Health"],
        ),
    },
    "Jhin": {
        "BOTTOM": page(
            RN["Fleet Footwork"], "Precision",
            [RN["Presence of Mind"], RN["Legend: Bloodline"], RN["Coup de Grace"]],
            "Sorcery", [RN["Absolute Focus"], RN["Gathering Storm"]],
            ["Adaptive Force", "Attack Speed", "Health"],
        ),
    },
    "Draven": {
        "BOTTOM": page(
            RN["Conqueror"], "Precision",
            [RN["Triumph"], RN["Legend: Bloodline"], RN["Last Stand"]],
            "Domination", [RN["Taste of Blood"], RN["Treasure Hunter"]],
            ["Adaptive Force", "Attack Speed", "Health"],
        ),
    },
    "Samira": {
        "BOTTOM": page(
            RN["Conqueror"], "Precision",
            [RN["Triumph"], RN["Legend: Alacrity"], RN["Last Stand"]],
            "Domination", [RN["Sudden Impact"], RN["Treasure Hunter"]],
            ["Adaptive Force", "Attack Speed", "Health"],
        ),
    },
    "Xayah": {
        "BOTTOM": page(
            RN["Lethal Tempo"], "Precision",
            [RN["Presence of Mind"], RN["Legend: Alacrity"], RN["Cut Down"]],
            "Domination", [RN["Taste of Blood"], RN["Treasure Hunter"]],
            ["Adaptive Force", "Attack Speed", "Health"],
        ),
    },
    # ── Top ──
    "Darius": {
        "TOP": page(
            RN["Conqueror"], "Precision",
            [RN["Triumph"], RN["Legend: Haste"], RN["Last Stand"]],
            "Resolve", [RN["Second Wind"], RN["Overgrowth"]],
            ["Adaptive Force", "Adaptive Force", "Health"],
        ),
    },
    "Malphite": {
        "TOP": page(
            RN["Grasp"], "Resolve",
            [RN["Demolish"], RN["Second Wind"], RN["Overgrowth"]],
            "Sorcery", [RN["Manaflow Band"], RN["Transcendence"]],
            ["Ability Haste", "Armor", "Health"],
        ),
    },
    "Garen": {
        "TOP": page(
            RN["Conqueror"], "Precision",
            [RN["Triumph"], RN["Legend: Haste"], RN["Last Stand"]],
            "Resolve", [RN["Second Wind"], RN["Overgrowth"]],
            ["Adaptive Force", "Adaptive Force", "Health"],
        ),
    },
    "Fiora": {
        "TOP": page(
            RN["Conqueror"], "Precision",
            [RN["Triumph"], RN["Legend: Alacrity"], RN["Last Stand"]],
            "Domination", [RN["Sudden Impact"], RN["Treasure Hunter"]],
            ["Adaptive Force", "Adaptive Force", "Health"],
        ),
    },
    "Camille": {
        "TOP": page(
            RN["Conqueror"], "Precision",
            [RN["Triumph"], RN["Legend: Alacrity"], RN["Last Stand"]],
            "Resolve", [RN["Bone Plating"], RN["Overgrowth"]],
            ["Adaptive Force", "Adaptive Force", "Health"],
        ),
    },
    "Irelia": {
        "TOP": page(
            RN["Conqueror"], "Precision",
            [RN["Triumph"], RN["Legend: Alacrity"], RN["Last Stand"]],
            "Resolve", [RN["Bone Plating"], RN["Overgrowth"]],
            ["Adaptive Force", "Adaptive Force", "Health"],
        ),
    },
    "Aatrox": {
        "TOP": page(
            RN["Conqueror"], "Precision",
            [RN["Triumph"], RN["Legend: Haste"], RN["Last Stand"]],
            "Resolve", [RN["Bone Plating"], RN["Overgrowth"]],
            ["Adaptive Force", "Adaptive Force", "Health"],
        ),
    },
    "Sett": {
        "TOP": page(
            RN["Conqueror"], "Precision",
            [RN["Triumph"], RN["Legend: Haste"], RN["Last Stand"]],
            "Resolve", [RN["Bone Plating"], RN["Overgrowth"]],
            ["Adaptive Force", "Adaptive Force", "Health"],
        ),
    },
    "Jax": {
        "TOP": page(
            RN["Conqueror"], "Precision",
            [RN["Triumph"], RN["Legend: Alacrity"], RN["Last Stand"]],
            "Resolve", [RN["Bone Plating"], RN["Revitalize"]],
            ["Adaptive Force", "Attack Speed", "Health"],
        ),
    },
    "Mordekaiser": {
        "TOP": page(
            RN["Conqueror"], "Precision",
            [RN["Triumph"], RN["Legend: Haste"], RN["Last Stand"]],
            "Resolve", [RN["Bone Plating"], RN["Overgrowth"]],
            ["Adaptive Force", "Adaptive Force", "Health"],
        ),
    },
    "Nasus": {
        "TOP": page(
            RN["Conqueror"], "Precision",
            [RN["Triumph"], RN["Legend: Haste"], RN["Last Stand"]],
            "Resolve", [RN["Second Wind"], RN["Revitalize"]],
            ["Adaptive Force", "Adaptive Force", "Health"],
        ),
    },
    "Gwen": {
        "TOP": page(
            RN["Conqueror"], "Precision",
            [RN["Triumph"], RN["Legend: Alacrity"], RN["Last Stand"]],
            "Resolve", [RN["Conditioning"], RN["Overgrowth"]],
            ["Adaptive Force", "Adaptive Force", "Health"],
        ),
    },
    # ── Support ──
    "Thresh": {
        "UTILITY": page(
            RN["Aftershock"], "Resolve",
            [RN["Font of Life"], RN["Bone Plating"], RN["Unflinching"]],
            "Inspiration", [RN["Biscuit Delivery"], RN["Cosmic Insight"]],
            ["Ability Haste", "Armor", "Health"],
        ),
    },
    "Blitzcrank": {
        "UTILITY": page(
            RN["Aftershock"], "Resolve",
            [RN["Font of Life"], RN["Bone Plating"], RN["Overgrowth"]],
            "Precision", [RN["Triumph"], RN["Legend: Haste"]],
            ["Ability Haste", "Armor", "Health"],
        ),
    },
    "Leona": {
        "UTILITY": page(
            RN["Aftershock"], "Resolve",
            [RN["Font of Life"], RN["Bone Plating"], RN["Overgrowth"]],
            "Inspiration", [RN["Biscuit Delivery"], RN["Cosmic Insight"]],
            ["Ability Haste", "Armor", "Health"],
        ),
    },
    "Nautilus": {
        "UTILITY": page(
            RN["Aftershock"], "Resolve",
            [RN["Font of Life"], RN["Bone Plating"], RN["Overgrowth"]],
            "Inspiration", [RN["Biscuit Delivery"], RN["Cosmic Insight"]],
            ["Ability Haste", "Armor", "Health"],
        ),
    },
    "Soraka": {
        "UTILITY": page(
            RN["Arcane Comet"], "Sorcery",
            [RN["Manaflow Band"], RN["Transcendence"], RN["Scorch"]],
            "Resolve", [RN["Second Wind"], RN["Revitalize"]],
            ["Ability Haste", "Adaptive Force", "Health"],
        ),
    },
    "Nami": {
        "UTILITY": page(
            RN["Summon Aery"], "Sorcery",
            [RN["Manaflow Band"], RN["Transcendence"], RN["Scorch"]],
            "Inspiration", [RN["Biscuit Delivery"], RN["Cosmic Insight"]],
            ["Ability Haste", "Adaptive Force", "Health"],
        ),
    },
    "Lulu": {
        "UTILITY": page(
            RN["Summon Aery"], "Sorcery",
            [RN["Manaflow Band"], RN["Celerity"], RN["Scorch"]],
            "Inspiration", [RN["Biscuit Delivery"], RN["Cosmic Insight"]],
            ["Ability Haste", "Adaptive Force", "Health"],
        ),
    },
    "Janna": {
        "UTILITY": page(
            RN["Summon Aery"], "Sorcery",
            [RN["Manaflow Band"], RN["Celerity"], RN["Scorch"]],
            "Inspiration", [RN["Biscuit Delivery"], RN["Cosmic Insight"]],
            ["Ability Haste", "Adaptive Force", "Health"],
        ),
    },
    "Seraphine": {
        "UTILITY": page(
            RN["Arcane Comet"], "Sorcery",
            [RN["Manaflow Band"], RN["Transcendence"], RN["Scorch"]],
            "Inspiration", [RN["Biscuit Delivery"], RN["Cosmic Insight"]],
            ["Ability Haste", "Adaptive Force", "Health"],
        ),
    },
    "Pyke": {
        "UTILITY": page(
            RN["Electrocute"], "Domination",
            [RN["Sudden Impact"], RN["Grisly Mementos"], RN["Ultimate Hunter"]],
            "Precision", [RN["Triumph"], RN["Legend: Alacrity"]],
            ["Adaptive Force", "Adaptive Force", "Armor"],
        ),
    },
    "Karma": {
        "UTILITY": page(
            RN["Summon Aery"], "Sorcery",
            [RN["Manaflow Band"], RN["Transcendence"], RN["Scorch"]],
            "Resolve", [RN["Bone Plating"], RN["Revitalize"]],
            ["Ability Haste", "Adaptive Force", "Health"],
        ),
    },
    "Zilean": {
        "UTILITY": page(
            RN["Arcane Comet"], "Sorcery",
            [RN["Manaflow Band"], RN["Transcendence"], RN["Gathering Storm"]],
            "Inspiration", [RN["Biscuit Delivery"], RN["Cosmic Insight"]],
            ["Ability Haste", "Adaptive Force", "Health"],
        ),
    },
    "Milio": {
        "UTILITY": page(
            RN["Summon Aery"], "Sorcery",
            [RN["Manaflow Band"], RN["Transcendence"], RN["Scorch"]],
            "Inspiration", [RN["Biscuit Delivery"], RN["Cosmic Insight"]],
            ["Ability Haste", "Adaptive Force", "Health"],
        ),
    },
    "Bard": {
        "UTILITY": page(
            RN["First Strike"], "Inspiration",
            [RN["Magical Footwear"], RN["Biscuit Delivery"], RN["Cosmic Insight"]],
            "Domination", [RN["Taste of Blood"], RN["Treasure Hunter"]],
            ["Ability Haste", "Adaptive Force", "Health"],
        ),
    },
}

# ── Skill orders ──────────────────────────────────────────────────────────────
# max_order: priority from highest to lowest (R always first where applicable)
# first_3:   what to put points into at levels 1, 2, 3

SKILL_ORDERS = {
    # Jungle
    "MasterYi":  {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Q through walls to escape or engage"},
    "Warwick":   {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Q for sustain — max it first for healing"},
    "Hecarim":   {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "E before engaging to gain max MS boost"},
    "Vi":        {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Q to gap close, E for wave clear"},
    "Amumu":     {"max_order": "R > E > Q > W", "first_3": ["E", "Q", "W"],  "tip": "E first for AoE clear, R to teamfight"},
    "Kayn":      {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Collect form by targeting the opposing carry type"},
    "LeeSin":    {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "Q > ward hop is core mobility mechanic"},
    "Graves":    {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Reload between autos — don't spam abilities"},
    "KhaZix":    {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "Evolve Q first, isolate targets for bonus damage"},
    "Evelynn":   {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "Stay hidden post-6, gank from unexpected angles"},
    "Shaco":     {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Place boxes at jungle camps for extra fear CC"},
    "Nunu":      {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Snowball to engage, use R in brush unseen"},
    "JarvanIV":  {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "E+Q combo to knock up, R to trap carries"},
    "Rammus":    {"max_order": "R > E > Q > W", "first_3": ["E", "Q", "W"],  "tip": "Q into target, E to return damage, R in teamfights"},
    "Sejuani":   {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Q to initiate, land R on grouped enemies"},
    "Zac":       {"max_order": "R > E > Q > W", "first_3": ["E", "Q", "W"],  "tip": "E into enemy team, chunk with Q"},
    "Volibear":  {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "R disables towers — use it when diving"},
    "Kindred":   {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Track marks for bonus stacks and scaling"},
    "Rengar":    {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Leap from brush, use empowered Q on target"},
    "Elise":     {"max_order": "R > E > Q > W", "first_3": ["E", "Q", "W"],  "tip": "Human E stun, then swap to Spider for burst"},
    # Mid
    "Ahri":      {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Save R charges to reposition, not just to engage"},
    "Veigar":    {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Stack passive on minions, E cage before W"},
    "Lux":       {"max_order": "R > E > Q > W", "first_3": ["E", "Q", "W"],  "tip": "E clears waves; Q root sets up everything else"},
    "Zed":       {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "W shadow first, then Q+E combo for max burst"},
    "Annie":     {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "Auto-attack to stack passive, stun with 4 stacks"},
    "Syndra":    {"max_order": "R > Q > W > E", "first_3": ["Q", "E", "W"],  "tip": "Collect spheres before using R for max damage"},
    "Viktor":    {"max_order": "R > E > Q > W", "first_3": ["E", "Q", "W"],  "tip": "Upgrade E first, then Q for shield + slow"},
    "Katarina":  {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Collect daggers to reset cooldowns and spam E"},
    "Diana":     {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Q to trigger R reset — use Q before R on first target"},
    "Fizz":      {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "E to dodge key skillshots, Q to stick to target"},
    "Orianna":   {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "Keep ball near carries, land R on full team"},
    "Ekko":      {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "W circle on predicted path, not where they stand now"},
    "Talon":     {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Roam at level 6 — your R makes it free"},
    "LeBlanc":   {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "Q+W for burst, W return as escape if needed"},
    "Akali":     {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Shroud to dodge crucial abilities, R twice to finish"},
    "Yasuo":     {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Stack Q knockup, combo with any teammate's CC"},
    "Yone":      {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "E then R for massive team engage — save for 2+ targets"},
    "Cassiopeia":{"max_order": "R > E > Q > W", "first_3": ["E", "Q", "W"],  "tip": "R from front to face — don't use it from behind"},
    "Ryze":      {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "Build mana first — all abilities scale off mana"},
    "Brand":     {"max_order": "R > W > Q > E", "first_3": ["W", "Q", "E"],  "tip": "W > Q > E to proc passive — all abilities stack Blaze"},
    # Top
    "Darius":    {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "Stack 5 bleeds then R — R resets on kill"},
    "Camille":   {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "W on minions to heal during trades"},
    "Garen":     {"max_order": "R > E > Q > W", "first_3": ["E", "Q", "W"],  "tip": "E spin through minions for bonus resistance"},
    "Malphite":  {"max_order": "R > E > W > Q", "first_3": ["E", "Q", "W"],  "tip": "Build armor — Q passive scales with armor"},
    "Sett":      {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "Collect Grit (W passive) by taking damage, then dump it"},
    "Jax":       {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "E block autos for 2s, then stun — trade during block"},
    "Irelia":    {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Q resets on last-hit — dash through minions to enemies"},
    "Nasus":     {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "Farm Q stacks before 15 mins — aim for 200+ stacks"},
    "Tryndamere": {"max_order": "R > Q > E > W","first_3": ["E", "Q", "W"],  "tip": "R at low HP, spin through walls to disengage"},
    "Gwen":      {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "W makes you untargetable to enemies outside it"},
    "Aatrox":    {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "Sweet spot of Q (center) deals bonus damage"},
    "Fiora":     {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "Hit all 4 Vitals in R for massive true damage heal"},
    "Mordekaiser": {"max_order": "R > Q > E > W","first_3": ["Q", "E", "W"], "tip": "R to isolate fed carries in 1v1 death realm"},
    "Renekton":  {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "Empowered W stuns — build Fury before trading"},
    # Bot
    "Jinx":      {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "Get a reset (kill/assist) to snowball with passive"},
    "Caitlyn":   {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "Set W under E to force enemies into your trap"},
    "MissFortune":{"max_order": "R > Q > W > E","first_3": ["Q", "W", "E"],  "tip": "R from brush or Flash R to catch enemies grouped"},
    "Jhin":      {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "4th shot crits — time your autos for max burst"},
    "Ashe":      {"max_order": "R > Q > W > E", "first_3": ["W", "Q", "E"],  "tip": "W for poke/vision, Q when fully stacked by autos"},
    "Sivir":     {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "E to spellshield key CC, then go aggressive"},
    "KaiSa":     {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "Stack passive with Q, W to mark, E in to finish"},
    "Xayah":     {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Leave feathers, E to recall them and root enemies"},
    "Draven":    {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "Catch axes in predictable spots to chain Q indefinitely"},
    "Vayne":     {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Pin enemies to walls with E for true damage proc"},
    "Ezreal":    {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "Q stacks items — spam it on minions or enemies"},
    "Tristana":  {"max_order": "R > Q > E > W", "first_3": ["E", "Q", "W"],  "tip": "E resets on kill — dive carries, E, kill, E again"},
    "Lucian":    {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "Each ability triggers a double passive auto after cast"},
    "Samira":    {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "Build Style gauge to S then chain R for massive burst"},
    # Support
    "Thresh":    {"max_order": "R > E > Q > W", "first_3": ["Q", "W", "E"],  "tip": "Q hook then walk through to chain — or just E W Q"},
    "Blitzcrank":{"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Position in brush, Q the squishiest target"},
    "Nami":      {"max_order": "R > W > Q > E", "first_3": ["W", "Q", "E"],  "tip": "W is your main heal and damage tool — max it first"},
    "Leona":     {"max_order": "R > E > Q > W", "first_3": ["E", "Q", "W"],  "tip": "E>Q chain stun — activate Q before E lands"},
    "Morgana":   {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "Black Shield (E) on your carry before key CC lands"},
    "Nautilus":  {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Auto-attack resets with passive knockup — chain CC"},
    "Soraka":    {"max_order": "R > W > Q > E", "first_3": ["W", "Q", "E"],  "tip": "Self-sacrifice HP for heals — Q on enemies restores it"},
    "Janna":     {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "R to disengage when allies dive in — reposition carries"},
    "Alistar":   {"max_order": "R > W > Q > E", "first_3": ["W", "Q", "E"],  "tip": "W then Q instantly for knock-up combo into wall"},
    "Sona":      {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "Proc Power Chord (every 3 spells) on high-value targets"},
    "Seraphine": {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "W shield on low HP allies, R across map to engage"},
    "Pyke":      {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "R resets and shares gold — execute low HP targets"},
    "Bard":      {"max_order": "R > Q > W > E", "first_3": ["Q", "W", "E"],  "tip": "Collect Chimes for stacks then use W heals effectively"},
    "Brand":     {"max_order": "R > W > Q > E", "first_3": ["W", "Q", "E"],  "tip": "Stack Blaze on multiple enemies before landing R"},
    "Karma":     {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Mantra Q for burst, Mantra E for shield power"},
    "Zilean":    {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Double bomb (E+Q+E) for stun — save R for clutch revives"},
    "Milio":     {"max_order": "R > W > Q > E", "first_3": ["W", "Q", "E"],  "tip": "R cleanses CC from full team — save it for key moments"},
    "Lulu":      {"max_order": "R > W > E > Q", "first_3": ["W", "E", "Q"],  "tip": "W on carries to polymorph threats or speed up allies"},
}

DEFAULT_SKILL_ORDERS = {
    "AD":   {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Max primary damage ability first"},
    "AP":   {"max_order": "R > Q > E > W", "first_3": ["Q", "E", "W"],  "tip": "Max primary damage ability first"},
    "TANK": {"max_order": "R > E > Q > W", "first_3": ["E", "Q", "W"],  "tip": "Max CC or sustain ability first"},
}


def get_rune_page(champion_id: str, role: str, damage_type: str) -> dict:
    """Return the best rune page for a champion/role combo."""
    override = CHAMPION_RUNE_OVERRIDES.get(champion_id, {}).get(role)
    if override:
        return override
    # Try exact match, then AD fallback for same role, then global default.
    # This prevents TANK champs from falling to MIDDLE AP (which has wrong shards).
    return (
        ROLE_RUNE_PAGES.get((role, damage_type)) or
        ROLE_RUNE_PAGES.get((role, "AD")) or
        ROLE_RUNE_PAGES.get(("MIDDLE", "AP"))
    )


def get_skill_order(champion_id: str, damage_type: str) -> dict:
    """Return skill levelling order for a champion."""
    return SKILL_ORDERS.get(champion_id, DEFAULT_SKILL_ORDERS.get(damage_type, DEFAULT_SKILL_ORDERS["AD"]))
