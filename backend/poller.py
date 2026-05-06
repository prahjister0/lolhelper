"""
Polls the LoL Live Client Data API at a set interval.

Endpoint: https://127.0.0.1:2999/liveclientdata/allgamedata
- Uses a self-signed SSL certificate — verification is disabled intentionally.
- Detects game start, game running, and game end states.
- Calls registered callbacks with the parsed GameState on each tick.
"""
import asyncio
import logging
from typing import Callable, Awaitable, Optional
from enum import Enum

import httpx

from backend.game_state import GameState

logger = logging.getLogger(__name__)

LOL_API_BASE = "https://127.0.0.1:2999/liveclientdata"
ALLGAMEDATA_URL = f"{LOL_API_BASE}/allgamedata"
POLL_INTERVAL_SECONDS = 1.5   # How often to hit the API
RETRY_INTERVAL_SECONDS = 3.0  # How often to retry when game is not detected


class GameStatus(str, Enum):
    NOT_RUNNING = "not_running"
    LOADING = "loading"
    IN_GAME = "in_game"
    ENDED = "ended"


class GamePoller:
    """
    Async poller that continuously reads from the LoL Live Client Data API.

    Usage:
        poller = GamePoller()
        poller.on_state_update(my_async_callback)
        poller.on_game_start(my_start_callback)
        poller.on_game_end(my_end_callback)
        await poller.start()
    """

    def __init__(
        self,
        poll_interval: float = POLL_INTERVAL_SECONDS,
        retry_interval: float = RETRY_INTERVAL_SECONDS,
    ):
        self.poll_interval = poll_interval
        self.retry_interval = retry_interval
        self.status = GameStatus.NOT_RUNNING
        self.last_state: Optional[GameState] = None
        self._running = False
        self._last_event_count = 0

        # Registered callbacks
        self._state_callbacks: list[Callable[[GameState], Awaitable[None]]] = []
        self._start_callbacks: list[Callable[[GameState], Awaitable[None]]] = []
        self._end_callbacks: list[Callable[[], Awaitable[None]]] = []

    # ── Callback registration ─────────────────────────────────────────────────

    def on_state_update(self, callback: Callable[[GameState], Awaitable[None]]):
        """Register a callback invoked every poll tick with the current GameState."""
        self._state_callbacks.append(callback)

    def on_game_start(self, callback: Callable[[GameState], Awaitable[None]]):
        """Register a callback invoked once when a game is first detected."""
        self._start_callbacks.append(callback)

    def on_game_end(self, callback: Callable[[], Awaitable[None]]):
        """Register a callback invoked when the game ends / client disconnects."""
        self._end_callbacks.append(callback)

    # ── Main loop ─────────────────────────────────────────────────────────────

    async def start(self):
        """Start polling. Runs forever until stop() is called."""
        self._running = True
        logger.info("[Poller] Starting LoL Live Client poller...")

        async with httpx.AsyncClient(verify=False, timeout=2.0) as client:
            while self._running:
                try:
                    response = await client.get(ALLGAMEDATA_URL)
                    response.raise_for_status()
                    raw_data = response.json()
                    await self._handle_data(raw_data)
                    await asyncio.sleep(self.poll_interval)

                except (httpx.ConnectError, httpx.ConnectTimeout,
                        httpx.RemoteProtocolError):
                    await self._handle_no_game()
                    await asyncio.sleep(self.retry_interval)

                except httpx.ReadTimeout:
                    logger.debug("[Poller] Read timeout — game may be loading")
                    await asyncio.sleep(self.retry_interval)

                except httpx.HTTPStatusError as e:
                    logger.warning(f"[Poller] HTTP error: {e.response.status_code}")
                    await asyncio.sleep(self.retry_interval)

                except Exception as e:
                    logger.error(f"[Poller] Unexpected error: {e}", exc_info=True)
                    await asyncio.sleep(self.retry_interval)

    def stop(self):
        """Signal the polling loop to stop."""
        self._running = False
        logger.info("[Poller] Stopping...")

    # ── Internal handlers ─────────────────────────────────────────────────────

    async def _handle_data(self, raw_data: dict):
        """Parse raw API data and fire callbacks."""
        try:
            state = GameState.from_raw(raw_data)
        except Exception as e:
            logger.error(f"[Poller] Failed to parse game state: {e}", exc_info=True)
            return

        was_running = self.status == GameStatus.IN_GAME
        self.status = GameStatus.IN_GAME
        self.last_state = state

        # Fire game-start callbacks on first successful parse
        if not was_running:
            logger.info(
                f"[Poller] Game detected! "
                f"Champion: {state.active_player.champion_name} | "
                f"Summoner: {state.active_player.summoner_name}"
            )
            for cb in self._start_callbacks:
                await cb(state)

        # Fire state update callbacks every tick
        for cb in self._state_callbacks:
            await cb(state)

    async def _handle_no_game(self):
        """Handle connection failure — game not running."""
        if self.status == GameStatus.IN_GAME:
            logger.info("[Poller] Game ended or client closed.")
            self.status = GameStatus.ENDED
            self._last_event_count = 0
            # Fire end callbacks BEFORE clearing last_state so that
            # on_game_end can still read poller.last_state for outcome detection.
            for cb in self._end_callbacks:
                await cb()
            self.last_state = None
        elif self.status != GameStatus.NOT_RUNNING:
            self.status = GameStatus.NOT_RUNNING

        logger.debug("[Poller] Waiting for LoL game to start...")
