"""Plays a whole made-up map: sides, money, score and overtime."""

from __future__ import annotations

from dataclasses import dataclass
from random import Random

from .arena import Arena
from .simulate import ULTIMATE_COST, Moment, Player, RoundSim, make_plan
from .spots import Habits, spots_of
from .teams import AGENTS, ARMOR, WEAPONS, MadeUpTeam

HALF = 12
AFTER = 7.2
"""Seconds between the end of a round and the start of the next one."""
START_MONEY, MOST_MONEY, OVERTIME_MONEY = 800, 9000, 5000
WIN_MONEY, LOSS_MONEY = 3000, (1900, 2400, 2900)
FULL_BUY = 3900


@dataclass(frozen=True)
class Gear:
    """What a player holds when the round starts."""

    weapon: str
    armor: str | None
    money: int
    value: int


@dataclass(frozen=True)
class PlayedRound:
    number: int
    buy_time: float
    sides: dict[str, str]
    gear: dict[str, Gear]
    moments: list[Moment]
    winner: str
    reason: str


@dataclass(frozen=True)
class PlayedMap:
    teams: tuple[MadeUpTeam, MadeUpTeam]
    players: dict[str, list[Player]]
    rounds: list[PlayedRound]

    @property
    def score(self) -> tuple[int, int]:
        won = [r.winner for r in self.rounds]
        return won.count(self.teams[0].id), won.count(self.teams[1].id)


def play_map(arena: Arena, teams: tuple[MadeUpTeam, MadeUpTeam], seed: str) -> PlayedMap:
    """Play until one team has 13 rounds, or leads by two in overtime. The same seed gives the same map."""
    rng, spots = Random(seed), spots_of(arena)
    squads = {
        t.id: [Player(f"{t.id}-p{i}", name, agent, t.id, Random(name).uniform(0.9, 1.1), Habits(name, spots)) for i, (name, agent) in enumerate(t.players, 1)]
        for t in teams
    }
    score, losses, rounds = {t.id: 0 for t in teams}, {t.id: 0 for t in teams}, []
    while max(score.values()) <= HALF or abs(score[teams[0].id] - score[teams[1].id]) < 2:
        number = len(rounds) + 1
        first_attacks = number <= HALF if number <= 2 * HALF else number % 2 == 1
        attack, defense = teams if first_attacks else teams[::-1]
        attacks, defends = (t.style_on(len(arena.sites)) for t in (attack, defense))
        gear = {}
        for t in teams:
            _new_round(squads[t.id], number)
            _buy(rng, squads[t.id], number)
            gear |= {p.id: Gear(p.weapon, p.armor, p.money, _value(p)) for p in squads[t.id]}
        poor = sum(gear[p.id].value for p in squads[attack.id]) < 10_000
        sim = RoundSim(
            spots, rng, squads[attack.id], squads[defense.id],
            plan=make_plan(rng, attacks, arena, poor),
            setup=rng.choices(defends.defense, (6, 3, 2)[: len(defends.defense)])[0],
            buy_time=45.0 if number in (1, HALF + 1) else 30.0,
        )
        sim.play()
        winner, loser = (attack, defense) if sim.winner == "attack" else (defense, attack)
        score[winner.id] += 1
        losses[winner.id], losses[loser.id] = 0, losses[loser.id] + 1
        for team, money in ((winner, WIN_MONEY), (loser, LOSS_MONEY[min(losses[loser.id], 3) - 1])):
            for p in squads[team.id]:
                p.money = min(MOST_MONEY, p.money + money)
        rounds.append(PlayedRound(number, -sim.begin, {attack.id: "attacker", defense.id: "defender"}, gear, sim.moments, winner.id, sim.reason))
    return PlayedMap(teams, squads, rounds)


def _new_round(squad: list[Player], number: int) -> None:
    """New halves start from nothing, and so does everyone who died."""
    for p in squad:
        if number in (1, HALF + 1):
            p.money, p.alive, p.ultimate = START_MONEY, False, 0
        elif number > 2 * HALF:
            p.money = OVERTIME_MONEY
        if not p.alive:
            p.weapon, p.armor = "classic", None


def _buy(rng: Random, squad: list[Player], number: int) -> None:
    """The team decides together. Everybody then buys what they can afford."""
    average = sum(p.money + WEAPONS[p.weapon].cost for p in squad) / len(squad)
    if number in (1, HALF + 1):
        wish = "pistol"
    elif average >= FULL_BUY or number in (HALF, 2 * HALF):
        wish = "full"
    else:
        wish = "light" if average >= 2300 and rng.random() < 0.35 else "save"
    for i, p in enumerate(squad):
        if wish == "full":
            sniper = i == 0 and rng.random() < 0.5
            guns = (("operator",) if sniper else ()) + (("vandal", "phantom") if rng.random() < 0.65 else ("phantom", "vandal")) + ("bulldog", "spectre", "sheriff")
            shields = ("heavyshield", "lightshield")
        elif wish == "light":
            guns, shields = rng.choice((("spectre", "stinger"), ("bulldog", "stinger"), ("marshal",))), ("lightshield",)
        elif wish == "save":
            guns, shields = rng.choice(((), ("ghost",), ("sheriff",))), ()
        else:
            guns, shields = rng.choice(((), ("ghost",), ("sheriff",), ("ghost",))), ("lightshield",)
        for gun in guns:
            if WEAPONS[gun].cost > WEAPONS[p.weapon].cost and WEAPONS[gun].cost <= p.money:
                p.money -= WEAPONS[gun].cost
                p.weapon = gun
                break
        for shield in shields:
            if p.armor != "heavyshield" and p.armor != shield and ARMOR[shield][0] <= p.money:
                p.money -= ARMOR[shield][0]
                p.armor = shield
                break
        p.charges = {}
        for a in AGENTS[p.agent]:
            if a.slot == "ULTIMATE":
                p.charges[a.id] = int(p.ultimate >= ULTIMATE_COST)
                continue
            share = {"full": 0.95, "light": 0.7, "save": 0.3, "pistol": 0.55}[wish]
            p.charges[a.id] = sum(rng.random() < share for _ in range(a.charges))
            p.money = max(0, p.money - 150 * p.charges[a.id])


def _value(p: Player) -> int:
    abilities = sum(n for i, n in p.charges.items() if i not in {a.id for a in AGENTS[p.agent] if a.slot == "ULTIMATE"})
    return WEAPONS[p.weapon].cost + ARMOR[p.armor][0] + 150 * abilities
