#====================玩家难度====================

#记忆参数为P_slots,D_slots,limit,prob
#classic表示完全记忆Case贪心
#graph表示完全记忆图贪心

PLAYER_DIFFICULTY = {
    "single":{
        1:(2,0,0,0),
        2:(2,0,1,.5),
        3:(2,0,1,0),
        4:(4,0,0,0),
        5:"classic"
    },

    "full":{
        1:(2,0,0,0),
        2:(2,1,1,0),
        3:(4,1,1,0),
        4:"classic",
        5:"graph"
    }
}


#====================魔女难度====================

#plain参数为回合末交换概率
#greedy参数为随机展示概率

WITCH_DIFFICULTY = {
    1:("plain",0),
    2:("plain",.5),
    3:("greedy",.5),
    4:("greedy",.2),
    5:("greedy",0)
}


#====================难度查询====================

#UI难度编号从0开始
def difficulty(mode,level):
    if mode not in PLAYER_DIFFICULTY:
        raise ValueError("非法游戏目标")

    if level not in range(5):
        raise ValueError("难度超出范围")

    return (
        PLAYER_DIFFICULTY[mode][level+1],
        WITCH_DIFFICULTY[level+1]
    )