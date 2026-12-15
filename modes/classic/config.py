#====================玩家难度====================

#参数顺序为P_slots,D_slots,limit,prob
#classic表示经典完全记忆
#strong表示强Bot完全记忆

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
        5:"strong"
    }
}

#====================魔女难度====================

#plain参数表示交换概率
#search参数表示决策失误概率

WITCH_DIFFICULTY = {
    1:("plain",0),
    2:("plain",.5),
    3:("search",.5),
    4:("search",.2),
    5:("search",0)
}