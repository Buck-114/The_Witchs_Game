import csv
import os
import time

from pathlib import Path
from statistics import mean,median,pstdev
from concurrent.futures import ProcessPoolExecutor

from modes.classic.config import (
    PLAYER_DIFFICULTY,
    WITCH_DIFFICULTY
)

from modes.classic.session import create_game


#====================基础配置====================

MODES = ("single","full")

PAIRS = (4,8,12,18,22)

GAMES = 30
SEED = 0

MAX_TURNS = 2000

WORKERS = max(
    1,
    min(8,(os.cpu_count() or 2)-1)
)

OUTPUT = Path("results/classic")


#====================单局模拟====================

def play(mode,n,seed,player,witch):
    game = create_game(
        n,
        mode,
        seed,
        player=player,
        witch=witch
    )

    for turn in range(1,MAX_TURNS+1):
        game.play_turn()

        if game.finished():
            return (
                seed,
                turn,
                True,
                game.witch.decisions,
                game.witch.blunders,
                game.witch.swaps
            )

    return (
        seed,
        MAX_TURNS,
        False,
        game.witch.decisions,
        game.witch.blunders,
        game.witch.swaps
    )


#====================批量模拟====================

def batch(job):
    mode,n,p,w = job

    player = PLAYER_DIFFICULTY[mode][p]
    witch = WITCH_DIFFICULTY[w]

    rows = []

    start = time.perf_counter()

    for seed in range(SEED,SEED+GAMES):
        rows.append(
            play(
                mode,
                n,
                seed,
                player,
                witch
            )
        )

    elapsed = time.perf_counter()-start

    turns = [
        row[1]
        for row in rows
        if row[2]
    ]

    summary = (
        mode,
        n,
        p,
        w,
        len(rows),
        len(turns),
        len(rows)-len(turns),
        mean(turns) if turns else "",
        median(turns) if turns else "",
        pstdev(turns) if turns else "",
        min(turns) if turns else "",
        max(turns) if turns else "",
        sum(row[3] for row in rows),
        sum(row[4] for row in rows),
        sum(row[5] for row in rows),
        round(elapsed,4)
    )

    return summary,rows


#====================任务生成====================

def jobs():
    for mode in MODES:
        for n in PAIRS:
            for p in PLAYER_DIFFICULTY[mode]:
                for w in WITCH_DIFFICULTY:
                    yield mode,n,p,w


#====================程序入口====================

def main():
    OUTPUT.mkdir(
        parents=True,
        exist_ok=True
    )

    tasks = list(jobs())

    with (
        open(
            OUTPUT/"summary.csv",
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as f,

        open(
            OUTPUT/"games.csv",
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as g
    ):
        summary = csv.writer(f)
        games = csv.writer(g)

        summary.writerow((
            "模式",
            "牌对数",
            "玩家难度",
            "魔女难度",
            "总局数",
            "完成局数",
            "超时局数",
            "平均回合",
            "中位回合",
            "标准差",
            "最少回合",
            "最多回合",
            "魔女决策",
            "随机展示",
            "回合末交换",
            "耗时"
        ))

        games.writerow((
            "模式",
            "牌对数",
            "玩家难度",
            "魔女难度",
            "种子",
            "回合",
            "完成",
            "魔女决策",
            "随机展示",
            "回合末交换"
        ))

        with ProcessPoolExecutor(WORKERS) as pool:
            results = pool.map(batch,tasks)

            for i,(stats,rows) in enumerate(results,1):
                summary.writerow(stats)

                games.writerows(
                    (*stats[:4],*row)
                    for row in rows
                )

                f.flush()
                g.flush()

                mode,n,p,w = stats[:4]

                print(
                    f"[{i:>4}/{len(tasks)}] "
                    f"{mode:>6} "
                    f"n={n:>2} "
                    f"P{p} W{w} "
                    f"mean={stats[7]} "
                    f"timeout={stats[6]}",
                    flush=True
                )


if __name__=="__main__":
    main()