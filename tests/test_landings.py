from collections import defaultdict

import pytest

from cloudvision import settings
from cloudvision.analysis import landings
from cloudvision.importer.build import FORMAT
from cloudvision.store import Store, read_json

NORTH, EAST = [1, 0, 0], [0, 1, 0]


def labels(casts, damage=()):
    """Casts are (time, player, ability) and maybe the aim, all thrown from zero. Damage is (time, from, ability, x, y)."""
    return landings.of_round({
        "casts": [{"id": f"c{i}", "t": t, "player": p, "ability": a, "pos": [0, 0, 0], "view": view[0] if view else NORTH} for i, (t, p, a, *view) in enumerate(casts, 1)],
        "damage": [{"t": t, "from": p, "to": "b1", "with": a, "amount": 10, "pos": [x, y]} for t, p, a, x, y in damage],
    })


def areas(casts, damage):
    return {i: known["at"] for i, known in labels(casts, damage).items() if known["label"] == "estimated_area"}


@pytest.mark.parametrize(("ability", "label"), [
    ("toxic-screen", "estimated_line"), ("turret", "near_player"), ("recon-bolt", "unknown"), ("dark-cover", "not_possible"), ("owl-drone", "not_tracked"),
    ("moon-beam", "unknown"), (None, "unknown"),
])
def test_a_throw_that_hurt_nobody_has_the_label_of_its_ability(ability, label):
    assert labels([(5, "r1", ability)]) == {"c1": {"label": label}}


def test_a_molly_that_hurt_nobody_says_so():
    assert labels([(5, "r1", "snake-bite"), (5, "r1", "orbital-strike")]) == {"c1": {"label": "unknown", "hurtNobody": True}, "c2": {"label": "not_possible"}}


def test_the_area_is_in_the_middle_of_two_victims():
    assert labels([(5, "r1", "snake-bite")], [(7, "r1", "snake-bite", 1000, 0), (7.5, "r1", "snake-bite", 1400, 200)]) == {
        "c1": {"label": "estimated_area", "at": [1200, 100], "radius": 500},
    }


def test_victims_after_the_first_moment_do_not_move_the_area():
    burning = [(7 + n / 4, "r1", "snake-bite", 1000 + 100 * n, 0) for n in range(20)]
    assert areas([(5, "r1", "snake-bite")], burning) == {"c1": [1150, 0]}


def test_one_far_victim_does_not_pull_the_area_along():
    hits = [(7, "r1", "snake-bite", x, 0) for x in (1000, 1100, 1900)]
    assert areas([(5, "r1", "snake-bite")], hits) == {"c1": [1100, 0]}


def test_victims_who_do_not_fit_into_one_area_are_not_put_into_one():
    """Halfway between them, nobody was hurt."""
    hits = [(7, "r1", "paint-shells", 1000, 0), (7.1, "r1", "paint-shells", 3000, 0)]
    assert areas([(5, "r1", "paint-shells")], hits) == {"c1": [1000, 0]}


def test_a_victim_in_the_arena_of_another_ability_is_not_on_the_map():
    assert labels([(5, "r1", "snake-bite")], [(7, "r1", "snake-bite", -50_000, 0)]) == {"c1": {"label": "unknown"}}


def test_damage_that_fits_no_throw_is_not_denied():
    assert labels([(5, "r1", "incendiary")], [(18, "r1", "incendiary", 900, 0)]) == {"c1": {"label": "unknown"}}


def test_an_ability_placed_on_a_screen_has_an_area_once_it_hurt_someone():
    assert areas([(5, "r1", "orbital-strike")], [(8, "r1", "orbital-strike", 3000, 0)]) == {"c1": [3000, 0]}


def test_damage_of_an_ability_that_does_not_show_where_it_was():
    """A trapwire or a wall can hurt someone far from where the player put it."""
    assert areas([(5, "r1", "trapwire"), (5, "r1", "blaze")], [(8, "r1", "trapwire", 3000, 0), (8, "r1", "blaze", 3000, 0)]) == {}


@pytest.mark.parametrize(("ability", "limit"), landings.LIMITS.items())
def test_time_limits(ability, limit):
    assert areas([(5, "r1", ability)], [(5 + limit, "r1", ability, 900, 0)]) == {"c1": [900, 0]}
    assert areas([(5, "r1", ability)], [(5.1 + limit, "r1", ability, 900, 0)]) == {}
    assert areas([(5, "r1", ability)], [(4.9, "r1", ability, 900, 0)]) == {}, "nothing hurts before it is thrown"


# Several throws at once


def test_throws_of_other_players_and_other_abilities_are_never_taken():
    casts = [(5, "r1", "snake-bite"), (6, "r2", "snake-bite"), (6, "r1", "shock-bolt")]
    assert areas(casts, [(7, "r1", "snake-bite", 900, 0)]) == {"c1": [900, 0]}


def test_damage_stays_in_its_round():
    def rnd(n, damage):
        return {"n": n, "casts": [{"id": "c1", "t": 5, "player": "r1", "ability": "snake-bite", "pos": [0, 0, 0], "view": NORTH}], "damage": damage}

    hit = {"t": 7, "from": "r1", "to": "b1", "with": "snake-bite", "amount": 10, "pos": [900, 0]}
    found = landings.find({"id": "t1-1", "rounds": [rnd(1, []), rnd(2, [hit])]})
    assert {n: one["c1"]["label"] for n, one in found["rounds"].items()} == {"1": "unknown", "2": "estimated_area"}


def test_the_latest_throw_that_fits_is_taken():
    casts = [(5, "r1", "shock-bolt"), (9, "r1", "shock-bolt"), (12, "r1", "shock-bolt")]
    assert areas(casts, [(11, "r1", "shock-bolt", 900, 0)]) == {"c2": [900, 0]}


def test_a_throw_that_is_still_in_the_air_hurt_nobody():
    casts = [(5, "r1", "shock-bolt"), (6.9, "r1", "shock-bolt")]
    assert areas(casts, [(7, "r1", "shock-bolt", 900, 0)]) == {"c1": [900, 0]}


def test_two_throws_that_hit_at_once_in_different_places():
    casts = [(5, "r1", "shock-bolt"), (6, "r1", "shock-bolt")]
    found = areas(casts, [(8, "r1", "shock-bolt", 900, 0), (8, "r1", "shock-bolt", 900, 6000)])
    assert sorted(found.values()) == [[900, 0], [900, 6000]]


def test_coming_back_into_the_same_one_moves_nothing_and_blames_no_other():
    casts = [(5, "r1", "nanoswarm", NORTH), (6, "r1", "nanoswarm", EAST)]
    hits = [(40, "r1", "nanoswarm", 900, 0), (43, "r1", "nanoswarm", 600, 500)]
    assert labels(casts, hits) == {"c1": {"label": "estimated_area", "at": [900, 0], "radius": 500}, "c2": {"label": "unknown", "hurtNobody": True}}


def test_a_second_throw_at_the_same_spot_hurt_someone_after_the_time_limit_of_the_first():
    casts = [(5, "r1", "shock-bolt"), (14, "r1", "shock-bolt")]
    hits = [(7, "r1", "shock-bolt", 900, 0), (16, "r1", "shock-bolt", 600, 300)]
    assert areas(casts, hits) == {"c1": [900, 0], "c2": [600, 300]}


def test_each_throw_gets_its_own_victims():
    casts = [(5, "r1", "shock-bolt"), (20, "r1", "shock-bolt")]
    assert areas(casts, [(7, "r1", "shock-bolt", 900, 0), (22, "r1", "shock-bolt", 0, 900)]) == {"c1": [900, 0], "c2": [0, 900]}


@pytest.mark.parametrize("ability", sorted(landings.WAITING))
def test_of_those_that_wait_the_one_aimed_closest_to_the_victim_is_taken(ability):
    casts = [(5, "r1", ability, NORTH), (9, "r1", ability, EAST), (10, "r1", ability, None)]
    assert areas(casts, [(40, "r1", ability, 900, 100)]) == {"c1": [900, 100]}
    assert areas(casts, [(40, "r1", ability, 100, 900)]) == {"c2": [100, 900]}


def test_someone_who_runs_through_one_molly_is_not_hurt_by_two():
    """They run from the north to the east, where the other one was aimed."""
    casts = [(5, "r1", "nanoswarm", NORTH), (6, "r1", "nanoswarm", EAST)]
    running = [(40 + n / 4, "r1", "nanoswarm", 900 - 100 * n, 100 * n) for n in range(10)]
    assert list(areas(casts, running)) == ["c1"]
    assert list(areas(casts, [*running, (44, "r1", "nanoswarm", 0, 900)])) == ["c1", "c2"], "after a break it is another one"


@pytest.mark.grid
def test_time_limits_keep_real_throws():
    """Only rounds in which the player threw it once, so it is certain which throw hurt someone.

    `nanoswarm` keeps the 90 seconds of the prototype, which the specs of `add-lineups` use too. That loses some.
    """
    store = Store(settings.load().data)
    waited = defaultdict(list)
    for name in sorted(store.games(FORMAT)):
        match = read_json(store.game(name))
        for rnd in match["rounds"] if not match["madeUp"] else ():
            thrown, hurt = defaultdict(list), {}
            for cast in rnd["casts"]:
                thrown[cast["player"], cast["ability"]].append(cast["t"])
            for hit in rnd["damage"]:
                key = hit["from"], hit["with"]
                hurt[key] = min(hit["t"], hurt.get(key, hit["t"]))
            for key, t in hurt.items():
                if key[1] in landings.LIMITS and len(thrown[key]) == 1:
                    waited[key[1]].append(t - thrown[key][0])
    if not waited:
        pytest.skip("no real match is imported")
    kept = {a: sum(0 <= t <= landings.LIMITS[a] for t in times) / len(times) for a, times in waited.items()}
    for ability, times in sorted(waited.items()):
        print(f"{ability:15} {len(times):5} throws, {kept[ability]:.1%} within {landings.LIMITS[ability]} s, longest {max(times):.1f} s")
    assert waited.keys() == landings.LIMITS.keys() and min(map(len, waited.values())) >= 50
    assert all(share >= (0.98 if a == "nanoswarm" else 0.99) for a, share in kept.items())
