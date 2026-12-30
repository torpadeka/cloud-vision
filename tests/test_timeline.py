from cloudvision.timeline import Where, where


def rnd(samples, kills=(), revives=()):
    return {"positions": {"p": samples}, "kills": [{"t": t, "victim": "p"} for t in kills], "revives": [{"t": t, "player": "p"} for t in revives]}


def test_samples_close_together_give_the_middle():
    assert where(rnd([[10, 0, 0], [12, 100, 40]]), "p", 11) == Where("moving", (50, 20), 1)


def test_samples_far_apart_give_the_last_known_spot():
    assert where(rnd([[10, 0, 0], [20, 100, 40]]), "p", 15) == Where("last", (0, 0), 5)


def test_six_seconds_still_count_as_close():
    assert where(rnd([[10, 0, 0], [16, 60, 0]]), "p", 13).kind == "moving"
    assert where(rnd([[10, 0, 0], [16.001, 60, 0]]), "p", 13).kind == "last"


def test_dead_players_stay_where_they_died():
    r = rnd([[10, 0, 0], [12, 100, 0]], kills=[12])
    assert where(r, "p", 11).pos == (50, 0)
    assert where(r, "p", 40) == Where("dead", (100, 0), 28)


def test_no_sample_yet():
    assert where(rnd([[10, 0, 0]]), "p", 5) == Where("none")
    assert where({"positions": {}, "kills": [], "revives": []}, "p", 5) == Where("none")


def test_revived_players_are_back_but_not_joined_to_the_place_they_died():
    r = rnd([[10, 0, 0], [14, 100, 0]], kills=[11], revives=[13])
    assert where(r, "p", 12).kind == "dead"
    assert where(r, "p", 13.5) == Where("last", (0, 0), 3.5)
    assert where(r, "p", 14) == Where("last", (100, 0), 0)
