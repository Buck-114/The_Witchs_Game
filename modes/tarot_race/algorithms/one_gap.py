#====================永久疲倦 r = 1====================
#只处理无命运牌的纯U局面。
#未见牌面数量比确定牌对数量多1时, 可以直接计算最优动作与价值。
from fractions import Fraction
from math import comb


#====================纯贪心决策====================
#存在确定牌对时直接配对, 否则探索未知位置
def first_action(pairs):
    if pairs:
        return "MATCH"

    return "U"


#命中已有单牌时直接配对, 否则继续探索
def second_action(has_match):
    if has_match:
        return "MATCH"

    return "EXPLORE"


#====================启示次数分布====================
#计算第turn次启示后首次只剩一种未见牌面的概率
def last_hidden(unknown, hidden, turn):
    if hidden == 1:
        return Fraction(int(turn == 0))

    if turn < hidden-1 or turn > unknown-3:
        return Fraction(0)

    #容斥计算其他未见牌面均至少出现一次的选法数量
    ways = sum(
        (-1)**excluded*comb(hidden-2, excluded)
        *comb(unknown-4-2*excluded, turn-1)
        for excluded in range(hidden-1)
    )

    return Fraction(
        2*hidden*(hidden-1)*ways,
        comb(unknown, turn-1)*(unknown-turn+1)
    )


#====================失配概率====================
#计算指定行动方首次被迫探索并失配的概率
def upset(unknown, hidden, parity, limit):
    result = Fraction(0)

    for turn in range(parity, min(limit, unknown-3)+1, 2):
        remaining = unknown-turn

        risk = Fraction(
            2*(remaining-2),
            remaining*(remaining-1)
        )

        result += last_hidden(
            unknown, hidden, turn
        )*risk

    return result


#====================解析价值函数====================
#根据双方目标距离和首次耗尽确定牌对的回合奇偶性计算胜率
def one_gap(pairs, singles, hidden, own, opponent):
    if hidden-pairs != 1:
        raise ValueError("仅支持r为1的局面")

    if pairs+singles+hidden < own+opponent:
        raise ValueError("剩余牌对数量不足")

    unknown = singles+2*hidden

    if own < opponent:
        return Fraction(1)

    if own > opponent+1:
        return Fraction(0)

    if own == opponent:
        return 1-upset(
            unknown, hidden, 0, 2*own-2
        )

    return upset(
        unknown, hidden, 1, 2*opponent-1
    )