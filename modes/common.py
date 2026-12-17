from copy import copy


#====================公共牌桌状态====================

class State:
    mode = None

    #====================初始化====================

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
            x for x in range(1,size+1)
            for _ in range(2)
        ]
        for position in range(1, 2*size+1):
            if self.val[position] > 0:
                self.unused.remove[self.val[position]]

    #====================基础查询====================

    def status_at(self, position):
        partner = self.par[position]

        if partner == -1:
            return "R"
        if partner == 0:
            return "U"
        if partner == position:
            return "D"
        else:
            return "P"

    #====================位置查询====================

    def active_positions(self):
        return tuple(
            i for i in range(1, 2*self.size+1)
            if self.par[i] != -1
        )

    def status_positions(self, status):
        return tuple(
            i for i in range(1, 2*self.size+1)
            if self.status_at(i) == status
        )

    def value_positions(self, value):
        return tuple(
            i for i in range(1, 2*self.size+1)
            if self.val[i] == value
        )

    def pairs(self):
        return tuple(
            (i, self.par[i])
            for i in range(1, 2*self.size+1)
            if self.par[i] > i
        )

    #返回合法交换来源
    def equiv_positions(self, position):
        partner = self.par[position]

        if partner == -1:
            return ()
        if partner == 0:
            return self.status_positions("U")
        if partner == position:
            return (position, )
        else:
            return (position, partner)

    #====================自动补全====================

    def complete(self):

        count = len(self.unused)
        if count not in (1,2):
            return
        unknown = self.status_positions("U")

        #公共记忆补入推断值
        if self.mode != "witch":
            for position, value in zip(unknown,self.unused):
                self.val[position] = value

        #一个未知位置补全为D
        #两个未知位置补全为P
        position_first, position_last = unknown[0], unknown[-1]
        self.par[position_first], self.par[position_last] = position_last, position_first

        self.unused.clear()

    #====================翻牌更新====================

    #解除原关联关系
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

    #第一张牌翻开后更新
    def update_first(self, position_first, value_first):
        self.expose(position_first, value_first)
        self.complete()

    #第二张牌翻开后更新
    def update_second(self, position_first, position_second, value_second):
        self.expose(position_second, value_second)
        self.par[position_first], self.par[position_second] = position_second, position_first
        self.complete()

    #====================移除====================

    def remove(self, position_first, position_second):
        self.par[position_first] = -1
        self.par[position_second] = -1

    #====================复制====================

    def copy(self):
        state = copy(self)

        state.val = self.val.copy()
        state.par = self.par.copy()
        state.unused = self.unused.copy()

        return state

#====================玩家接口====================

class Player:
    def __init__(self, state, mode):
        self.state = state
        self.size = state.size
        self.mode = mode

    #====================决策====================

    def choose_first(self, candidates):
        raise NotImplementedError

    def choose_second(self, position_first, value_first, candidates):
        raise NotImplementedError

    #====================观察====================

    def observe_first(self, position_first, value_first):
        self.state.update_first(position_first, value_first)

    def observe_second(self, position_first, position_second, value_second):
        self.state.update_second(position_first, position_second, value_second)

    #====================结算====================

    def remove(self, position_first, position_second):
        self.state.remove(position_first, position_second)

    def finish_turn(self, position_first, position_second, matched):
        if matched:
            self.remove(position_first, position_second)


#====================魔女接口====================

class Witch:
    def __init__(self,state,mode):
        self.state = state
        self.mode = mode

    #====================展示====================

    def show(self, position):
        return self.state.val[position]

    def show_first(self, position_first, candidates):
        raise NotImplementedError

    def show_second(self, position_first, position_second, candidates):
        raise NotImplementedError

    #====================结算====================

    def remove(self, position_first, position_second):
        self.state.remove(position_first, position_second)

    def finish_turn(self, position_first, position_second, matched):
        if matched:
            self.remove(position_first, position_second)