#====================Classic双方贪心====================
#Case贪心根据局部牌型优先级生成候选位置组。
#图贪心根据标准分量及全局统计直接生成动作。
#魔女根据游戏目标及玩家动作直接计算展示响应。
#正式决策不需要枚举后继状态或读取精确决策表。

from .graph import build_layout


#====================Case贪心====================
#牌型按照优先级从高到低排列。
#D表示确定牌，P表示关联牌，C表示当前已翻开的第一张牌。
#x和y表示不同牌值，N表示探索未知位置。

CASES = (
    "caseDxDx",
    "casePxyDxDy",
    "casePxyPxy",
    "casePxyDxPy",
    "casePxyDx",
    "casePxyPxPy",
    "casePxyPx"
)


#统计当前玩家牌桌中能够直接识别的局部牌型
def collect_cases(state):
    groups = [
        []
        for _ in range(state.size+1)
    ]
    result = {}

    #按照已知牌值收集位置
    for position in state.active_positions():
        if state.par[position] > 0:
            groups[state.val[position]].append(position)

    #====================确定牌及平行关联边====================

    for group in groups:
        if len(group) != 2:
            continue

        left, right = group
        left_partner = state.par[left]
        right_partner = state.par[right]

        #两张同值牌均已确定
        if left == left_partner and right == right_partner:
            result.setdefault("caseDxDx", []).append((left, right))

        #两组关联牌具有相同的牌值集合
        if (
            left != left_partner
            and right != right_partner
            and state.val[left_partner] == state.val[right_partner]
        ):
            result.setdefault("casePxyPxy", []).append((left, right))

    #返回另一张同值牌的公开状态
    def matching_status(position):
        group = groups[state.val[position]]

        if len(group) == 1:
            return "U"

        left, right = group

        return state.status_at(
            right if left == position else left
        )

    #====================关联边牌型====================
    #检查关联边两端对应的另一张同值牌是否已经确定或建立关联。

    for left, right in state.pairs():
        left_status = matching_status(left)
        right_status = matching_status(right)

        if left_status == right_status == "D":
            case = "casePxyDxDy"
        elif {left_status, right_status} == {"P", "D"}:
            case = "casePxyDxPy"
        elif "D" in (left_status, right_status):
            case = "casePxyDx"
        elif left_status == right_status == "P":
            case = "casePxyPxPy"
        elif "P" in (left_status, right_status):
            case = "casePxyPx"

            if right_status == "P":
                left, right = right, left
        else:
            continue

        result.setdefault(case, []).append((left, right))

    return result


#====================图贪心第一张====================
#按照标准分量的排列顺序选择满足条件的动作。
#优先处理双确定链、自环、偶数环和可直接利用的长链。
#没有合适分量时探索未知端点，最后处理剩余奇数环。

#根据回合开始分量选择第一张动作
def choose_first_action(components):
    if not components or any(
        "C" in kind
        for kind, length in components
    ):
        raise ValueError("非法上半回合状态")

    for kind, length in components:
        #双确定链
        if kind == "DD":
            if length == 1:
                return ("D", kind, length)
            if length == 2 or length%2:
                return ("P", kind, length, 1)
            return ("P", kind, length, 2)

        #自环及偶数环
        if kind == "O" and (length == 1 or length%2 == 0):
            return ("O", length)

        #单未知长链
        if kind == "UD" and length >= 3:
            return ("P", kind, length, 1 if length%2 else 2)

        #双未知长链
        if kind == "UU" and length >= 2:
            return ("P", kind, length, 1)

    #探索未知位置
    if any("U" in kind for kind, length in components):
        return ("U",)

    #剩余分量均为非平凡奇数环
    return components[0]


#====================图贪心第二张====================
#首张所在分量必定为CD链或CU链。
#根据当前链的类别、长度奇偶和其他分量的统计选择第二张。
#balance对应原公式中的x，chain_weight对应原公式中的y。

#根据半回合状态选择第二张动作
def choose_second_action(graph_key):
    (lead_kind, lead_length), *remaining = graph_key[1]

    if lead_kind not in ("CU", "CD"):
        raise ValueError("非法下半回合状态")

    current_edge = ("P", lead_kind, lead_length, 1)

    #CD1可以直接配对，CD偶数链直接操作当前关联边
    if lead_kind == "CD":
        if lead_length == 1:
            return ("D", lead_kind, lead_length)
        if lead_length%2 == 0:
            return current_edge

    #====================剩余分量统计====================

    balance = 0
    chain_weight = 0
    bonus_count = 0

    odd_ring = None
    even_uu = None
    odd_uu = None
    odd_ud = None

    has_unknown = False

    for kind, length in remaining:
        action = ("P", kind, length, 1)

        #非平凡奇数环
        if kind == "O" and length > 1 and length%2:
            balance -= 1
            odd_ring = ("O", length)

        #双未知链
        if kind == "UU":
            has_unknown = True

            if length == 1:
                balance += 1
            else:
                bonus_count += 1
                chain_weight += 2-length%2

                if length%2:
                    odd_uu = action
                else:
                    even_uu = action

        #单未知链
        if kind == "UD":
            has_unknown = True
            chain_weight += length%2

            if length > 1 and length%2:
                bonus_count += 1
                odd_ud = action

    long_uu = even_uu or odd_uu

    #====================CD奇数长链====================

    if lead_kind == "CD":
        if bonus_count == 1 and balance >= 0 and chain_weight >= balance+3:
            return long_uu or odd_ud

        if odd_ring or long_uu:
            return odd_ring or long_uu

        if not has_unknown or (odd_ud and chain_weight > balance+3):
            return current_edge

        return ("U",)

    #====================CU偶数链====================

    if lead_length%2 == 0:
        if balance < 0:
            if balance%2 and chain_weight == 1:
                return odd_ring
            if balance%2 == 0 and chain_weight >= 3 and bonus_count:
                return odd_ring

        return long_uu or current_edge

    #====================CU奇数链====================

    if bonus_count:
        return long_uu or odd_ud

    if odd_ring and not (
        balance < 0 and balance%2 == 0 and chain_weight == 1
    ):
        return odd_ring

    return current_edge if lead_length > 1 else ("U",)


#====================玩家统一决策====================
#将不同贪心策略统一转换为牌型名称及实际候选位置组。
#候选位置组为None时，由玩家探索系统选择未知位置。

#根据玩家策略生成合法候选位置组
def player_candidates(state, strategy, first = None):
    #====================图贪心====================

    if strategy == "graph":
        graph_key, position_moves = build_layout(state, first)

        if first is None:
            action = choose_first_action(graph_key[1])
        else:
            action = choose_second_action(graph_key)

        if action == ("U",):
            return "graphU", None

        groups = [
            (position,)
            for position, (move_action, reply) in position_moves.items()
            if move_action == action
        ]

        return "graph"+action[0], groups

    #====================Case第二张====================
    #优先选择第一张牌对应的另一张已知同值牌。

    if first is not None:
        for position in state.value_positions(state.val[first]):
            if position != first and state.par[position] > 0:
                case = (
                    "caseCxDx"
                    if state.par[position] == position
                    else "caseCxPx"
                )

                return case, [(position,)]

        return "caseCxN", None

    #====================Case第一张====================

    cases = collect_cases(state)

    for case in CASES:
        if cases.get(case):
            return case, cases[case]

    return "caseN", None


#====================首次配对魔女====================
#首次配对目标只考虑第一次成功消除之前的回合数。
#未知位置响应返回来源所在的分量。
#关联边响应返回展示方向，唯一响应返回星号。

#根据首次配对目标及玩家动作选择魔女响应
def single_reply(graph_key, action):
    components = graph_key[1]
    lead_kind, lead_length = components[0]
    is_first = lead_kind[0] != "C"

    #====================未知位置====================

    if action[0] == "U":
        uu_pair = None
        long_uu = None

        ud_one = None
        ud_two = None
        ud_three = None
        long_ud = None

        #按照长度收集可用来源
        for kind, length in components:
            if kind == "UU":
                if length == 1:
                    uu_pair = (kind, length)
                else:
                    long_uu = (kind, length)

            if kind == "UD":
                if length == 1:
                    ud_one = (kind, length)
                elif length == 2:
                    ud_two = (kind, length)
                elif length == 3:
                    ud_three = (kind, length)
                else:
                    long_ud = (kind, length)

        #第一张牌
        if is_first:
            return uu_pair or long_uu or ud_three or long_ud or ud_two or ud_one

        #第一张位于CD长链
        if lead_kind == "CD" and lead_length > 1:
            return uu_pair or long_uu or ud_one or ud_two or ud_three or long_ud

        #第一张位于CU链
        if lead_kind == "CU":
            return uu_pair or ud_two or ud_three or long_ud or long_uu or ud_one

        return uu_pair or long_uu or ud_two or ud_three or long_ud or ud_one

    #确定端点及环只有一种标准响应
    if action[0] != "P":
        return "*"

    #====================关联边====================

    _, kind, length, left_length = action
    right_length = length-left_length

    #镜像对称
    if kind[0] == kind[1] and left_length == right_length:
        return "L"

    #双确定链
    if kind == "DD":
        return "R" if is_first and left_length == 1 else "L"

    #单未知链
    if kind == "UD":
        if is_first:
            return "R" if right_length in (3, 4) else "L"
        return "L" if right_length >= 3 else "R"

    #当前CU长链的特殊边界
    if kind == "CU" and left_length >= 3 and right_length == 1:
        if any(component_kind == "UU" for component_kind, size in components):
            return "L"

    return "R"


#====================完全配对魔女====================
#根据全局分量统计响应任意合法玩家动作。
#未知端点需要选择来源分量。
#关联边需要选择展示方向。
#确定端点及环的响应已经由图对称性唯一确定。

#根据完全配对目标及玩家动作选择魔女响应
def full_reply(graph_key, action):
    if action[0] not in ("U", "P"):
        return "*"

    components = graph_key[1]
    lead_kind, lead_length = components[0]
    is_first = lead_kind[0] != "C"

    balance = 0
    chain_weight = 0
    unknown_count = 0
    bonus_count = 0

    uu_pair = None
    even_uu = None
    odd_uu = None

    ud_one = None
    even_ud = None
    odd_ud = None

    current_cu = None

    #====================分量统计====================

    for kind, length in components:
        #非平凡奇数环
        if kind == "O" and length > 1 and length%2:
            balance -= 1

        #双未知链
        if kind == "UU":
            unknown_count += 2

            if length == 1:
                uu_pair = (kind, length)
                balance += 1
            else:
                bonus_count += 1
                chain_weight += 2-length%2

                if length%2:
                    odd_uu = (kind, length)
                else:
                    even_uu = (kind, length)

        #单未知链
        if kind == "UD":
            unknown_count += 1
            chain_weight += length%2

            if length == 1:
                ud_one = (kind, length)
            elif length%2:
                odd_ud = (kind, length)
                bonus_count += 1
            else:
                even_ud = (kind, length)

        #首张所在CU链
        if kind == "CU":
            unknown_count += 1
            current_cu = (kind, length)

    #====================未知位置====================
    #根据当前半回合类型及全局修正项选择来源分量。

    if action[0] == "U":
        #====================第一张牌====================

        if is_first:
            if unknown_count == 3:
                if chain_weight == 1 and even_ud and not (
                    uu_pair or even_uu or odd_uu
                ):
                    return even_ud

                return uu_pair or even_uu or odd_uu or odd_ud or even_ud or ud_one

            if balance < 0 and chain_weight <= 2:
                if chain_weight == 1 and even_ud and not uu_pair:
                    return even_ud

                return even_uu or uu_pair or odd_ud or odd_uu or even_ud or ud_one

            return even_uu or odd_ud or odd_uu or even_ud or uu_pair or ud_one

        #====================第二张CD链====================

        if lead_kind == "CD":
            if lead_length%2:
                if unknown_count == 3:
                    return even_ud or uu_pair or even_uu or odd_uu or ud_one or odd_ud

                return even_ud or ud_one or even_uu or odd_ud or odd_uu or uu_pair

            if unknown_count == 3:
                return ud_one or odd_ud or uu_pair or even_uu or odd_uu or even_ud

            return ud_one or odd_ud or even_uu or odd_uu or uu_pair or even_ud

        #====================第二张CU偶数链====================

        if lead_length%2 == 0:
            return (
                ud_one or odd_ud or even_uu or odd_uu
                or even_ud or uu_pair or current_cu
            )

        #====================第二张CU奇数链====================

        if unknown_count == 3:
            if chain_weight == 1 and lead_length > 1 and not (
                uu_pair or even_uu or odd_uu
            ):
                return current_cu

            return uu_pair or even_uu or odd_uu or ud_one or odd_ud or even_ud

        if bonus_count:
            if even_uu or ud_one:
                return even_uu or ud_one

            if (
                bonus_count > 1
                and (odd_ud or odd_uu)
                and (odd_ud or lead_length == 1)
            ):
                return odd_ud or odd_uu

            return (
                (current_cu if lead_length > 1 else None)
                or uu_pair
                or odd_uu
                or even_ud
                or odd_ud
            )

        if chain_weight == 1:
            return (current_cu if lead_length > 1 else None) or uu_pair or ud_one

        return ud_one or even_ud or uu_pair

    #====================关联边====================
    #根据关联边切分后的左右长度及全局权重确定展示方向。

    _, kind, length, left_length = action
    right_length = length-left_length

    #对称链中央关联边
    if kind[0] == kind[1] and left_length == right_length:
        return "L"

    #双确定链
    if kind == "DD":
        return "R" if left_length%2 else "L"

    #双未知链
    if kind == "UU":
        return "L" if left_length%2 else "R"

    #单未知链
    if kind == "UD":
        if right_length%2:
            return "L"

        if (
            left_length == 1
            and (is_first or lead_length%2 == 0)
            and chain_weight > 1
        ):
            return "L"

        return "R"

    #当前CD链
    if kind == "CD":
        return "L" if left_length > 1 and lead_length%2 == 0 else "R"

    #当前CU链
    if left_length > 1 and left_length%2:
        if lead_length%2 == 0:
            return "R" if chain_weight else "L"
        if bonus_count or chain_weight == 1:
            return "L"

    return "R"


#====================贪心路径直接响应====================
#以下规则只针对图贪心玩家选出的动作。
#保留为研究及独立验证用途。
#实际游戏中使用能够处理任意合法动作的通用魔女响应。

#选择贪心路径中第二张未知动作的展示来源
def unknown_reply_for_greedy(components):
    (lead_kind, lead_length), *remaining = components

    unknown_count = 0

    even_ud = None
    ud_chain = None
    uu_chain = None

    for kind, length in remaining:
        if kind == "UD":
            unknown_count += 1
            ud_chain = (kind, length)

            if length%2 == 0:
                even_ud = ud_chain

        if kind == "UU":
            unknown_count += 2
            uu_chain = (kind, length)

    if lead_kind == "CD" and unknown_count == 3 and uu_chain:
        return uu_chain

    return even_ud or ud_chain or uu_chain


#响应图贪心玩家选出的第一张动作
def greedy_first_reply(graph_key, action):
    components = graph_key[1]

    if action[0] == "U":
        for component in (("UU", 1), ("UD", 2), ("UD", 1)):
            if component in components:
                return component

    if action[0] != "P":
        return "*"

    _, kind, length, edge_index = action

    if kind == "DD":
        return "R" if length%2 else "L"
    if kind == "UU":
        return "L"
    if length%2 == 0:
        return "R"

    odd_ud_count = sum(
        component_length%2
        for component_kind, component_length in components
        if component_kind == "UD"
    )

    return "R" if odd_ud_count == 1 else "L"


#响应图贪心玩家选出的第二张动作
def greedy_second_reply(graph_key, action):
    components = graph_key[1]

    if action[0] == "U":
        return unknown_reply_for_greedy(components)

    if action[0] != "P":
        return "*"

    if action[1] == components[0][0]:
        return "R"

    return "L"


#====================半回合解析价值====================
#首先计算所有分量的基础贡献及全局统计。
#随后根据第二张贪心动作直接修正相关分量贡献。
#最终得到包含当前回合在内的最优剩余回合数。

#计算已经翻开第一张牌后的解析价值
def half_turn_value(graph_key):
    components = graph_key[1]
    lead_kind, lead_length = components[0]

    action = choose_second_action(graph_key)

    base_score = 0
    balance = 0
    chain_weight = 0
    unknown_count = 0
    bonus_count = 0
    uu_count = 0

    #====================分量贡献调整====================
    #公共基础贡献3*length在外部统一计算。
    #sign为1时加入额外贡献，为-1时扣除额外贡献。

    #更新指定分量对基础分数及全局统计的贡献
    def adjust_component(kind, length, sign = 1):
        nonlocal base_score, balance, chain_weight
        nonlocal unknown_count, bonus_count, uu_count

        parity = length%2

        if kind == "DD":
            base_score += sign*(parity-2)

        elif kind == "O":
            base_score -= sign*(length == 1)
            balance -= sign*(length > 1 and parity)

        elif kind == "UU":
            base_score += sign*(parity+(length == 1))

            uu_count += sign
            unknown_count += 2*sign

            balance += sign*(length == 1)
            chain_weight += sign*(2-parity)*(length > 1)
            bonus_count += sign*(length > 1)

        elif kind == "UD":
            base_score -= sign*parity

            unknown_count += sign
            chain_weight += sign*parity
            bonus_count += sign*(length > 1 and parity)

    #====================基础贡献====================
    #首张所在分量暂时只计算公共基础贡献。

    for kind, length in components:
        base_score += 3*length

        if kind[0] != "C":
            adjust_component(kind, length)

    #====================确定消除====================

    if action[0] == "D":
        base_score -= 3

    #====================拆开奇数环====================

    elif action[0] == "O":
        balance += 1
        adjust_component(lead_kind[1]+"D", lead_length+1)

    #====================操作关联边====================

    elif action[0] == "P":
        _, kind, length, _ = action

        #操作首张所在分量
        if kind == lead_kind:
            adjust_component(lead_kind[1]+"D", lead_length)

        #操作其他分量
        else:
            adjust_component(kind, length, -1)

            adjust_component(
                "UU" if lead_kind == "CU" else "UD",
                lead_length+1
            )

            adjust_component(kind[1]+"D", length-1)

    #====================探索未知位置====================

    else:
        #剩余三个未知端点时，翻牌会触发自动补全
        if unknown_count+(lead_kind == "CU") == 3:
            if lead_kind == "CU":
                base_score += -2 if uu_count else 2*(chain_weight//2)-1
            elif uu_count:
                base_score += 2*chain_weight-4
            else:
                base_score += -1 if chain_weight else -3

            return 1+(base_score+(balance-uu_count)%2)//2

        #存在可用偶数UD链
        if unknown_count > 2*uu_count+chain_weight:
            adjust_component("UD", 2, -1)
            adjust_component(lead_kind[1]+"D", lead_length+2)

        #存在其他带权未知链
        elif chain_weight:
            adjust_component("UD", 3 if bonus_count else 1, -1)
            adjust_component(lead_kind[1]+"D", lead_length+1)

        #消耗一条UU1链
        else:
            adjust_component("UU", 1, -1)

            adjust_component(
                "UU" if lead_kind == "CU" else "UD",
                lead_length+1
            )

    #====================全局修正====================
    #修正方式与回合开始价值函数保持一致。

    parity = balance%2

    if unknown_count == 0 or (
        balance < 0 and chain_weight == 1 and not uu_count
    ):
        correction = parity
    else:
        if bonus_count:
            upper_bound = max(balance+2, 2-parity)
        else:
            upper_bound = max(balance, parity)

        limit = chain_weight-1
        limit -= (limit-balance)%2

        correction = min(upper_bound, limit)

    return 1+(base_score+correction)//2