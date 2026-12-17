import csv
import time

from collections import deque
from pathlib import Path

from modes.classic.graph import branches


#====================基础配置====================

PAIRS = tuple(range(1,15))

SAVE_PAIRS = ()

OUTPUT = Path("results_exact")


#====================终局处理====================

def target(child,n,single):
    if single and sum(m for k,m in child[1])<n:
        return n,()

    return child


#====================逆向精确求解====================

def solve(n,*,single=False):
    if n<1:
        raise ValueError("牌对数量必须为正数")

    initial = (
        n,
        (("UU",1),)*n
    )

    states = [initial]
    ids = {initial:0}

    parents = [[]]

    owner = []
    pending = []

    #====================建立决策图====================

    for i,key in enumerate(states):
        for action,replies in branches(key):
            a = len(owner)

            owner.append(i)
            pending.append(len(replies))

            for reply,child in replies:
                child = target(child,n,single)

                if child not in ids:
                    ids[child] = len(states)

                    states.append(child)
                    parents.append([])

                parents[ids[child]].append(a)

    #====================终局初始化====================

    end = ids[n,()]

    dist = [-1]*len(states)
    dist[end] = 0

    queue = deque([end])

    #====================逆向传播====================

    while queue:
        j = queue.popleft()

        for a in parents[j]:
            pending[a] -= 1

            i = owner[a]

            if pending[a]==0 and dist[i]<0:
                dist[i] = dist[j]+1

                queue.append(i)

    if -1 in dist:
        raise RuntimeError(
            f"无法保证结束的状态数 {dist.count(-1)}"
        )

    return ids,dist


#====================核验及导出====================

def verify(ids,dist,out=None,*,single=False):
    for key,i in ids.items():
        n,parts = key

        if not parts:
            assert dist[i]==0
            continue

        second = parts[0][0][0]=="C"

        assert dist[i]%2==int(second)

        best = float("inf")

        for action,replies in branches(key):
            scores = []

            for reply,child in replies:
                child = target(child,n,single)

                j = ids[child]

                scores.append(
                    (reply,j,dist[j]+1)
                )

            worst = max(
                cost for reply,j,cost in scores
            )

            best = min(best,worst)

            if out is not None:
                for reply,j,cost in scores:
                    out.writerow((
                        i,
                        parts,
                        2 if second else 1,
                        action,
                        reply,
                        j,
                        (dist[i]+1)//2,
                        (worst-dist[i])//2,
                        (worst-cost)//2
                    ))

        assert best==dist[i],(
            key,
            best,
            dist[i]
        )


#====================运行求解====================

def run(n,save=False,*,single=False):
    start = time.perf_counter()

    ids,dist = solve(
        n,
        single=single
    )

    solved = time.perf_counter()

    mode = "single" if single else "full"

    if save:
        OUTPUT.mkdir(
            parents=True,
            exist_ok=True
        )

        name = (
            f"single_{n}.csv"
            if single
            else f"exact_{n}.csv"
        )

        with open(
            OUTPUT/name,
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as f:
            out = csv.writer(f)

            out.writerow((
                "id",
                "parts",
                "stage",
                "action",
                "reply",
                "child",
                "turns",
                "player_loss",
                "witch_loss"
            ))

            verify(
                ids,
                dist,
                out,
                single=single
            )

    else:
        verify(
            ids,
            dist,
            single=single
        )

    end = time.perf_counter()

    print(
        f"mode={mode:>6} "
        f"n={n:>2} "
        f"states={len(ids):>8} "
        f"turns={dist[0]//2:>3} "
        f"solve={solved-start:.3f}s "
        f"verify={end-solved:.3f}s",
        flush=True
    )

    return ids,dist


#====================程序入口====================

if __name__=="__main__":
    for n in PAIRS:
        branches.cache_clear()

        run(
            n,
            save=n in SAVE_PAIRS
        )