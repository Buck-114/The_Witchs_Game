from functools import lru_cache

from .graph import features

#====================分量操作====================

#标准化链方向
def chain(a,b,n):
    if "CTUD".index(a)>"CTUD".index(b):
        a,b = b,a

    return a+b,n

#连接两个端点
def join(parts,a,b):
    #寻找第一个端点
    i = next(
        i for i,(k,n) in enumerate(parts)
        if a in k
    )

    k,n = parts.pop(i)
    other = k.replace(a,"",1)

    #两个端点属于同一分量
    if other==b:
        #自动补全或形成普通环
        if a=="U" or n>1:
            parts.append(("O",n))

        #CT1直接消除
        return

    #寻找第二个端点
    j = next(
        j for j,(h,m) in enumerate(parts)
        if b in h
    )

    h,m = parts.pop(j)

    #合并两条链
    parts.append(
        chain(
            other,
            h.replace(b,"",1),
            n+m
        )
    )

#完成本次翻牌后的状态更新
def finish(parts,second):
    #第二张翻开后连接CT
    if second:
        join(parts,"C","T")

    #自动补全
    count = sum(
        k.count("U")
        for k,n in parts
    )

    if count==2:
        join(parts,"U","U")

    elif count==1:
        i = next(
            i for i,(k,n) in enumerate(parts)
            if "U" in k
        )

        k,n = parts[i]

        parts[i] = chain(
            k.replace("U",""),
            "D",
            n
        )

    return tuple(sorted(parts))

#====================动作与展示====================

#枚举单个分量的全部简并动作
def cuts(k,n,x):
    #环
    if k=="O":
        yield ("O",n),"*",[
            chain(x,"D",n)
        ]
        return

    a,b = k

    #未知端点
    if "U" in k:
        yield ("U",),(k,n),[
            chain(
                x,
                k.replace("U","",1),
                n
            )
        ]

    #确定端点
    if "D" in k:
        yield ("D",k,n),"*",[
            chain(
                x,
                k.replace("D","",1),
                n
            )
        ]

    #P边
    for i in range(1,(n//2+1) if a==b else n):
        action = ("P",k,n,i)

        #展示左侧
        yield action,"L",[
            chain(a,x,i),
            chain("D",b,n-i)
        ]

        #展示右侧
        if a!=b or i*2!=n:
            yield action,"R",[
                chain(a,"D",i),
                chain(x,b,n-i)
            ]

#====================完整状态转移====================

#返回玩家动作、魔女响应及后继状态
@lru_cache(20000)
def branches(key):
    size,parts = key

    #判断上下半回合
    second = any(
        "C" in k
        for k,n in parts
    )

    x = "T" if second else "C"

    result = {}

    for i,(k,n) in enumerate(parts):
        #相同分量简并
        if i and parts[i-1]==parts[i]:
            continue

        #移除当前操作分量
        rest = list(parts[:i]+parts[i+1:])

        #枚举动作及响应
        for action,reply,added in cuts(k,n,x):
            child = size,finish(
                rest+added,
                second
            )

            result.setdefault(
                action,[]
            ).append((reply,child))

    return tuple(
        (action,tuple(replies))
        for action,replies in result.items()
    )

#====================四层搜索====================

class GraphSearch:
    def __init__(self,weights):
        self.weights = tuple(weights)

        #半回合估值缓存
        self.second = lru_cache(50000)(
            self._second
        )

    #叶节点评估
    def leaf(self,key):
        if not key[1]:
            return 0.0

        return sum(
            x*w for x,w in zip(
                features(key),
                self.weights,
                strict=True
            )
        )

    #第二张选择的最优估值
    def _second(self,key):
        return min(
            self.scores(key).values()
        )

    #所有玩家动作的最坏估值
    def scores(self,key):
        #根据当前阶段选择后续评估方法
        second = any(
            "C" in k
            for k,n in key[1]
        )

        f = self.leaf if second else self.second

        return {
            action:max(
                f(child)
                for reply,child in replies
            )
            for action,replies in branches(key)
        }