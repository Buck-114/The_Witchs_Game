from collections import defaultdict
from functools import lru_cache


#====================状态图====================

def graph(s,first=None):
    return layout(s,first)[0]


#构建标准状态图及实际位置映射
def layout(s,first=None):
    if first is not None and s.par[first]!=first:
        raise ValueError("首张牌必须已经翻开")

    groups = defaultdict(list)

    active = s.active_positions()
    unknown = iter(s.unused)

    ends = {}

    #====================同值关系====================

    for i in active:
        j = s.par[i]

        x = (
            next(unknown)
            if j==0 and not s.real
            else s.val[i]
        )

        groups[x].append(i)

        if j in (0,i):
            ends[i] = (
                "C" if i==first
                else "U" if j==0
                else "D"
            )

    mate = {}

    for a,b in groups.values():
        mate[a],mate[b] = b,a

    #====================遍历分量====================

    seen = set()
    parts = []
    moves = {}

    for start in (*ends,*active):
        if start in seen:
            continue

        i = start
        edges = []

        while True:
            j = mate[i]

            seen.update((i,j))

            if j in ends:
                break

            i = s.par[j]

            edges.append((j,i))

            if i==start:
                break

        #====================环====================

        if start not in ends:
            ring = ("O",len(edges))

            parts.append(ring)

            for a,b in edges:
                moves[a] = moves[b] = (ring,"*")

            continue

        #====================链====================

        n = len(edges)+1
        h = chain(ends[start],ends[j],n)[0]

        parts.append((h,n))

        #统一方向
        if ends[start]!=h[0]:
            edges = [
                (b,a)
                for a,b in reversed(edges)
            ]

        #端点映射
        for pos in (start,j):
            if ends[pos]=="U":
                moves[pos] = (
                    ("U",),
                    (h,n)
                )

            elif ends[pos]=="D":
                moves[pos] = (
                    ("D",h,n),
                    "*"
                )

        #关联边映射
        same = h[0]==h[1]

        for t,(a,b) in enumerate(edges,1):
            #镜像简并
            if same and 2*t>n:
                t,a,b = n-t,b,a

            action = ("P",h,n,t)

            moves[a] = (action,"L")

            moves[b] = (
                action,
                "L" if same and 2*t==n else "R"
            )

    return (s.size,tuple(sorted(parts))),moves


#====================分量操作====================

#标准化链方向
def chain(a,b,n):
    if "CTUD".index(a)>"CTUD".index(b):
        a,b = b,a

    return a+b,n


#连接两个端点
def join(parts,a,b):
    i = next(
        i for i,(k,n) in enumerate(parts)
        if a in k
    )

    k,n = parts.pop(i)

    other = k.replace(a,"",1)

    #同一分量闭合
    if other==b:
        if a=="U" or n>1:
            parts.append(("O",n))

        #CT1直接消除
        return

    #连接其他分量
    j = next(
        j for j,(h,m) in enumerate(parts)
        if b in h
    )

    h,m = parts.pop(j)

    parts.append(
        chain(
            other,
            h.replace(b,"",1),
            n+m
        )
    )


#====================翻牌结算====================

def finish(parts,second):
    if second:
        join(parts,"C","T")

    count = sum(
        k.count("U")
        for k,n in parts
    )

    #剩余两个未知端点
    if count==2:
        join(parts,"U","U")

    #剩余一个未知端点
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


#====================动作及响应====================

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

    #关联边
    end = n//2+1 if a==b else n

    for i in range(1,end):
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


#====================纯图状态转移====================

@lru_cache(20000)
def branches(key):
    size,parts = key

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

        rest = list(parts[:i]+parts[i+1:])

        for action,reply,added in cuts(k,n,x):
            child = (
                size,
                finish(rest+added,second)
            )

            result.setdefault(
                action,[]
            ).append((reply,child))

    return tuple(
        (action,tuple(replies))
        for action,replies in result.items()
    )