from collections import Counter

import orjson
import pytest
from fastapi.testclient import TestClient

from cloudvision import ability_icons, settings
from cloudvision.abilities import ABILITIES
from cloudvision.importer.feed import lines
from cloudvision.library import Library
from cloudvision.maps import minimaps
from cloudvision.sample.teams import AGENTS
from cloudvision.server.app import create_app
from cloudvision.store import Store

from .feed import RED, Feed

TYPES = {"smoke", "damage", "flash", "stun", "recon", "trap", "wall", "move", "heal", "ultimate", "other"}

IN_THE_DATA = {
    "astra": "gravity-well nova-pulse nebula-dissipate stars",
    "breach": "aftershock flashpoint fault-line rolling-thunder",
    "brimstone": "stim-beacon incendiary sky-smoke orbital-strike",
    "chamber": "trademark headhunter rendezvous tour-de-force",
    "clove": "pick-me-up meddle ruse not-dead-yet",
    "cypher": "trapwire cyber-cage spycam neural-theft",
    "deadlock": "barrier-mesh sonic-sensor gravnet annihilation",
    "fade": "prowler seize haunt nightfall",
    "gekko": "mosh-pit wingman dizzy thrash",
    "harbor": "cascade storm-surge cove high-tide reckoning",
    "iso": "contingency undercut double-tap kill-contract",
    "jett": "cloudburst updraft tailwind",
    "kay/o": "frag-ment flash-drive zero-point null-cmd",
    "killjoy": "nanoswarm alarmbot turret lockdown",
    "miks": "m-pulse harmonize waveform bassquake",
    "neon": "fast-lane relay-bolt high-gear",
    "omen": "shrouded-step paranoia dark-cover from-the-shadows",
    "phoenix": "blaze hot-hands curveball",
    "raze": "boom-bot blast-pack paint-shells showstopper",
    "reyna": "leer devour",
    "sage": "barrier-orb slow-orb healing-orb resurrection",
    "skye": "regrowth trailblazer guiding-light seekers",
    "sova": "owl-drone shock-bolt recon-bolt hunter's-fury",
    "tejo": "stealth-drone special-delivery guided-salvo armageddon",
    "veto": "crosscut chokehold interceptor",
    "viper": "snake-bite poison-cloud toxic-screen viper's-pit",
    "vyse": "razorvine shear arc-rose steel-garden",
    "waylay": "saturate light-speed refract convergent-paths",
    "yoru": "fakeout blindside gatecrash dimensional-drift",
}
"""Every ability that was recorded as used, by agent. Counted in all real matches."""

ONLY_KILLS = {"blade-storm": "jett", "overdrive": "neon"}


def test_every_ability_has_a_name_an_agent_and_a_type():
    used = {ability: agent for agent, all_of_them in IN_THE_DATA.items() for ability in all_of_them.split()}
    assert len(used) == 111
    assert {i: a["agent"] for i, a in ABILITIES.items()} == used | ONLY_KILLS
    for ability in ABILITIES.values():
        assert set(ability) == {"name", "agent", "type", "landing"}
        assert ability["name"].strip() and ability["type"] in TYPES
    assert len({a["name"] for a in ABILITIES.values()}) == 113


def test_types_the_team_confirmed():
    """The questions from the review, and how many abilities each type got."""
    asked = "toxic-screen prowler fakeout blast-pack cyber-cage shear meddle m-pulse storm-surge zero-point undercut".split()
    assert [ABILITIES[i]["type"] for i in asked] == ["wall", "recon", "flash", "move", "smoke", "trap", "damage", "stun", "flash", "stun", "stun"]
    assert Counter(a["type"] for a in ABILITIES.values()) == {
        "ultimate": 25, "stun": 14, "damage": 13, "flash": 11, "move": 10, "smoke": 9, "wall": 8, "trap": 7, "other": 6, "recon": 6, "heal": 4,
    }


def test_abilities_whose_aim_says_nothing():
    """The ones that `abilities.md` calls "not possible to know"."""
    assert {i for i, a in ABILITIES.items() if a["landing"] == "not_possible"} == set(
        "gravity-well nova-pulse nebula-dissipate stars sky-smoke orbital-strike ruse cove waveform dark-cover from-the-shadows guided-salvo armageddon".split())


def test_landing_labels():
    """Counted in `abilities.md`. Blade Storm and Overdrive are not in it, because nobody ever threw them."""
    assert Counter(a["landing"] for i, a in ABILITIES.items() if i not in ONLY_KILLS) == {
        "not_tracked": 50, "unknown": 32, "near_player": 15, "not_possible": 13, "estimated_line": 1,
    }
    from_the_prototype = {
        "estimated_line": "toxic-screen", "near_player": "turret alarmbot", "not_possible": "dark-cover", "unknown": "poison-cloud recon-bolt",
        "not_tracked": "paranoia relay-bolt fast-lane high-gear shrouded-step",
    }
    for label, abilities in from_the_prototype.items():
        assert {ABILITIES[i]["landing"] for i in abilities.split()} == {label}


def test_made_up_matches_use_abilities_from_the_list():
    assert {(a.id, agent) for agent, own in AGENTS.items() for a in own} <= {(i, a["agent"]) for i, a in ABILITIES.items()}


def test_an_ability_that_is_not_in_the_list_is_reported(load):
    feed = Feed()
    for n in (1, 2):
        feed.start(100 * n, n)
        feed.drop(100 * n + 20)
        feed.cast(100 * n + 30, "a1", "moon-beam")
        feed.cast(100 * n + 31, "a1", "recon-bolt")
        feed.win(100 * n + 50, RED)
        feed.end(100 * n + 57)
    match, report = load(feed)
    assert [c["ability"] for c in match["rounds"][0]["casts"]] == ["moon-beam", "recon-bolt"], "it stays in the match"
    [gap] = report["gaps"]
    assert gap["what"] == "ability-unknown" and gap["rounds"] == [1, 2]
    assert gap["text"].startswith('"moon-beam"') and '"other"' in gap["text"]


def test_an_ability_that_only_hurt_someone_is_reported_too(load):
    """Like Blade Storm and Overdrive, which are never recorded as used. Weapons are not abilities."""
    feed = Feed()
    feed.abilities.append("moon-beam")
    feed.start(0, 1)
    feed.drop(20)
    feed.hurt(30, "a1", "b1", "moon-beam")
    feed.kill(30, "a1", "b1", weapon=None)
    feed.hurt(35, "a1", "b2", "new-rifle")
    feed.kill(35, "a1", "b2", weapon="new-rifle")
    feed.win(50, RED)
    feed.end(57)
    [gap] = load(feed)[1]["gaps"]
    assert gap["what"] == "ability-unknown" and gap["text"].startswith('"moon-beam"')


@pytest.mark.grid
def test_the_list_holds_exactly_the_abilities_in_the_real_data():
    files = list((settings.load().grid / "val-ability-supplements").glob("*.zst"))
    assert files
    used = {orjson.loads(line)["ability"] for file in files for line in lines(file, b"")}
    assert used - {None} == ABILITIES.keys() - ONLY_KILLS.keys()


# Riot's icons


def _answers(monkeypatch, image=minimaps.PNG + b"icon", host=minimaps.HOST):
    asked = []
    agents = [
        {"displayName": agent.upper(), "abilities": [
            {"displayName": ability_icons.OTHER_NAMES.get(i, a["name"]), "displayIcon": f"{host}{n}.png"}
            for n, (i, a) in enumerate(ABILITIES.items()) if a["agent"] == agent and i != "cascade"
        ]}
        for agent in IN_THE_DATA
    ]

    def get(address, timeout):
        asked.append(address)
        return orjson.dumps({"data": agents}) if address == ability_icons.LIST else image

    monkeypatch.setattr(minimaps, "get", get)
    return asked


def test_every_ability_gets_its_icon_once(tmp_path, monkeypatch):
    store, asked = Store(tmp_path), _answers(monkeypatch)
    assert ability_icons.download(store) == []
    assert ability_icons.names(store) == list(ABILITIES), "also the ones with another name, or that left the game"
    before = len(asked)
    assert ability_icons.download(store) == [] and len(asked) == before


@pytest.mark.parametrize("wrong", [{"image": b"<html>"}, {"host": "https://example.com/"}])
def test_anything_but_an_icon_is_refused(tmp_path, monkeypatch, wrong):
    _answers(monkeypatch, **wrong)
    assert "toxic-screen" in ability_icons.download(Store(tmp_path))
    assert "toxic-screen" not in ability_icons.names(Store(tmp_path))


def test_without_internet_there_are_no_icons(tmp_path, monkeypatch):
    def offline(address, timeout):
        raise OSError

    monkeypatch.setattr(minimaps, "get", offline)
    assert ability_icons.download(Store(tmp_path)) == list(ABILITIES)


def test_the_server_hands_out_the_icons_it_has(tmp_path):
    library = Library(settings.Settings(tmp_path, tmp_path, tmp_path))
    path = library.store.ability_icon("viper's-pit")
    path.parent.mkdir()
    path.write_bytes(minimaps.PNG)
    with TestClient(create_app(library.settings, library), base_url="http://127.0.0.1:8710") as client:
        assert client.get("/data/ability-icons.json").json() == ["viper's-pit"]
        icon = client.get("/data/ability-icons/vipers-pit.png")
        assert icon.content == minimaps.PNG and icon.headers["content-type"] == "image/png"
        assert [client.get(f"/data/ability-icons/{name}.png").status_code for name in ("toxic-screen", "..%2Fx")] == [404] * 2
