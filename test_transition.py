from collections import deque

import benchmark_second as b

from modes.classic.graph import graph
from modes.classic.transition import branches,GraphSearch

#====================可达状态对拍====================

def check(n):
    _,s,_ = b.create_board(n,0)

    start = graph(s)

    queue = deque([(s,None)])
    seen = {start}

    total = 0

    while queue:
        s,a = queue.popleft()

        key = graph(s,a)
        expected = set()

        #原始玩家候选
        for i in s.active_positions():
            if i==a:
                continue

            children = set()

            #原始魔女候选
            for j in s.equiv_positions(i):
                t = s.copy()
                t.swap(i,j)

                #第一张
                if a is None:
                    t.update_first(
                        i,
                        t.val[i]
                    )

                    first = i

                #第二张
                else:
                    t.update_second(
                        a,
                        i,
                        t.val[i]
                    )

                    if t.val[a]==t.val[i]:
                        t.remove(a,i)

                    first = None

                #生成后继状态
                child = graph(t,first)

                children.add(child)
                total += 1

                #加入BFS
                if child not in seen:
                    seen.add(child)
                    queue.append((t,first))

            expected.add(
                frozenset(children)
            )

        #纯图转移
        actual = {
            frozenset(
                child for _,child in replies
            )
            for _,replies in branches(key)
        }

        #检查动作响应集合
        assert expected==actual,(
            key,
            expected-actual,
            actual-expected
        )

    print(
        n,
        len(seen),
        total,
        flush=True
    )

#====================评估对拍====================

def compare():
    _,s,_ = b.create_board(3,0)

    q = GraphSearch(
        b.ClassicEvaluationWitch(
            s,
            "full",
            0
        ).weights
    )

    for n in range(3,7):
        for seed in range(50):
            p,s,_ = b.generate(
                n,
                seed,
                b.SOURCES[seed%2]
            )

            w = b.ClassicEvaluationWitch(
                s,
                "full",
                seed
            )

            #原版完整四层搜索
            ref = min(
                w.evaluate_MaxMinMax(
                    i,
                    s.equiv_positions(i)
                )[0]
                for i in s.active_positions()
            )

            #纯图完整四层搜索
            new = min(
                q.scores(
                    graph(p.state)
                ).values()
            )

            assert abs(new-ref)<1e-9,(
                n,
                seed,
                new,
                ref
            )

    print(q.second.cache_info())

#====================程序入口====================

if __name__=="__main__":
    for n in range(1,9):
        check(n)

    compare()