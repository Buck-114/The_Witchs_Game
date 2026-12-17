#====================纯U局面未见牌面与确定牌对之差====================
#检查最大失配次数, 解析胜负边界及第二张探索规则。
from collections import Counter, defaultdict
from fractions import Fraction

from tools.tarot_race.solve_counts import (
    value, new_first
)

from tools.tarot_race.check_counts import (
    generate_counts, generate_scores,
    explore_value, miss_value
)


#====================解析参数====================
#返回执行指定探索策略时的最大自身失配次数
def max_misses(pairs, hidden):
    return max(0, (hidden-pairs+2)//3)


#根据最大失配次数判断回合开始胜负
def start_boundary(pairs, hidden, own, opponent):
    misses = max_misses(pairs, hidden)

    if own+misses <= opponent:
        return Fraction(1)

    if opponent+misses < own:
        return Fraction(0)

    return None


#第一张翻出新牌且参数不超过2时直接计算半回合价值
def new_boundary(pairs, singles, hidden, own, opponent):
    if hidden-pairs > 2:
        return None

    if own < opponent:
        return Fraction(1)

    if own > opponent:
        return Fraction(0)

    return Fraction(1, singles+2*hidden-1)


#已证明的第二张继续探索充分条件
def guaranteed_explore(pairs, hidden, own, opponent):
    deficit = hidden-pairs
    difference = opponent-own

    if deficit <= 2:
        return True

    if difference >= (deficit+2)//3:
        return True

    if -difference >= deficit//3:
        return True

    return False


#尚未完全证明的对称三倍分差猜想
def predicted_explore(pairs, hidden, own, opponent):
    deficit = hidden-pairs
    difference = abs(own-opponent)

    return deficit < 3*(difference+1)


#====================异常记录====================
#每类错误输出前五个反例
def record(counts, name, state, actual, expected):
    if counts[name] < 5:
        print(
            name,
            state,
            actual,
            expected,
            flush = True
        )

    counts[name] += 1


#====================回合开始检查====================
#比较新解析边界与原数量递推价值
def check_start(state, counts):
    pairs, singles, hidden, own, opponent = state

    expected = start_boundary(
        pairs, hidden, own, opponent
    )

    if expected is None:
        return

    counts["start_boundary"] += 1

    actual = value(*state)

    if actual != expected:
        record(
            counts, "start_errors",
            state, actual, expected
        )

    if hidden <= pairs:
        counts["stable_boundary"] += 1


#====================半回合解析价值检查====================
#检查第一张翻出新牌后的低阶解析价值
def check_new(state, counts):
    pairs, singles, hidden, own, opponent = state

    expected = new_boundary(*state)

    if expected is None:
        return

    counts["new_boundary"] += 1

    actual = new_first(*state)
    explore = explore_value(*state)

    if actual != expected:
        record(
            counts, "new_errors",
            state, actual, expected
        )

    if explore != expected:
        record(
            counts, "new_explore_errors",
            state, explore, expected
        )


#====================探索与失配检查====================
#分别统计已证明条件与推广猜想的覆盖范围
def check_explore(state, counts, statistics):
    pairs, singles, hidden, own, opponent = state

    if pairs+singles == 0:
        return

    deficit = hidden-pairs
    difference = opponent-own

    explore = explore_value(*state)
    miss = miss_value(*state)

    counts["comparison"] += 1

    if guaranteed_explore(pairs, hidden, own, opponent):
        counts["proved"] += 1

        if explore < miss:
            record(
                counts, "proved_errors",
                state, explore, miss
            )

    if predicted_explore(pairs, hidden, own, opponent):
        counts["predicted"] += 1

        if explore < miss:
            record(
                counts, "predicted_errors",
                state, explore, miss
            )

    if explore < miss:
        preferred = "miss"
        counts["miss"] += 1

    elif explore > miss:
        preferred = "explore"

    else:
        preferred = "equal"

    statistics[(deficit, difference)][preferred] += 1


#====================指定规模验证====================
#保持原数量求解器完整, 不加入待检查边界进行剪枝
def verify(size, total, statistics):
    counts = Counter()

    for pairs, singles, hidden in generate_counts(size):
        for own, opponent in generate_scores(size):
            state = (
                pairs, singles, hidden,
                own, opponent
            )

            counts["states"] += 1

            check_start(state, counts)
            check_new(state, counts)
            check_explore(state, counts, statistics)

    total.update(counts)

    print(
        f"n={size} "
        f"states={counts['states']} "
        f"start={counts['start_boundary']} "
        f"stable={counts['stable_boundary']} "
        f"new={counts['new_boundary']} "
        f"comparison={counts['comparison']} "
        f"proved={counts['proved']} "
        f"predicted={counts['predicted']} "
        f"miss={counts['miss']}",
        flush = True
    )


#====================分布输出====================
#统计每个参数下主动失配严格最优的分差范围
def print_statistics(statistics):
    ranges = defaultdict(list)

    for key in sorted(statistics):
        deficit, difference = key
        counts = statistics[key]

        if counts["miss"]:
            ranges[deficit].append(difference)

    print()
    print("deficit min_difference max_difference differences")

    for deficit in sorted(ranges):
        differences = ranges[deficit]

        print(
            deficit,
            min(differences),
            max(differences),
            differences
        )


#====================运行入口====================
if __name__ == "__main__":
    total = Counter()
    statistics = defaultdict(Counter)

    for size in range(2, 23):
        verify(size, total, statistics)

    print()
    print(
        {
            name: total[name]
            for name in (
                "states",
                "start_boundary",
                "stable_boundary",
                "new_boundary",
                "comparison",
                "proved",
                "predicted",
                "miss"
            )
        }
    )

    print(
        {
            name: total[name]
            for name in (
                "start_errors",
                "new_errors",
                "new_explore_errors",
                "proved_errors",
                "predicted_errors"
            )
        }
    )

    print_statistics(statistics)