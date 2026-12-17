#====================回合开始解析价值====================
#各分量首先贡献基础分数，再根据全局分量统计进行修正。
#base_score以半回合为单位，最终除以2得到剩余回合数。
#balance对应原公式中的x。
#chain_weight对应原公式中的y。
#unknown_count对应原公式中的u。

from functools import lru_cache


#====================完全配对价值函数====================
#balance表示UU1数量减去非平凡奇数环数量。
#chain_weight统计长UU链及奇数UD链产生的权重。
#has_bonus记录是否存在长UU链或非平凡奇数UD链。

#计算回合开始时的最优剩余回合数
@lru_cache(100000)
def turn_value(components):
    if components == (("UU", 1),):
        return 1

    base_score = 0
    balance = 0
    chain_weight = 0
    unknown_count = 0

    has_bonus = False
    has_uu = False

    #====================分量贡献====================

    for kind, length in components:
        #双确定链
        if kind == "DD":
            base_score += 2*((3*length-1)//2)

        #环
        elif kind == "O":
            base_score += 3*length-(length == 1)

            if length > 1 and length%2:
                balance -= 1

        #双未知链
        elif kind == "UU":
            has_uu = True
            unknown_count += 2
            base_score += 3*length+(length == 1)+length%2

            if length == 1:
                balance += 1
            else:
                has_bonus = True
                chain_weight += 2-length%2

        #单未知链
        elif kind == "UD":
            unknown_count += 1
            base_score += 3*length-length%2
            chain_weight += length%2

            if length > 1 and length%2:
                has_bonus = True

        else:
            raise ValueError(
                f"非法回合开始分量 {(kind, length)}"
            )

    #====================全局修正====================
    #先计算修正项上界，再根据balance限制修正项的奇偶性。

    parity = balance%2

    if has_bonus:
        upper_bound = max(balance+2, 2-parity)
    else:
        upper_bound = max(balance, parity)

    limit = chain_weight-1
    limit -= (limit-balance)%2

    correction = min(upper_bound, limit)

    #无未知端点及特殊链分布边界
    if unknown_count == 0 or (
        balance < 0 and chain_weight == 1 and not has_uu
    ):
        correction = parity

    return (base_score+correction)//2