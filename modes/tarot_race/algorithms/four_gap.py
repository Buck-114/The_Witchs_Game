from fractions import Fraction

from .one_gap import one_gap
from .two_gap import two_gap
from .three_gap import three_gap

from math import comb


#====================Four Gap 回合结算====================
#完成本回合的翻牌和得分后, 触发一次随机启示.
#根据启示后的deficit调用对应的低层解析价值函数.
#返回值始终采用当前行动方的视角.


#计算指定解析价值函数下的回合结算胜率
def settle_value(value, pairs, singles, hidden, own, opponent):
    if own == 0:
        return Fraction(1)

    unknown = singles+2*hidden
    loss = Fraction(0)

    if singles:
        loss += singles*value(
            pairs+1, singles-1, hidden, opponent, own
        )

    if hidden:
        loss += 2*hidden*value(
            pairs, singles+1, hidden-1, opponent, own
        )

    return 1-loss/unknown


#====================Four Gap 主动失配====================
#第一张翻出全新牌后, 第二张选择已知异牌.
#首张对应的全新牌面转化为单牌, 启示后进入Two Gap.


#计算主动失配的解析胜率
def miss_value(pairs, singles, hidden, own, opponent):
    if pairs+singles == 0:
        raise ValueError("不存在已知异牌")

    return settle_value(
        two_gap,
        pairs, singles+1, hidden-1,
        own, opponent
    )


#====================Four Gap 继续探索====================
#成功配对后进入Two Gap.
#命中其他已知单牌或全新牌面后进入One Gap.
#根据三个分支的未知位置数量计算加权胜率.


#计算第二张成功配对后的条件胜率
def match_value(pairs, singles, hidden, own, opponent):
    return settle_value(
        two_gap,
        pairs, singles, hidden-1,
        own-1, opponent
    )


#计算第二张命中其他已知单牌后的条件胜率
def known_value(pairs, singles, hidden, own, opponent):
    if singles == 0:
        raise ValueError("不存在其他已知单牌")

    return settle_value(
        one_gap,
        pairs+1, singles, hidden-1,
        own, opponent
    )


#计算第二张命中其他全新牌面后的条件胜率
def fresh_value(pairs, singles, hidden, own, opponent):
    return settle_value(
        one_gap,
        pairs, singles+2, hidden-2,
        own, opponent
    )


#计算第二张继续探索的解析胜率
def explore_value(pairs, singles, hidden, own, opponent):
    unknown = singles+2*hidden
    state = pairs, singles, hidden, own, opponent

    total = match_value(*state)

    if singles:
        total += singles*known_value(*state)

    total += 2*(hidden-1)*fresh_value(*state)

    return total/(unknown-1)


#====================Four Gap 全新牌半回合====================
#落后时主动失配无法获胜.
#领先至少两分时继续探索能够保证获胜.
#领先一分和双方持平时暂时保留解析价值比较.


#计算第一张翻出全新牌后的最优胜率
def new_first(pairs, singles, hidden, own, opponent):
    if hidden-pairs != 4:
        raise ValueError("局面不满足 Four Gap 条件")

    if own+2 <= opponent:
        return Fraction(1)

    if own >= opponent+2:
        return Fraction(0)

    state = pairs, singles, hidden, own, opponent
    explore = explore_value(*state)

    if pairs+singles == 0 or own > opponent:
        return explore

    return max(miss_value(*state), explore)


#====================双方均差一分====================
#无已知配对且双方均只差一分时, 主动失配和继续探索
#均可消去低层价值函数, 直接使用未知单牌数量计算.


#计算双方均差一分时主动失配的胜率
def final_miss(singles):
    if singles == 0:
        raise ValueError("不存在已知异牌")

    return Fraction(
        24*(singles+4),
        (singles+7)*(singles+6)*(singles+5)
    )


#计算双方均差一分时继续探索的胜率
def final_explore(singles):
    chance = Fraction(
        48*(singles+3),
        (singles+6)*(singles+5)*(singles+4)
    )

    return (1+chance)/(singles+7)


#计算双方均差一分时两个动作的价值差分子
def final_difference(singles):
    return -singles**3+9*singles**2+70*singles+120


#判断双方均差一分且无已知配对时是否应当主动失配
def final_should_miss(singles):
    return 1 <= singles <= 14


#====================Four Gap 第二张候选决策====================
#已经得到整数判据的局面直接使用对应规则.
#其余尚未完成贪心提炼的局面暂时比较解析价值.


#选择第一张翻出全新牌后的第二张动作
def second_action(pairs, singles, hidden, own, opponent):
    if hidden-pairs != 4:
        raise ValueError("局面不满足 Four Gap 条件")

    if pairs+singles == 0:
        return "EXPLORE"

    if own > opponent or own+2 <= opponent:
        return "EXPLORE"

    if pairs == 0 and own == opponent == 1:
        if final_should_miss(singles):
            return "MISS"

        return "EXPLORE"

    state = pairs, singles, hidden, own, opponent

    if miss_value(*state) > explore_value(*state):
        return "MISS"

    return "EXPLORE"

#====================Four Gap 同分整数判据====================
#无已知配对时, 将两个动作的价值差统一为七个连续整数的乘积.
#分母恒正, 只需要判断六次多项式分子的符号.
#extra表示剩余牌对数量超过双方目标分数之和的部分.


#计算同分时仅与单牌数量有关的多项式
def tied_base(singles):
    return (
        7*singles**6
        +160*singles**5
        +1325*singles**4
        +5325*singles**3
        +11028*singles**2
        +11060*singles
        +4080
    )


#计算同分时主动失配相对于继续探索的价值差分子
def tied_difference(singles, own):
    extra = singles+4-2*own

    return (
        tied_base(singles)
        -12*singles*extra**5
        +(15*singles-60)*extra**4
        -(40*singles**2+100*singles+40)*extra**3
        +180*extra**2
        +(40*singles**2+112*singles+40)*extra
    )


#====================Four Gap 领先一分整数公式====================
#该公式仅用于验证领先一分时继续探索的最优性.
#正式贪心无需计算这一多项式.


#计算领先一分时主动失配相对于继续探索的价值差分子
def ahead_difference(singles, own):
    extra = singles+3-2*own

    return (
        -12*singles**6
        -185*singles**5
        -1150*singles**4
        -3690*singles**3
        -6458*singles**2
        -5845*singles
        -2100
        +12*singles*extra**5
        +(30-15*singles)*extra**4
        +20*(singles+1)**2*extra**3
        -90*extra**2
        -(20*singles**2+52*singles+20)*extra
    )


#计算两个动作价值差的公共分母
def difference_denominator(singles):
    return (
        5*(singles+1)*(singles+2)
        *(singles+3)*(singles+4)
        *(singles+5)*(singles+6)*(singles+7)
    )


#计算无已知配对时同分或领先一分的动作价值差
def direct_difference(singles, own, opponent):
    if singles == 0:
        raise ValueError("不存在已知异牌")

    if own == opponent:
        numerator = tied_difference(singles, own)
    elif own+1 == opponent:
        numerator = ahead_difference(singles, own)
    else:
        raise ValueError("局面不满足动作差公式条件")

    return Fraction(numerator, difference_denominator(singles))


#====================Four Gap 无已知配对第二张贪心====================
#第一张命中全新牌后, 非同分时直接继续探索.
#双方持平时使用六次整数多项式比较动作价值.
#价值相同时统一选择继续探索.


#判断无已知配对时是否应当主动失配
def should_miss(singles, own, opponent):
    if singles == 0 or own != opponent:
        return False

    return tied_difference(singles, own) > 0


#选择无已知配对时第一张命中新牌后的第二张动作
def direct_second(singles, own, opponent):
    if should_miss(singles, own, opponent):
        return "MISS"

    return "EXPLORE"

#====================Four Gap 已知单牌====================
#第一张未知牌命中已有单牌后, 将其视为新增的已知配对.
#此时deficit降低为3, 根据Three Gap结论直接完成配对.


#计算第一张命中已知单牌后的最优胜率
def known_first(pairs, singles, hidden, own, opponent):
    if hidden-pairs != 4:
        raise ValueError("局面不满足 Four Gap 条件")

    if singles == 0:
        raise ValueError("不存在已知单牌")

    return three_gap(
        pairs+1, singles-1, hidden, own, opponent
    )


#====================Four Gap 无已知配对====================
#第一张选择探索时, 按照命中单牌和全新牌面的概率计算胜率.
#主动翻开两张已知异牌时, 启示后的两个分支均进入Three Gap.


#计算第一张探索未知牌的胜率
def unknown_value(singles, own, opponent):
    total = 8*new_first(
        0, singles, 4, own, opponent
    )

    if singles:
        total += singles*known_first(
            0, singles, 4, own, opponent
        )

    return total/(singles+8)


#计算回合开始主动失配的胜率
def pass_value(singles, own, opponent):
    if singles < 2:
        raise ValueError("已知异牌不足两张")

    loss = singles*three_gap(
        1, singles-1, 4, opponent, own
    )

    loss += 8*three_gap(
        0, singles+1, 3, opponent, own
    )

    return 1-loss/(singles+8)


#计算没有已知配对时的最优回合价值
def no_pairs(singles, own, opponent):
    explore = unknown_value(singles, own, opponent)

    if singles < 2:
        return explore

    return max(
        explore,
        pass_value(singles, own, opponent)
    )


#====================Four Gap 第一张贪心====================
#不存在已知配对时, 只有七个同分状态需要主动失配.
#利用剩余单牌数量和目标分数直接判断.
#存在已知配对时暂时采用立即配对的候选规则.


#判断回合开始是否应当主动翻开两张已知异牌
def should_pass(singles, own, opponent):
    return (
        own == opponent
        and 2 <= singles <= 4
        and own >= singles-1
    )


#选择回合开始时的候选最优动作
def first_action(pairs, singles, hidden, own, opponent):
    if hidden-pairs != 4:
        raise ValueError("局面不满足 Four Gap 条件")

    if pairs:
        return "MATCH"

    if should_pass(singles, own, opponent):
        return "PASS"

    return "U"

#====================Four Gap 首次到达时间====================
#连续完成已有配对时, 每次启示命中全新牌面都会减少一个DD1.
#最后一个DD1耗尽时, 恰好剩余四种全新牌面.


#计算第turn次启示后首次只剩四种全新牌面的概率
def four_hidden(unknown, hidden, turn):
    if hidden == 4:
        return Fraction(int(turn == 0))

    if turn < hidden-4 or turn > unknown-9:
        return Fraction(0)

    ways = sum(
        (-1)**excluded*comb(hidden-5, excluded)
        *comb(unknown-10-2*excluded, turn-1)
        for excluded in range(hidden-4)
    )

    return Fraction(
        2*comb(hidden, 4)*(hidden-4)*ways,
        comb(unknown, turn-1)*(unknown-turn+1)
    )


#====================Four Gap 连续配对策略====================
#假设双方在存在DD1时均立即配对.
#若完成比赛前已知配对耗尽, 进入无已知配对的解析局面.
#该公式暂时作为策略价值使用, DD1配对最优性仍需单独证明.


#计算双方连续完成已知配对时的策略价值
def four_gap(pairs, singles, hidden, own, opponent):
    size = pairs+singles+hidden

    if hidden-pairs != 4 or size < own+opponent:
        raise ValueError("局面不满足 Four Gap 条件")

    if pairs == 0:
        return no_pairs(singles, own, opponent)

    unknown = singles+2*hidden
    baseline = int(own <= opponent)
    result = Fraction(baseline)
    limit = min(2*own-2, 2*opponent-1, unknown-8)

    for turn in range(hidden-4, limit+1):
        probability = four_hidden(unknown, hidden, turn)

        if not probability:
            continue

        first = own-(turn+1)//2
        second = opponent-turn//2
        remaining = unknown-turn-8

        if turn%2 == 0:
            score = no_pairs(remaining, first, second)
        else:
            score = 1-no_pairs(remaining, second, first)

        result += probability*(score-baseline)

    return result