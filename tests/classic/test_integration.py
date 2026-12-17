from random import Random

from modes.classic.graph import graph
from modes.classic.value import value
from modes.classic.session import Session,create_game


#====================完全记忆图贪心====================

def check(n,seed):
    game = create_game(
        n,
        "full",
        seed,
        player="graph",
        witch=("greedy",0)
    )

    turns = value(graph(game.board)[1])

    for turn in range(1,turns+1):
        #第一张
        a = game.pick()

        game.reveal(a)

        assert (
            graph(game.player.state,a)
            ==graph(game.board,a)
        )

        #第二张
        b = game.pick()

        game.reveal(b)

        #结算
        game.settle()

        #双方公共状态一致
        assert (
            graph(game.player.state)
            ==graph(game.board)
        )

        #每回合价值减少1
        current = value(
            graph(game.board)[1]
        )

        assert current==turns-turn,(
            n,
            seed,
            turn,
            current,
            turns-turn
        )

    assert game.finished()
    assert game.round==turns
    assert not game.board.active_positions()


#====================角色及难度测试====================

def check_session(mode,level,human,seed):
    rng = Random(seed)

    game = Session(
        {
            "n":6,
            "pairing":mode,
            "difficulty":level,
            "seed":seed
        },
        human
    )

    #策略初始化检查
    if human:
        expected = (
            "graph"
            if mode=="full" and level==4
            else "classic"
        )

        assert game.player.strategy==expected

    else:
        expected = (
            "plain"
            if level<2
            else "greedy"
        )

        assert game.witch.kind==expected

    #完整对局
    while not game.finished():
        assert game.round<1000

        for _ in range(2):
            if human:
                #模拟真人魔女
                pos = game.pick()

                source = rng.choice(
                    game.board.equiv_positions(pos)
                )

            else:
                #模拟真人玩家
                pos = rng.choice(
                    game.available()
                )

                source = None

            game.reveal(pos,source)

        game.settle()

        assert (
            game.player.state.active_positions()
            ==game.board.active_positions()
        )


#====================程序入口====================

if __name__=="__main__":
    for n in (*range(1,15),22):
        for seed in range(20):
            check(n,seed)

        turns = value((("UU",1),)*n)

        print(
            f"n={n:>2} "
            f"turns={turns:>3} "
            f"OK"
        )

    print("完整对局通过")

    for mode in ("single","full"):
        for level in range(5):
            for human in (True,False):
                for seed in range(5):
                    check_session(
                        mode,
                        level,
                        human,
                        seed
                    )

    print("难度及真人对局通过")