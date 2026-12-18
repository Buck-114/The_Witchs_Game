#====================永久疲倦确定胜负对拍====================
#将解析胜负边界与精确数量递推逐状态比较
from collections import Counter

from modes.tarot_race.algorithms.permanent_boundary import boundary_value
from tools.tarot_race.solve_counts import action_values, value


#====================状态生成====================
#枚举所有存在未知对且尚未进入直接确定边界的局面
def states(size):
    for pairs in range(size):
        for hidden in range(1, size-pairs+1):
            singles = size-pairs-hidden

            if singles+2*hidden <= 2:
                continue

            for own in range(1, size):
                for opponent in range(1, size-own+1):
                    yield pairs, singles, hidden, own, opponent


#====================边界分类====================
#按优先顺序区分基础边界与各类额外边界
def boundary_type(pairs, singles, hidden, own, opponent):
    deficit = hidden-pairs

    if own <= opponent:
        if deficit <= 3*(opponent-own):
            return "win_basic"

        if pairs >= 2*own-1:
            return "win_pairs"

        if pairs == 1 and singles == 0:
            if deficit == 3*(opponent-own)+1:
                return "win_special"

        return "uncertain"

    if deficit <= 3*(own-opponent-1):
        return "loss_basic"

    if pairs >= 2*opponent:
        return "loss_pairs"

    if pairs == 0:
        if hidden == 3*(own-opponent)-2:
            return "loss_single"

        if singles == 0 and hidden == 3*(own-opponent)-1:
            return "loss_special"

    return "uncertain"


#====================完整对拍====================
#检查确定胜负的充分性、必要性及直接配对动作
def verify(limit):
    totals = Counter()
    types = Counter()
    errors = Counter()
    examples = {}

    #记录错误数量与首个反例
    def check(name, condition, state, number):
        if not condition:
            errors[name] += 1
            examples.setdefault(name, (state, number))
        else:
            errors[name] += 0

    for size in range(2, limit+1):
        counts = Counter()

        for state in states(size):
            pairs, singles, hidden, own, opponent = state

            exact = value(*state)
            predicted = boundary_value(*state)
            category = boundary_type(*state)

            counts["states"] += 1
            types[category] += 1

            #====================确定胜负====================
            if predicted == 1:
                counts["win"] += 1
                check("win", exact == 1, state, exact)

            elif predicted == 0:
                counts["loss"] += 1
                check("loss", exact == 0, state, exact)

            else:
                counts["uncertain"] += 1
                check("uncertain", 0 < exact < 1, state, exact)

            #====================逆命题====================
            if exact == 1:
                check("win_reverse", predicted == 1, state, exact)

            elif exact == 0:
                check("loss_reverse", predicted == 0, state, exact)

            else:
                check("uncertain_reverse", predicted is None, state, exact)

            #====================分类一致性====================
            if category.startswith("win"):
                check("win_type", predicted == 1, state, predicted)

            elif category.startswith("loss"):
                check("loss_type", predicted == 0, state, predicted)

            else:
                check("uncertain_type", predicted is None, state, predicted)

            #====================确定区域动作====================
            if predicted is None:
                if pairs:
                    counts["uncertain_pairs"] += 1
                else:
                    counts["uncertain_empty"] += 1

                continue

            actions = action_values(*state)

            if predicted == 0:
                check(
                    "loss_actions",
                    all(number == 0 for number in actions.values()),
                    state,
                    max(actions.values())
                )

            if pairs:
                counts["match"] += 1
                check("match", actions["MATCH"] == exact, state, actions["MATCH"])
            else:
                counts["explore"] += 1
                check("explore", actions["U"] == exact, state, actions["U"])

        totals.update(counts)

        print(
            f"n={size}",
            f"states={counts['states']}",
            f"win={counts['win']}",
            f"loss={counts['loss']}",
            f"uncertain={counts['uncertain']}",
            f"pairs={counts['uncertain_pairs']}",
            f"empty={counts['uncertain_empty']}"
        )

    #====================输出统计====================
    print()
    print(dict(totals))
    print(dict(types))
    print(dict(errors))

    print()
    print("condition state value")

    for name, (state, number) in examples.items():
        print(name, state, number)


if __name__ == "__main__":
    verify(22)