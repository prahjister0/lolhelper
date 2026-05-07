# Contributing Champion Strategies

Thank you for helping improve LoL Advisor! Community strategies are reviewed by a human before being merged, which means they're higher quality than AI-extracted ones and take priority in the advisor.

## How to contribute

1. **Fork** this repository on GitHub
2. **Create** a JSON file at `strategies/{Champion}/{ROLE}.json`
   - Champion must match the Data Dragon ID exactly (e.g. `Jinx`, `AurelionSol`, `LeeSin`, `Wukong`)
   - Role must be one of: `TOP`, `JUNGLE`, `MIDDLE`, `BOTTOM`, `UTILITY`
3. **Write** your strategy using the schema below
4. **Submit** a pull request

The maintainer will review it, merge it, and all users who sync community strategies will get your advice immediately.

---

## File location

```
strategies/
  Jinx/
    BOTTOM.json
  AurelionSol/
    MIDDLE.json
  LeeSin/
    JUNGLE.json
```

---

## Template

Copy this and fill in what you know. All fields are optional except `champion` and `role`. Use `null` for fields you're unsure about.

```json
{
  "champion": "ChampionDataDragonId",
  "role": "BOTTOM",
  "patch": "16.9",
  "contributor": "your_github_username",

  "playstyle_summary": "One sentence. Max 20 words.",
  "early_game_plan": "What to focus on before 15 minutes. Max 20 words.",
  "mid_game_plan": "Priorities between 15-30 minutes. Max 20 words.",
  "late_game_plan": "Win condition after 30 minutes. Max 20 words.",
  "win_condition": "The single most important thing to do to win.",
  "ability_priority": "R > Q > E > W",
  "avoid_tips": "The biggest mistake players make. Max 20 words.",
  "keystone_note": "Which keystone and why. Max 20 words.",

  "powerspikes": [
    {
      "timing": "level 6",
      "note": "Why this level matters and what to do"
    },
    {
      "timing": "Kraken Slayer",
      "note": "First big item spike — look for fights"
    }
  ],

  "matchups": {
    "Caitlyn": {
      "difficulty": "hard",
      "early_game_tip": "Stay behind minions to avoid Headshot. Max 20 words.",
      "trading_pattern": "Only trade when she wastes her E. Max 20 words.",
      "powerspike_timing": "You outscale at 3 items. Max 20 words.",
      "key_counters": [
        "Stand behind minions to block Headshot",
        "Fight when she has no E charge"
      ],
      "item_spike_note": "Immortal Shieldbow helps survive her burst combo."
    }
  }
}
```

---

## Field descriptions

| Field | Required | Description |
|---|---|---|
| `champion` | ✅ | Data Dragon champion ID (case-sensitive) |
| `role` | ✅ | `TOP`, `JUNGLE`, `MIDDLE`, `BOTTOM`, or `UTILITY` |
| `patch` | — | Patch version like `16.9`, or `any` for timeless tips |
| `contributor` | — | Your GitHub username |
| `playstyle_summary` | — | One-sentence overview of how the champion plays |
| `early_game_plan` | — | First 15 minutes — farm safely, play aggressive, etc. |
| `mid_game_plan` | — | 15-30 min — objectives, roaming, teamfights |
| `late_game_plan` | — | After 30 min — how to close out the game |
| `win_condition` | — | The one thing that wins games |
| `ability_priority` | — | Max order: `R > Q > E > W` |
| `avoid_tips` | — | Common mistake to avoid |
| `keystone_note` | — | Recommended keystone and brief reason |
| `powerspikes` | — | List of `{"timing": "...", "note": "..."}` entries |
| `matchups` | — | Per-enemy object keyed by Data Dragon champion ID |

---

## Champion ID reference

Find the correct Data Dragon ID at:
`https://ddragon.leagueoflegends.com/cdn/14.9.1/data/en_US/champion.json`

Common gotchas:
- `AurelionSol` (not `Aurelion Sol`)
- `LeeSin` (not `Lee Sin`)
- `Wukong` (not `MonkeyKing`)
- `Nunu` (not `NunuWillump`)
- `TwistedFate` (not `Twisted Fate`)

---

## Tips for good contributions

- **Be specific** — "poke with Q before 6" is better than "play safe"
- **Be concise** — each field is spoken via text-to-speech during gameplay
- **Focus on actionable advice** — things the player can do right now
- **One PR per champion** — makes review easier
- **Matchups** — even just 3-5 hard matchup entries are very valuable

Thank you for contributing!
