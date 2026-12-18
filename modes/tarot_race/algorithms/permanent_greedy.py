#====================永久疲倦纯U贪心====================
#适用于无命运牌的永久疲倦纯U局面.
#pairs表示已知配对数量.
#singles表示已知单牌数量.
#hidden表示全新牌对数量.
#own和opponent分别表示双方剩余目标分数.


#====================第一张决策====================
#存在已知配对时直接完成配对.
#没有已知配对时, Three Gap存在两个主动失配特例.
#其余已解决局面直接探索未知牌.


#选择回合开始时的最优动作
def first_action(pairs, singles, hidden, own, opponent):
    deficit = hidden-pairs

    if deficit > 3:
        raise ValueError("尚未解决该 deficit 的最优决策")

    if pairs:
        return "MATCH"

    if deficit == 3:
        if own == opponent and singles == own and 2 <= own <= 3:
            return "PASS"

    return "U"


#====================Three Gap 第二张决策====================
#仅在双方持平且存在已知异牌时需要比较主动失配和继续探索.
#利用平方数列求和得到的三次多项式直接判断动作价值差.


#判断无已知配对的Three Gap局面是否应主动失配
def should_miss(singles, own, opponent):
    if singles == 0 or own != opponent:
        return False

    size = singles+3
    extra = size-2*own

    return size**3+3*size**2-22*size+24 > 4*extra*(extra-1)*(extra+1)


#====================第二张决策====================
#第一张命中已知单牌时立即完成配对.
#One Gap和Two Gap命中全新牌时继续探索.
#Three Gap命中全新牌时使用整数判据.
#这里只处理采用最优第一张策略后实际到达的探索半回合.


#选择第一张探索未知牌后的最优第二张动作
def second_action(pairs, singles, hidden, own, opponent, known):
    deficit = hidden-pairs

    if deficit > 3:
        raise ValueError("尚未解决该 deficit 的最优决策")

    if pairs:
        raise ValueError("最优第一张策略应当优先完成已知配对")

    if known:
        return "MATCH"

    if deficit == 3 and should_miss(singles, own, opponent):
        return "MISS"

    return "EXPLORE"

#====================永久疲倦小目标贪心====================
#仅适用于无命运牌、无现成配对且剩余牌对数不超过22的局面
#所有数量均使用回合开始时的数量
#返回None表示当前目标距离尚未完成解析判定


#判断第一张是否应当确定失配
def small_pass(singles, hidden, own, opponent):
    if singles < 2:
        return False

    #双方均差一分
    if own == opponent == 1:
        return singles == 2 and hidden == 4

    #双方均差两分
    if own == opponent == 2:
        return 2 <= singles < hidden <= 4

    #己方差一分, 对方差两分
    if own == 1 and opponent == 2:
        return singles == 2 and hidden == 7

    return None


#第一张翻出新牌面后, 判断第二张是否应当确定失配
def small_miss(singles, hidden, own, opponent):
    if not singles or hidden <= 2:
        return False

    #双方均差一分
    if own == opponent == 1:
        return singles+1 < 4*(hidden-2)**2

    #双方均差两分
    if own == opponent == 2:
        if hidden == 3:
            return singles <= 8

        return singles+abs(hidden-7) >= 3

    #己方差一分, 对方差两分
    if own == 1 and opponent == 2:
        if hidden < 6:
            return False

        if singles == 1:
            return hidden != 11

        boundary = hidden-4-int(hidden == 6 or hidden >= 12)

        return singles <= boundary

    return None