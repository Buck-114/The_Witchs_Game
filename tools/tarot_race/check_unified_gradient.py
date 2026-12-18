#====================永久疲倦统一差分====================
#研究直接得分、增加单牌与产生现成配对造成的价值变化
from collections import Counter, defaultdict
from fractions import Fraction

from tools.tarot_race.solve_counts import action_values, settle


#====================基础差分====================
#将一个未知对转化为单牌造成的价值差
def hidden_gradient(singles, hidden, own, opponent):
    current = settle(0, singles, hidden, own, opponent)
    following = settle(0, singles+1, hidden-1, own, opponent)

    return current-following


#获得一分并移除一个单牌造成的价值差
def score_gradient(singles, hidden, own, opponent):
    current = settle(0, singles, hidden, own, opponent)
    scored = settle(0, singles-1, hidden, own-1, opponent)

    return scored-current


#翻出新牌面后避免命中其他单牌造成的价值差
def known_gradient(singles, hidden, own, opponent):
    miss = settle(0, singles+1, hidden-1, own, opponent)
    known = settle(1, singles, hidden-1, own, opponent)

    return miss-known


#====================符号处理====================
#返回差分符号
def sign(number):
    return int(number > 0)-int(number < 0)


#忽略零值并合并连续相同符号
def pattern(values):
    result = []

    for index, number in sorted(values.items()):
        symbol = sign(number)
        if symbol and (not result or result[-1] != symbol):
            result.append(symbol)

    return "".join("+" if symbol > 0 else "-" for symbol in result) or "0"


#统计差分符号变化模式
def show_patterns(name, sequences):
    counts = Counter()
    examples = {}

    for key, values in sequences.items():
        result = pattern(values)
        counts[result] += 1
        examples.setdefault(result, key)

    print()
    print(name)

    for result, count in counts.most_common():
        print(result, count, examples[result])


#====================差分性质验证====================
#分别检查两个基础差分的相邻关系、符号与外围边界
def scan(limit):
    totals = Counter()
    errors = Counter()
    examples = {}

    widths = defaultdict(Counter)
    diagonal = defaultdict(dict)
    horizontal = defaultdict(dict)
    score_lines = defaultdict(dict)
    second_lines = defaultdict(dict)

    #记录每条候选性质的首个反例
    def check(name, condition, state, number):
        if not condition:
            errors[name] += 1
            examples.setdefault(name, (state, number))
        else:
            errors[name] += 0

    for size in range(2, limit+1):
        counts = Counter()

        for hidden in range(1, size):
            singles = size-hidden

            for own in range(1, size):
                for opponent in range(1, size-own+1):
                    state = (0, singles, hidden, own, opponent)
                    distance = own-opponent
                    width = hidden-3*abs(distance)
                    unknown = singles+2*hidden
                    remaining = unknown-1

                    counts["states"] += 1
                    row = widths[width]
                    row["states"] += 1

                    #====================基础差分====================
                    hidden_change = hidden_gradient(singles, hidden, own, opponent)
                    score_change = score_gradient(singles, hidden, own, opponent)
                    known_change = known_gradient(singles, hidden, own, opponent)

                    next_score = score_gradient(singles+1, hidden-1, own, opponent)
                    next_hidden = Fraction(0)

                    if hidden > 1:
                        next_hidden = hidden_gradient(singles+1, hidden-1, own, opponent)

                    benefit = singles*known_change+2*(hidden-1)*next_hidden
                    second_difference = benefit-next_score

                    check("score_positive", score_change >= 0, state, score_change)
                    check("next_positive", next_score >= 0, state, next_score)

                    if hidden_change > 0:
                        counts["hidden_positive"] += 1
                        row["hidden_positive"] += 1
                    elif hidden_change < 0:
                        counts["hidden_negative"] += 1
                        row["hidden_negative"] += 1

                    if score_change > 0:
                        counts["score_positive"] += 1
                        row["score_positive"] += 1

                    if known_change > 0:
                        row["known_positive"] += 1
                    elif known_change < 0:
                        row["known_negative"] += 1

                    if benefit > 0:
                        counts["benefit_positive"] += 1
                        row["benefit_positive"] += 1

                    #====================零值对应关系====================
                    check(
                        "second_zero",
                        (next_score == 0) == (second_difference == 0),
                        state,
                        second_difference
                    )

                    if next_score == 0:
                        check("zero_benefit", benefit == 0, state, benefit)
                        check("zero_known", known_change == 0, state, known_change)
                        check("zero_fresh", next_hidden == 0, state, next_hidden)

                    if score_change == 0:
                        check("zero_hidden", hidden_change == 0, state, hidden_change)

                    #====================第二张外围====================
                    if width < 3:
                        check("outer_benefit", benefit <= 0, state, benefit)
                        check("outer_hidden", hidden_change <= 0, state, hidden_change)
                        check("outer_next", next_hidden <= 0, state, next_hidden)
                        check("outer_known", known_change <= 0, state, known_change)

                    if width <= 1:
                        check("far_hidden", hidden_change <= 0, state, hidden_change)
                        check("far_known", known_change <= 0, state, known_change)

                    if benefit > 0:
                        check("benefit_width", width >= 3, state, benefit)

                    if second_difference > 0:
                        counts["miss"] += 1
                        row["miss"] += 1

                    #====================差分序列====================
                    diagonal[size, own, opponent][hidden] = hidden_change
                    horizontal[hidden, own, opponent][singles] = hidden_change
                    score_lines[singles, hidden, distance][own] = hidden_change
                    second_lines[hidden, own, opponent][singles] = second_difference

                    if singles < 2:
                        continue

                    #====================第一张====================
                    actions = action_values(*state)
                    direct = 2*hidden*hidden_change-singles*score_change

                    correction = 2*hidden*min(Fraction(0), second_difference)/remaining
                    first_difference = direct+correction

                    exact = unknown*(actions["PASS"]-actions["U"])

                    check("first_identity", first_difference == exact, state, first_difference-exact)
                    check("first_zero", (score_change == 0) == (direct == 0), state, direct)
                    check("final_zero", (score_change == 0) == (first_difference == 0), state, first_difference)

                    if hidden_change <= 0:
                        check("hidden_pass", first_difference <= 0, state, first_difference)

                    if direct > 0:
                        counts["direct"] += 1
                        row["direct"] += 1

                        check("direct_width", width >= 2, state, direct)
                        check("direct_singles", singles <= hidden, state, direct)

                    if first_difference > 0:
                        counts["pass"] += 1
                        row["pass"] += 1

                    #外围区域能否仅使用成功收益抵消第一张优势
                    if width < 3:
                        upper = direct-2*hidden*next_score/remaining
                        check("outer_upper", upper <= 0, state, upper)

        totals.update(counts)

        print(
            f"n={size}",
            f"states={counts['states']}",
            f"positive={counts['hidden_positive']}",
            f"negative={counts['hidden_negative']}",
            f"score={counts['score_positive']}",
            f"benefit={counts['benefit_positive']}",
            f"miss={counts['miss']}",
            f"direct={counts['direct']}",
            f"pass={counts['pass']}"
        )

    #====================输出统计====================
    print()
    print(dict(totals))
    print(dict(errors))

    print()
    print("width states H+ H- R+ J+ J- benefit miss direct pass")

    for width, row in sorted(widths.items()):
        if width < -3:
            continue

        print(
            width,
            row["states"],
            row["hidden_positive"],
            row["hidden_negative"],
            row["score_positive"],
            row["known_positive"],
            row["known_negative"],
            row["benefit_positive"],
            row["miss"],
            row["direct"],
            row["pass"]
        )

    show_patterns("fixed_size", diagonal)
    show_patterns("fixed_hidden", horizontal)
    show_patterns("fixed_difference", score_lines)
    show_patterns("second_fixed_hidden", second_lines)

    print()
    print("condition state difference")

    for name, (state, number) in examples.items():
        print(name, state, number)


if __name__ == "__main__":
    scan(22)