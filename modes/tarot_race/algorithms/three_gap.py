from fractions import Fraction

from .one_gap import upset

from math import comb

from .two_gap import two_gap

#====================Three Gap 半回合价值====================
#第一张翻出全新牌后, 主动失配和探索成功均会进入 One Gap.
#探索失败则进入稳定区域.
#将当前回合结束时的启示计入 One Gap 的启示次数.


#计算主动失配的胜率
def miss_value(pairs, singles, hidden, own, opponent):
    if pairs+singles == 0:
        raise ValueError("不存在已知异牌")

    unknown = singles+2*hidden

    if own+1 < opponent:
        return Fraction(1)
    if own+1 == opponent:
        return 1-upset(unknown-1, hidden-1, 0, 2*own)
    if own == opponent:
        return upset(unknown-1, hidden-1, 1, 2*own-1)

    return Fraction(0)


#计算继续探索的胜率
def explore_value(pairs, singles, hidden, own, opponent):
    unknown = singles+2*hidden

    if own < opponent:
        return Fraction(1)
    if own == opponent:
        risk = upset(unknown-2, hidden-1, 0, 2*own-2)
        return (1-risk)/(unknown-1)
    if own == opponent+1:
        chance = upset(unknown-2, hidden-1, 1, 2*opponent-1)
        return chance/(unknown-1)

    return Fraction(0)


#计算第一张翻出全新牌后的最优胜率
def new_first(pairs, singles, hidden, own, opponent):
    if hidden-pairs != 3:
        raise ValueError("局面不满足 Three Gap 条件")

    explore = explore_value(pairs, singles, hidden, own, opponent)

    if own != opponent or pairs+singles == 0:
        return explore

    miss = miss_value(pairs, singles, hidden, own, opponent)

    return max(miss, explore)


#====================无已知配对的解析公式====================
#双方持平时, 将 One Gap 的组合求和化为平方数列求和.
#随后利用立方差消去求和, 得到两个动作的解析价值.


#计算双方持平时的平方数列之和
def square_sum(size, own):
    extra = size-2*own
    return (size**3-extra**3-2*own)//6


#计算无已知配对且双方持平时的主动失配胜率
def direct_miss(size, own):
    total = square_sum(size, own)
    denominator = (size+2)*(size+1)*size*(size-1)

    return Fraction(8*total, denominator)


#计算无已知配对且双方持平时的继续探索胜率
def direct_explore(size, own):
    total = square_sum(size, own)-(size-1)**2
    denominator = (size+1)*size*(size-1)*(size-2)
    risk = Fraction(8*total, denominator)

    return (1-risk)/(size+2)


#计算主动失配相对于继续探索的价值差分子
def difference(size, own):
    extra = size-2*own
    return size**3+3*size**2-22*size+24-4*extra*(extra-1)*(extra+1)


#====================Three Gap 第二张贪心====================
#没有已知配对时直接使用整数判据.
#存在已知配对且双方持平时暂时使用 One Gap 解析公式.
#两个动作价值相同时统一选择继续探索.


#判断第一张翻出全新牌后是否应当主动失配
def should_miss(pairs, singles, hidden, own, opponent):
    if hidden-pairs != 3:
        raise ValueError("局面不满足 Three Gap 条件")

    if own != opponent or pairs+singles == 0:
        return False

    if pairs == 0:
        return difference(singles+hidden, own) > 0

    miss = miss_value(pairs, singles, hidden, own, opponent)
    explore = explore_value(pairs, singles, hidden, own, opponent)

    return miss > explore


#返回第一张翻出全新牌后的最优动作
def second_action(pairs, singles, hidden, own, opponent):
    if should_miss(pairs, singles, hidden, own, opponent):
        return "MISS"

    return "EXPLORE"

#====================Three Gap 已知单牌====================
#第一张命中已有单牌后, 将其视为新增的已知配对.
#此时 deficit 降为2, 可以直接使用 Two Gap 的配对结论.


#计算第一张命中已知单牌后的最优胜率
def known_first(pairs, singles, hidden, own, opponent):
    if singles == 0:
        raise ValueError("不存在已知单牌")

    return two_gap(pairs+1, singles-1, hidden, own, opponent)


#====================Three Gap 无已知配对====================
#不存在已知配对时, 比较探索未知牌和主动翻开两张已知异牌.
#主动失配不会改变牌面信息, 随后的启示将局面转入 Two Gap.


#计算第一张探索未知牌的胜率
def unknown_value(singles, own, opponent):
    total = 6*new_first(0, singles, 3, own, opponent)

    if singles:
        total += singles*known_first(0, singles, 3, own, opponent)

    return total/(singles+6)


#计算主动翻开两张已知异牌的胜率
def pass_value(singles, own, opponent):
    if singles < 2:
        raise ValueError("已知异牌不足两张")

    loss = singles*two_gap(1, singles-1, 3, opponent, own)
    loss += 6*two_gap(0, singles+1, 2, opponent, own)

    return 1-loss/(singles+6)


#计算没有已知配对时的最优回合价值
def no_pairs(singles, own, opponent):
    explore = unknown_value(singles, own, opponent)

    if singles < 2:
        return explore

    passed = pass_value(singles, own, opponent)

    return max(explore, passed)


#====================Three Gap 首次到达时间====================
#连续完成已知配对时, 每次启示命中全新牌面都会减少一个DD1.
#最后一个DD1耗尽时, 恰好剩余三种全新牌面.
#使用容斥原理计算首次到达这一局面的概率.


#计算第turn次启示后首次只剩三种全新牌面的概率
def three_hidden(unknown, hidden, turn):
    if hidden == 3:
        return Fraction(int(turn == 0))

    if turn < hidden-3 or turn > unknown-7:
        return Fraction(0)

    ways = sum(
        (-1)**excluded*comb(hidden-4, excluded)
        *comb(unknown-8-2*excluded, turn-1)
        for excluded in range(hidden-3)
    )

    return Fraction(
        2*comb(hidden, 3)*(hidden-3)*ways,
        comb(unknown, turn-1)*(unknown-turn+1)
    )


#====================Three Gap 回合开始价值====================
#首先处理确定胜负的比分边界.
#余量为1或2时使用已经推导的临界解析公式.
#更高余量暂时使用连续完成已知配对的首次到达时间公式.


#计算Three Gap回合开始时的候选最优胜率
def three_gap(pairs, singles, hidden, own, opponent):
    size = pairs+singles+hidden

    if hidden-pairs != 3 or size < own+opponent:
        raise ValueError("局面不满足 Three Gap 条件")

    if own < opponent:
        return Fraction(1)

    if own > opponent+1:
        return Fraction(0)

    margin = own+opponent-1-pairs

    if margin <= 0:
        return Fraction(int(own == opponent))

    if margin == 1:
        return critical_value(
            pairs, singles, hidden, own, opponent
        )

    if margin == 2:
        return second_critical_value(
            pairs, singles, hidden, own, opponent
        )

    if pairs == 0:
        return no_pairs(singles, own, opponent)

    unknown = singles+2*hidden
    baseline = int(own == opponent)
    result = Fraction(baseline)
    limit = min(2*own-2, 2*opponent-1, unknown-6)

    for turn in range(hidden-3, limit+1):
        probability = three_hidden(unknown, hidden, turn)

        if not probability:
            continue

        first = own-(turn+1)//2
        second = opponent-turn//2
        remaining = unknown-turn-6

        if turn%2 == 0:
            score = no_pairs(remaining, first, second)
        else:
            score = 1-no_pairs(remaining, second, first)

        result += probability*(score-baseline)

    return result

#====================Three Gap 第一张====================
#存在已知配对时直接配对.
#无已知配对时仅两个特殊同分局面主动失配.


#选择第一张牌的动作类型
def first_action(pairs, singles, hidden, own, opponent):
    if hidden-pairs != 3:
        raise ValueError("局面不满足 Three Gap 条件")

    if pairs:
        return "MATCH"

    if own == opponent and singles == own and 2 <= own <= 3:
        return "PASS"

    return "U"


#====================Three Gap 第二张====================
#第一张命中已知单牌时立即配对.
#第一张命中全新牌且双方持平时使用三次多项式判据.


#判断无已知配对时是否需要主动失配
def should_miss(singles, own, opponent):
    if singles == 0 or own != opponent:
        return False

    size = singles+3
    extra = size-2*own

    return size**3+3*size**2-22*size+24 > 4*extra*(extra-1)*(extra+1)


#选择无已知配对时第二张牌的动作类型
def second_action(singles, own, opponent, known):
    if known:
        return "MATCH"

    if should_miss(singles, own, opponent):
        return "MISS"

    return "EXPLORE"

#====================Three Gap 临界配对====================
#同分且已有配对数量为2*own-2时, 当前玩家承担最后的探索风险.
#落后一分且已有配对数量为2*opponent-1时, 对手承担最后的探索风险.
#两类局面在连续配对过程中交替出现.


#计算双方均差一分且没有已知配对时的先手失败概率
def final_risk(unknown):
    explore = Fraction(1, unknown-1)

    if unknown == 6:
        return 1-explore

    miss = Fraction(
        8*(unknown-4),
        (unknown-1)*(unknown-2)*(unknown-3)
    )

    return Fraction(6, unknown)*(1-max(miss, explore))


#计算连续启示均命中不同全新牌面的概率
def continuous_probability(pairs, singles, hidden):
    unknown = singles+2*hidden

    return Fraction(
        2**pairs*comb(hidden, 3),
        comb(unknown, pairs)
    )


#判断是否属于已经证明的两类临界配对局面
def is_critical(pairs, own, opponent):
    if own == opponent:
        return pairs == 2*own-2

    if own == opponent+1:
        return pairs == 2*opponent-1

    return False


#计算临界配对局面的解析胜率
def critical_value(pairs, singles, hidden, own, opponent):
    if hidden-pairs != 3:
        raise ValueError("局面不满足 Three Gap 条件")

    if not is_critical(pairs, own, opponent):
        raise ValueError("局面不满足临界配对条件")

    remaining = singles+pairs+6
    probability = continuous_probability(pairs, singles, hidden)
    risk = probability*final_risk(remaining)

    if own == opponent:
        return 1-risk

    return risk


#计算同分临界局面中主动失配的解析胜率
def critical_pass(pairs, singles, hidden):
    unknown = singles+2*hidden
    remaining = unknown-pairs

    reveal = Fraction(2*hidden, unknown)
    probability = Fraction(
        2**pairs*comb(hidden-1, 2),
        comb(unknown-1, pairs)
    )
    risk = Fraction(
        4*(remaining-3),
        (remaining-1)*(remaining-2)
    )

    return reveal*probability*risk

#====================Three Gap 第二层临界配对====================
#定义余量为双方剩余目标分数之和减去1和已有配对数量.
#当余量为2时, 耗尽DD1之前最多允许一次启示命中单牌.
#分别计算没有额外单牌启示和恰好一次单牌启示的贡献.


#计算无已知配对时第二层临界价值的两个概率分支
def behind_value(unknown, singles):
    known = Fraction(
        24*singles*(unknown-4),
        unknown*(unknown-1)*(unknown-2)*(unknown-3)
    )

    fresh = Fraction(
        48*(unknown-5),
        unknown*(unknown-1)*(unknown-2)*(unknown-3)*(unknown-4)
    )

    return known+fresh


#计算双方分别差两分和一分时的无已知配对胜率
def final_behind(unknown):
    return behind_value(unknown, unknown-6)


#计算耗尽DD1前恰好一次启示命中单牌的概率
def single_reveal_probability(pairs, singles, hidden):
    remaining = singles+pairs+6
    probability = continuous_probability(pairs, singles, hidden)

    return probability*Fraction(
        pairs*(2*singles+pairs-1),
        2*remaining
    )


#判断是否属于第二层临界配对局面
def is_second_critical(pairs, own, opponent):
    return (
        own-opponent in (0, 1)
        and own+opponent-pairs == 3
    )


#计算第二层临界配对的胜负反转概率
def second_risk(pairs, singles, hidden):
    remaining = singles+pairs+6

    continuous = continuous_probability(pairs, singles, hidden)
    single = single_reveal_probability(pairs, singles, hidden)

    risk = continuous*final_behind(remaining)

    if single:
        risk += single*final_risk(remaining-1)

    return risk


#计算第二层临界配对的候选解析价值
def second_critical_value(pairs, singles, hidden, own, opponent):
    if hidden-pairs != 3:
        raise ValueError("局面不满足 Three Gap 条件")

    if not is_second_critical(pairs, own, opponent):
        raise ValueError("局面不满足第二层临界条件")

    risk = second_risk(pairs, singles, hidden)

    if own == opponent:
        return 1-risk

    return risk


#====================第二层临界动作差====================
#当前玩家落后一分时, 探索价值和立即配对价值具有相同的概率因子.
#相减后只剩两个非负项, 其中第一项严格为正.


#计算落后一分时直接探索未知牌的解析价值
def second_behind_explore(pairs, singles, hidden):
    remaining = singles+pairs+6
    probability = continuous_probability(pairs, singles, hidden)

    return probability*behind_value(remaining, singles)


#计算落后一分时立即配对相对于探索的胜率优势
def second_behind_difference(pairs, singles, hidden):
    remaining = singles+pairs+6

    continuous = continuous_probability(pairs, singles, hidden)
    single = single_reveal_probability(pairs, singles, hidden)

    difference = continuous*Fraction(
        24*pairs*(remaining-4),
        remaining*(remaining-1)*(remaining-2)*(remaining-3)
    )

    if single:
        difference += single*final_risk(remaining-1)

    return difference