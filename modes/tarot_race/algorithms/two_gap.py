#====================永久疲倦 r = 2====================
#无DD1局面使用已证明的探索策略。
#存在DD1时计算双方连续取分至确定牌对耗尽的策略价值。
from fractions import Fraction
from math import comb

from .one_gap import one_gap


#====================无确定牌对局面====================
#第一张命中已有单牌, 完成配对后进入r为1的局面
def known_value(singles, own, opponent):
    if own == 1:
        return Fraction(1)

    #启示全新牌面
    loss = 4*one_gap(
        0, singles, 1,
        opponent, own-1
    )

    #启示其他已有单牌
    if singles > 1:
        loss += (singles-1)*one_gap(
            1, singles-2, 2,
            opponent, own-1
        )

    return 1-loss/(singles+3)


#无DD1时直接探索未知位置的精确价值
def no_pairs(singles, own, opponent):
    if own < opponent or own > opponent+1:
        return Fraction(int(own < opponent))

    #第一张翻出全新牌面
    result = Fraction(
        4*int(own == opponent),
        singles+3
    )

    #第一张命中已有单牌
    if singles:
        result += singles*known_value(
            singles, own, opponent
        )

    return result/(singles+4)


#====================启示次数分布====================
#计算第turn次启示后首次只剩两种未见牌面的概率
def two_hidden(unknown, hidden, turn):
    if hidden == 2:
        return Fraction(int(turn == 0))

    if turn < hidden-2 or turn > unknown-5:
        return Fraction(0)

    #前turn-1次启示必须已覆盖其他未见牌面
    ways = sum(
        (-1)**excluded*comb(hidden-3, excluded)
        *comb(unknown-6-2*excluded, turn-1)
        for excluded in range(hidden-2)
    )

    return Fraction(
        2*comb(hidden, 2)*(hidden-2)*ways,
        comb(unknown, turn-1)*(unknown-turn+1)
    )


#====================连续取分策略价值====================
#双方连续取DD1, 耗尽后切换至无确定牌对的解析价值
def two_gap(pairs, singles, hidden, own, opponent):
    if hidden-pairs != 2:
        raise ValueError("仅支持r为2的局面")

    if pairs+singles+hidden < own+opponent:
        raise ValueError("剩余牌对数量不足")

    if own < opponent or own > opponent+1:
        return Fraction(int(own < opponent))

    unknown = singles+2*hidden

    #确定牌对在终局前没有耗尽时, 按交替得分计算
    result = Fraction(int(own == opponent))
    limit = min(2*own-2, 2*opponent-1, unknown-4)

    for turn in range(limit+1):
        probability = two_hidden(
            unknown, hidden, turn
        )

        if not probability:
            continue

        first = own-(turn+1)//2
        second = opponent-turn//2
        remaining = unknown-turn-4

        #偶数回合后仍由原行动方先手
        if turn%2 == 0:
            score = no_pairs(
                remaining, first, second
            )

        #奇数回合后由对手先手
        else:
            score = 1-no_pairs(
                remaining, second, first
            )

        result += probability*(
            score-int(own == opponent)
        )

    return result