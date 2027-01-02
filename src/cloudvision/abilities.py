"""The name, agent, type and landing label of every ability. The web page reads the same file."""

from __future__ import annotations

from pathlib import Path

import orjson

ABILITIES: dict[str, dict[str, str]] = orjson.loads(Path(__file__).with_name("abilities.json").read_bytes())
"""By GRID's ID. A person who plays the game checked the types, and the landings are still suggestions.

The landing says what is known about a throw that hurt nobody, see `analysis.landings`. "not_possible" is placed on a map screen or from far away,
so the aim says nothing about it."""
