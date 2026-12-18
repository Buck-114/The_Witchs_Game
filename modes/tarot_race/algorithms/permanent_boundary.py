#====================永久疲倦确定胜负====================
#仅适用于无命运牌且剩余对数不少于双方剩余目标之和的局面
#返回1表示必胜, 0表示必败, None表示需要继续判断


#根据现成配对数量、未知对数量及双方剩余目标判断确定胜负
def boundary_value(pairs, singles, hidden, own, opponent):
    if own <= 0:
        return 1
    if opponent <= 0:
        return 0

    if not hidden or singles+2*hidden <= 2:
        return int(own <= opponent)

    deficit = hidden-pairs

    #领先或持平时优先判断能否连续得分至结束
    if own <= opponent:
        if pairs >= 2*own-1:
            return 1

        boundary = 3*(opponent-own)
        if pairs == 1 and singles == 0:
            boundary += 1

        if deficit <= boundary:
            return 1

        return None

    #落后时判断对方能否保证连续得分
    if pairs >= 2*opponent:
        return 0

    boundary = 3*(own-opponent-1)
    if pairs == 0:
        boundary += 1
        if singles == 0:
            boundary += 1

    if deficit <= boundary:
        return 0

    return None