#====================最后一分整数价值递推====================
#适用于永久疲倦、无命运牌且至少一方只差一分的局面
#使用未知位置的合法配对方案数消去所有概率分母
from functools import cache
from math import factorial


#====================合法方案数量====================
#size表示剩余总对数, hidden表示完全未知的牌对数
@cache
def arrangements(size, hidden):
    if hidden < 0 or hidden > size:
        return 0

    return factorial(size+hidden)//(2**hidden*factorial(hidden))


#====================双方均差一分====================
#返回当前行动方的失败方案数与确定失配失败方案数
def final_layer(size):
    losses = {0: 0}
    passed = {0: arrangements(size, 0)}

    for hidden in range(1, size+1):
        singles = size-hidden

        #确定失配后启示命中已有单牌时, 对方立即获胜
        passed[hidden] = (
            singles*arrangements(size-1, hidden)
            +arrangements(size, hidden-1)
            -losses[hidden-1]
        )

        #第一张翻出新牌面后比较确定失配与继续探索
        miss = passed[hidden-1]

        explore = (
            singles*arrangements(size-1, hidden-1)
            +passed.get(hidden-2, 0)
        )

        unknown = min(miss, explore) if singles else explore

        #至少存在两种已知牌面时才能主动确定失配
        losses[hidden] = (
            min(passed[hidden], unknown)
            if singles >= 2 else unknown
        )

    return losses, passed


#====================一般目标距离====================
#losses表示己方只差一分时的失败方案数
#wins表示对方只差一分时的获胜方案数
#passed表示己方只差一分时确定失配的失败方案数
@cache
def solve_layer(size, target):
    if target < 1 or size < target+1:
        raise ValueError("剩余牌对数不足")

    if target == 1:
        losses, passed = final_layer(size)

        wins = {
            hidden: arrangements(size, hidden)-number
            for hidden, number in losses.items()
        }

        return losses, wins, passed

    previous = solve_layer(size-1, target-1)[0]

    losses = {-2: 0, -1: 0, 0: 0}
    wins = {-2: 0, -1: 0, 0: 0}
    passed = {-2: 0, -1: 0, 0: 0}

    for hidden in range(1, size+1):
        singles = size-hidden

        #====================己方只差一分====================
        known = singles*previous.get(hidden-1, 0)

        passed[hidden] = known+wins[hidden-1]

        miss = passed[hidden-1]

        explore = (
            singles*previous.get(hidden-3, 0)
            +passed[hidden-2]
        )

        unknown = min(miss, explore) if singles else explore

        losses[hidden] = (
            min(passed[hidden], unknown)
            if singles >= 2 else unknown
        )

        #====================对方只差一分====================
        miss = losses[hidden-2]

        explore = (
            previous.get(hidden-2, 0)
            +losses[hidden-3]
        )

        unknown = known+(
            max(miss, explore) if singles else explore
        )

        wins[hidden] = (
            max(losses[hidden-1], unknown)
            if singles >= 2 else unknown
        )

    return losses, wins, passed


#====================第一张与第二张动作====================
#返回己方只差一分时的各动作失败方案数
def own_last_actions(size, hidden, target):
    if target < 2:
        raise ValueError("一般目标层要求target至少为2")

    singles = size-hidden
    previous = solve_layer(size-1, target-1)[0]
    losses, wins, passed = solve_layer(size, target)

    miss = passed[hidden-1]

    explore = (
        singles*previous.get(hidden-3, 0)
        +passed[hidden-2]
    )

    unknown = min(miss, explore) if singles else explore

    first = {"U": unknown}
    second = {"U": explore}

    if singles >= 2:
        first["PASS"] = passed[hidden]

    if singles:
        second["MISS"] = miss

    return first, second


#返回对方只差一分时的各动作获胜方案数
def opponent_last_actions(size, hidden, target):
    if target < 2:
        raise ValueError("一般目标层要求target至少为2")

    singles = size-hidden
    previous = solve_layer(size-1, target-1)[0]
    losses = solve_layer(size, target)[0]

    known = singles*previous.get(hidden-1, 0)

    miss = losses[hidden-2]

    explore = (
        previous.get(hidden-2, 0)
        +losses[hidden-3]
    )

    unknown = known+(
        max(miss, explore) if singles else explore
    )

    first = {"U": unknown}
    second = {"U": explore}

    if singles >= 2:
        first["PASS"] = losses[hidden-1]

    if singles:
        second["MISS"] = miss

    return first, second