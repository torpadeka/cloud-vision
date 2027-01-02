"""The matches this app can open, and the work of importing them."""

from __future__ import annotations

import threading
from collections.abc import Iterable
from concurrent.futures import BrokenExecutor, ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

from . import ability_icons, catalog
from .ai import player_plan
from .analysis import (
    beaten,
    landings,
    lineups,
    operator,
    plans,
    playbook,
    players,
    rules,
    signs,
    similar,
    utility,
)
from .analysis.site_meter import FORMAT as SITE_FORMAT
from .analysis.win_chance import FORMAT as WIN_FORMAT
from .catalog import Game
from .confirmed import Confirmed, Saved
from .importer.build import FORMAT, ImportFailed, import_map
from .maps import minimaps
from .maps.file import FORMAT as MAP_FORMAT
from .maps.file import GameMap
from .maps.file import load as load_map
from .maps.flat import FORMAT as DRAWING_FORMAT
from .maps.versions import file_of
from .sample import make as sample
from .settings import Settings
from .store import Store, read_json


@dataclass
class Job:
    """One import, as the page sees it."""

    state: str = "waiting"  # waiting, running, done or failed
    progress: float = 0.0
    problem: str | None = None


class Library:
    def __init__(self, settings: Settings, with_confirmed: bool = True):
        """`with_confirmed` is off for the public demo, which must never hold a landing marked by hand: the note is personal."""
        self.settings = settings
        self.store = Store(settings.data)
        self.confirmed = Confirmed(self.store)
        self._with_confirmed = with_confirmed
        self.samples = sample.Progress()
        self._jobs: dict[str, Job] = {}
        self._lock = threading.Lock()
        self._seen: dict[str, tuple[tuple[float, float], list[beaten.Seen]]] = {}
        self._seeing = threading.Lock()
        self._indexes: dict[str, tuple[float, similar.Index]] = {}
        self._indexing = threading.Lock()
        self._sampling: threading.Thread | None = None
        self._pool = ThreadPoolExecutor(2, thread_name_prefix="import")
        self._ready = self.store.games(FORMAT)
        self._catalog = self._read_catalog()

    def _read_catalog(self) -> catalog.Catalog:
        return catalog.read((self.settings.grid, False), (self.settings.samples, True))

    def for_page(self) -> dict:
        return self._catalog.for_page(self._ready)

    def has_map_file(self, name: str) -> bool:
        """True if any match in the list was played on this version of a map."""
        return any(g.map_file == name for g in self._catalog.games.values())

    def _confirmed(self, map_file: str) -> list[Saved]:
        return self.confirmed.entries(map_file) if self._with_confirmed else []

    def usable_samples(self) -> list[Game]:
        return self._catalog.usable(made_up=True)

    def is_ready(self, map_id: str) -> bool:
        return self.store.has_game(map_id, FORMAT)

    def has_map(self, name: str) -> bool:
        return self.store.has_map(name, MAP_FORMAT)

    def has_drawing(self, name: str) -> bool:
        return self.store.has_drawing(name, DRAWING_FORMAT)

    def has_site_chances(self, map_id: str) -> bool:
        return self.store.has_site_chances(map_id, SITE_FORMAT)

    def has_win_chances(self, map_id: str) -> bool:
        return self.store.has_win_chances(map_id, WIN_FORMAT)

    def players(self, map_id: str) -> dict:
        """What each player did in this imported match. Counted when asked, so it never gets old."""
        chances = read_json(self.store.win_chances(map_id)) if self.has_win_chances(map_id) else None
        return players.count(read_json(self.store.game(map_id)), chances)

    def plans(self, map_id: str) -> dict:
        """What both teams did early in each round of this imported match. Counted when asked, so a newly built map counts at once."""
        match = read_json(self.store.game(map_id))
        map_file = file_of(match["map"], match["date"])
        return plans.of_match(match, map_file, load_map(self.store, map_file))

    def utility(self, map_id: str) -> dict:
        """Which utility each player of this imported match used, from where and when. Counted when asked."""
        match = read_json(self.store.game(map_id))
        game_map = load_map(self.store, file_of(match["map"], match["date"]))
        return utility.count(match, game_map.place if game_map else None)

    def landings(self, map_id: str) -> dict:
        """What is known about where each throw of this imported match landed. Worked out when asked."""
        match = read_json(self.store.game(map_id))
        return landings.find(match, self._confirmed(file_of(match["map"], match["date"])))

    def operator(self, map_id: str) -> dict:
        """Who held the Operator in this imported match, where, and how it went. Counted when asked."""
        match = read_json(self.store.game(map_id))
        game_map = load_map(self.store, file_of(match["map"], match["date"]))
        return operator.profile(match, game_map.place if game_map else None)

    def similar(self, map_id: str) -> dict:
        """Rounds of other teams that started like each gun round of this imported match. Counted when asked."""
        match = read_json(self.store.game(map_id))
        map_file = file_of(match["map"], match["date"])
        return similar.of_match(match, map_file, self._index(map_file))

    def _index(self, map_file: str) -> similar.Index | None:
        """The setups of one map file. Kept until the file is made again."""
        with self._indexing:
            if not self.store.has_similar_index(map_file, similar.FORMAT):
                return None
            path = self.store.similar_index(map_file)
            made = path.stat().st_mtime
            if map_file not in self._indexes or self._indexes[map_file][0] != made:
                self._indexes[map_file] = made, similar.Index.of(read_json(path))
            return self._indexes[map_file][1]

    def beaten(self, map_id: str) -> dict:
        """How the plans of both teams of this imported match were beaten. Counted when asked.

        The first time on a map this reads every imported game on it, which can take 15 seconds. Later it is quick.
        """
        game = self._catalog.games[map_id]
        game_map = load_map(self.store, game.map_file)
        match = read_json(self.store.game(map_id))
        if plans.why_off(match["map"], game_map):
            return beaten.of_match(match, game.map_file, game_map, {}, {}, list)
        alike = [g for g in self._catalog.usable(game.map, game.made_up) if g.map_file == game.map_file]
        ready = [g for g in alike if self.is_ready(g.id)]
        dates = {s.id: s.date for s in self._catalog.series}
        own, missing, imported = {}, {}, {}
        for team in game.team_ids:
            usual = usual_games(alike, team, game, dates)
            here = [g for g in usual if g in ready]
            imported[team] = here
            missing[team] = len(usual) - len(here)
            own[team] = [one for g in here for one in self._seen_in(g, game_map) if one.team == team]
        found = beaten.of_match(match, game.map_file, game_map, own, missing, lambda: (one for g in ready for one in self._seen_in(g, game_map)))
        for team, games in imported.items():
            eligible = [t for t in found["tips"] if t["team"] == team and t["source"] and t["buy"] == "gun"]
            if not eligible or len(games) < lineups.GAMES:
                continue
            repeated = lineups.find([read_json(self.store.game(g.id)) for g in games], team, game_map.place)
            plan_of = {one.id: one.plan for one in own[team] if one.buy == "gun"}
            for tip in eligible:
                cues = signs.find(repeated, tip["side"], tip["plan"], plan_of, for_tip=True)
                tip["sign"] = next(iter(cues), None)
        teams = {s.id: [name for _, name in s.teams] for s in self._catalog.series}
        for tip in found["tips"]:
            if not tip["source"]:
                continue
            examples = {w["round"] for w in tip["watch"]}
            examples.update(r for fact in tip["did"] for r in fact["examples"])
            if sign := tip.get("sign"):
                examples.update(sign["times"])
            tip["replays"] = {}
            for key in sorted({r.rpartition(":")[0] for r in examples}):
                g = self._catalog.games[key]
                tip["replays"][key] = {"date": g.date, "teams": teams[g.series]}
        # Made-up matches say nothing about the real game, and the other way round.
        tested = read_json(self.store.rule_test("real")) if not game.made_up and self.store.has_rule_test("real", rules.FORMAT) else None
        return rules.add(found, tested, game.map_file, game_map.areas.names)

    def _seen_in(self, game: Game, game_map: GameMap) -> list[beaten.Seen]:
        """The plans of one game with what the other team did. Kept until the game or its map is made again."""
        with self._seeing:
            made = self.store.game(game.id).stat().st_mtime, self.store.map(game.map_file).stat().st_mtime
            if game.id not in self._seen or self._seen[game.id][0] != made:
                self._seen[game.id] = made, beaten.read_match(read_json(self.store.game(game.id)), game.map_file, game_map.areas)
            return self._seen[game.id][1]

    def lineups(self, team: str, map_ids: Iterable[str]) -> dict | None:
        """What this team repeats over several imported matches, and which plans followed. Counted when asked.

        None if that can't be counted: fewer than two matches, one that isn't imported or without this team, or different versions of a map.
        """
        if (several := self._several(team, map_ids)) is None:
            return None
        matches, map_file, game_map = several
        found = lineups.find(matches, team, game_map.place if game_map else None, self._confirmed(map_file))
        problem = self.confirmed.problem() if self._with_confirmed else None
        return found | {"plans": signs.of_team(found, matches, map_file, game_map), "confirmedProblem": problem}

    def playbook(self, team: str, map_ids: Iterable[str]) -> dict | None:
        """What this team did over several imported matches, for the scouting report. None in the same cases as `lineups`."""
        several = self._several(team, map_ids)
        return None if several is None else playbook.of_team(several[0], team, *several[1:])

    def player_plan(self, team: str, map_ids: Iterable[str]) -> dict | None:
        """The page for the players, with the lines made by code. None in the same cases as `lineups`."""
        plan = self.planned(team, map_ids)
        return None if plan is None else plan.for_page()

    def planned(self, team: str, map_ids: Iterable[str]) -> player_plan.Plan | None:
        """The same lines as facts, for the AI draft."""
        if (several := self._several(team, map_ids)) is None:
            return None
        matches, map_file, game_map = several
        return player_plan.of_team(matches, team, self._catalog.team_names[team]["name"], map_file, game_map)

    def our_plan(self, team: str, map_file: str, side: str) -> Path | None:
        """Where the coach's own text lies. None if the catalog has no game of this team on this version of a map."""
        known = side in plans.SIDES and any(team in g.team_ids and g.map_file == map_file for g in self._catalog.games.values())
        return self.store.our_plan(team, map_file, side) if known else None

    def similar_plans(self, team: str, map_ids: Iterable[str]) -> dict | None:
        """Similar rounds for each plan of this team, for the scouting report. None in the same cases as `lineups`."""
        if (several := self._several(team, map_ids)) is None:
            return None
        matches, map_file, game_map = several
        return similar.of_plans(matches, team, map_file, game_map, self._index(map_file))

    def _several(self, team: str, map_ids: Iterable[str]) -> tuple[list[dict], str, GameMap | None] | None:
        """The matches of this team, and the version of the map they were all played on."""
        games = [self._catalog.games.get(i) for i in sorted(set(map_ids))]
        if len(games) < lineups.GAMES or not all(g and team in g.team_ids and self.is_ready(g.id) for g in games) or len({g.map_file for g in games}) > 1:
            return None
        return [read_json(self.store.game(g.id)) for g in games], games[0].map_file, load_map(self.store, games[0].map_file)

    def start_import(self, map_id: str) -> Job:
        """Import a map in the background. Asking twice doesn't start it twice."""
        game = self._catalog.games.get(map_id)
        if game is None:
            return Job("failed", problem="This match is not in the list.")
        if game.why_not:
            return Job("failed", problem=game.why_not)
        with self._lock:
            job = self._jobs.get(map_id)
            if job is None or job.state in ("done", "failed"):
                job = self._jobs[map_id] = Job()
                self._pool.submit(self._import, game, job)
        return job

    def job(self, map_id: str) -> Job | None:
        return self._jobs.get(map_id)

    def _import(self, game: Game, job: Job) -> None:
        job.state = "running"

        def progress(part: float) -> None:
            job.progress = round(min(part, 0.99), 2)

        source = self.settings.samples if game.made_up else self.settings.grid
        try:
            import_map(game, source, self.store, progress)
        except ImportFailed as error:
            job.problem, job.state = str(error), "failed"
        except Exception as error:  # the page must always hear how it ended
            job.problem, job.state = f"The import stopped unexpectedly ({type(error).__name__}: {error}).", "failed"
        else:
            self._ready.add(game.id)
            job.progress, job.state = 1.0, "done"

    def make_samples(self) -> None:
        """Create the made-up matches and their map if they are missing. Runs in the background."""

        def run() -> None:
            sample.make(self.settings.samples, self.store, self.samples)
            self._catalog = self._read_catalog()
            self._ready |= self.store.games(FORMAT)
            self.samples.finish()

        self._sampling = threading.Thread(target=run, name="samples", daemon=True)
        self._sampling.start()

    def find_sample_key_rounds(self) -> None:
        """Work out the key rounds of the made-up matches once those are there. Runs in the background."""

        def run() -> None:
            if self._sampling:
                self._sampling.join()
            try:
                sample.find_key_rounds(self.settings.samples, self.store)
            except (OSError, BrokenExecutor) as error:  # the app works without them, and the page says that they are missing
                print(f"The key rounds of the made-up matches could not be worked out: {error}")

        threading.Thread(target=run, name="sample-key-rounds", daemon=True).start()

    def get_minimaps(self) -> None:
        """Fetch Riot's minimaps that are missing, for real matches only. Without them the replay uses our own drawing."""
        names = sorted({g.map for g in self._catalog.usable()})
        threading.Thread(target=minimaps.download, args=(self.store, names), name="minimaps", daemon=True).start()

    def get_ability_icons(self) -> None:
        """Fetch Riot's ability icons that are missing. Without them the replay uses our own signs."""
        threading.Thread(target=ability_icons.download, args=(self.store,), name="ability-icons", daemon=True).start()

    def close(self) -> None:
        self._pool.shutdown(wait=False, cancel_futures=True)


def usual_games(games: list[Game], team: str, game: Game, dates: dict[str, str]) -> list[Game]:
    """The open game and the team's five latest others on this version of the map. The same rule as `usualGames` in the web app.

    `dates` are those of the series. A game after midnight has another one.
    """
    others = sorted((g for g in games if team in g.team_ids and g.id != game.id), key=lambda g: (dates[g.series], g.id), reverse=True)
    return [game, *others[:5]]


def as_dict(job: Job) -> dict:
    return asdict(job)
