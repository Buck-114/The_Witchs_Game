from functools import lru_cache

from .graph import branches
from .value import value

#====================玩家下半回合====================

#玩家各个第二张动作的最坏结果
def second_scores(key):
    return {
        action:max(
            value(child[1])
            for reply,child in replies
        )
        for action,replies in branches(key)
    }

#最优第二张动作
def player_second(key):
    scores = second_scores(key)

    return min(
        scores,
        key=scores.get
    )

#半回合剩余价值，包含当前回合
@lru_cache(50000)
def second_value(key):
    return 1+min(
        second_scores(key).values()
    )

#====================魔女下半回合====================

#第二张牌的最优展示
def witch_second(key,action):
    replies = dict(branches(key))[action]

    reply,child = max(
        replies,
        key=lambda item:value(item[1][1])
    )

    return reply

#====================魔女上半回合====================

#第一张牌的最优展示
def witch_first(key,action):
    replies = dict(branches(key))[action]

    reply,child = max(
        replies,
        key=lambda item:second_value(item[1])
    )

    return reply

#====================玩家上半回合====================

#玩家各个第一张动作的最坏结果
def first_scores(key):
    return {
        action:max(
            second_value(child)
            for reply,child in replies
        )
        for action,replies in branches(key)
    }

#最优第一张动作
def player_first(key):
    scores = first_scores(key)

    return min(
        scores,
        key=scores.get
    )