from functools import lru_cache


#====================回合开始解析价值====================

@lru_cache(100000)
def value(parts):
    #仅剩一对完整未知牌
    if parts==(("UU",1),):
        return 1

    base = 0

    x = 0
    y = 0
    u = 0

    bonus = False
    has_uu = False

    #====================分量贡献====================

    for k,n in parts:
        #双确定链
        if k=="DD":
            base += 2*((3*n-1)//2)

        #环
        elif k=="O":
            base += 3*n-(n==1)

            if n>1 and n%2:
                x -= 1

        #双未知链
        elif k=="UU":
            has_uu = True

            u += 2

            base += 3*n+(n==1)+n%2

            if n==1:
                x += 1

            else:
                bonus = True
                y += 2-n%2

        #单未知链
        elif k=="UD":
            u += 1

            base += 3*n-n%2

            y += n%2

            if n>1 and n%2:
                bonus = True

        else:
            raise ValueError(
                f"非法回合开始分量 {(k,n)}"
            )

    #====================修正项====================

    parity = x%2

    if bonus:
        cap = max(x+2,2-parity)

    else:
        cap = max(x,parity)

    limit = y-1
    limit -= (limit-x)%2

    delta = min(cap,limit)

    #特殊边界
    if u==0 or (x<0 and y==1 and not has_uu):
        delta = parity

    return (base+delta)//2