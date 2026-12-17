#====================命运牌计分检查====================
from modes.tarot_race.loop import RaceGame


#按实际牌序翻开指定的一对牌
def match(game, value):
    for position in game.available():
        if game.witch.state.val[position] == value:
            game.reveal(position)

    assert game.settle()


#检查普通配对、命运配对和超过目标时的终局
def verify():
    game = RaceGame.create(8, 4, 114, destiny_count = 2, destiny_score = 3)
    normal = RaceGame.create(8, 4, 114)

    assert game.witch.state.val == normal.witch.state.val
    assert game.view().destiny_score == 3

    first, second = game.view().destiny
    ordinary = [value for value in range(1, 9) if value not in game.destiny]

    match(game, first)
    match(game, ordinary[0])

    assert game.scores == [3, 1]
    assert game.active == 6

    match(game, second)

    assert game.scores == [6, 1]
    assert game.active == 5
    assert game.finished()
    assert game.winner() == 0


if __name__ == "__main__":
    verify()
    print("命运牌测试通过")