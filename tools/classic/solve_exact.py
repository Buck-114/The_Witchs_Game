import csv
import time
from collections import deque
from pathlib import Path

from modes.classic.graph import branches

#====================基础配置====================

#求解规模
PAIRS = tuple(range(13, 15))

#需要导出完整决策表的规模
SAVE_PAIRS = (range(13, 15))

#输出目录
OUTPUT = Path("results_exact")

#====================逆向求解====================

def solve(n):
    #初始状态
    states = [
        (n,(("UU",1),)*n)
    ]

    ids = {
        states[0]:0
    }

    #反向边
    parents = [[]]

    #每个动作所属的状态
    owner = []

    #每个动作尚未确定的响应数量
    pending = []

    #====================建立完整决策图====================

    for i,key in enumerate(states):
        for action,replies in branches(key):
            #创建玩家动作
            a = len(owner)

            owner.append(i)
            pending.append(len(replies))

            #枚举魔女响应
            for reply,child in replies:
                if child not in ids:
                    ids[child] = len(states)

                    states.append(child)
                    parents.append([])

                #记录反向边
                parents[ids[child]].append(a)

    #====================初始化终局====================

    end = ids[n,()]

    dist = [-1]*len(states)
    dist[end] = 0

    queue = deque([end])

    #====================逆向传播====================

    while queue:
        j = queue.popleft()

        #所有能够转移至当前状态的动作
        for a in parents[j]:
            pending[a] -= 1

            i = owner[a]

            #全部魔女响应均已确定
            if pending[a]==0 and dist[i]<0:
                dist[i] = dist[j]+1
                queue.append(i)

    #检查无法保证结束的状态
    if -1 in dist:
        raise RuntimeError(
            f"未能保证结束的状态数 {dist.count(-1)}"
        )

    return ids,dist

#====================状态核验及决策导出====================

def verify(ids,dist,out=None):
    for key,i in ids.items():
        parts = key[1]

        #终局
        if not parts:
            assert dist[i]==0
            continue

        #上下半回合
        second = any(
            "C" in k
            for k,n in parts
        )

        #回合开始为偶数，半回合为奇数
        assert dist[i]%2==int(second)

        best = float("inf")

        #枚举玩家所有动作
        for action,replies in branches(key):
            #魔女最优响应
            worst = 1+max(
                dist[ids[t]]
                for _,t in replies
            )

            best = min(best,worst)

            if out is None:
                continue

            #导出所有魔女响应
            for reply,t in replies:
                j = ids[t]

                cost = 1+dist[j]

                #玩家决策损失
                player_loss = (worst-dist[i])//2

                #魔女决策损失
                witch_loss = (worst-cost)//2

                out.writerow((
                    i,
                    parts,
                    2 if second else 1,
                    action,
                    reply,
                    j,
                    (dist[i]+1)//2,
                    player_loss,
                    witch_loss
                ))

        #验证MinMax递推关系
        assert best==dist[i],(
            key,
            best,
            dist[i]
        )

#====================单个规模求解====================

def run(n,save=False):
    #清空上一规模的状态转移缓存
    branches.cache_clear()

    start = time.perf_counter()

    #完整求解
    ids,dist = solve(n)

    solve_time = time.perf_counter()-start

    #统计状态
    first_count = 0
    second_count = 0

    for size,parts in ids:
        if not parts:
            continue

        if any("C" in k for k,m in parts):
            second_count += 1
        else:
            first_count += 1

    #导出完整决策表
    if save:
        path = OUTPUT/f"exact_{n}.csv"

        with path.open(
            "w",
            encoding="utf-8-sig",
            newline=""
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

            verify(ids,dist,out)

    else:
        verify(ids,dist)

    elapsed = time.perf_counter()-start

    #初始最优回合数
    value = dist[0]//2

    #理论猜想，仅用于比较
    expected = (5*n-1)//2

    #原始贪心上界
    greedy = 3*n-2

    print(
        f"n={n:>2} "
        f"states={len(ids):>9} "
        f"first={first_count:>8} "
        f"second={second_count:>8} "
        f"value={value:>3} "
        f"expected={expected:>3} "
        f"greedy={greedy:>3} "
        f"solve={solve_time:>8.3f}s "
        f"total={elapsed:>8.3f}s",
        flush=True
    )

    return {
        "n":n,
        "states":len(ids),
        "first":first_count,
        "second":second_count,
        "value":value,
        "expected":expected,
        "greedy":greedy,
        "difference":value-expected,
        "improvement":greedy-value,
        "solve_time":solve_time,
        "elapsed":elapsed
    }

#====================程序入口====================

def main():
    OUTPUT.mkdir(
        parents=True,
        exist_ok=True
    )

    start = time.perf_counter()

    print("="*100)
    print("Classic 完整MinMax求解")
    print(f"求解规模 {PAIRS}")
    print(f"导出规模 {SAVE_PAIRS}")
    print("="*100)

    path = OUTPUT/"summary.csv"

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as f:
        writer = None

        for n in PAIRS:
            row = run(
                n,
                n in SAVE_PAIRS
            )

            if writer is None:
                writer = csv.DictWriter(
                    f,
                    fieldnames=row.keys()
                )

                writer.writeheader()

            writer.writerow(row)
            f.flush()

    elapsed = time.perf_counter()-start

    print("="*100)
    print(f"总耗时 {elapsed:.3f}s")
    print("="*100)

if __name__=="__main__":
    main()