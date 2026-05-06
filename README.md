# LoL Advisor

A real-time League of Legends companion that reads from the LoL Live Client Data API and gives in-game item build advice, enemy threat analysis, and post-game history — all served through a local web UI.

## Features

- **Live build advice** — recommends the next item to buy based on your champion, role, current gold, and what enemies you're facing
- **Counter-item detection** — flags when you should adapt your build against heavy AP, tanks, healing, etc.
- **TTS alerts** — speaks item advice and low-HP warnings so you don't have to keep glancing at the window
- **Game history** — records every game with per-minute snapshots; shows KDA, gold, items, and win/loss
- **Build lookup** — browse the recommended build path for any champion/role without being in a game
- **Item skip** — permanently suppress items you never want recommended

## Requirements

- Python 3.11+
- Node.js 18+ (to build the frontend)
- League of Legends (Windows) — the Live Client Data API runs locally while a game is active

## Setup

### 1. Clone and install Python dependencies

```bash
git clone https://github.com/yourname/lolhelper.git
cd lolhelper
pip install -r requirements.txt
```

### 2. Build the frontend

```bash
cd frontend
npm install
npm run build
cd ..
```

### 3. Configure (optional)

```bash
cp .env.example .env
# edit .env if you want to change the port or log level
```

### 4. Run

Double-click **`start.bat`**, or run manually:

```bash
python -m uvicorn backend.main:app --port 8000
```

Then open **http://localhost:8000** in your browser.  
The UI updates automatically when a game starts.

## Scripts

| Script | Purpose |
|---|---|
| `start.bat` | Start the backend and open the browser |
| `stop.bat` | Stop the backend |
| `record_game.bat` | Standalone game recorder (alternative to the built-in auto-recorder) |
| `analyse_game.bat <id>` | Print a full timeline report for a recorded session |

## Project structure

```
backend/
  main.py            FastAPI app — WebSocket, REST endpoints, poller callbacks
  advisor.py         Build advice engine
  poller.py          Async LoL Live Client API poller
  recorder.py        Snapshot recording and session management
  game_state.py      Typed game state from raw API data
  tts.py             Edge TTS wrapper
  db/                SQLAlchemy models and database init
  scraper/           Data Dragon champion/item scraper
frontend/
  src/               React source (Vite)
  dist/              Built output served by FastAPI (generated — not in repo)
data/
  config/            Static champion properties for counter-item logic
tests/               Pytest test suite
```

## Notes

- The Live Client Data API only runs on the same machine as the LoL client (`https://127.0.0.1:2999`). SSL verification is intentionally disabled for this self-signed local certificate.
- Champion and item data is downloaded automatically from Data Dragon on first run.
- The SQLite database is stored at `data/lol_advisor.db` and is not included in the repo.
