from .graph import layout


#====================Case贪心====================

CASES = (
    "caseDxDx",
    "casePxyDxDy",
    "casePxyPxy",
    "casePxyDxPy",
    "casePxyDx",
    "casePxyPxPy",
    "casePxyPx"
)


#统计局部牌型
def local_cases(state):
    groups = [
        []
        for _ in range(state.size+1)
    ]

    result = {}

    for i in state.active_positions():
        if state.par[i]>0:
            groups[state.val[i]].append(i)

    #确定牌及平行边
    for group in groups:
        if len(group)!=2:
            continue

        a,b = group

        u,v = state.par[a],state.par[b]

        if a==u and b==v:
            result.setdefault(
                "caseDxDx",[]
            ).append((a,b))

        if a!=u and b!=v and state.val[u]==state.val[v]:
            result.setdefault(
                "casePxyPxy",[]
            ).append((a,b))

    #另一张同值牌的状态
    def other(i):
        group = groups[state.val[i]]

        if len(group)==1:
            return "U"

        a,b = group

        return state.status_at(
            b if a==i else a
        )

    #关联边
    for a,b in state.pairs():
        x,y = other(a),other(b)

        if x==y=="D":
            case = "casePxyDxDy"

        elif {x,y}=={"P","D"}:
            case = "casePxyDxPy"

        elif "D" in (x,y):
            case = "casePxyDx"

        elif x==y=="P":
            case = "casePxyPxPy"

        elif "P" in (x,y):
            case = "casePxyPx"

            if y=="P":
                a,b = b,a

        else:
            continue

        result.setdefault(
            case,[]
        ).append((a,b))

    return result


#====================图贪心第一张====================

def player_first(parts):
    if not parts or any("C" in k for k,n in parts):
        raise ValueError("非法上半回合状态")

    for k,n in parts:
        #双确定链
        if k=="DD":
            if n==1:
                return ("D",k,n)

            if n==2 or n%2:
                return ("P",k,n,1)

            return ("P",k,n,2)

        #自环及偶数环
        if k=="O" and (n==1 or n%2==0):
            return ("O",n)

        #单未知长链
        if k=="UD" and n>=3:
            return ("P",k,n,1 if n%2 else 2)

        #双未知长链
        if k=="UU" and n>=2:
            return ("P",k,n,1)

    #探索未知位置
    if any("U" in k for k,n in parts):
        return ("U",)

    #剩余奇数环
    return parts[0]


#====================第二张候选简并====================

def second_candidate(action):
    t = action[0]

    if t=="U":
        return True

    if t=="O":
        n = action[1]

        return n>=3 and n%2==1

    if t=="D":
        return action[1]=="CD"

    _,k,n,i = action

    if i!=1:
        return False

    if k in ("CU","CD","UU"):
        return True

    if k=="UD":
        return n>=3 and n%2==1

    return False


#====================图贪心第二张====================

def player_second(key):
    (k,n),*rest = key[1]

    if k not in ("CU","CD"):
        raise ValueError("非法下半回合状态")

    own = ("P",k,n,1)

    #CD1及CD偶数链
    if k=="CD":
        if n==1:
            return ("D",k,n)

        if n%2==0:
            return own

    x = 0
    y = 0
    bonus = 0

    ring = None
    even = None
    odd = None
    single = None

    unknown = False

    #统计剩余分量
    for h,m in rest:
        action = ("P",h,m,1)

        #奇数长环
        if h=="O" and m>1 and m%2:
            x -= 1
            ring = ("O",m)

        #双未知链
        if h=="UU":
            unknown = True

            if m==1:
                x += 1

            else:
                bonus += 1
                y += 2-m%2

                if m%2:
                    odd = action
                else:
                    even = action

        #单未知链
        if h=="UD":
            unknown = True
            y += m%2

            if m>1 and m%2:
                bonus += 1
                single = action

    pair = even or odd

    #====================CD奇数长链====================

    if k=="CD":
        if bonus==1 and x>=0 and y>=x+3:
            return pair or single

        if ring or pair:
            return ring or pair

        if not unknown or (single and y>x+3):
            return own

        return ("U",)

    #====================CU偶数链====================

    if n%2==0:
        if x<0:
            if x%2 and y==1:
                return ring

            if x%2==0 and y>=3 and bonus:
                return ring

        return pair or own

    #====================CU奇数链====================

    if bonus:
        return pair or single

    if ring and not (x<0 and x%2==0 and y==1):
        return ring

    return own if n>1 else ("U",)


#====================玩家统一决策====================

#返回策略名称和候选分组
#None表示探索未知位置
def options(s,strategy,first=None):
    #图贪心
    if strategy=="graph":
        key,moves = layout(s,first)

        if first is None:
            action = player_first(key[1])
        else:
            action = player_second(key)

        if action==("U",):
            return "graphU",None

        groups = [
            (i,)
            for i,(a,reply) in moves.items()
            if a==action
        ]

        return "graph"+action[0],groups

    #Case第二张
    if first is not None:
        for i in s.value_positions(s.val[first]):
            if i!=first and s.par[i]>0:
                case = (
                    "caseCxDx"
                    if s.par[i]==i
                    else "caseCxPx"
                )

                return case,[(i,)]

        return "caseCxN",None

    #Case第一张
    cases = local_cases(s)

    for case in CASES:
        if cases.get(case):
            return case,cases[case]

    return "caseN",None


#====================首次配对魔女====================

def single_witch(key,action):
    parts = key[1]

    k,n = parts[0]

    first = k[0]!="C"

    #未知位置
    if action[0]=="U":
        pair = None
        chain = None

        one = None
        two = None
        three = None
        long = None

        for h,m in parts:
            if h=="UU":
                if m==1:
                    pair = (h,m)
                else:
                    chain = (h,m)

            if h=="UD":
                if m==1:
                    one = (h,m)
                elif m==2:
                    two = (h,m)
                elif m==3:
                    three = (h,m)
                else:
                    long = (h,m)

        if first:
            return pair or chain or three or long or two or one

        if k=="CD" and n>1:
            return pair or chain or one or two or three or long

        if k=="CU":
            return pair or two or three or long or chain or one

        return pair or chain or two or three or long or one

    #确定端点及环
    if action[0]!="P":
        return "*"

    #关联边
    _,h,m,i = action

    j = m-i

    if h[0]==h[1] and i==j:
        return "L"

    if h=="DD":
        return "R" if first and i==1 else "L"

    if h=="UD":
        if first:
            return "R" if j in (3,4) else "L"

        return "L" if j>=3 else "R"

    if h=="CU" and i>=3 and j==1:
        if any(a=="UU" for a,b in parts):
            return "L"

    return "R"


#====================完全配对魔女====================

def witch(key,action):
    #确定端点及环
    if action[0] not in ("U","P"):
        return "*"

    parts = key[1]

    k,n = parts[0]

    first = k[0]!="C"

    x = 0
    y = 0
    u = 0
    bonus = 0

    pair = None
    even = None
    odd = None

    one = None
    short = None
    long = None

    current = None

    #====================分量统计====================

    for h,m in parts:
        if h=="O" and m>1 and m%2:
            x -= 1

        if h=="UU":
            u += 2

            if m==1:
                pair = (h,m)
                x += 1

            else:
                bonus += 1
                y += 2-m%2

                if m%2:
                    odd = (h,m)
                else:
                    even = (h,m)

        if h=="UD":
            u += 1
            y += m%2

            if m==1:
                one = (h,m)

            elif m%2:
                long = (h,m)
                bonus += 1

            else:
                short = (h,m)

        if h=="CU":
            u += 1
            current = (h,m)

    #====================未知位置====================

    if action[0]=="U":
        #上半回合
        if first:
            if u==3:
                if y==1 and short and not (pair or even or odd):
                    return short

                return pair or even or odd or long or short or one

            if x<0 and y<=2:
                if y==1 and short and not pair:
                    return short

                return even or pair or long or odd or short or one

            return even or long or odd or short or pair or one

        #CD链
        if k=="CD":
            if n%2:
                if u==3:
                    return short or pair or even or odd or one or long

                return short or one or even or long or odd or pair

            if u==3:
                return one or long or pair or even or odd or short

            return one or long or even or odd or pair or short

        #CU偶数链
        if n%2==0:
            return one or long or even or odd or short or pair or current

        #CU奇数链
        if u==3:
            if y==1 and n>1 and not (pair or even or odd):
                return current

            return pair or even or odd or one or long or short

        if bonus:
            if even or one:
                return even or one

            if bonus>1 and (long or odd) and (long or n==1):
                return long or odd

            return (
                (current if n>1 else None)
                or pair
                or odd
                or short
                or long
            )

        if y==1:
            return (current if n>1 else None) or pair or one

        return one or short or pair

    #====================关联边====================

    _,h,m,i = action

    j = m-i

    #镜像对称
    if h[0]==h[1] and i==j:
        return "L"

    #DD链
    if h=="DD":
        return "R" if i%2 else "L"

    #UU链
    if h=="UU":
        return "L" if i%2 else "R"

    #UD链
    if h=="UD":
        if j%2:
            return "L"

        if i==1 and (first or n%2==0) and y>1:
            return "L"

        return "R"

    #CD链
    if h=="CD":
        return "L" if i>1 and n%2==0 else "R"

    #CU链
    if i>1 and i%2:
        if n%2==0:
            return "R" if y else "L"

        if bonus or y==1:
            return "L"

    return "R"


#====================魔女兼容接口====================

def witch_first(key,action):
    return witch(key,action)


def witch_second(key,action):
    return witch(key,action)


#====================贪心路径直接响应====================

def unknown_reply(parts):
    (k,n),*rest = parts

    u = 0

    even = None
    single = None
    pair = None

    for h,m in rest:
        if h=="UD":
            u += 1
            single = (h,m)

            if m%2==0:
                even = single

        if h=="UU":
            u += 2
            pair = (h,m)

    if k=="CD" and u==3 and pair:
        return pair

    return even or single or pair


def greedy_witch_first(key,action):
    parts = key[1]

    if action[0]=="U":
        for p in (("UU",1),("UD",2),("UD",1)):
            if p in parts:
                return p

    if action[0]!="P":
        return "*"

    _,k,n,i = action

    if k=="DD":
        return "R" if n%2 else "L"

    if k=="UU":
        return "L"

    if n%2==0:
        return "R"

    count = sum(
        m%2 for h,m in parts
        if h=="UD"
    )

    return "R" if count==1 else "L"


def greedy_witch_second(key,action):
    parts = key[1]

    if action[0]=="U":
        return unknown_reply(parts)

    if action[0]!="P":
        return "*"

    if action[1]==parts[0][0]:
        return "R"

    return "L"


#====================半回合解析价值====================

def second_value(key):
    parts = key[1]

    k,n = parts[0]

    action = player_second(key)

    base = 0
    x = 0
    y = 0
    u = 0

    bonus = 0
    pairs = 0

    #更新分量额外贡献
    def add(h,m,s=1):
        nonlocal base,x,y,u,bonus,pairs

        p = m%2

        if h=="DD":
            base += s*(p-2)

        elif h=="O":
            base -= s*(m==1)
            x -= s*(m>1 and p)

        elif h=="UU":
            base += s*(p+(m==1))

            pairs += s
            u += 2*s

            x += s*(m==1)
            y += s*(2-p)*(m>1)

            bonus += s*(m>1)

        elif h=="UD":
            base -= s*p

            u += s
            y += s*p

            bonus += s*(m>1 and p)

    #基础贡献
    for h,m in parts:
        base += 3*m

        if h[0]!="C":
            add(h,m)

    #确定消除
    if action[0]=="D":
        base -= 3

    #拆开奇数环
    elif action[0]=="O":
        x += 1

        add(k[1]+"D",n+1)

    #操作关联边
    elif action[0]=="P":
        _,h,m,_ = action

        if h==k:
            add(k[1]+"D",n)

        else:
            add(h,m,-1)

            add(
                "UU" if k=="CU" else "UD",
                n+1
            )

            add(h[1]+"D",m-1)

    #探索未知位置
    else:
        #自动补全边界
        if u+(k=="CU")==3:
            if k=="CU":
                base += -2 if pairs else 2*(y//2)-1

            elif pairs:
                base += 2*y-4

            else:
                base += -1 if y else -3

            return 1+(base+(x-pairs)%2)//2

        if u>2*pairs+y:
            add("UD",2,-1)
            add(k[1]+"D",n+2)

        elif y:
            add("UD",3 if bonus else 1,-1)
            add(k[1]+"D",n+1)

        else:
            add("UU",1,-1)

            add(
                "UU" if k=="CU" else "UD",
                n+1
            )

    #修正项
    parity = x%2

    if u==0 or (x<0 and y==1 and not pairs):
        delta = parity

    else:
        if bonus:
            cap = max(x+2,2-parity)
        else:
            cap = max(x,parity)

        limit = y-1
        limit -= (limit-x)%2

        delta = min(cap,limit)

    return 1+(base+delta)//2