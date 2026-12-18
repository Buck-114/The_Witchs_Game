#========== 塔罗竞速贪心决策 ==========
from .four_gap import should_miss as four_miss, should_pass as four_pass
from .permanent_greedy import first_action, should_miss


#========== 永久疲倦第二张决策 ==========

# 第一张翻出全新牌面后判断是否主动失配
def prefer_miss(singles, hidden, own, opponent):
    # 三缺口整数判据
    if hidden == 3 and own == opponent:
        return should_miss(singles, own, opponent)

    # 四缺口整数判据
    if hidden == 4:
        return four_miss(singles, own, opponent)

    # 未解决区域默认继续探索
    return False


#========== 永久疲倦主动失配 ==========

# 在无配对及关联的等分牌局中判断是否应翻已知异牌
def prefer_known(view, size, singles, unknown):
    # 仅处理永久疲倦且存在已知单牌的状态
    if view.limit or not singles:
        return False

    # 混合分值牌面暂不使用等分判据
    if view.destiny and view.destiny_score != 1 and len(view.destiny) != size:
        return False

    # 将剩余分数换算为所需配对次数
    score = view.destiny_score if view.destiny else 1

    own = (view.goal-view.scores[view.current]+score-1)//score
    opponent = (view.goal-view.scores[1-view.current]+score-1)//score

    # 第二张决策时恢复回合开始前的数量
    if view.opened:
        if view.first_explored:
            unknown += 1
        else:
            singles += 1

    # 计算完全未知牌对数量
    hidden = (unknown-singles)//2

    # 检查当前解析公式的适用范围
    if singles+hidden < own+opponent:
        return False

    # 第一张探索得到全新牌面
    if view.opened and view.first_explored:
        return prefer_miss(
            singles,
            hidden,
            own,
            opponent
        )

    # 第一张决策及PASS后续第二张决策
    if hidden == 3:
        return first_action(
            0,
            singles,
            hidden,
            own,
            opponent
        ) == "PASS"

    if hidden == 4:
        return four_pass(
            singles,
            own,
            opponent
        )

    return False


#========== 实际位置决策 ==========

# 根据公开牌面、关联关系及双方目标选择位置
def choose_position(state, view, candidates):
    destiny = set(view.destiny)
    known = {}
    linked = {}
    unknown = []
    pairs = []

    #========== 牌桌信息分类 ==========

    # 关联位置的两个可能值等概率, 不使用其存储顺序
    for position in candidates:
        partner = state.par[position]
        value = state.val[position]

        # 完全未知位置
        if partner == 0:
            unknown.append(position)

        # 已确定位置
        elif partner == position:
            if value in known:
                pairs.append(position)

            known[value] = position

        # 关联位置
        else:
            linked[value] = min(position, partner)

    #========== 永久疲倦特殊决策 ==========

    # 排除现成配对、关联牌及首张已经命中确定配对的情况
    if (not linked and not pairs
            and (not view.opened or view.opened[0][1] not in known)
            and prefer_known(view, state.size, len(known), len(unknown))):
        return next(iter(known.values()))

    #========== 第二张决策 ==========

    if view.opened:
        value = view.opened[0][1]

        # 优先完成确定配对
        if value in known:
            return known[value]

        #========== 制胜配对阻断 ==========

        # 对方下一次得分即可获胜, 己方本回合无法结束比赛
        # 主动破坏唯一确定配对, 避免对方直接获胜
        if (view.limit and not view.rest and not destiny and len(pairs) == 1
                and view.goal-view.scores[view.current] > 1
                and view.goal-view.scores[1-view.current] == 1):
            return pairs[0]

        #========== 关联牌配对 ==========

        # 尝试命中关联位置中的对应牌
        if value in linked:
            return linked[value]

        #========== 未知位置探索 ==========

        if unknown:
            # 亢奋期拆开关联后, 尝试破坏对方的确定配对
            if (not destiny and not view.first_explored and not view.rest
                    and view.fatigue+1 < view.limit
                    and len(pairs) == len(known) == 1):
                return pairs[0]

            return unknown[0]

        # 不存在未知位置时优先拆开关联
        return next(iter(linked.values()), candidates[0])

    #========== 第一张决策 ==========

    #========== 亢奋期连续得分 ==========

    # 确定配对不足时, 优先兑现两端均有确定牌的关联
    if pairs and linked and view.limit and not view.rest and not destiny:
        own = view.goal-view.scores[view.current]
        opponent = view.goal-view.scores[1-view.current]

        # 判断是否能够通过DD2保证连续得分
        if own <= opponent and 2*own-3 <= len(pairs) < 2*own-1:
            for position in linked.values():
                partner = state.par[position]

                if state.val[position] in known and state.val[partner] in known:
                    return position

    #========== 确定配对 ==========

    # 优先完成现有确定配对
    if pairs:
        return max(
            pairs,
            key = lambda pos: state.val[pos] in destiny
        )

    #========== 自动补全残局 ==========

    # 己方只差一分时, 优先探索能触发自动补全的残局
    if (not destiny and len(unknown) == 3 and len(known) == 1
            and len(candidates) == 6 and known.keys() & linked.keys()
            and view.goal-view.scores[view.current] == 1
            and view.goal-view.scores[1-view.current] == 2):
        return unknown[0]

    #========== 关联牌决策 ==========

    # 优先拆开能够与确定牌配对的关联
    if linked:
        best = None
        best_score = 0

        for position in linked.values():
            if position == best:
                continue

            score = 0

            # 计算关联两端对应的直接得分价值
            for index in (position, state.par[position]):
                value = state.val[index]

                if value in known:
                    score += view.destiny_score if value in destiny else 1

            if score > best_score:
                best = position
                best_score = score

        if best is not None:
            return best

    #========== 默认探索 ==========

    # 不存在直接得分机会时探索未知位置
    if unknown:
        return unknown[0]

    # 全关联残局
    return next(iter(linked.values()), candidates[0])