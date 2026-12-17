from modes.classic.graph import branches

from modes.classic.value import value

from modes.classic.greedy import (
    player_first,
    player_second,
    second_value,
    witch_first,
    witch_second,
    greedy_witch_first,
    greedy_witch_second
)

from tools.classic.solve_exact import solve


#====================精确对拍====================

def verify(n):
    ids,dist = solve(n)

    first_count = 0
    second_count = 0

    first_actions = 0
    second_actions = 0

    for key,i in ids.items():
        size,parts = key

        #终局
        if not parts:
            assert dist[i]==0
            continue

        second = any(
            "C" in k
            for k,m in parts
        )

        turns = (dist[i]+1)//2

        #====================价值函数====================

        if second:
            first = False

            second_count += 1

            estimate = second_value(key)
            selected = player_second(key)

            witch = witch_second
            greedy = greedy_witch_second

        else:
            first = True

            first_count += 1

            estimate = value(parts)
            selected = player_first(parts)

            witch = witch_first
            greedy = greedy_witch_first

        assert estimate==turns,(
            "价值错误",
            key,
            estimate,
            turns
        )

        found = False

        #====================全部玩家动作====================

        for action,replies in branches(key):
            if first:
                first_actions += 1
            else:
                second_actions += 1

            worst = max(
                dist[ids[child]]
                for reply,child in replies
            )

            children = dict(replies)

            #魔女通用响应
            reply = witch(key,action)

            assert reply in children,(
                "非法魔女响应",
                key,
                action,
                reply
            )

            actual = dist[ids[children[reply]]]

            assert actual==worst,(
                "魔女响应损失",
                key,
                action,
                reply,
                actual,
                worst
            )

            #====================玩家贪心动作====================

            if action!=selected:
                continue

            found = True

            assert 1+worst==dist[i],(
                "玩家贪心损失",
                key,
                selected,
                1+worst,
                dist[i]
            )

            #魔女直接贪心响应
            reply = greedy(key,action)

            assert reply in children,(
                "非法直接响应",
                key,
                action,
                reply
            )

            actual = dist[ids[children[reply]]]

            assert actual==worst,(
                "魔女直接贪心损失",
                key,
                action,
                reply,
                actual,
                worst
            )

        assert found,(
            "非法玩家动作",
            key,
            selected
        )

    print(
        n,
        first_count,
        second_count,
        first_actions,
        second_actions
    )


#====================运行测试====================

if __name__=="__main__":
    for n in range(1,15):
        verify(n)