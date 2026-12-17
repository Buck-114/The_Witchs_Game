#====================公共牌桌与角色接口====================
#State负责维护牌面、关联关系及剩余未知牌值。
#Player和Witch分别定义双方的基本操作接口。
#具体游戏模式继承公共接口，实现各自的决策及结算规则。

from copy import copy


#====================公共牌桌状态====================
#val记录当前位置的牌值。
#par记录当前位置的关联关系。
#unused记录尚未公开的牌值，允许重复。

class State:
    mode = None

    #====================初始化====================

    #初始化牌桌，并从未知牌池中扣除已经公开的牌值
    def __init__(self, size, values = None, partners = None):
        self.size = size

        self.val = (
            list(values)
            if values is not None
            else [0]*(2*size+1)
        )
        self.par = (
            list(partners)
            if partners is not None
            else [0]*(2*size+1)
        )

        self.unused = [
            value
            for value in range(1, size+1)
            for _ in range(2)
        ]

        for position in range(1, 2*size+1):
            if self.par[position] != 0 and self.val[position] > 0:
                self.unused.remove(self.val[position])

    #====================基础查询====================
    #关联关系决定位置的公开状态。
    #-1表示移除，0表示未知，自关联表示确定，其他正数表示关联。

    #返回指定位置的状态
    def status_at(self, position):
        partner = self.par[position]

        if partner == -1:
            return "R"
        if partner == 0:
            return "U"
        if partner == position:
            return "D"
        return "P"

    #====================位置查询====================

    #返回所有尚未移除的位置
    def active_positions(self):
        return tuple(
            position
            for position in range(1, 2*self.size+1)
            if self.par[position] != -1
        )

    #返回指定状态的所有位置
    def status_positions(self, status):
        return tuple(
            position
            for position in range(1, 2*self.size+1)
            if self.status_at(position) == status
        )

    #返回指定牌值的所有位置
    def value_positions(self, value):
        return tuple(
            position
            for position in range(1, 2*self.size+1)
            if self.val[position] == value
        )

    #返回所有关联位置组，每组只返回一次
    def pairs(self):
        return tuple(
            (position, self.par[position])
            for position in range(1, 2*self.size+1)
            if self.par[position] > position
        )

    #返回魔女能够合法选择的交换来源
    def equiv_positions(self, position):
        partner = self.par[position]

        if partner == -1:
            return ()
        if partner == 0:
            return self.status_positions("U")
        if partner == position:
            return (position,)
        return (position, partner)

    #====================自动补全====================
    #剩余一个未知位置时直接确定。
    #剩余两个未知位置且牌值相同时分别确定, 否则建立关联。
    #魔女保留真实牌序, 玩家根据剩余牌值补全公开信息。

    #补全最后一个或两个未知位置
    def complete(self):
        unknown_count = len(self.unused)

        if unknown_count not in (1, 2):
            return

        unknown_positions = self.status_positions("U")

        if self.mode != "witch":
            for position, value in zip(unknown_positions, self.unused):
                self.val[position] = value

        if unknown_count == 1 or self.unused[0] == self.unused[1]:
            for position in unknown_positions:
                self.par[position] = position
        else:
            first, second = unknown_positions
            self.par[first] = second
            self.par[second] = first

        self.unused.clear()

    #====================翻牌更新====================
    #翻开未知牌时，从未知牌池中移除对应牌值。
    #翻开关联牌时，根据展示结果确定原关联位置的牌值。

    #公开指定位置的牌值并解除原有关联
    def expose(self, position, value):
        partner = self.par[position]

        if partner == -1:
            raise ValueError("不能翻开已移除位置")

        if partner == 0:
            self.unused.remove(value)
        elif partner != position:
            if self.val[partner] == value:
                self.val[partner] = self.val[position]
            self.par[partner] = partner

        self.val[position] = value
        self.par[position] = position

    #更新第一张牌的公开信息
    def update_first(self, position_first, value_first):
        self.expose(position_first, value_first)
        self.complete()

    #更新第二张牌并建立本回合的关联关系
    def update_second(self, position_first, position_second, value_second):
        self.expose(position_second, value_second)

        self.par[position_first] = position_second
        self.par[position_second] = position_first

        self.complete()

    #====================移除====================

    #标记成功配对的两个位置
    def remove(self, position_first, position_second):
        self.par[position_first] = -1
        self.par[position_second] = -1

    #====================状态复制====================

    #复制牌桌及其内部可变数据
    def copy(self):
        state = copy(self)

        state.val = self.val.copy()
        state.par = self.par.copy()
        state.unused = self.unused.copy()

        return state


#====================玩家接口====================
#玩家只能根据自身掌握的牌桌信息进行决策。
#翻牌结果由对局流程统一传入。

class Player:
    #初始化玩家视角及游戏目标
    def __init__(self, state, mode):
        self.state = state
        self.size = state.size
        self.mode = mode

    #====================选牌====================

    #选择本回合第一张牌
    def choose_first(self, candidates):
        raise NotImplementedError

    #根据第一张牌的展示结果选择第二张牌
    def choose_second(self, position_first, value_first, candidates):
        raise NotImplementedError

    #====================观察====================

    #记录第一张牌的展示结果
    def observe_first(self, position_first, value_first):
        self.state.update_first(position_first, value_first)

    #记录第二张牌的展示结果
    def observe_second(self, position_first, position_second, value_second):
        self.state.update_second(
            position_first,
            position_second,
            value_second
        )

    #====================回合结算====================

    #从玩家视角移除成功配对的位置
    def remove(self, position_first, position_second):
        self.state.remove(position_first, position_second)

    #结算本回合的配对结果
    def finish_turn(self, position_first, position_second, matched):
        if matched:
            self.remove(position_first, position_second)


#====================魔女接口====================
#魔女维护真实牌桌，根据游戏规则决定最终展示的牌值。

class Witch:
    #初始化真实牌桌及游戏目标
    def __init__(self, state, mode):
        self.state = state
        self.mode = mode

    #====================展示====================

    #读取指定位置的真实牌值
    def show(self, position):
        return self.state.val[position]

    #决定第一张牌的展示结果
    def show_first(self, position_first, candidates):
        raise NotImplementedError

    #决定第二张牌的展示结果
    def show_second(self, position_first, position_second, candidates):
        raise NotImplementedError

    #====================回合结算====================

    #从真实牌桌移除成功配对的位置
    def remove(self, position_first, position_second):
        self.state.remove(position_first, position_second)

    #结算本回合的配对结果
    def finish_turn(self, position_first, position_second, matched):
        if matched:
            self.remove(position_first, position_second)