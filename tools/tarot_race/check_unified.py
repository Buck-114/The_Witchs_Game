#====================永久疲倦统一贪心扫描====================
#仅考虑无命运牌局面, 使用精确数量递推比较动作
from collections import Counter, defaultdict

from tools.tarot_race.solve_counts import action_values, known_first, settle


#====================半回合价值====================
#无现成配对且翻出新牌面时, 返回确定失配与继续探索的胜率差
def fresh_difference(singles, hidden, own, opponent):
    miss = settle(0, singles+1, hidden-1, own, opponent)

    explore = settle(0, singles, hidden-1, own-1, opponent)
    explore += singles*settle(1, singles, hidden-1, own, opponent)
    if hidden > 1:
        explore += 2*(hidden-1)*settle(0, singles+2, hidden-2, own, opponent)

    return miss-explore/(singles+2*hidden-1)


#====================状态生成====================
#枚举非确定边界, 双方剩余目标之和不超过剩余对数
def states(limit):
    for size in range(2, limit+1):
        for pairs in range(size):
            for hidden in range(1, size-pairs+1):
                singles = size-pairs-hidden
                if singles+2*hidden <= 2:
                    continue

                for own in range(1, size):
                    for opponent in range(1, size-own+1):
                        yield pairs, singles, hidden, own, opponent


#====================统一规律验证====================
#先验证两种直接配对, 再按未知对数统计严格最优动作的分差
def scan(limit):
    counts = Counter()
    examples = {}
    groups = defaultdict(lambda: [set(), set(), set()])

    #每条猜想仅记录最小规模的首个反例
    def check(name, condition, state, difference):
        if not condition:
            counts[name] += 1
            examples.setdefault(name, (state, difference))

    for state in states(limit):
        pairs, singles, hidden, own, opponent = state
        actions = action_values(*state)
        best = max(actions.values())
        counts["states"] += 1

        #第一张命中已有单牌时直接配对
        if singles:
            counts["known"] += 1
            direct = settle(pairs, singles-1, hidden, own-1, opponent)
            optimal = known_first(*state)
            check("known_errors", direct == optimal, state, direct-optimal)

        #存在现成配对时直接配对
        if pairs:
            counts["match"] += 1
            check("match_errors", actions["MATCH"] == best, state, actions["MATCH"]-best)
            continue

        #没有单牌时, 第一张和翻出新牌面后的第二张均只能探索
        if not singles:
            continue

        distance = own-opponent
        boundary = 3*(abs(distance)+1)
        miss = fresh_difference(singles, hidden, own, opponent)
        passed = "PASS" in actions and actions["PASS"] > actions["U"]
        pass_set, miss_set, optimal_set = groups[hidden]

        #第一张严格选择PASS的必要条件
        if passed:
            counts["pass"] += 1
            pass_set.add(distance)
            advantage = actions["PASS"]-actions["U"]

            check("pass_width", hidden >= boundary, state, advantage)
            check("pass_singles", singles <= hidden, state, advantage)
            check("pass_implies_miss", miss >= 0, state, miss)

        #统计所有翻出新牌面的半回合
        if miss > 0:
            counts["miss"] += 1
            miss_set.add(distance)

            #单独统计最优首手能够进入的半回合
            if not passed:
                counts["optimal_miss"] += 1
                optimal_set.add(distance)
                check("miss_width", hidden >= boundary, state, miss)

    #====================输出统计====================
    print(dict(counts))

    print("hidden PASS MISS MISS_after_optimal_U")
    for hidden, row in sorted(groups.items()):
        print(hidden, *(sorted(values) for values in row))

    for name, (state, difference) in examples.items():
        print(name, state, difference)


if __name__ == "__main__":
    scan(22)