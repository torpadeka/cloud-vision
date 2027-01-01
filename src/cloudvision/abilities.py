"""The name, agent and type of every ability. The web page reads the same file."""

from __future__ import annotations

from pathlib import Path

import orjson

ABILITIES: dict[str, dict[str, str]] = orjson.loads(Path(__file__).with_name("abilities.json").read_bytes())
"""By GRID's ID. A person who plays the game checked the types.

Some have the landing "not_possible": they are placed on a map screen or from far away, so the aim says nothing about them."""
