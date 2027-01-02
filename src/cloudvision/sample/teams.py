"""Made-up teams and players, and what their agents and weapons can do.

Agent and ability IDs are the ones GRID uses, so the sample matches fit the ability list.
All other numbers are rough guesses that make a round look right. They are not game data.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Ability:
    id: str
    slot: str
    kind: str
    """What it does in the simulation, see `RoundSim._take_effect`."""
    charges: int = 1
    map_wide: bool = False
    """Placed on a map screen instead of thrown, so the aim says nothing."""


def _agent(*rows: tuple) -> tuple[Ability, ...]:
    slots = {"1": "ABILITY_1", "2": "ABILITY_2", "G": "GRENADE", "X": "ULTIMATE"}
    return tuple(Ability(r[0], slots[r[1]], r[2], *r[3:]) for r in rows)


AGENTS = {
    "breach": _agent(("aftershock", "G", "burst"), ("flashpoint", "1", "flash", 2), ("fault-line", "2", "stun"), ("rolling-thunder", "X", "ult-area")),
    "brimstone": _agent(("stim-beacon", "G", "boost"), ("incendiary", "1", "molly"), ("sky-smoke", "2", "smoke", 3, True), ("orbital-strike", "X", "ult-hit", 1, True)),
    "cypher": _agent(("trapwire", "G", "trap", 2), ("cyber-cage", "1", "puff", 2), ("spycam", "2", "scout"), ("neural-theft", "X", "ult-area")),
    "fade": _agent(("prowler", "G", "scout", 2), ("seize", "1", "stun"), ("haunt", "2", "recon"), ("nightfall", "X", "ult-area")),
    "jett": _agent(("cloudburst", "G", "puff", 2), ("updraft", "1", "dash"), ("tailwind", "2", "dash")),
    "kay/o": _agent(("frag-ment", "G", "molly"), ("flash-drive", "1", "flash", 2), ("zero-point", "2", "recon"), ("null-cmd", "X", "ult-area")),
    "killjoy": _agent(("nanoswarm", "G", "molly", 2), ("alarmbot", "1", "trap"), ("turret", "2", "turret"), ("lockdown", "X", "ult-area")),
    "neon": _agent(("fast-lane", "G", "wall"), ("relay-bolt", "1", "stun", 2), ("high-gear", "2", "dash", 2)),
    "omen": _agent(("shrouded-step", "G", "dash", 2), ("paranoia", "1", "flash"), ("dark-cover", "2", "smoke", 2, True), ("from-the-shadows", "X", "ult-area", 1, True)),
    "phoenix": _agent(("blaze", "G", "wall"), ("hot-hands", "1", "molly"), ("curveball", "2", "flash", 2)),
    "raze": _agent(("boom-bot", "G", "scout"), ("blast-pack", "1", "dash", 2), ("paint-shells", "2", "burst"), ("showstopper", "X", "ult-hit")),
    "sage": _agent(("barrier-orb", "G", "wall"), ("slow-orb", "1", "stun", 2), ("healing-orb", "2", "heal"), ("resurrection", "X", "ult-revive")),
    "skye": _agent(("regrowth", "G", "heal"), ("trailblazer", "1", "scout"), ("guiding-light", "2", "flash", 2), ("seekers", "X", "ult-area")),
    "sova": _agent(("owl-drone", "G", "scout"), ("shock-bolt", "1", "burst", 2), ("recon-bolt", "2", "recon"), ("hunter's-fury", "X", "ult-hit")),
    "viper": _agent(("snake-bite", "G", "molly", 2), ("poison-cloud", "1", "smoke"), ("toxic-screen", "2", "wall"), ("viper's-pit", "X", "ult-area")),
}


@dataclass(frozen=True)
class Weapon:
    cost: int
    near: float
    """How strong it is in a close fight, compared with a Vandal."""
    far: float
    body: int
    head: int
    pause: float = 0.0
    """Seconds between two shots that can hit, for slow weapons."""


WEAPONS = {
    "classic": Weapon(0, 0.5, 0.3, 26, 78),
    "ghost": Weapon(500, 0.6, 0.5, 30, 105),
    "sheriff": Weapon(800, 0.65, 0.65, 55, 159, 0.5),
    "marshal": Weapon(950, 0.45, 0.9, 101, 202, 1.0),
    "stinger": Weapon(1100, 0.75, 0.4, 27, 67),
    "spectre": Weapon(1600, 0.9, 0.6, 26, 78),
    "bulldog": Weapon(2050, 0.85, 0.8, 35, 115),
    "phantom": Weapon(2900, 1.05, 0.95, 39, 156),
    "vandal": Weapon(2900, 1.0, 1.05, 40, 160),
    "operator": Weapon(4700, 0.9, 2.1, 150, 255, 1.4),
}
ARMOR = {None: (0, 0), "lightshield": (400, 25), "heavyshield": (1000, 50)}


@dataclass(frozen=True)
class Style:
    """How a made-up team likes to play. Gives every team habits a coach can find."""

    favorite: str
    """The site they go to more often."""
    fast: float
    """Share of rounds in which they go early."""
    split: float
    """Share of rounds in which two players come through mid."""
    defense: tuple[tuple[int, ...], ...]
    """Players on A, in mid, on B, and on C if there is one. The first one is used most."""


@dataclass(frozen=True)
class MadeUpTeam:
    id: str
    name: str
    players: tuple[tuple[str, str], ...]
    """Name and agent. The first player uses the Operator."""
    style: Style
    three: Style
    """How they play on a map with three sites."""

    def style_on(self, sites: int) -> Style:
        return self.three if sites == 3 else self.style


TEAMS = (
    MadeUpTeam("demo-t1", "Copper Foxes", (("rustle", "raze"), ("kindle", "sova"), ("ochre", "viper"), ("marl", "killjoy"), ("tinder", "omen")),
               Style("A", 0.35, 0.3, ((2, 1, 2), (3, 0, 2))),
               Style("C", 0.35, 0.3, ((2, 0, 1, 2), (2, 1, 0, 2)))),
    MadeUpTeam("demo-t2", "Night Harbor", (("skiffle", "jett"), ("lanternfish", "brimstone"), ("brine", "cypher"), ("moorhen", "skye"), ("tidepool", "fade")),
               Style("B", 0.2, 0.45, ((2, 0, 3), (2, 1, 2))),
               Style("A", 0.2, 0.45, ((2, 0, 0, 3), (2, 0, 1, 2)))),
    MadeUpTeam("demo-t3", "Paper Comets", (("quire", "neon"), ("vellum", "omen"), ("foldaway", "kay/o"), ("confetto", "sova"), ("inkling", "killjoy")),
               Style("B", 0.5, 0.15, ((2, 1, 2), (1, 2, 2))),
               Style("C", 0.5, 0.15, ((2, 0, 1, 2), (2, 0, 0, 3)))),
    MadeUpTeam("demo-t4", "Velvet Anvil", (("corduroy", "phoenix"), ("tongs", "viper"), ("satinet", "sage"), ("bellows", "breach"), ("hemline", "cypher")),
               Style("A", 0.15, 0.35, ((3, 0, 2), (2, 1, 2), (3, 1, 1))),
               Style("B", 0.15, 0.35, ((3, 0, 0, 2), (2, 1, 0, 2), (1, 0, 2, 2)))),
)
