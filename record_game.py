"""Entry point — run this before starting your game."""
import asyncio
from backend.recorder import run_recorder

if __name__ == "__main__":
    asyncio.run(run_recorder())
