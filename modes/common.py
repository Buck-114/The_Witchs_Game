import random

class BoardState:
    #====================初始化====================
    
    #约定: 
    #val中存储一副可能值, par中存储配对状态标识值, unused中存储所有未访问值
    #若par==-1表示移除, par==0表示未访问, par指向表示确定, par指向其余下标表示与之配对

    def __init__(self, size: int, values: list[int], partners: list[int], unused: list[int]):
        self.size = size
        self.val = list(values)
        self.par = list(partners)
        self.unused = list(unused)

    #====================查询====================

    #数值查询
    def value_at(self, position: int) -> int:
        return self.val[position]

    #配对点下标查询
    def partner_ind(self, position: int) -> int:
        return self.par[position]

    #配对点值查询
    def partner_val(self, position: int) -> int:
        return self.val[self.par[position]]

    #状态码查询
    def status_at(self, position: int) -> str:
        if self.par[position] == -1:
            return "R"
        if self.par[position] == position:
            return "D"
        if self.par[position] == 0:
            return "U"
        else:
            return "P"

    #====================返回_基础====================
    
    #返回未访问数列表
    def unused_nums(self) -> list[int]:
        return self.unused

    #返回剩余牌下标组
    def active_positions(self) -> tuple[int, ...]:
        return tuple(
            i for i in range(1, 2*self.size+1)
            if self.par[i] != -1
        )
    
    #返回对应状态码下标组
    def status_positions(self, status: str) -> tuple[int, ...]:
        return tuple(
            i for i in range(1, 2*self.size+1)
            if self.status_at(i) == status
        )

    #返回对应值下标组
    def value_positions(self, value: int) -> tuple[int, ...]:
        return tuple(
            i for i in range(1, 2*self.size+1)
            if self.val[i] == value
        )

    #返回对应值状态码组
    def value_statuses(self, value: int) -> tuple[str, ...]:
        positions = self.value_positions(value)
        return tuple(self.status_at(position)
                     for position in positions)

    #返回所有值二元组
    def pairs(self) -> tuple[tuple[int, int], ...]:
        return tuple(
            (i, self.par[i]) for i in range(1, 2*self.size+1)
            if self.par[i] > i
        )

    #返回所有等价点
    def equiv_positions(self, position: int) -> tuple[int, ...]:
        status = self.status_at(position)
        if status == "D":
            return (position,)
        if status == "P":
            return (position, self.par[position])
        if status == "U":
            return self.status_positions("U")
        return ()


    #返回状态快照
    def snapshot(self) -> tuple[tuple[int, ...], tuple[int, ...]]:
        return (tuple(self.val[1:]), 
                tuple(self.par[1:]), 
                tuple(self.status_at(position)
                      for position in range(1, 2*self.size+1)))


    #====================返回_贪心====================

    #返回N情形的所有下标元组
    #返回格式为(U, )
    def caseN_positions(self) -> tuple[tuple[int], ...]:
        return tuple((position, ) 
                     for position in self.status_positions("U"))

    #返回D(X)D(X)情形的所有下标元组
    #返回格式为(D(X), D(X))
    def caseDxDx_positions(self) -> tuple[tuple[int, int], ...]:
        return tuple(self.value_positions(value) 
                     for value in range(1, self.size+1)
                     if self.value_statuses(value) == ("D", "D"))

    #返回P1(XY)P2(XY)情形的所有下标元组
    #返回格式为(P1(X), P1(Y), P2(X), P2(Y))
    def casePxyPxy_positions(self) -> tuple[tuple[int, int, int, int], ...]:
        res = []
        for value in range(1, self.size+1):
            statuses = self.value_statuses(value)
            if statuses == ("P", "P"):
                positions = self.value_positions(value)
                position1, position2 = positions
                if self.val[self.par[position1]] == self.val[self.par[position2]]:
                    res.append(positions)
        return tuple(res)

    #P(XY)系列

    #返回P(XY)D(X)D(Y)情形的所有下标元组
    #返回格式为(P(X), P(Y))
    def casePxyDxDy_positions(self) -> tuple[tuple[int, int], ...]:
        res=[]
        target = (("D", "P"), ("P", "D"))
        for position_x, position_y in self.pairs():
            x, y = self.val[position_x], self.val[position_y]
            statuses_x, statuses_y = self.value_statuses(x), self.value_statuses(y)
            if statuses_x in target and statuses_y in target:
                res.append((position_x, position_y))
        return tuple(res)

    #返回P(XY)D(X)P(Y)情形的所有下标元组
    #返回格式为(P(X), P(Y))
    def casePxyDxPy_positions(self) -> tuple[tuple[int, int], ...]:
        res = []
        target = ((("D", "P"), ("P", "P")), (("P", "D"), ("P", "P")), (("P", "P"), ("D", "P")), (("P", "P"), ("P", "D")))
        for position_x, position_y in self.pairs():
            x, y = self.val[position_x], self.val[position_y]
            statuses_x, statuses_y = self.value_statuses(x), self.value_statuses(y)
            if (statuses_x, statuses_y) in target:
                res.append((position_x, position_y))
        return tuple(res)

    #返回P(XY)P(X)P(Y)情形的所有下标元组
    #返回格式为(P(X), P(Y))
    def casePxyPxPy_positions(self) -> tuple[tuple[int, int], ...]:
        res=[]
        target = ("P", "P")
        for position_x, position_y in self.pairs():
            x, y = self.val[position_x], self.val[position_y]
            statuses_x, statuses_y = self.value_statuses(x), self.value_statuses(y)
            if statuses_x == target and statuses_y == target:
                res.append((position_x, position_y))
        return tuple(res)

    #返回P(XY)D(X)情形的所有下标元组
    #返回格式为(D(X), P(X))
    def casePxyDx_positions(self) -> tuple[tuple[int, int], ...]:
        res=[]
        target = (("D", "P"), ("P", "D"))
        for position_x, position_y in self.pairs():
            x, y = self.val[position_x], self.val[position_y]
            statuses_x, statuses_y = self.value_statuses(x), self.value_statuses(y)
            if statuses_x in target or statuses_y in target:
                res.append((position_x, position_y))
        return tuple(res)
    
    #返回P(XY)P(X)情形的所有下标元组
    #返回格式为(P(X), P(Y))
    def casePxyPx_positions(self) -> tuple[tuple[int, int], ...]:
        res=[]
        target = ("P", "P")
        for position_x, position_y in self.pairs():
            x, y = self.val[position_x], self.val[position_y]
            statuses_x, statuses_y = self.value_statuses(x), self.value_statuses(y)
            if statuses_x == target:
                res.append((position_x, position_y))
            if statuses_y == target:
                res.append((position_y, position_x))
        return tuple(res)


    #按返回贪心情形和对应的位置元组
    def greedy_case_positions(self):
        return {
            "caseDxDx": self.caseDxDx_positions(),
            "casePxyDxDy": self.casePxyDxDy_positions(),
            "casePxyPxy": self.casePxyPxy_positions(),
            "casePxyDxPy": self.casePxyDxPy_positions(),
            "casePxyDx": self.casePxyDx_positions(),
            "casePxyPxPy": self.casePxyPxPy_positions(),
            "casePxyPx": self.casePxyPx_positions(),
            "caseN": self.caseN_positions(), 
        }

    #返回评估函数所需特征向量
    def feature_vector(self):
        return (
            1.0,
            float(len(self.status_positions("R"))),
            float(len(self.status_positions("D"))),
            float(len(self.status_positions("P"))),
            float(len(self.status_positions("U"))),
            float(len(self.caseDxDx_positions())),
            float(len(self.casePxyPxy_positions())),
            float(len(self.casePxyDxDy_positions())),
            float(len(self.casePxyDxPy_positions())),
            float(len(self.casePxyPxPy_positions())),
            float(len(self.casePxyDx_positions())),
            float(len(self.casePxyPx_positions())),
        )

    #====================更新====================

    #充足条件自动补全
    def complete(self) -> None:
        count = len(self.unused)
        if count not in (1, 2):
            return

        unknown = self.status_positions("U")
        #仅剩余一个数时补全为D
        if count == 1:
            position, = unknown
            self.val[position] = self.unused[0]
            self.par[position] = position
        #仅剩余两个数时补全为P
        else:
            first, second = unknown
            self.val[first], self.val[second] = self.unused
            self.par[first], self.par[second] = second, first

        self.unused.clear()

    #翻开第一张牌立即更新(与下一个配对使用)
    def update_first(self, position_first: int, value_first: int) -> None:
        #更新未访问数组
        if self.par[position_first] == 0:
             self.unused.remove(value_first)

        #仅P状态存在需要更新的旧配对点
        partner = self.par[position_first]
        if partner > 0 and partner != position_first:
            if value_first != self.val[position_first]:
                self.val[partner] = self.val[position_first]
            self.par[partner] = partner

        #更新自身的值并暂时设置状态码为D
        self.val[position_first], self.par[position_first] = value_first, position_first

        #尝试补全
        self.complete()
        

    #翻开第二张牌立即更新(与上一个配对使用)
    def update_second(self, position_first: int, position_second: int, value_second: int) -> None:
        #更新未访问数组
        if self.par[position_second] == 0:
             self.unused.remove(value_second)

        #仅P状态存在需要更新的旧配对点
        partner = self.par[position_second]
        if partner > 0 and partner != position_second:
            if value_second != self.val[position_second]:
                self.val[partner] = self.val[position_second]
            self.par[partner] = partner

        #更新自身的值并将本轮两张牌配对
        self.val[position_second] = value_second
        self.par[position_first], self.par[position_second] = position_second, position_first

        #尝试补全
        self.complete()

    #翻开两张牌后一并更新
    def update_full(self, position_first: int, value_first: int, position_second: int, value_second: int) -> None:
        #更新未访问数组
        if self.par[position_first] == 0:
             self.unused.remove(value_first)
        if self.par[position_second] == 0:
             self.unused.remove(value_second)

        #更新配对点的值
        if value_first != self.val[position_first]:
                    self.val[self.par[position_first]] = self.val[position_first]
        if value_second != self.val[position_second]:
                    self.val[self.par[position_second]] = self.val[position_second]

        #更新配对点状态码为D
        self.par[self.par[position_first]] = self.par[position_first]
        self.par[self.par[position_second]] = self.par[position_second]

        #更新本轮翻开牌的值并配对
        self.val[position_first], self.val[position_second] = value_first, value_second
        self.par[position_first], self.par[position_second] = position_second, position_first

        #尝试补全
        self.complete

    #移除两张牌
    def remove(self, position_first: int, position_second: int) -> None:
        self.par[position_first], self.par[position_second] = -1, -1

    #====================复制====================
    def copy(self) -> "BoardState": 
        copy = BoardState(self.size, self.val, self.par, self.unused)
        return copy

class Forget:
    #====================初始化====================

    #约定
    #存储一个bool数组, 表示此处是否留有记忆, 整体更新遗忘状态
    #存储一个状态数组, 表示此处的记忆类型(long_term_memory, short_term_memory)
    #存储一个值数组, 表示此处的记忆距离上次访问已有多久未更新
    #slots: 长期记忆槽位数, 代表此记忆永不遗忘
    #limit: 短期记忆时间, 所有短期记忆超过此时长未更新直接弃置
    #prob: 以上两种情形均未触发时, 单次更新丢失记忆的概率

    def __init__(self, size: int, slots: int, limit: int, prob: float):
        self.size = size
        self.memories = [False]*(2*size+1)
        self.types = [None]*(2*size+1)
        self.times = [0]*(2*size+1)
        self.slots = slots
        self.slot_cnt = 0
        self.limit = limit
        self.prob = prob

    def push(self, position: int) -> None:
        if self.memories[position]:
            if self.slot_cnt <= self.slots:
                self.types[position] = "long"
                self.slots_cnt += 1
            else:
                self.types[position] = "short"
            self.memories[position] = True
        self.times[position] = 0

    def pop(self, position: int) -> None:
        if self.types[position] == "long":
            self.slots_cnt += 1
        self.memories[position] = False
        self.types[position] = None
        self.times[position] = 0

    def update(self, position_first: int, position_second: int) -> None:
        for position in range(1, 2*self.size+1):
            if self.memories[position]:
                if self.types[position] == "long":
                    continue
                else:
                    if self.times[position] >= self.limit:
                        self.pop(position)
                    else:
                        self.times[position] += 1
                        if random.random() > self.prob:
                            self.pop(position)
        self.push(position_first)
        self.push(position_second)        

if __name__ == "__main__":
    pass