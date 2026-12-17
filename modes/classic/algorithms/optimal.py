#====================完整候选参考算法====================
#枚举玩家动作及魔女响应，通过回合开始解析价值计算动作代价。
#玩家选择最小代价，魔女选择最大代价。
#该文件保留用于算法研究及正确性验证，正式对局不调用。

from functools import lru_cache

from .graph import action_branches
from .value import turn_value


#====================玩家第二张====================
#第二张牌展示后进入下一回合。
#因此可以直接使用后继状态的回合开始价值。

#计算每个第二张动作遭遇最坏响应时的剩余代价
def second_action_costs(graph_key):
    return {
        action: max(
            turn_value(child[1])
            for reply, child in replies
        )
        for action, replies in action_branches(graph_key)
    }


#选择最坏响应下代价最小的第二张动作
def choose_second_action(graph_key):
    costs = second_action_costs(graph_key)

    return min(costs, key = costs.get)


#====================半回合价值====================

#计算包含当前回合在内的最优剩余回合数
@lru_cache(50000)
def half_turn_value(graph_key):
    return 1+min(second_action_costs(graph_key).values())


#====================魔女第二张====================

#选择使下一回合价值最大的展示响应
def second_reply(graph_key, action):
    replies = dict(action_branches(graph_key))[action]

    reply, child = max(
        replies,
        key = lambda item: turn_value(item[1][1])
    )

    return reply


#====================魔女第一张====================

#选择使半回合价值最大的展示响应
def first_reply(graph_key, action):
    replies = dict(action_branches(graph_key))[action]

    reply, child = max(
        replies,
        key = lambda item: half_turn_value(item[1])
    )

    return reply


#====================玩家第一张====================
#第一张牌展示后进入半回合状态。
#通过第二张动作的完整候选决策计算后继代价。

#计算每个第一张动作遭遇最坏响应时的剩余代价
def first_action_costs(graph_key):
    return {
        action: max(
            half_turn_value(child)
            for reply, child in replies
        )
        for action, replies in action_branches(graph_key)
    }


#选择最坏响应下代价最小的第一张动作
def choose_first_action(graph_key):
    costs = first_action_costs(graph_key)

    return min(costs, key = costs.get)