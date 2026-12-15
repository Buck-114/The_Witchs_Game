from collections import defaultdict
from functools import lru_cache

#====================状态图====================

#构建标准状态图
def graph(s,first=None):
    if first is not None and s.par[first]!=first:
        raise ValueError("首张牌必须已经翻开")

    groups = defaultdict(list)
    active = s.active_positions()
    unknown = iter(s.unused)
    ends = {}

    #建立同值位置关系
    for i in active:
        j = s.par[i]

        x = next(unknown) if j==0 else s.val[i]
        groups[x].append(i)

        if j==0 or j==i:
            ends[i] = "C" if i==first else "U" if j==0 else "D"

    #建立同值连接
    mate = {}

    for a,b in groups.values():
        mate[a],mate[b] = b,a

    seen = set()
    parts = []

    #优先遍历链，其次遍历环
    for start in (*ends,*active):
        if start in seen:
            continue

        i = start
        n = 0

        while True:
            j = mate[i]

            seen.update((i,j))
            n += 1

            #到达链的另一端
            if j in ends:
                a,b = ends[start],ends[j]

                #统一方向
                if (a=="D" and b=="U") or b=="C":
                    a,b = b,a

                parts.append((a+b,n))
                break

            #沿P边继续
            i = s.par[j]

            #回到起点
            if i==start:
                parts.append(("O",n))
                break

    return s.size,tuple(sorted(parts))

#====================分量评估====================

#计算单个分量的特征贡献
@lru_cache(None)
def component(kind,n):
    #环
    if kind=="O":
        return (
            0,
            2*n,
            0,
            0,
            n if n<=2 else 0,
            0,
            0,
            n,
            0,
            2*n
        )

    #链
    kind = kind.replace("C","D")
    d = kind.count("D")

    return (
        d,
        2*n-2,
        2-d,
        int(n==1 and d==2),
        0,
        int(n==2 and d==2),
        d if n>=3 else 0,
        max(0,n-3),
        min(d,n-1),
        2*max(0,n-2)
    )

#计算完整特征向量
@lru_cache(50000)
def features(key):
    size,parts = key

    #常数项及R数量
    v = [1,2*size]+[0]*10

    for kind,n in parts:
        v[1] -= 2*n

        for i,x in enumerate(component(kind,n),2):
            v[i] += x

    return tuple(v)

#====================候选简并====================

#玩家候选
def moves(s,first=None):
    #所有U等价
    u = s.status_positions("U")

    if u:
        yield u[0]

    #所有D
    for i in s.status_positions("D"):
        if i!=first:
            yield i

    #每组P保留一个位置
    for i,j in s.pairs():
        yield i

#魔女候选
def replies(s,i):
    #未知牌
    if s.par[i]==0:
        return tuple(dict.fromkeys(s.unused))

    #确定牌或关联牌
    return tuple(dict.fromkeys(
        s.val[j] for j in s.equiv_positions(i)
    ))

#====================状态图搜索====================

class Search:
    def __init__(self,weights):
        self.weights = tuple(weights)
        self.cache = {}

    #下半回合MinMax
    def second(self,s,a):
        key = graph(s,a)

        if key not in self.cache:
            self.cache[key] = min(
                max(
                    self.leaf(s,a,b,y)
                    for y in replies(s,b)
                )
                for b in moves(s,a)
            )

        return self.cache[key]

    #叶节点评估
    def leaf(self,s,a,b,y):
        t = s.copy()

        t.update_second(a,b,y)

        if t.val[a]==y:
            t.remove(a,b)

        key = graph(t)

        #全部消除
        if not key[1]:
            return 0.0

        return sum(
            x*w for x,w in zip(
                features(key),
                self.weights,
                strict=True
            )
        )

    #固定第一张后魔女各展示值的评估
    def first(self,s,a):
        values = {}

        for x in replies(s,a):
            t = s.copy()
            t.update_first(a,x)

            values[x] = self.second(t,a)

        return values

    #完整四层MinMax
    def solve(self,s):
        return {
            a:max(self.first(s,a).values())
            for a in moves(s)
        }