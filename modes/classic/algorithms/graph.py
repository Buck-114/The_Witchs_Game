#====================Classic状态图====================
#牌桌中的同值关系和关联关系交替组成链或环。
#每个分量通过端点类型及同值边数量进行标准化编码。
#实际对局使用位置映射，精确求解使用纯图状态转移。

from collections import defaultdict
from functools import lru_cache


#====================状态图编码====================
#C表示当前回合第一张牌。
#T表示当前回合第二张牌的临时端点。
#U表示未知端点，D表示确定端点。
#P表示关联边操作，O表示环。

#返回牌桌对应的标准状态图
def graph_key(state, first = None):
    return build_layout(state, first)[0]


#同时生成标准状态图及实际位置到图动作的映射
def build_layout(state, first = None):
    if first is not None and state.par[first] != first:
        raise ValueError("首张牌必须已经翻开")

    groups = defaultdict(list)
    active = state.active_positions()
    unknown = iter(state.unused)
    endpoints = {}

    #====================同值关系====================
    #玩家未知位置使用剩余牌值构造等价图。
    #魔女直接使用真实牌值建立同值关系。

    for position in active:
        partner = state.par[position]

        card_value = (
            next(unknown)
            if partner == 0 and state.mode != "witch"
            else state.val[position]
        )

        groups[card_value].append(position)

        if partner in (0, position):
            endpoints[position] = (
                "C" if position == first
                else "U" if partner == 0
                else "D"
            )

    equal_card = {}

    for left_position, right_position in groups.values():
        equal_card[left_position] = right_position
        equal_card[right_position] = left_position

    #====================遍历分量====================
    #优先从端点出发遍历所有链，再遍历剩余的环。
    #每次沿同值边前进，再沿关联边进入下一个位置。

    seen = set()
    components = []
    position_moves = {}

    for start in (*endpoints, *active):
        if start in seen:
            continue

        position = start
        edges = []

        while True:
            linked_position = equal_card[position]
            seen.update((position, linked_position))

            if linked_position in endpoints:
                break

            position = state.par[linked_position]
            edges.append((linked_position, position))

            if position == start:
                break

        #====================环====================
        #同一环上的所有关联边具有等价的标准动作。

        if start not in endpoints:
            ring = ("O", len(edges))
            components.append(ring)

            for left_position, right_position in edges:
                position_moves[left_position] = (ring, "*")
                position_moves[right_position] = (ring, "*")

            continue

        #====================链====================
        #链的长度为同值边数量，比关联边数量多一。

        length = len(edges)+1
        kind = canonical_chain(
            endpoints[start],
            endpoints[linked_position],
            length
        )[0]

        components.append((kind, length))

        #统一链的标准方向
        if endpoints[start] != kind[0]:
            edges = [
                (right_position, left_position)
                for left_position, right_position in reversed(edges)
            ]

        #建立端点动作映射
        for endpoint in (start, linked_position):
            if endpoints[endpoint] == "U":
                position_moves[endpoint] = (
                    ("U",),
                    (kind, length)
                )
            elif endpoints[endpoint] == "D":
                position_moves[endpoint] = (
                    ("D", kind, length),
                    "*"
                )

        #建立关联边动作映射
        symmetric = kind[0] == kind[1]

        for edge_index, (left_position, right_position) in enumerate(edges, 1):
            if symmetric and 2*edge_index > length:
                edge_index = length-edge_index
                left_position, right_position = right_position, left_position

            action = ("P", kind, length, edge_index)

            position_moves[left_position] = (action, "L")
            position_moves[right_position] = (
                action,
                "L" if symmetric and 2*edge_index == length else "R"
            )

    return (state.size, tuple(sorted(components))), position_moves


#====================分量操作====================
#链的两个端点按照C、T、U、D的优先级排序。
#标准方向保证镜像等价的链具有相同编码。

#统一链的端点方向
def canonical_chain(left_end, right_end, length):
    if "CTUD".index(left_end) > "CTUD".index(right_end):
        left_end, right_end = right_end, left_end

    return left_end+right_end, length


#连接指定类型的两个端点
def join_endpoints(components, left_end, right_end):
    index = next(
        index
        for index, (kind, length) in enumerate(components)
        if left_end in kind
    )

    kind, length = components.pop(index)
    remaining_end = kind.replace(left_end, "", 1)

    #同一条链的两个端点连接后形成环
    #CT1对应直接配对消除
    if remaining_end == right_end:
        if left_end == "U" or length > 1:
            components.append(("O", length))
        return

    #不同链的两个端点连接后形成新链
    other_index = next(
        other_index
        for other_index, (other_kind, other_length) in enumerate(components)
        if right_end in other_kind
    )

    other_kind, other_length = components.pop(other_index)

    components.append(
        canonical_chain(
            remaining_end,
            other_kind.replace(right_end, "", 1),
            length+other_length
        )
    )


#====================翻牌结算====================
#第二张牌翻开后连接C端点和T端点。
#随后执行与实际牌桌一致的未知位置自动补全。

#完成当前动作的关联及自动补全
def resolve_components(components, second):
    if second:
        join_endpoints(components, "C", "T")

    unknown_count = sum(
        kind.count("U")
        for kind, length in components
    )

    #两个未知位置属于同一牌面时分别确定, 否则建立关联
    if unknown_count == 2:
        if ("UU", 1) in components:
            index = components.index(("UU", 1))
            components[index] = ("DD", 1)
        else:
            join_endpoints(components, "U", "U")

    #一个未知端点直接确定
    elif unknown_count == 1:
        index = next(
            index
            for index, (kind, length) in enumerate(components)
            if "U" in kind
        )

        kind, length = components[index]

        components[index] = canonical_chain(
            kind.replace("U", ""),
            "D",
            length
        )

    return tuple(sorted(components))


#====================动作及响应====================
#枚举一个分量中所有不同的玩家动作及魔女响应。
#每次操作只返回被修改分量产生的新分量。

#枚举指定分量的所有合法切分方式
def split_component(kind, length, marker):
    #环被打开后形成一条链
    if kind == "O":
        yield ("O", length), "*", [
            canonical_chain(marker, "D", length)
        ]
        return

    left_end, right_end = kind

    #翻开未知端点
    if "U" in kind:
        yield ("U",), (kind, length), [
            canonical_chain(
                marker,
                kind.replace("U", "", 1),
                length
            )
        ]

    #翻开确定端点
    if "D" in kind:
        yield ("D", kind, length), "*", [
            canonical_chain(
                marker,
                kind.replace("D", "", 1),
                length
            )
        ]

    #对称链只需枚举一半关联边
    end = length//2+1 if left_end == right_end else length

    for index in range(1, end):
        action = ("P", kind, length, index)

        #展示关联边左侧牌值
        yield action, "L", [
            canonical_chain(left_end, marker, index),
            canonical_chain("D", right_end, length-index)
        ]

        #中央对称边的两个展示方向等价
        if left_end != right_end or index*2 != length:
            yield action, "R", [
                canonical_chain(left_end, "D", index),
                canonical_chain(marker, right_end, length-index)
            ]


#====================纯图状态转移====================
#按玩家动作合并所有魔女响应。
#相同分量仅枚举一次，避免重复生成等价后继状态。

#返回全部玩家动作、对应魔女响应及后继状态
@lru_cache(20000)
def action_branches(graph_key):
    size, components = graph_key

    second = any(
        "C" in kind
        for kind, length in components
    )
    marker = "T" if second else "C"

    result = {}

    for index, (kind, length) in enumerate(components):
        if index and components[index-1] == components[index]:
            continue

        remaining = list(
            components[:index]+components[index+1:]
        )

        for action, reply, fragments in split_component(kind, length, marker):
            child = (
                size,
                resolve_components(remaining+fragments, second)
            )

            result.setdefault(action, []).append((reply, child))

    return tuple(
        (action, tuple(replies))
        for action, replies in result.items()
    )