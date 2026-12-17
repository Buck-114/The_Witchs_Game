#====================永久疲倦数量递推====================
#pairs, singles, hidden分别表示DD1, UD1, UU1数量。
#只研究无命运牌且目标分数不超过初始牌对数一半的局面。
from fractions import Fraction
from functools import cache


#====================回合结算====================
#结算后强制启示一次, 返回本回合行动方的胜率
@cache
def settle(pairs, singles, hidden, own, opponent):
    if own == 0:
        return Fraction(1)

    unknown = singles+2*hidden

    #启示后至多剩两个未知位置, 全部进入稳定得分状态
    if unknown <= 3:
        return Fraction(int(own < opponent))

    loss = Fraction(0)

    #启示已有单牌的对应位置
    if singles:
        loss += singles*value(
            pairs+1, singles-1, hidden,
            opponent, own
        )

    #启示尚未出现的牌面
    if hidden:
        loss += 2*hidden*value(
            pairs, singles+1, hidden-1,
            opponent, own
        )

    return 1-loss/unknown


#====================第一张命中已有单牌====================
#比较直接配对, 确定失配和继续探索
def known_first(pairs, singles, hidden, own, opponent):
    remaining = singles+2*hidden-1

    #直接完成配对
    choices = [
        settle(pairs, singles-1, hidden, own-1, opponent)
    ]

    #选择另一种确定牌面主动失配
    if 2*pairs+singles > 1:
        choices.append(
            settle(pairs+1, singles-1, hidden, own, opponent)
        )

    #继续探索, 翻出全新牌面
    explore = 2*hidden*settle(
        pairs+1, singles, hidden-1,
        own, opponent
    )

    #继续探索, 命中其他已有单牌
    if singles > 1:
        explore += (singles-1)*settle(
            pairs+2, singles-2, hidden,
            own, opponent
        )

    return max(*choices, explore/remaining)


#====================第一张翻出全新牌面====================
#第二张未知牌可能配对, 命中其他单牌或再次翻出新牌面
def new_first(pairs, singles, hidden, own, opponent):
    remaining = singles+2*hidden-1

    #第二张成功配对
    explore = settle(
        pairs, singles, hidden-1,
        own-1, opponent
    )

    #第二张命中已有单牌
    if singles:
        explore += singles*settle(
            pairs+1, singles, hidden-1,
            own, opponent
        )

    #第二张翻出另一种新牌面
    if hidden > 1:
        explore += 2*(hidden-1)*settle(
            pairs, singles+2, hidden-2,
            own, opponent
        )

    #不存在确定位置时只能继续探索
    if pairs+singles == 0:
        return explore/remaining

    #选择确定位置主动失配
    miss = settle(
        pairs, singles+1, hidden-1,
        own, opponent
    )

    return max(miss, explore/remaining)


#====================回合开始====================
#只在存在UU1且未知位置至少三个时比较动作
def action_values(pairs, singles, hidden, own, opponent):
    unknown = singles+2*hidden

    if not hidden or unknown < 3:
        raise ValueError("确定胜负边界请使用value")

    result = {}

    #直接完成确定配对
    if pairs:
        result["MATCH"] = settle(
            pairs-1, singles, hidden,
            own-1, opponent
        )

    #选择两个不同牌面的确定位置主动失配
    if pairs+singles >= 2:
        result["PASS"] = settle(
            pairs, singles, hidden,
            own, opponent
        )

    #探索未知位置
    explore = 2*hidden*new_first(
        pairs, singles, hidden,
        own, opponent
    )

    if singles:
        explore += singles*known_first(
            pairs, singles, hidden,
            own, opponent
        )

    result["U"] = explore/unknown

    return result


#====================精确价值函数====================
#全部剩余牌均可保证得分时直接比较目标距离
@cache
def value(pairs, singles, hidden, own, opponent):
    if not hidden or singles+2*hidden <= 2:
        return Fraction(int(own <= opponent))

    return max(
        action_values(
            pairs, singles, hidden,
            own, opponent
        ).values()
    )


#====================运行入口====================
if __name__ == "__main__":
    print(action_values(0, 2, 3, 2, 2))
    print(value(0, 2, 3, 2, 2))