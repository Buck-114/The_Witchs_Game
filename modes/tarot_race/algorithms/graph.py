#====================Race随机状态图====================
#复用Classic的图编码、分量标准化及切分规则。
#玩家选牌后根据合法展示结果计算随机后继分布。
#第一张动作进入半回合状态，第二张动作完成回合结算。
#启示产生的额外随机结果直接合并至第二张动作的后继分布。

from collections import Counter, defaultdict
from fractions import Fraction
from typing import NamedTuple

from ...classic.algorithms.graph import (
    build_layout,
    canonical_chain,
    resolve_components,
    split_component
)

from ..config import (
    FATIGUE_INITIAL,
    FATIGUE_INTERVAL,
    FATIGUE_DURATION,
    SWAP_RATE
)


#====================标准决策状态====================
#components记录标准状态图。
#scores记录双方累计得分。
#current记录当前行动玩家。
#explored只在半回合状态下记录首张探索行为。

#========== 标准决策状态 ==========
class RaceKey(NamedTuple):
    components: tuple
    scores: tuple
    current: int
    goal: int
    cycle: int = 0
    fatigue: int = 0
    rest: int = 0
    explored: bool = False
    initial_limit: int = FATIGUE_INITIAL

    # 判断是否达到目标分数或牌桌耗尽
    @property
    def finished(self):
        return (
            not self.components
            or max(self.scores) >= self.goal
        )


#====================实际牌桌映射====================
#使用玩家独立维护的牌桌及当前对局信息生成标准状态。
#实际位置按照等价玩家动作分组。
#同组中的任意位置在完整记忆模型下具有相同的后继概率分布。

#将玩家自己的牌桌映射到决策状态和实际位置组
def race_layout(state, view):
    if view.destiny:
        raise ValueError("当前精确决策图仅支持无命运牌对局")

    if len(view.opened) > 1:
        raise ValueError("请先结算当前回合")

    first = view.opened[0][0] if view.opened else None

    (_, components), moves = build_layout(state, first)

    key = RaceKey(
        components,
        view.scores,
        view.current,
        view.goal,
        view.cycle,
        view.fatigue,
        view.rest,
        view.first_explored,
        view.initial_limit
    )

    positions = defaultdict(list)

    if not key.finished:
        for position, (action, reply) in moves.items():
            positions[action].append(position)

    return key, dict(positions)


#====================随机翻牌权重====================
#根据实际位置数量生成各分量的展示结果权重。
#同一动作内部归一化后得到玩家选牌的后继概率。
#对所有U及P位置统一归一化后得到启示的后继概率。

#枚举分量切分结果及对应的实际位置权重
def weighted_cuts(components, marker):
    for (kind, length), count in Counter(components).items():
        remaining = list(components)
        remaining.remove((kind, length))

        for action, reply, fragments in split_component(
            kind,
            length,
            marker
        ):
            #未知端点
            if action[0] == "U":
                weight = kind.count("U")

            #环上的全部位置均属于同一个标准动作
            elif action[0] == "O":
                weight = 2*length

            #关联边展示方向
            elif action[0] == "P":
                #对称链具有镜像边
                #中央边的两个展示方向已经合并
                weight = 2 if kind[0] == kind[1] else 1

            #确定端点
            else:
                weight = kind.count("D")

            yield (
                action,
                remaining+fragments,
                count*weight
            )


#将累计权重转换为精确概率分布
def normalize(weights):
    total = sum(weights.values())

    return {
        result: Fraction(weight, total)
        for result, weight in weights.items()
    }


#====================启示状态转移====================
#启示从全部未知位置及关联位置中等概率选择一个位置。
#启示使用D端点执行切分，不建立新的C端点或T端点。
#不存在合法启示位置时，状态保持不变。

#计算一次启示产生的全部后继分量及概率
def revelation_outcomes(components):
    weights = Counter()

    for action, parts, weight in weighted_cuts(components, "D"):
        if action[0] == "D":
            continue

        child = resolve_components(parts, False)
        weights[child] += weight

    if not weights:
        return {
            components: Fraction(1)
        }

    return normalize(weights)


#====================第二张牌分量结算====================
#CT1表示当前回合的两张牌具有相同牌值。
#亢奋阶段配对失败时建立新的关联边。
#疲倦阶段配对失败时两个位置均保持确定状态。

#根据配对结果及魔女状态结算当前图分量
def settle_components(parts, tired):
    #成功配对
    if ("CT", 1) in parts:
        parts.remove(("CT", 1))

        return resolve_components(parts, False), True

    #亢奋期间连接当前两个翻牌端点
    if not tired:
        return resolve_components(parts, True), False

    #疲倦期间分别确定两个翻牌端点
    determined = []

    for kind, length in parts:
        if "C" in kind or "T" in kind:
            ends = kind.replace("C", "D").replace("T", "D")

            kind, length = canonical_chain(
                *ends,
                length
            )

        determined.append((kind, length))

    return resolve_components(determined, False), False


#====================完整回合结算====================
#通过当前周期推导疲倦上限及启示节点。
#先处理配对和疲倦状态，再计算启示及下一位行动者。
#结算顺序与RaceGame保持一致。

#计算第二张展示后的全部回合结算结果
def settle_outcomes(key, parts, explored):
    cycle = key.cycle
    fatigue = key.fatigue
    rest = key.rest

    limit = max(
        0,
        key.initial_limit-cycle//FATIGUE_INTERVAL
    )

    exhausted = limit == 0
    tired = exhausted or rest > 0

    components, matched = settle_components(parts, tired)

    scores = list(key.scores)
    trigger = exhausted

    #====================配对成功====================

    if matched:
        scores[key.current] += 1

        if not exhausted:
            cycle += 1
            fatigue = 0
            rest = 0

    #====================临时疲倦====================

    elif rest:
        rest -= 1

        if not rest:
            cycle += 1
            fatigue = 0

    #====================亢奋阶段====================
    #只有未探索未知位置的失败回合才会积攒疲倦值。

    elif not exhausted and not explored:
        fatigue += 1

        trigger = fatigue == (limit+1)//2

        if fatigue == limit:
            rest = FATIGUE_DURATION

    #====================生成结算状态====================

    child = RaceKey(
        components,
        tuple(scores),
        key.current,
        key.goal,
        cycle,
        fatigue,
        rest,
        initial_limit = key.initial_limit
    )

    #终局不继续发动启示，也不切换行动方
    if child.finished:
        return {
            child: Fraction(1)
        }

    #切换行动方
    child = child._replace(
        current = 1-key.current
    )

    #未触发启示时只有一个结算结果
    if not trigger:
        return {
            child: Fraction(1)
        }

    #====================启示结算====================

    return {
        child._replace(components = result): probability
        for result, probability
        in revelation_outcomes(components).items()
    }


#====================玩家动作状态转移====================
#第一张牌使用C端点，第二张牌使用T端点。
#同一个玩家动作可能对应多个随机展示结果。
#相同后继状态的概率需要合并。

#返回全部合法玩家动作及对应的精确后继概率分布
def action_branches(key):
    if SWAP_RATE != 0.5:
        raise ValueError("当前图模型要求秘密交换概率为0.5")

    if key.finished:
        return {}

    second = key.components[0][0].startswith("C")
    marker = "T" if second else "C"

    branches = defaultdict(Counter)

    for action, parts, weight in weighted_cuts(
        key.components,
        marker
    ):
        explored = key.explored or action[0] == "U"

        #====================第一张牌====================

        if not second:
            components = resolve_components(parts, False)

            child = key._replace(
                components = components,
                explored = explored
            )

            branches[action][child] += weight

        #====================第二张牌====================

        else:
            outcomes = settle_outcomes(
                key,
                parts,
                explored
            )

            for child, probability in outcomes.items():
                branches[action][child] += weight*probability

    #====================概率归一化====================

    return {
        action: normalize(weights)
        for action, weights in branches.items()
    }