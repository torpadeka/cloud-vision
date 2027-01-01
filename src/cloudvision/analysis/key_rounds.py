"""Which rounds to watch first, and one line on what happened in each."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

from .win_inputs import ATTACKERS, DEFENDERS, PLANTED, RoundRows

MOST_SWING = 3
"""How many rounds are listed for their largest swing."""
COMEBACK = 0.2
"""A round won from below this chance is always listed."""


@dataclass(frozen=True)
class Chances:
    """The attackers' chance at the start of a round, and right before and after each of its steps."""

    rows: RoundRows
    start: float
    before: list[float]
    after: list[float]

    def credited(self) -> list[int]:
        """The steps with a swing. A revive changes the chance too, but the spec gives no credit for it."""
        return [i for i, step in enumerate(self.rows.steps) if step.kind != "revive"]

    def swing(self, i: int) -> float:
        return self.after[i] - self.before[i]


def swings(c: Chances) -> dict:
    """What every kill, plant and defuse did to the attackers' chance, and what nobody gets credit for.

    The player who did it gets the change for their own team. If an enemy did it, the killed player loses it.
    """
    rest, chance = 0.0, c.start
    credited = set(c.credited())
    for i, (before, after) in enumerate(zip(c.before, c.after, strict=True)):
        rest += before - chance  # time went by
        if i not in credited:
            rest += after - before
        chance = after
    end = float(c.rows.attack_won)
    return {
        "start": c.start,
        "end": end,
        "steps": [asdict(c.rows.steps[i]) | {"before": c.before[i], "after": c.after[i]} for i in c.credited()],
        "notCredited": round(rest + end - chance, 3),
    }


def find(match: dict, rounds: list[Chances]) -> list[dict]:
    """The rounds with the largest single swings and every round won from far behind, the largest swing first."""
    numbered = {r["n"]: r for r in match["rounds"]}
    found = []
    for c in rounds:
        if steps := c.credited():
            biggest = max(steps, key=lambda i: abs(c.swing(i)))
            found.append((abs(c.swing(biggest)), biggest, c))
    found.sort(key=lambda f: (-f[0], f[2].rows.number))
    key = []
    for place, (size, biggest, c) in enumerate(found):
        rnd, low = numbered[c.rows.number], _lowest(c)
        if low.chance < COMEBACK:
            t, why, text = low.t, "comeback", _tell_comeback(match, rnd, low)
        elif place < MOST_SWING:
            t, why, text = c.rows.steps[biggest].t, "swing", _tell_swing(match, rnd, c, biggest)
        else:
            continue
        key.append({"id": rnd["id"], "n": rnd["n"], "t": t, "why": why, "team": rnd["winner"], "swing": round(size, 3), "text": text})
    return key


@dataclass(frozen=True)
class _View:
    """One moment, seen from one team."""

    t: float
    chance: float
    players: str
    """Such as 1v3, the team itself first."""
    planted: str


def _view(row: np.ndarray, t: float, chance: float, attack: bool) -> _View:
    ours, theirs = int(row[ATTACKERS]), int(row[DEFENDERS])
    if not attack:
        chance, ours, theirs = 1 - chance, theirs, ours
    return _View(t, chance, f"{ours}v{theirs}", " after the plant" if row[PLANTED] else "")


def _lowest(c: Chances) -> _View:
    """The winner's worst moment: the start, or right after something happened."""
    rows = c.rows
    moments = [_view(rows.start[0], 0.0, c.start, rows.attack_won)]
    moments += [_view(rows.after[i], step.t, c.after[i], rows.attack_won) for i, step in enumerate(rows.steps) if not rows.over[i]]
    return min(moments, key=lambda m: m.chance)


def _tell_comeback(match: dict, rnd: dict, low: _View) -> str:
    how = f"in a {low.players}{low.planted}"
    if low.players.startswith("0v"):  # the spike still went off
        how = f"with nobody left alive{low.planted}"
    return f"{_team(match, rnd['winner'])} won from {percent(low.chance)}, {how}."


def _tell_swing(match: dict, rnd: dict, c: Chances, i: int) -> str:
    """Seen from the team of the player who did it."""
    step, names = c.rows.steps[i], {p["id"]: p["name"] for p in match["players"]}
    team_of = {p["id"]: p["team"] for p in match["players"]}
    attack = next(tid for tid, info in rnd["teams"].items() if info["side"] == "attack")
    team = team_of.get(step.player, attack)  # only attackers plant
    was = _view(c.rows.before[i], step.t, c.before[i], team == attack)
    now = c.after[i] if team == attack else 1 - c.after[i]

    who, victim = names.get(step.player, "Someone"), names.get(step.victim)
    if step.kind != "kill":
        did = f"{who} {step.kind}{'d' if step.kind == 'defuse' else 'ed'}"
    elif step.player == step.victim:
        did = f"{who} died without an enemy"
    elif team_of[step.victim] == team:
        did = f"{who} killed their teammate {victim}"
    else:
        did = f"{who} killed {victim}"
    did += f" in a {was.players}{was.planted if step.kind == 'kill' else ''}"
    if c.rows.over[i]:
        return f"{did} and {'won' if now else 'lost'} the round. {_team(match, team)} had {percent(was.chance)}."
    return f"{did}. {_team(match, team)} went from {percent(was.chance)} to {percent(now)}."


def _team(match: dict, team: str) -> str:
    return next(t["name"] for t in match["teams"] if t["id"] == team)


def percent(chance: float) -> str:
    """Never 0% or 100%, because the round was still open."""
    if chance < 0.01:
        return "under 1%"
    if chance > 0.99:
        return "over 99%"
    return f"{100 * chance:.0f}%"
