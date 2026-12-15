from collections import deque

from modes.classic.graph import graph,branches
from modes.classic.greedy import player_first,player_second
from modes.classic.player import ClassicPlayerState
from modes.classic.witch import ClassicWitchState

from tools.classic.solve_exact import solve

#====================基础配置====================

#原始牌桌转移对拍
GRAPH_PAIRS = tuple(range(1,9))

#贪心决策对拍
GREEDY_PAIRS = tuple(range(1,9))

#====================完整状态转移对拍====================

def check(n):
    #建立初始局面
    p = ClassicPlayerState(n)

    s = ClassicWitchState(
        n,
        [0]+list(range(1,n+1))*2
    )

    queue = deque([
        (p,s,None)
    ])

    seen = {graph(p)}
    count = 0

    while queue:
        p,s,a = queue.popleft()

        key = graph(p,a)
        expected = set()

        #枚举玩家位置
        for i in s.active_positions():
            if i==a:
                continue

            children = set()

            #枚举魔女交换
            for j in s.equiv_positions(i):
                q = p.copy()
                t = s.copy()

                t.swap(i,j)

                x = t.val[i]

                #同步更新玩家及魔女状态
                for state in (q,t):
                    #上半回合
                    if a is None:
                        state.update_first(i,x)

                    #下半回合
                    else:
                        state.update_second(a,i,x)

                        if state.val[a]==x:
                            state.remove(a,i)

                first = i if a is None else None

                #检查双方状态图一致性
                child = graph(q,first)

                assert child==graph(t,first),(
                    key,
                    i,
                    j
                )

                children.add(child)
                count += 1

                #加入未访问状态
                if child not in seen:
                    seen.add(child)

                    queue.append((
                        q,
                        t,
                        first
                    ))

            expected.add(
                frozenset(children)
            )

        #纯图状态转移
        actual = {
            frozenset(
                child for reply,child in replies
            )
            for action,replies in branches(key)
        }

        #检查动作及响应集合
        assert actual==expected,(
            key,
            actual^expected
        )

    print(
        f"n={n:>2} "
        f"states={len(seen):>8} "
        f"transitions={count:>10} "
        f"OK",
        flush=True
    )

#====================贪心决策对拍====================

def check_greedy(n):
    ids,dist = solve(n)

    first_count = 0
    second_count = 0

    for key,i in ids.items():
        parts = key[1]

        #终局
        if not parts:
            continue

        #下半回合
        if dist[i]%2:
            action = player_second(key)
            second_count += 1

        #上半回合
        else:
            action = player_first(parts)
            first_count += 1

        #获取该动作的全部响应
        actions = dict(branches(key))

        assert action in actions,(
            "非法动作",
            key,
            action
        )

        replies = actions[action]

        #计算最坏距离
        cost = 1+max(
            dist[ids[child]]
            for reply,child in replies
        )

        #检查是否取得精确最优值
        assert cost==dist[i],(
            "贪心决策失误",
            key,
            action,
            cost,
            dist[i]
        )

    print(
        f"n={n:>2} "
        f"first={first_count:>8} "
        f"second={second_count:>8} "
        f"value={dist[0]//2:>3} "
        f"OK",
        flush=True
    )

#====================程序入口====================

def main():
    print("="*70)
    print("状态图及完整转移对拍")
    print("="*70)

    for n in GRAPH_PAIRS:
        branches.cache_clear()
        check(n)

    print()
    print("="*70)
    print("玩家贪心精确对拍")
    print("="*70)

    for n in GREEDY_PAIRS:
        branches.cache_clear()
        check_greedy(n)

    print()
    print("="*70)
    print("全部测试通过")
    print("="*70)

if __name__=="__main__":
    main()