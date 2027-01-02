import pytest

from cloudvision.analysis import changes, lineups

from .test_lineups import match, throw


def game(n, *rounds, held=(), agent="viper", players=None, **more):
    """Red defends. `held` are the numbers of the rounds that r1 starts with an Operator."""
    made = match(n, *rounds, agent=agent, **more) | {"teams": [{"id": "red"}, {"id": "blue"}]}
    if players:
        made["players"] = [{"id": p, "name": p, "team": "red", "agent": a} for p, a in players.items()] + made["players"][1:]
    ids = [p["id"] for p in made["players"]]
    for i, r in enumerate(made["rounds"], 1):
        r |= {"n": i, "winner": "red", "kills": [], "positions": {p: [[0.0, 0.0, 0.0]] for p in ids}, "deaths": {}}
        r["gear"] = {"r1": {"items": ["operator"] if i in held else []}}
    return made


def habits(*games, side="defense"):
    return changes.of_team(list(games), "red", None)[side]


def marks(*games, side="defense"):
    return [(h["ability"], h["mark"]) for h in habits(*games, side=side)]


USED = [[throw()], [throw()]]
NOT = [[], [], []]


def test_gone_is_in_every_earlier_game_and_not_in_the_latest():
    assert marks(game(1, *USED), game(2, *USED), game(3, *NOT)) == [("snake-bite", "gone")]
    assert marks(game(1, *USED), game(2, *USED), game(3, [throw()], [])) == [("snake-bite", None)], "once is not gone"
    assert marks(game(1, *USED), game(2, *NOT), game(3, *USED), game(4, *NOT)) == [("snake-bite", None)], "not in game 2 either"
    one = habits(game(1, *USED), game(2, *USED), game(3, *NOT))[0]
    assert one["games"] == [["g1-1:1", "g1-1:2"], ["g2-1:1", "g2-1:2"], []] and one["spot"] == 1 and one["close"] == []


def test_new_is_in_three_rounds_of_the_latest_game_and_never_before():
    now = [[throw()], [throw()], [throw()]]
    found = habits(game(1, *NOT), game(2, *NOT), game(3, *now))
    assert [(h["mark"], h["games"], h["spot"]) for h in found] == [("new", [[], [], ["g3-1:1", "g3-1:2", "g3-1:3"]], None)]
    assert marks(game(1, *NOT), game(2, *NOT), game(3, *USED)) == [], "two rounds"
    assert marks(game(1, *NOT), game(2, *NOT), game(3, [throw(), throw(t=1), throw(t=2)])) == [], "three times in one round"


def test_something_close_in_an_earlier_game_is_not_new():
    # The middle one is 80 cm from both others, and only the last one is close to what a teammate did before.
    now = [[throw(0)], [throw(80)], [throw(160)]]
    both = {"r1": "viper", "r2": "viper"}
    assert marks(game(1, [throw(261, player="r2")], players=both), game(2, *NOT), game(3, *now)) == [("snake-bite", "new")]
    assert marks(game(1, [throw(259, player="r2")], players=both), game(2, *NOT), game(3, *now)) == []


def test_something_close_in_the_latest_game_is_not_gone():
    before = [game(1, [throw(0)], [throw(80)]), game(2, [throw(80)], [throw(160)])]
    found = habits(*before, game(3, [throw(259)], []))
    assert [(h["mark"], h["close"], h["games"][2]) for h in found] == [("close", ["g3-1:1"], [])]
    assert marks(*before, game(3, [throw(261)], [])) == [("snake-bite", "gone")]


def test_a_teammate_who_takes_over_keeps_the_habit():
    earlier = [game(n, *USED, players={"r1": "viper", "r2": "sova"}) for n in (1, 2)]
    other = [[throw(player="r2")]] * 3
    found = habits(*earlier, game(3, *other, players={"r1": "sova", "r2": "viper"}))
    assert [(h["player"], h["mark"], h["played"]) for h in found] == [("r1", "close", [True, True, False])], "and it isn't new for r2"


def test_says_when_the_player_was_on_another_agent_or_not_there():
    for last in (game(3, *NOT, agent="sova"), game(3, *NOT, players={"r2": "viper"})):
        assert [(h["mark"], h["played"]) for h in habits(game(1, *USED), game(2, *USED), last)] == [("gone", [True, True, False])]


def test_starting_with_the_operator():
    four = [[], [], [], []]
    assert marks(game(1, *four, held=[1]), game(2, *four, held=[1, 2]), game(3, *four)) == [(None, "gone")]
    assert marks(game(1, *four), game(2, *four), game(3, *four, held=[1, 2, 3])) == [(None, "new")]
    assert marks(game(1, *four), game(2, *four), game(3, *four, held=[1, 2])) == [], "twice in one game is no habit"
    assert marks(game(1, *four, held=[1]), game(2, *four), game(3, *four, held=[1, 2])) == [(None, None)]


def test_sides_are_apart_and_marked_ones_come_first():
    both = [[throw(), throw(5000)], [throw(), throw(5000)]]
    games = [game(1, *both), game(2, *both), game(3, [throw()], [throw()])]
    assert [(h["mark"], h["spot"]) for h in habits(*games)] == [("gone", 2), (None, 1)]
    assert habits(*games, side="attack") == []
    assert habits(*games) == habits(*reversed(games)), "in any order"


def test_needs_three_games():
    assert changes.of_team([game(1, *USED), game(2, *NOT)], "red", None) is None


@pytest.mark.parametrize("last", [NOT, USED])
def test_every_lineup_has_the_number_of_the_lineups_page(last):
    games = [game(1, [throw(), throw(3000)], [throw(), throw(3000)]), game(2, [throw(), throw(3000)], [throw()]), game(3, *last)]
    spots = lineups.find(games, "red", None)["abilities"][0]["spots"]
    for h in habits(*games):
        assert list(dict.fromkeys(t["round"] for t in spots[h["spot"] - 1]["throws"])) == [r for ids in h["games"] for r in ids]
