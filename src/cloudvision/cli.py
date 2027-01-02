"""The `cloudvision` command. Heavy modules load only when a command needs them."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from . import settings as settings_module
from .settings import SettingsError

PORT = 8710


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")  # player names, also in old Windows terminals
    args = _parser().parse_args(argv)
    try:
        return args.run(args)
    except SettingsError as error:
        print(error, file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nStopped.")
        return 130


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cloudvision", description="Review VALORANT matches. Without a command, the app starts.")
    parser.add_argument("--port", type=int, default=PORT, help=f"where the app listens on this computer (default {PORT})")
    parser.add_argument("--no-browser", action="store_true", help="don't open the browser")
    parser.set_defaults(run=_start)
    commands = parser.add_subparsers(title="commands", metavar="")

    commands.add_parser("doctor", help="check the setup").set_defaults(run=_doctor)

    check = commands.add_parser("check-repo", help="stop match data, Riot's pictures and keys from being committed")
    check.add_argument("--all", action="store_true", help="check every file git knows, not only the staged ones")
    check.set_defaults(run=_check_repo)

    entry = commands.add_parser("check-submission", help="check everything before we submit, and list what is left to do by hand")
    entry.add_argument("--quick", action="store_true", help="leave out the tests and the demo, which take about 5 minutes")
    entry.set_defaults(run=_check_submission)

    many = commands.add_parser("import", help="import matches ahead of time")
    many.add_argument("ids", nargs="*", metavar="ID", help="maps such as 2934512-1, or whole series such as 2934512")
    many.add_argument("--map", help="every usable game on one map, such as haven")
    many.add_argument("--all", action="store_true", help="every usable game (about 1 GB)")
    many.add_argument("--again", action="store_true", help="also import maps that are already there")
    many.add_argument("--workers", type=int, help="how many to import at the same time")
    many.set_defaults(run=_import)

    shape = commands.add_parser("build-map", help="build the 3D maps from the matches")
    shape.add_argument("names", nargs="*", metavar="MAP", help="such as haven or ascent")
    shape.add_argument("--all", action="store_true", help="every map")
    shape.add_argument("--workers", type=int, help="how many matches to read at the same time")
    shape.set_defaults(run=_build_map)

    meter = commands.add_parser("site-meter", help="test the plant site meter on each map, and save its values")
    meter.add_argument("names", nargs="*", metavar="MAP", help="such as haven or ascent")
    meter.add_argument("--all", action="store_true", help="every map")
    meter.add_argument("--workers", type=int, help="how many processes to run at the same time")
    meter.set_defaults(run=_site_meter)

    alike = commands.add_parser("similar-rounds", help="test similar rounds on each map, and save the setups they are searched in")
    alike.add_argument("names", nargs="*", metavar="MAP", help="such as haven or ascent")
    alike.add_argument("--all", action="store_true", help="every map")
    alike.add_argument("--workers", type=int, help="how many processes to run at the same time")
    alike.set_defaults(run=_similar_rounds)

    chance = commands.add_parser("win-chance", help="test the win chance on all imported matches, and save their key rounds")
    chance.add_argument("--workers", type=int, help="how many processes to run at the same time")
    chance.set_defaults(run=_win_chance)

    general = commands.add_parser("find-rules", help="test on all imported matches whether anything beats a plan for every team")
    general.add_argument("--workers", type=int, help="how many processes to run at the same time")
    general.set_defaults(run=_find_rules)

    commands.add_parser("map-pictures", help="draw all built maps on one page, to look for mistakes").set_defaults(run=_map_pictures)

    made_up = commands.add_parser("samples", help="create the made-up matches")
    made_up.add_argument("--again", action="store_true", help="also if they are already there")
    made_up.set_defaults(run=_samples)

    save = commands.add_parser("save-demo", help="save the app with the made-up matches as plain files, for a web server without Python")
    save.add_argument("--map", choices=["haven"], help="play them on this real map, from what collect-maps made or from our release")
    save.set_defaults(run=_save_demo)

    commands.add_parser("collect-maps", help="collect the real maps for the public site, and say how large they are").set_defaults(run=_collect_maps)

    publish = commands.add_parser("check-site", help="stop a folder with match data, Riot's pictures or keys from being published")
    publish.add_argument("folder", type=Path, help="the folder that is about to go online")
    publish.set_defaults(run=_check_site)

    names = commands.add_parser("find-real-names", help="stop a folder with real teams, players or match IDs from being published")
    names.add_argument("folder", type=Path, help="the folder that is about to go online")
    names.set_defaults(run=_find_real_names)
    return parser


def _start(args) -> int:
    from .server.run import start

    return start(settings_module.load(), args.port, open_browser=not args.no_browser)


def _doctor(args) -> int:
    from . import doctor

    checks = doctor.run(settings_module.load())
    print(doctor.show(checks))
    return 1 if any(not c.ok and c.needed for c in checks) else 0


def _check_repo(args) -> int:
    from . import repo_check
    from .store import Store

    here = repo_check.top_folder(Path.cwd())
    data = settings_module.load().data
    pictures = (data / Store.MINIMAPS, data / Store.ABILITY_ICONS)
    problems = repo_check.check_tracked(here, *pictures) if args.all else repo_check.check_staged(here, *pictures)
    if not problems:
        return 0
    print("Stopped. These files must not go into git:\n")
    for p in problems:
        print(f"  {p.path}\n      {p.reason}")
    print("\nTake a file out with: git restore --staged <file>")
    return 1


def _check_submission(args) -> int:
    from . import repo_check, submission

    failed = 0
    for step in submission.steps(repo_check.top_folder(Path.cwd()), settings_module.load(), args.quick):
        print(f"{step.title} ... ", end="", flush=True)
        result = step.run()
        failed += bool(result.problems)
        print("FIX" if result.problems else "ok" + (f" ({result.note})" if result.note else ""))
        for problem in result.problems:
            print(f"    {problem}", flush=True)
    if failed:
        print(f"\nNot ready. {failed} {'check' if failed == 1 else 'checks'} found something to fix.")
        return 1
    if args.quick:
        print("\nNothing found so far. The tests and the demo were left out, so run it once more without --quick.")
        return 0
    print("\nEverything that a computer can check is fine. Look at these yourself before you submit:")
    for item in submission.BY_HAND:
        print(f"  - {item}")
    return 0


def _import(args) -> int:
    from . import catalog
    from .importer.bulk import clock, estimate, import_many
    from .store import Store

    settings = settings_module.load()
    if not settings.has_grid:
        print("No match data found. Run: uv run cloudvision doctor", file=sys.stderr)
        return 1
    games = _wanted(args, catalog.read((settings.grid, False)))
    if not games:
        return 1

    began, state = time.perf_counter(), {"done": 0, "failed": 0}

    def done(game, report, problem) -> None:
        state["done"] += 1
        if problem:
            state["failed"] += 1
            print(f"  {game.id} ({game.map}): {problem}")
        elif state["done"] % 25 == 0:
            left = estimate(began, state["done"], len(games))
            print(f"  {state['done']} maps imported" + (f", about {left} left" if left else ""), flush=True)

    before = import_many(games, settings.grid, Store(settings.data), done, args.again, args.workers)
    print(f"{state['done'] - state['failed']} maps imported in {clock(time.perf_counter() - began)}, {before} were already there, {state['failed']} failed.")
    return 1 if state["failed"] else 0


def _build_map(args) -> int:
    from concurrent.futures import ProcessPoolExecutor

    from . import catalog
    from .importer.bulk import clock, import_many, worker_count
    from .maps import places
    from .maps.build import build_maps
    from .sample import make
    from .store import Store

    settings = settings_module.load()
    store, began = Store(settings.data), time.perf_counter()
    failed = []

    def imported(game, report, problem) -> None:
        if problem:
            failed.append(game.id)
            print(f"  {game.id}: {problem}")

    def built(name, check) -> None:
        shape = f"3D on, heights right in {check['within30cm']:.1%}" if check["use3d"] else f"3D off. {check['why2d'].removesuffix('.')}"
        plans = f"{check['areaHit']:.0%} of {check['areaRounds']} rounds, against {check['areaBase']:.0%}"
        print(f"  {name}: {shape}. Plans {'on' if check['usePlans'] else 'off'}, areas point to the right site in {plans}.", flush=True)
        if check["changedArea"] > 50:
            print(f"    The floor changed in {check['changedArea']:.0f} m². This may be a new version of the map.")
        if check["movedAfter"]:
            print(f"    Players used an area of {check['movedArea']} m² only before or only after {check['movedAfter']}. If the map was rebuilt, add the old version to maps/versions.py.")

    todo = []
    for folder, made_up in ((settings.grid, False), (settings.samples, True)):
        games = catalog.read((folder, made_up)).usable(made_up=made_up)
        todo.append((folder, [g for g in games if args.all or g.map in args.names]))
    missing = set(args.names) - {g.map for _, games in todo for g in games}
    if missing or not any(games for _, games in todo):
        print(f"No matches on {', '.join(sorted(missing)) or 'any map'}. Say which map to build, such as haven, or use --all.", file=sys.stderr)
        return 1
    for folder, games in todo:
        if not games:
            continue
        if folder == settings.grid and not places.download(store):
            print("  The public list of place names could not be loaded, so places are called \"near A\".")
        import_many(games, folder, store, imported, workers=args.workers)
        practice = make.practice(folder) if games[0].made_up else None
        with ProcessPoolExecutor(worker_count(args.workers)) as pool:
            unseen = make.practice_rounds(practice, pool) if practice else None
            build_maps([g for g in games if g.id not in failed], folder, store, pool, built, unseen)
    print(f"Done in {clock(time.perf_counter() - began)}.")
    return 1 if failed else 0


def _by_map_file(args, settings, store) -> tuple[dict[str, list], list[str]] | None:
    """Import what is missing of the wanted maps. Returns their games by map file and those that failed, or None if a map has no matches."""
    from . import catalog
    from .importer.bulk import import_many

    failed = []

    def imported(game, report, problem) -> None:
        if problem:
            failed.append(game.id)
            print(f"  {game.id}: {problem}")

    todo = []
    for folder, made_up in ((settings.grid, False), (settings.samples, True)):
        games = catalog.read((folder, made_up)).usable(made_up=made_up)
        todo.append((folder, [g for g in games if args.all or g.map in args.names]))
    missing = set(args.names) - {g.map for _, games in todo for g in games}
    if missing or not any(games for _, games in todo):
        print(f"No matches on {', '.join(sorted(missing)) or 'any map'}. Say which map, such as haven, or use --all.", file=sys.stderr)
        return None

    by_map: dict[str, list] = {}
    for folder, games in todo:
        if games:
            import_many(games, folder, store, imported, workers=args.workers)
        for game in games:
            by_map.setdefault(game.map_file, []).append(game)
    return by_map, failed


def _site_meter(args) -> int:
    from concurrent.futures import ProcessPoolExecutor

    from .analysis import site_meter
    from .importer.bulk import clock, worker_count
    from .maps.file import FORMAT as MAP_FORMAT
    from .sample import make
    from .store import Store

    settings = settings_module.load()
    store, began = Store(settings.data), time.perf_counter()
    if (wanted := _by_map_file(args, settings, store)) is None:
        return 1
    by_map, failed = wanted
    unbuilt = []
    workers = worker_count(args.workers)
    practice = {name: make.practice(settings.samples) for name, games in by_map.items() if games[0].made_up}
    with ProcessPoolExecutor(workers) as pool:
        for name in sorted(by_map, key=lambda m: -len(by_map[m])):
            if not store.has_map(name, MAP_FORMAT):
                unbuilt.append(name)
                print(f"  {name}: no map yet. Run: uv run cloudvision build-map {by_map[name][0].map}", flush=True)
                continue
            print(f"  {name}: {_meter_line(site_meter.run(by_map[name], store, pool, workers, practice.get(name)))}", flush=True)
    print(f"Done in {clock(time.perf_counter() - began)}.")
    return 1 if failed or unbuilt else 0


def _similar_rounds(args) -> int:
    from concurrent.futures import ProcessPoolExecutor

    from .analysis import similar
    from .importer.bulk import clock, worker_count
    from .maps.file import FORMAT as MAP_FORMAT
    from .sample import make
    from .store import Store

    settings = settings_module.load()
    store, began = Store(settings.data), time.perf_counter()
    if (wanted := _by_map_file(args, settings, store)) is None:
        return 1
    by_map, failed = wanted
    unbuilt = []
    workers = worker_count(args.workers)
    practice = {name: make.practice(settings.samples) for name, games in by_map.items() if games[0].made_up}
    with ProcessPoolExecutor(workers) as pool:
        for name in sorted(by_map, key=lambda m: -len(by_map[m])):
            if not store.has_map(name, MAP_FORMAT):
                unbuilt.append(name)
                print(f"  {name}: no map yet. Run: uv run cloudvision build-map {by_map[name][0].map}", flush=True)
                continue
            print(f"  {name}: {_similar_line(similar.run(by_map[name], store, pool, workers, practice.get(name)))}", flush=True)
    print(f"Done in {clock(time.perf_counter() - began)}.")
    return 1 if failed or unbuilt else 0


def _similar_line(test: dict) -> str:
    from .analysis import similar

    state = "on" if similar.passes(test) else "off"
    rounds = test["rounds"]
    if not rounds:
        return f"{state}. No round could be tested."
    return (
        f"{state}. The closest rounds agree on the planted site in {test['agree'] / rounds:.1%} of {rounds} rounds, "
        f"always guessing {test['site']} is right in {test['base'] / rounds:.1%}."
    )


def _meter_line(result: dict) -> str:
    state = "on" if result["passed"] else "off"
    if result["why"]:
        return f"{state}. {result['why']}"
    test, (low, high), weak = result["test"], result["range"], result["test"]["weak"]
    rounds = test["rounds"]
    sure = f"right {test['sureRight'] / test['sure']:.1%} of {test['sure']} rounds" if test["sure"] else "never sure"
    return (
        f"{state}. At 20 s right {test['right'] / rounds:.1%} ({test['right']} of {rounds}), "
        f"counting players {test['counting'] / rounds:.1%} ({test['counting']}), gain {100 * low:+.1f} to {100 * high:+.1f} points (95%). "
        f"When sure, {sure}. Weak on {weak['site']}: {weak['found']} of {weak['planted']} found."
    )


def _win_chance(args) -> int:
    from concurrent.futures import ProcessPoolExecutor

    from . import catalog
    from .analysis import win_chance
    from .importer.build import FORMAT as GAME_FORMAT
    from .importer.bulk import clock, worker_count
    from .sample import make
    from .store import Store, write_json

    settings = settings_module.load()
    store, began, results = Store(settings.data), time.perf_counter(), []
    games = catalog.read((settings.grid, False)).usable()
    imported = store.games(GAME_FORMAT)
    ready = [g for g in games if g.id in imported]
    if ready:
        workers = worker_count(args.workers)
        with ProcessPoolExecutor(workers) as pool:
            results.append(("Real matches", win_chance.run(ready, store, pool, workers)))
        write_json(store.win_test("real"), results[-1][1])
    if made_up := make.find_key_rounds(settings.samples, store, again=True):
        results.append(("Made-up matches", made_up))
    if not results:
        print("No match is imported yet. Run: uv run cloudvision import --all", file=sys.stderr)
        return 1
    for name, result in results:
        print(f"{name}: {result['games']} games, {result['rounds']} rounds. {_chance_line(result)}")
        for map_file, one in sorted(result["maps"].items(), key=lambda m: -m[1]["games"]):
            print(f"  {map_file}, {one['games']} games: {_chance_line(one)}")
    if missing := len(games) - len(ready):
        print(f"{missing} matches are not imported, so they have no key rounds. Run: uv run cloudvision import --all")
    print(f"Done in {clock(time.perf_counter() - began)}.")
    return 0


def _chance_line(result: dict) -> str:
    from .analysis.win_chance import ENOUGH, off

    state = "on" if result["passed"] else "off"
    if result.get("why"):
        return f"{state}. {result['why']}"
    test = result["test"]
    steps = [off(s) for s in test["steps"] if s["moments"] >= ENOUGH]
    return (
        f"{state}. Error {test['error']:.3f} on {test['moments']} moments, counting players {test['counting']:.3f}. "
        f"While the round was open {test['openError']:.3f}, counting {test['openCounting']:.3f}. "
        + (f"Steps of 10 points are off by {max(steps):.1f} at most." if steps else "Too few moments to test steps of 10 points.")
    )


def _find_rules(args) -> int:
    from concurrent.futures import ProcessPoolExecutor

    from . import catalog
    from .analysis import rules
    from .importer.build import FORMAT as GAME_FORMAT
    from .importer.bulk import clock, worker_count
    from .store import Store, write_json

    settings = settings_module.load()
    store, began = Store(settings.data), time.perf_counter()
    found = catalog.read((settings.grid, False))
    imported = store.games(GAME_FORMAT)
    ready = [g for g in found.usable() if g.id in imported]
    if not ready:
        print("No match is imported yet. Run: uv run cloudvision import --all", file=sys.stderr)
        return 1
    with ProcessPoolExecutor(worker_count(args.workers)) as pool:
        result = rules.run(ready, {s.id: s.date for s in found.series}, store, pool)
    write_json(store.rule_test("real"), result)
    for why in result["off"].values():
        print(why)
    for side in result["sides"]:
        print(f"\nAgainst plans on {side['side']}: {side['rounds']:,} rounds on {side['maps']} maps, {side['newer']:,} of them newer. Chance alone lets {side['byChance']:.2f} rules through.")
        print(f"  {'':10}{'with it':>16}{'without':>16}{'older':>8}{'newer':>8}  95% range      same money")
        for one in side["actions"]:
            plain, money = one["all"], one["likeMoney"]
            shares = "".join(f"{lost / max(1, rounds):>7.1%} of {rounds:>5}" for lost, rounds in (one["with"], one["without"]))
            print(f"  {one['id']:10}{shares}{100 * plain['older']:+8.1f}{100 * plain['newer']:+8.1f}  {_range(plain)}  {100 * money['older']:+.1f}, {100 * money['newer']:+.1f} {_range(money)}{'  PASSED on ' + ', '.join(one['holdsOn']) if one['passed'] else ''}")
    teams = result["teams"]
    print(f"\nOne team and one plan, {teams['groups']} groups of about {teams['usual']} rounds: {teams['findings']} findings, and {teams['byChance']:.0f} with wins shuffled. {teams['held']} of {teams['older']} from older games pointed the same way in newer ones.")
    print(f"Done in {clock(time.perf_counter() - began)}.")
    return 0


def _range(one: dict) -> str:
    return "{:+.1f} to {:+.1f}".format(*(100 * n for n in one["range"]))


def _map_pictures(args) -> int:
    from .maps import pictures
    from .store import Store

    store = Store(settings_module.load().data)
    if missing := pictures.minimaps_missing(store):
        print(f"  No minimap for {', '.join(missing)}. Our own drawing is used there.")
    drawn = pictures.write(store)
    if not drawn:
        print("No map is built yet. Run: uv run cloudvision build-map --all", file=sys.stderr)
        return 1
    print(f"{drawn} maps drawn. Open {store.map_pictures}")
    return 0


def _samples(args) -> int:
    return _make_samples(settings_module.load(), args.again)


def _make_samples(settings, again: bool = False, map_file: Path | None = None) -> int:
    from .sample import make
    from .store import Store

    began, progress = time.perf_counter(), make.Progress()
    make.make(settings.samples, Store(settings.data), progress, again, map_file)
    if not progress.problem:
        make.find_key_rounds(settings.samples, Store(settings.data), again, map_file)
    print(progress.problem or f"The made-up matches are ready ({time.perf_counter() - began:.0f} s).")
    return 1 if progress.problem else 0


def _save_demo(args) -> int:
    from . import demo, site_files, start
    from .ai.prepared import Prepared
    from .store import Store, read_json

    settings = own = settings_module.load()
    map_file = None
    if args.map:
        own = demo.on_map(settings, args.map)
        map_file = site_files.folder_of(Store(settings.data)) / "data" / "maps" / f"{args.map}.json"
        if not map_file.is_file():
            print(f"{map_file} is missing. Run collect-maps, or unpack site-maps.zip from our release site-maps-1 into {map_file.parents[2]}. Nothing was saved.", file=sys.stderr)
            return 1
    if _make_samples(own, map_file=map_file):
        return 1
    prepared = Prepared()
    try:
        matches = demo.save(own, demo.folder_of(settings), prepared)
    except demo.NotSaved as error:
        print(f"{error} Nothing was saved.", file=sys.stderr)
        return 1
    if lost := start.missing(read_json(demo.folder_of(settings) / "data" / "start.json")):
        # An error, so that the build never publishes a first screen with a gap.
        print(f"The demo is in {demo.folder_of(settings)}, but its first screen has no link to: {', '.join(lost)}. No made-up match has a good example.", file=sys.stderr)
        return 1
    print(f"{len(matches)} made-up matches and the app are in {demo.folder_of(settings)}")
    if args.map:
        # The others were written for other counts, so the page shows the counted sentences there.
        print(f"{len(prepared.lines) - len(prepared.missing())} of {len(prepared.lines)} prepared AI lines are in the demo.")
    return 0


def _collect_maps(args) -> int:
    from . import site_files
    from .store import Store

    try:
        done = site_files.collect(Store(settings_module.load().data))
    except site_files.NotCollected as error:
        print(f"{error}\nNothing was saved.", file=sys.stderr)
        return 1
    for name, size in done.maps.items():
        print(f"  {name}: {_megabytes(size)}")
    for name, why in done.left_out.items():
        print(f"  {name} stays on this computer: {why}")
    print(f"{len(done.maps)} real maps in {done.total.files} files, {_megabytes(done.total)}. A match loads only its own map.")
    print(f"They are in {done.folder}. To take them off the site, publish it without this folder.")
    return 0


def _megabytes(size) -> str:
    return f"{size.plain / 1e6:.1f} MB, about {size.packed / 1e6:.2f} MB to download"


def _check_site(args) -> int:
    from . import site_files
    from .store import Store

    data = settings_module.load().data
    problems = site_files.check(args.folder, data / Store.MINIMAPS, data / Store.ABILITY_ICONS)
    if not problems:
        print(f"{args.folder} can be published.")
        return 0
    print("Stopped. These files must not be published:\n")
    for p in problems:
        print(f"  {p.path}\n      {p.reason}")
    return 1


def _find_real_names(args) -> int:
    from . import real_names

    try:
        problems = real_names.search(args.folder, real_names.read(settings_module.load().grid))
    except real_names.NoTables as error:
        print(f"Stopped, because nothing was searched. {error}", file=sys.stderr)
        return 1
    if not problems:
        print(f"{args.folder} names no real team, player or match.")
        return 0
    print("Stopped. These files must not be published:\n")
    for p in problems:
        print(f"  {p.path}\n      {p.reason}")
    return 1


def _wanted(args, found) -> list:
    if args.all or args.map:
        games = found.usable(args.map)
        if not games:
            print(f"No usable games on {args.map}. Maps: {', '.join(sorted({g.map for g in found.usable()}))}", file=sys.stderr)
        return games
    games = []
    for wanted in args.ids:
        hits = [g for g in found.games.values() if wanted in (g.id, g.series)]
        if not hits:
            print(f"No match with the ID {wanted}.", file=sys.stderr)
        for g in hits:
            if g.why_not:
                print(f"{g.id} can't be opened: {g.why_not}", file=sys.stderr)
            else:
                games.append(g)
    if not args.ids:
        print("Say what to import: IDs, --map haven, or --all", file=sys.stderr)
    return games

