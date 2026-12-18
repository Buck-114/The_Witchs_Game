from fractions import Fraction
from math import comb


#====================首次到达概率====================
#连续完成已有配对时, 首次启示一种全新牌面会减少一个DD1.
#首次只剩指定数量的全新牌面时, 对应的已知配对恰好耗尽.
#使用容斥原理计算首次到达指定层的概率.


#计算第turn次启示后首次只剩target种全新牌面的概率
def arrival_probability(unknown, hidden, target, turn):
    if target < 1 or hidden < target:
        raise ValueError("目标全新牌面数量不合法")

    if unknown < 2*hidden:
        raise ValueError("未知位置数量不足")

    if hidden == target:
        return Fraction(int(turn == 0))

    removed = hidden-target

    if turn < removed or turn > unknown-2*target-1:
        return Fraction(0)

    ways = sum(
        (-1)**excluded*comb(removed-1, excluded)
        *comb(unknown-2*target-2-2*excluded, turn-1)
        for excluded in range(removed)
    )

    return Fraction(
        2*comb(hidden, target)*removed*ways,
        comb(unknown, turn-1)*(unknown-turn+1)
    )


#====================连续配对概率权重====================
#根据首次到达时剩余的未知位置数量,
#分别计算原始单牌, 新增单牌和全新牌面的概率权重.


#计算首次到达时剩余全新牌面的探索概率权重
def fresh_weight(unknown, hidden, target, turn):
    probability = arrival_probability(
        unknown, hidden, target, turn
    )

    if not probability:
        return Fraction(0)

    return probability*Fraction(
        2*target, unknown-turn
    )


#计算首次到达时探索命中原始单牌的概率权重
def original_weight(unknown, hidden, target, turn):
    singles = unknown-2*hidden

    if singles == 0:
        return Fraction(0)

    probability = arrival_probability(
        unknown-1, hidden, target, turn
    )

    return Fraction(singles, unknown)*probability


#计算首次到达时探索命中新增单牌的概率权重
def added_weight(unknown, hidden, target, turn):
    probability = arrival_probability(
        unknown, hidden, target, turn
    )

    if not probability:
        return Fraction(0)

    fresh = fresh_weight(
        unknown, hidden, target, turn
    )

    original = original_weight(
        unknown, hidden, target, turn
    )

    return probability-fresh-original


#计算首次到达时连续探索两张全新牌并成功配对的概率权重
def success_weight(unknown, hidden, target, turn):
    fresh = fresh_weight(
        unknown, hidden, target, turn
    )

    if not fresh:
        return Fraction(0)

    return fresh/(unknown-turn-1)