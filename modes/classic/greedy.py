from .graph import branches
from .value import value

#====================玩家上半回合====================

#选择第一张牌
def player_first(parts):
    if not parts or any("C" in k for k,n in parts):
        raise ValueError(
            f"非法上半回合状态 {parts}"
        )

    for k,n in parts:
        #双确定端点
        if k=="DD":
            #直接消除
            if n==1:
                return ("D",k,n)

            #长度为2或奇数链
            if n==2 or n%2:
                return ("P",k,n,1)

            #偶数长链
            return ("P",k,n,2)

        #自环及偶数环
        if k=="O" and (n==1 or n%2==0):
            return ("O",n)

        #单确定端点长链
        if k=="UD" and n>=3:
            if n%2:
                return ("P",k,n,1)

            return ("P",k,n,2)

        #双未知端点链
        if k=="UU" and n>=2:
            return ("P",k,n,1)

    #探索未知位置
    if any("U" in k for k,n in parts):
        return ("U",)

    #剩余奇数环
    return parts[0]

#====================玩家下半回合====================

#判断是否保留第二张候选
def second_candidate(action):
    t = action[0]

    #探索未知位置
    if t=="U":
        return True

    #奇数环
    if t=="O":
        n = action[1]

        return n>=3 and n%2==1

    #确定端点
    if t=="D":
        return action[1]=="CD"

    #关联边
    _,k,n,i = action

    #只保留第一条边
    if i!=1:
        return False

    #当前关联链及双未知链
    if k in ("CU","CD","UU"):
        return True

    #单确定端点奇数长链
    if k=="UD":
        return n>=3 and n%2==1

    return False

#选择第二张牌
def player_second(key):
    parts = key[1]

    if not any("C" in k for k,n in parts):
        raise ValueError(
            f"非法下半回合状态 {parts}"
        )

    #直接消除
    if ("CD",1) in parts:
        return ("D","CD",1)

    #简并候选的最坏价值
    scores = {
        action:max(
            value(child[1])
            for reply,child in replies
        )
        for action,replies in branches(key)
        if second_candidate(action)
    }

    if not scores:
        raise RuntimeError(
            f"不存在合法下半回合动作 {key}"
        )

    return min(scores,key=scores.get)