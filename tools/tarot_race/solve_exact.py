#====================Race精确求解====================
#所有价值均从当前行动方观察, 胜、平、负分别记为1、1/2、0。
from fractions import Fraction

from modes.tarot_race.algorithms.graph import RaceKey, action_branches
from modes.tarot_race.config import FATIGUE_INITIAL, FATIGUE_INTERVAL


EXHAUSTED = FATIGUE_INITIAL*FATIGUE_INTERVAL


#====================边界价值====================
#比较双方最终得分
def payoff(own, opponent):
    if own == opponent:
        return Fraction(1, 2)

    return Fraction(int(own > opponent))


#永久疲倦且全部确定时, 双方交替取分
def boundary(key):
    own = key.scores[key.current]
    opponent = key.scores[1-key.current]

    if key.finished:
        return payoff(own, opponent)

    if key.cycle < key.initial_limit*FATIGUE_INTERVAL:
        return None

    if not all(part in (("DD", 1), ("CD", 1)) for part in key.components):
        return None

    remaining = len(key.components)

    for turn in range(remaining):
        if turn%2 == 0:
            own += 1
        else:
            opponent += 1

        if max(own, opponent) >= key.goal:
            break

    return payoff(own, opponent)


#====================动作期望====================
#终局保留最后行动方编号, 只有实际切换行动方时才取补值
def expectation(key, outcomes, values):
    result = Fraction(0)

    for child, probability in outcomes.items():
        value = values[child]

        if child.current != key.current:
            value = 1-value

        result += probability*value

    return result


#从标准初始局面开始求解
def solve(size, goal = None):
    if goal is None:
        goal = max(1, size//2)

    if not 1 <= goal <= size:
        raise ValueError("非法目标分数")

    initial = RaceKey((("UU", 1),)*size, (0, 0), 0, goal)

    return solve_from(initial)


#从指定局面展开完整决策图
def solve_from(initial):
    states = [initial]
    seen = {initial}
    values = {}
    actions = {}

    #遍历全部可达状态, 初始化终局和解析边界价值
    for key in states:
        if key.finished:
            values[key] = payoff(key.scores[key.current], key.scores[1-key.current])
            continue

        known = boundary(key)
        if known is not None:
            values[key] = known

        branches = action_branches(key)
        if not branches:
            raise ValueError(f"非终局没有合法动作 {key!r}")

        for outcomes in branches.values():
            for child in outcomes:
                if child not in seen:
                    seen.add(child)
                    states.append(child)

    #先求所有后继, 再计算当前状态
    for start in states:
        if start in values:
            continue

        stack = [(start, action_branches(start))]
        pending = {start}

        while stack:
            key, branches = stack[-1]

            missing = next((
                child for outcomes in branches.values()
                for child in outcomes if child not in values
            ), None)

            if missing is not None:
                if missing in pending:
                    raise ValueError(f"发现未处理的循环 {missing}")

                pending.add(missing)
                stack.append((missing, action_branches(missing)))
                continue

            actions[key] = {
                action: expectation(key, outcomes, values)
                for action, outcomes in branches.items()
            }

            values[key] = max(actions[key].values())

            stack.pop()
            pending.remove(key)

    #补齐全确定残局的动作价值, 检查解析结果
    for key in states:
        if key.finished or key in actions:
            continue

        actions[key] = {
            action: expectation(key, outcomes, values)
            for action, outcomes in action_branches(key).items()
        }

        assert values[key] == max(actions[key].values())

    return initial, values, actions


#====================确定配对检查====================
#直接配对必须连续选中DD1及其对应的CD1
def pair_value(key, actions):
    outcomes = action_branches(key)[("D", "DD", 1)]
    half = next(iter(outcomes))

    return actions[half][("D", "CD", 1)]


#统计各阶段直接配对造成价值损失的状态数量
def check_pairs(values, actions):
    counts = {
        stage: [0, 0]
        for stage in ("亢奋", "临时疲倦", "永久疲倦")
    }

    for key in actions:
        if key.components[0][0].startswith("C"):
            continue

        if ("DD", 1) not in key.components:
            continue

        if key.cycle >= key.initial_limit*FATIGUE_INTERVAL:
            stage = "永久疲倦"
        else:
            stage = "临时疲倦" if key.rest else "亢奋"

        direct = pair_value(key, actions)

        counts[stage][0] += 1
        counts[stage][1] += int(direct < values[key])

    return counts


#====================运行入口====================
if __name__ == "__main__":
    for size, goal in ((1, 1), (2, 2), (3, 2), (4, 2), (4, 3), (5, 3)):
        initial, values, actions = solve(size, goal)

        print(size, goal, len(values), values[initial], flush = True)
        print(check_pairs(values, actions), flush = True)