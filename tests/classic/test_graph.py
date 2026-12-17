from collections import deque

from modes.classic.graph import (
    graph,
    layout,
    branches
)

from modes.classic.player import ClassicPlayerState
from modes.classic.witch import ClassicWitchState


#====================实际牌桌转移对拍====================

def check(n):
    player = ClassicPlayerState(n)

    witch = ClassicWitchState(
        n,
        [0]+list(range(1,n+1))*2
    )

    queue = deque([
        (player,witch,None)
    ])

    seen = {graph(player)}

    count = 0

    while queue:
        p,s,a = queue.popleft()

        key,public = layout(p,a)
        actual_key,real = layout(s,a)

        assert key==actual_key

        actions = {
            action:dict(replies)
            for action,replies in branches(key)
        }

        #所有位置均已映射
        assert (
            set(public)
            ==set(real)
            ==set(s.active_positions())-{a}
        )

        #抽象动作集合一致
        assert {
            action
            for action,reply in public.values()
        }==set(actions)

        expected = set()

        #枚举全部具体玩家位置
        for i in s.active_positions():
            if i==a:
                continue

            action = real[i][0]

            assert public[i][0]==action

            children = set()

            #枚举全部合法交换来源
            for j in s.equiv_positions(i):
                q = p.copy()
                t = s.copy()

                t.swap(i,j)

                x = t.val[i]

                for state in (q,t):
                    if a is None:
                        state.update_first(i,x)

                    else:
                        state.update_second(a,i,x)

                        if state.val[a]==x:
                            state.remove(a,i)

                first = i if a is None else None

                child = graph(q,first)

                #双方状态图一致
                assert child==graph(t,first),(
                    key,
                    i,
                    j
                )

                #展示方向及后继一致
                move,reply = real[j]

                assert move==action

                assert actions[action][reply]==child,(
                    key,
                    i,
                    j,
                    action,
                    reply,
                    child,
                    actions[action][reply]
                )

                children.add(child)
                count += 1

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

        #比较全部动作的后继集合
        actual = {
            frozenset(
                child
                for reply,child in replies
            )
            for action,replies in branches(key)
        }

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


#====================程序入口====================

if __name__=="__main__":
    for n in range(1,9):
        branches.cache_clear()

        check(n)