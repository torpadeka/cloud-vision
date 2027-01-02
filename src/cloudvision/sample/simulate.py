"""Plays one made-up round.

This is a toy, not a model of VALORANT. It has to look right in a replay and give the
later features something to find: habits, repeated throws, trades, retakes and clutches.

Every player follows a small script (a generator that takes one step per call). Fights,
rotations and the spike replace or interrupt these scripts.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from random import Random

import numpy as np

from .arena import SIGHT, Arena
from .spots import MID, Habits, Place, Spots
from .teams import AGENTS, ARMOR, WEAPONS, Ability, Style

STEP = 0.25
ROUND = 100.0
SPIKE = 45.0
PLANTING, DEFUSING = 4.0, 7.0
RUN, WALK = 5.4, 2.9
ULTIMATE_COST = 7

Vec = tuple[float, float, float]
Script = Iterator[None]


@dataclass(eq=False)
class Player:
    """What a player keeps between rounds, and where they are right now."""

    id: str
    name: str
    agent: str
    team: str
    skill: float
    habits: Habits
    money: int = 800
    weapon: str = "classic"
    armor: str | None = None
    ultimate: int = 0
    charges: dict[str, int] = field(default_factory=dict)

    alive: bool = True
    health: float = 100.0
    pos: Vec = (0.0, 0.0, 0.0)
    speed: Vec = (0.0, 0.0, 0.0)
    script: list[Script] = field(default_factory=list)
    busy: float = -99.0
    blind: float = -99.0
    slow: float = -99.0
    still_since: float = -99.0
    next_shot: float = -99.0
    noticed: dict[str, float] = field(default_factory=dict)
    """When this player can start shooting at an enemy they see."""
    hurt_by: dict[str, float] = field(default_factory=dict)

    def abilities(self, *kinds: str) -> list[Ability]:
        return [a for a in AGENTS[self.agent] if a.kind in kinds and self.charges.get(a.id)]


@dataclass(frozen=True)
class Plan:
    """What the attackers want to do this round."""

    site: str
    go: float
    """When they go in, in seconds after the barriers drop."""
    lobbies: tuple[str, ...]
    """Where each of the five waits for the barriers."""
    through_mid: int
    """How many come in from mid."""


@dataclass
class Moment:
    """Something GRID would send an event for."""

    t: float
    kind: str
    data: dict
    places: dict[str, Vec]
    """Where every living player is."""


@dataclass(eq=False)
class Cloud:
    """Smoke or fire on the ground."""

    at: Vec
    radius: float
    until: float
    owner: Player
    ability: str
    burns: float = 0.0


class RoundSim:
    def __init__(self, spots: Spots, rng: Random, attack: list[Player], defense: list[Player], plan: Plan, setup: tuple[int, ...], buy_time: float):
        self.spots, self.arena, self.rng, self.plan = spots, spots.arena, rng, plan
        self.attack, self.defense, self.players = attack, defense, attack + defense
        self.t = self.begin = -buy_time
        self.moments: list[Moment] = []
        self.winner: str | None = None
        self.reason = ""
        self.spike: Vec | None = None
        self.planted: float | None = None
        self.called: str | None = None
        self.saving = self.hiding = False
        self.three = len(spots.arena.sites) == 3
        """With three sites the ways are longer, so defenders react sooner, can change their mind, and wait for each other before a retake.
        Without that, attackers won about two of three rounds on Haven."""
        self.heard = 40.0
        """With three sites: meters on foot to a site from where attackers give away where they go. Those who wait on the way to a site are farther away, but some of those in mid count for B."""
        self.gather = 11.0
        """How long after the plant the defenders go in together."""
        self.clouds: list[Cloud] = []
        self.later: list[tuple[float, Callable[[], None]]] = []
        self._last = self.begin
        self._next_look = self.begin
        self.carrier = rng.choice(attack)
        for team, spawn in ((attack, "attack"), (defense, "defense")):
            start = rng.sample(self.arena.around(self.arena.spawns[spawn], 0, 5), 5)
            for p, point in zip(team, start, strict=True):
                p.pos, p.speed, p.alive, p.health = tuple(self.arena.points[point].tolist()), (0.0, 0.0, 0.0), True, 100.0 + ARMOR[p.armor][1]
                p.busy = p.blind = p.slow = p.next_shot = -99.0
                p.noticed, p.hurt_by, p.still_since = {}, {}, self.begin
        areas = [*spots.arena.sites]
        where = [area for area, number in zip((areas[0], MID, *areas[1:]), setup, strict=True) for _ in range(number)]
        for i, p in enumerate(attack):
            p.script = [self._attack(p, i)]
        for p, area in zip(defense, where, strict=True):
            p.script = [self._defend(p, area)]
        self.area = {p.id: area for p, area in zip(defense, where, strict=True)}

    # The clock

    def play(self) -> None:
        self._note("start")
        dropped = False
        while self.winner is None:
            self.t += STEP
            if not dropped and self.t >= 0:
                self._note("drop", charges={p.id: dict(p.charges) for p in self.players})
                dropped = True
            self._due()
            for p in self.players:
                if p.alive and self.t >= p.busy:
                    self._follow(p)
            if dropped:
                self._burn()
                self._look()
                self._shoot()
                self._react()
                self._call()
            if self.t >= self._next_look:
                self._note("look")
            self._judge()

    def _note(self, kind: str, **data) -> None:
        """Record an event, a few milliseconds after the one before it."""
        now = min(max(self._last + 0.004, self.t + self.rng.uniform(0, 0.08)), self.t + STEP - 0.002)
        self._last = max(now, self._last + 0.001)
        self.moments.append(Moment(self._last, kind, data, {p.id: p.pos for p in self.players if p.alive}))
        self._next_look = self.t + self.rng.uniform(1.8, 3.6)

    def _due(self) -> None:
        now = [job for job in self.later if job[0] <= self.t]
        self.later = [job for job in self.later if job[0] > self.t]
        for _, job in now:
            job()

    def _judge(self) -> None:
        """Has someone won?"""
        attackers, defenders = any(p.alive for p in self.attack), any(p.alive for p in self.defense)
        if not defenders:
            self._win("attack", "opponentEliminated")
        elif self.planted is None and not attackers:
            self._win("defense", "opponentEliminated")
        elif self.planted is None and self.t >= ROUND:
            self._win("defense", "timeExpired")
        elif self.planted is not None and self.t >= self.planted + SPIKE:
            self._win("attack", "bombExploded")

    def _win(self, side: str, reason: str) -> None:
        if self.winner is None:
            self.winner, self.reason = side, reason
            self._note("win", side=side, reason=reason)

    # Moving

    def _follow(self, p: Player) -> None:
        before = p.pos
        while p.script:
            try:
                next(p.script[-1])
                break
            except StopIteration:
                p.script.pop()
        p.speed = tuple((b - a) / STEP for a, b in zip(before, p.pos, strict=True))
        if p.pos != before:
            p.still_since = self.t

    def _wait(self, until: float) -> Script:
        while self.t < until:
            yield

    def _walk(self, p: Player, place: Place, speed: float = RUN, stop: float = 0.8) -> Script:
        """Go somewhere. Players who see an enemy mostly stop to shoot."""
        line = self.arena.path(self.arena.closest(*p.pos), place.point).tolist()
        line[0], line[-1] = p.pos, place.at
        for goal in line[1:]:
            while (gap := math.dist(p.pos, goal)) > 0.05:
                if p.noticed and self.rng.random() < stop:
                    yield
                    continue
                step = speed * STEP * (0.5 if self.t < p.slow else 1.0)
                if gap <= step * 0.6:
                    break
                part = min(1.0, step / gap)
                p.pos = tuple(a + (b - a) * part for a, b in zip(p.pos, goal, strict=True))
                yield
        p.pos = place.at

    # Attackers

    def _attack(self, p: Player, number: int) -> Script:
        plan, rng, site = self.plan, self.rng, self.plan.site
        area = plan.lobbies[number]
        yield from self._wait(self.begin + rng.uniform(4, 11))
        yield from self._walk(p, p.habits.place(rng, "lobby", area))
        yield from self._use(p, self.spots.front[area], "trap", "turret", "wall", chance=0.5)
        yield from self._wait(rng.uniform(-2, 2))
        yield from self._use(p, self.spots.front[area], "smoke", "recon", "scout", chance=0.55)
        side = number >= 5 - plan.through_mid
        while self.t < plan.go - 20:
            # Slow rounds: take space step by step and wait for a mistake.
            yield from self._wait(self.t + rng.uniform(4, 10))
            peek = self.t > 18 and rng.random() < 0.2
            if peek:
                yield from self._use(p, self.spots.front[area], "flash", "stun", "scout", "dash", "puff", chance=0.7)
            yield from self._walk(p, p.habits.place(rng, "door" if peek else rng.choice(("way", "lobby")), area), WALK)
        yield from self._use(p, self.spots.front[area], "smoke", "scout", "recon", chance=0.3)
        yield from self._walk(p, p.habits.place(rng, "way", MID if side else site))
        yield from self._wait(plan.go - 7)
        yield from self._walk(p, p.habits.place(rng, "side" if side else "door", site))
        yield from self._wait(plan.go - 4)
        yield from self._open_site(p, site)
        yield from self._wait(plan.go + rng.uniform(0, 1.2) + (0.8 if p is self.carrier else 0))
        yield from self._use(p, self.arena.sites[site], "dash", "boost", "puff", chance=0.85)
        if p is not self.carrier:
            yield from self._walk(p, p.habits.place(rng, "entry", site))
            yield from self._use(p, self.spots.rear[site], "smoke", "wall", "burst", "stun", "dash", chance=0.6)
        yield from self._bring_spike(p)

    def _open_site(self, p: Player, site: str) -> Script:
        """The throws right before going in."""
        go, rng = self.plan.go, self.rng
        center, rear, side = self.arena.sites[site], self.spots.rear[site], self.spots.side[site]
        corner = rng.choice(self.spots.pools["hold", site][:4])
        for wait, target, chance, kinds in (
            (4.0, center, 0.9, ("recon", "scout")),
            (3.2, center, 0.8, ("ult-area", "ult-hit", "ult-revive")),
            (2.6, rear, 0.95, ("smoke", "wall")),
            (1.8, side, 0.85, ("smoke",)),
            (1.4, corner, 0.6, ("molly", "burst")),
            (0.9, center, 0.85, ("stun",)),
            (0.4, center, 0.9, ("flash",)),
            (0.0, corner, 0.5, ("flash", "burst")),
        ):
            if p.abilities(*kinds):
                yield from self._wait(go - wait)
                yield from self._use(p, target, *kinds, chance=chance)

    def _bring_spike(self, p: Player) -> Script:
        """The one with the spike plants it. The others cover, or pick it up."""
        site = self.plan.site
        while self.planted is None:
            if self.spike and p.alive and p is min((a for a in self.attack if a.alive), key=lambda a: math.dist(a.pos, self.spike)):
                yield from self._walk(p, Place(self.arena.closest(*self.spike), self.spike))
                if self.spike:
                    self.spike, self.carrier = None, p
            if p is self.carrier:
                place = p.habits.place(self.rng, "plant", site)
                yield from self._walk(p, place, stop=0.3)
                started = self.t
                while self.t < started + PLANTING:
                    if self._someone_near(p, 13):
                        started = self.t  # stop planting and fight
                    else:
                        p.next_shot = self.t + 0.4
                    yield
                self._plant(p, site)
            yield

    def _someone_near(self, p: Player, reach: float) -> bool:
        """Does this player see an enemy closer than this?"""
        return any(e.id in p.noticed and math.dist(e.pos, p.pos) < reach for e in self.players)

    def _plant(self, p: Player, site: str) -> None:
        self.planted, self.spike, self.called = self.t, p.pos, site
        left, right = sum(d.alive for d in self.defense), sum(a.alive for a in self.attack)
        self.saving = left + 1 < right and self.rng.random() < 0.6
        self._note("plant", player=p.id)
        for a in self.attack:
            if a.alive:
                a.script = [self._guard(a, site)]
        if self.three:
            far, _ = self.arena.ways_to(self.spots.rear[site])
            self.gather = max([self.gather, *(float(far[self.arena.closest(*d.pos)]) / RUN + 2 for d in self.defense if d.alive)])
        for d in self.defense:
            if d.alive:
                d.script = [self._retake(d, site)]

    def _guard(self, p: Player, site: str) -> Script:
        yield from self._use(p, self.spots.rear[site], "smoke", "wall", "trap", "turret", "heal", chance=0.8)
        yield from self._walk(p, p.habits.place(self.rng, "post", site))
        while True:
            yield from self._use(p, self.spots.rear[site], "trap", "recon", "scout", "stun", "puff", chance=0.4)
            yield from self._wait(self.t + self.rng.uniform(4, 11))
            if self.rng.random() < 0.3:
                yield from self._walk(p, p.habits.place(self.rng, "post", site), WALK)

    # Defenders

    def _defend(self, p: Player, area: str) -> Script:
        rng, front = self.rng, self.spots.front[area]
        yield from self._wait(self.begin + rng.uniform(3, 9))
        yield from self._walk(p, p.habits.place(rng, "hold", area))
        for _ in range(4):
            yield from self._use(p, front, "trap", "turret", chance=0.9)
        yield from self._use(p, front, "wall", "scout", "boost", "molly", chance=0.7)
        yield from self._wait(rng.uniform(-1.5, 8))
        yield from self._use(p, front, "recon", "smoke", "stun", "scout", chance=0.65)
        while True:
            yield from self._wait(self.t + rng.uniform(9, 22))
            yield from self._use(p, front, "recon", "scout", "smoke", "puff", "flash", "stun", "burst", chance=0.35)
            yield from self._walk(p, p.habits.place(rng, "hold", area), WALK)

    def _call(self) -> None:
        """Defenders notice where the attack goes, and others come to help."""
        if self.three:
            self._call_one_of_three()
            return
        if self.called or self.t < 4:
            self._hide_the_last()
            return
        for site, center in self.arena.sites.items():
            spot = self.arena.points[center]
            close = [a for a in self.attack if a.alive and math.dist(a.pos, spot) < 24]
            seen = sum(any(a.id in d.noticed for d in self.defense) for a in close)
            if seen >= 2 or len(close) >= 3:  # seen or heard
                self.called = site
                for d in self.defense:
                    if d.alive and self.area[d.id] == site:
                        d.script.append(self._hold_off(d, site))
                    elif d.alive:
                        d.script.append(self._help(d, site))
                return

    def _call_one_of_three(self) -> None:
        """Sites lie so close together that an attacker counts only for the nearest one. A call changes if the attack shows up elsewhere."""
        if self.t < 4 or self.planted is not None or self.hiding:
            return
        close: dict[str, list[Player]] = {site: [] for site in self.arena.sites}
        for a in self.attack:
            if a.alive:
                point = self.arena.closest(*a.pos)
                far, site = min((float(self.arena.ways_to(center)[0][point]), site) for site, center in self.arena.sites.items())
                if far < self.heard:
                    close[site].append(a)
        site = max(close, key=lambda s: len(close[s]))
        seen = sum(any(a.id in d.noticed for d in self.defense) for a in close[site])
        if site == self.called or (seen < 2 and len(close[site]) < 3) or (self.called and len(close[site]) <= len(close[self.called])):
            if self.called:
                self._hide_the_last()
            return
        self.called = site
        for d in self.defense:
            if d.alive:
                at_home = self.area[d.id] == site and float(self.arena.ways_to(self.arena.sites[site])[0][self.arena.closest(*d.pos)]) < 25
                # Whoever was on the way to another site turns around.
                d.script = [d.script[0], self._hold_off(d, site) if at_home else self._help(d, site)]

    def _hide_the_last(self) -> None:
        """One or two remaining defenders don't fight alone. They wait for the plant."""
        left = [d for d in self.defense if d.alive]
        if self.hiding or self.planted is not None or len(left) > 2 or sum(a.alive for a in self.attack) <= len(left):
            return
        self.hiding = True
        for d in left:
            d.script = [self._hide(d, self.called)]

    def _hide(self, p: Player, site: str) -> Script:
        yield from self._walk(p, p.habits.place(self.rng, "back", site), stop=0.1)
        yield from self._wait(self.t + 30)
        yield from self._walk(p, p.habits.place(self.rng, "hold", site))
        while True:
            yield

    def _hold_off(self, p: Player, site: str) -> Script:
        yield from self._wait(self.t + self.rng.uniform(0.3, 1.2))
        for kinds in (("molly", "burst"), ("stun", "flash"), ("smoke", "wall"), ("ult-area", "ult-hit"), ("molly", "flash", "burst"), ("puff", "dash")):
            yield from self._use(p, self.spots.front[site], *kinds, chance=0.75)
        if self.rng.random() < 0.6:
            # Too many of them: fall back and take the site again with everyone.
            yield from self._walk(p, p.habits.place(self.rng, "back", site))
            yield from self._wait(self.t + self.rng.uniform(8, 16))
            yield from self._walk(p, p.habits.place(self.rng, "hold", site))

    def _help(self, p: Player, site: str) -> Script:
        yield from self._wait(self.t + self.rng.uniform(1, 3 if self.area[p.id] == MID else 5 if self.three else 9))
        yield from self._use(p, self.spots.rear[site], "dash", "boost", chance=0.5)
        yield from self._walk(p, p.habits.place(self.rng, "back", site))
        yield from self._use(p, self.arena.sites[site], "recon", "scout", "flash", "stun", "smoke", chance=0.8)
        yield from self._wait(self.t + self.rng.uniform(2, 12))
        yield from self._walk(p, p.habits.place(self.rng, "hold", site))
        while True:
            yield

    def _retake(self, p: Player, site: str) -> Script:
        """Gather, throw, go in together, defuse. Too few players save their weapons instead."""
        rng = self.rng
        if self.saving:
            yield from self._wait(self.t + rng.uniform(0.5, 3))
            yield from self._walk(p, Place(self.arena.spawns["defense"], tuple(self.arena.points[self.arena.spawns["defense"]].tolist())))
            while True:
                yield
        yield from self._walk(p, p.habits.place(rng, "back", site))
        together = self.planted + self.gather
        yield from self._wait(together - 3)
        yield from self._use(p, self.arena.sites[site], "recon", "scout", "ult-area", "ult-hit", "ult-revive", chance=0.9)
        yield from self._wait(together - 1.5)
        yield from self._use(p, self.arena.sites[site], "smoke", "wall", "molly", "heal", "boost", chance=0.8)
        yield from self._wait(together - 0.5)
        yield from self._use(p, self.arena.sites[site], "flash", "stun", "burst", "dash", "puff", chance=0.9)
        yield from self._wait(together + rng.uniform(0, 1))
        while self.spike:
            closest = min((d for d in self.defense if d.alive), key=lambda d: math.dist(d.pos, self.spike))
            if p is not closest:
                yield from self._walk(p, p.habits.place(rng, "entry", site))
                yield from self._wait(self.t + 1)
                continue
            yield from self._walk(p, Place(self.arena.closest(*self.spike), self.spike))
            started = self.t
            while self.t < started + DEFUSING:
                if self._someone_near(p, 20):
                    started = self.t
                elif self.t == started + 1.5:
                    self._stop_defuse(p)
                yield
            self._note("defuse", player=p.id)
            self._win("defense", "bombDefused")

    def _stop_defuse(self, defuser: Player) -> None:
        """An attacker who hears the defuse throws something at the spike."""
        for a in self.attack:
            if a.alive and not a.noticed and a.abilities("molly", "burst") and self.rng.random() < 0.7:
                a.script.append(self._use(a, self.arena.closest(*self.spike), "molly", "burst"))
                return

    # Abilities

    def _react(self) -> None:
        """Things players do without a plan: heal each other, and get away when hurt."""
        for p in self.players:
            if not p.alive or self.t < p.busy or self.rng.random() > 0.25:
                continue
            kinds = ()
            if p.noticed and p.health < 70:
                kinds = ("dash", "puff")
            elif not p.noticed and any(f.alive and f.health < 65 for f in (self.attack if p in self.attack else self.defense)):
                kinds = ("heal",)
            if p.abilities(*kinds):
                p.script.append(self._use(p, self.arena.closest(*p.pos), *kinds, in_danger=True))

    def _use(self, p: Player, target: int, *kinds: str, chance: float = 1.0, in_danger: bool = False) -> Script:
        """Use one ability of these kinds, if there is one left and nobody is shooting."""
        ready = p.abilities(*kinds)
        if not ready or (p.noticed and not in_danger) or self.rng.random() > chance:
            return
        ability = ready[0]
        p.charges[ability.id] -= 1
        if ability.slot == "ULTIMATE":
            p.ultimate = 0
        wobble = [self.rng.gauss(0, 0.07) for _ in range(2)]
        if p.speed == (0.0, 0.0, 0.0):
            p.pos = (p.pos[0] + wobble[0], p.pos[1] + wobble[1], p.pos[2])
        lob = not ability.map_wide and ability.kind in ("smoke", "molly", "burst", "recon", "stun", "flash", "puff")
        view = p.habits.aim(self.rng, ability.id, p.pos, target, lob)
        self._note("cast", player=p.id, ability=ability.id, slot=ability.slot, view=view, speed=p.speed)
        p.busy = self.t + self.rng.uniform(0.5, 1.0)
        flight = 0.3 if ability.kind in ("dash", "boost", "heal", "puff") else self.rng.uniform(0.8, 1.6)
        at = tuple(self.arena.points[target].tolist())
        self.later.append((self.t + flight, lambda: self._take_effect(p, ability, at)))
        yield

    def _take_effect(self, p: Player, ability: Ability, at: Vec) -> None:
        enemies = [e for e in (self.defense if p in self.attack else self.attack) if e.alive]
        friends = self.attack if p in self.attack else self.defense

        def near(radius: float) -> list[Player]:
            return [e for e in enemies if math.dist(e.pos, at) < radius]

        match ability.kind:
            case "smoke":
                self.clouds.append(Cloud(at, 4.1, self.t + 16, p, ability.id))
            case "wall":
                self.clouds.append(Cloud(at, 4.5, self.t + 11, p, ability.id))
            case "puff":
                self.clouds.append(Cloud(p.pos, 2.6, self.t + 4.5, p, ability.id))
            case "molly":
                self.clouds.append(Cloud(at, 4.5, self.t + 6, p, ability.id, burns=38))
            case "flash":
                for e in near(16):
                    if self.rng.random() < (0.75 if self.planted else 0.55):  # no safe corner after the plant
                        e.blind = self.t + self.rng.uniform(1, 2.2)
            case "stun" | "ult-area":
                for e in near(9 if ability.kind == "stun" else 17):
                    e.slow = self.t + (3 if ability.kind == "stun" else 6)
            case "recon" | "scout":
                for e in near(15):
                    e.slow = max(e.slow, self.t + 1.5)
            case "burst" | "ult-hit":
                for e in near(5 if ability.kind == "burst" else 9)[:2]:
                    self._hurt(p, e, ability.id, self.rng.uniform(25, 75) * (1 if ability.kind == "burst" else 2.2))
            case "dash":
                p.noticed = {}  # gone before anyone can aim
            case "heal":
                weakest = min((f for f in friends if f.alive), key=lambda f: f.health, default=p)
                weakest.health = max(weakest.health, min(100.0, weakest.health + 60))
            case "ult-revive":
                if fallen := [f for f in friends if not f.alive]:
                    back = fallen[-1]
                    back.alive, back.health, back.pos, back.armor = True, 100.0, p.pos, None
                    back.noticed, back.hurt_by = {}, {}
                    back.script = [self._guard(back, self.called or self.plan.site)] if back in self.attack else [self._help(back, self.called or self.plan.site)]
                    self._note("revive", player=back.id, by=p.id)

    def _burn(self) -> None:
        self.clouds = [c for c in self.clouds if c.until > self.t]
        for c in self.clouds:
            if not c.burns:
                continue
            for e in self.defense if c.owner in self.attack else self.attack:
                if e.alive and math.dist(e.pos, c.at) < c.radius:
                    self._hurt(c.owner, e, c.ability, c.burns * STEP)
                    if e.alive and len(e.script) < 4 and e.speed == (0.0, 0.0, 0.0):
                        away = [i for i in self.arena.around(self.arena.closest(*e.pos), 5, 9)]
                        point = self.rng.choice(away)
                        e.script.append(self._walk(e, Place(point, tuple(self.arena.points[point].tolist()))))

    # Fights

    def _look(self) -> None:
        """Who sees whom? Noticing an enemy takes a moment."""
        pairs = [(a, d) for a in self.attack if a.alive for d in self.defense if d.alive and math.dist(a.pos, d.pos) < SIGHT]
        seen: dict[str, list[str]] = {}
        if pairs:
            free = self.arena.sees(np.array([a.pos for a, _ in pairs]), np.array([d.pos for _, d in pairs]))
            for (a, d), ok in zip(pairs, free.tolist(), strict=True):
                if ok and not any(_crosses(a.pos, d.pos, c) for c in self.clouds if not c.burns):
                    seen.setdefault(a.id, []).append(d.id)
                    seen.setdefault(d.id, []).append(a.id)
        for p in self.players:
            holding = self.t - p.still_since > 1.5
            wait = self.rng.uniform(0.1, 0.4) if holding else self.rng.uniform(0.35, 0.9)
            p.noticed = {e: p.noticed.get(e, self.t + wait) for e in seen.get(p.id, ())} if p.alive else {}

    def _shoot(self) -> None:
        for p in self.rng.sample(self.players, len(self.players)):
            ready = [e for e in self.players if p.alive and e.alive and p.noticed.get(e.id, math.inf) <= self.t]
            if not ready or self.t < max(p.busy, p.next_shot):
                continue
            enemy = min(ready, key=lambda e: math.dist(e.pos, p.pos))
            gun, far = WEAPONS[p.weapon], math.dist(enemy.pos, p.pos)
            reach = min(1.0, max(0.0, (far - 8) / 27))
            chance = 0.36 * p.skill * (gun.near + (gun.far - gun.near) * reach) * (1.15 - far / 48)
            chance *= 0.25 if self.t < p.blind else 1.0
            chance *= 0.65 if self.t < p.slow else 1.0
            chance *= 0.6 if p.speed != (0.0, 0.0, 0.0) else 1.0
            chance *= 1.25 if self.t - p.still_since > 1.5 else 1.0
            p.next_shot = self.t + gun.pause
            if self.rng.random() < chance:
                self._hurt(p, enemy, p.weapon, gun.head if self.rng.random() < 0.2 else gun.body - self.rng.choice((0, 0, 2, 6)))

    def _hurt(self, by: Player, victim: Player, source: str, amount: float) -> None:
        if not victim.alive or self.winner:
            return
        amount = max(1, round(min(amount, victim.health)))
        victim.health -= amount
        victim.hurt_by[by.id] = victim.hurt_by.get(by.id, 0) + amount
        self._note("damage", player=by.id, victim=victim.id, source=source, amount=amount)
        if victim.health > 0:
            return
        helped = [i for i, n in victim.hurt_by.items() if i != by.id and n >= 25]
        self._note("kill", player=by.id, victim=victim.id, weapon=source if source in WEAPONS else None, assists=helped)
        victim.alive = False
        by.money += 200
        by.ultimate += 1
        victim.ultimate += 1
        if victim is self.carrier and self.planted is None:
            self.spike, self.carrier = victim.pos, None


def _crosses(one: Vec, other: Vec, cloud: Cloud) -> bool:
    """Does the line between two players pass through this smoke?"""
    dx, dy = other[0] - one[0], other[1] - one[1]
    length = dx * dx + dy * dy or 1.0
    part = max(0.0, min(1.0, ((cloud.at[0] - one[0]) * dx + (cloud.at[1] - one[1]) * dy) / length))
    return math.hypot(one[0] + part * dx - cloud.at[0], one[1] + part * dy - cloud.at[1]) < cloud.radius


def make_plan(rng: Random, style: Style, arena: Arena, short_of_money: bool) -> Plan:
    """A team's plan for one attack round, following its habits."""
    sites = [*arena.sites]
    site = style.favorite if rng.random() < 0.62 else rng.choice([s for s in sites if s != style.favorite])
    other = rng.choice([s for s in sites if s != site])
    fast = rng.random() < style.fast + (0.25 if short_of_money else 0)
    split = rng.random() < style.split
    if fast:
        lobbies = (site, site, site, *((MID, MID) if split else (site, site)))
        go = rng.uniform(12, 20)
    else:
        lobbies = (site, site, other, *((MID, MID) if split else (other, MID)))
        if len(sites) == 3:
            # Together from the start, spread out, or a feint. Always together, the site would be known after 10 seconds.
            together, feint = (site, site, site, *((MID, MID) if split else (site, other))), (other, other, other, MID, MID if split else site)
            [lobbies] = rng.choices((together, lobbies, feint), (4, 4, 2))
        go = rng.uniform(34, 66)
    return Plan(site, go, lobbies, 2 if split else 0)
