#====================Classic难度配置====================
#玩家根据游戏目标使用不同的难度配置。
#魔女在两种游戏目标下共用一套难度参数。
#界面难度从0开始，配置表难度从1开始。


#====================玩家难度====================
#记忆参数依次为P槽数量、D槽数量、短期记忆期限、遗忘概率。
#classic表示完全记忆Case贪心。
#graph表示完全记忆图贪心。

PLAYER_DIFFICULTY = {
    "single": {
        1: (2, 0, 0, 0),
        2: (2, 0, 1, .5),
        3: (2, 0, 1, 0),
        4: (4, 0, 0, 0),
        5: "classic"
    },
    "full": {
        1: (2, 0, 0, 0),
        2: (2, 1, 1, 0),
        3: (4, 1, 1, 0),
        4: "classic",
        5: "graph"
    }
}


#====================魔女难度====================
#plain表示普通魔女，参数为回合结束后的交换概率。
#greedy表示贪心魔女，参数为随机选择展示来源的概率。

WITCH_DIFFICULTY = {
    1: ("plain", 0),
    2: ("plain", .5),
    3: ("greedy", .5),
    4: ("greedy", .2),
    5: ("greedy", 0)
}


#====================难度查询====================

#根据游戏目标及界面难度返回双方策略参数
def difficulty(mode, level):
    if mode not in PLAYER_DIFFICULTY:
        raise ValueError("非法游戏目标")
    if level not in range(5):
        raise ValueError("难度超出范围")

    return (
        PLAYER_DIFFICULTY[mode][level+1],
        WITCH_DIFFICULTY[level+1]
    )