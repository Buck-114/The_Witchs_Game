from copy import copy


#====================公共牌桌状态====================

class State:
    #真实牌桌标识
    real = False

    #====================初始化====================

    def __init__(self,size,values=None,partners=None,unused=None):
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

        if unused is None:
            unused = (
                x
                for x in range(1,size+1)
                for _ in range(2)
            )

        self.unused = list(unused)

    #====================基础查询====================

    def value_at(self,i):
        return self.val[i]

    def partner_ind(self,i):
        return self.par[i]

    def partner_val(self,i):
        return self.val[self.par[i]]

    def status_at(self,i):
        j = self.par[i]

        if j==-1:
            return "R"

        if j==0:
            return "U"

        if j==i:
            return "D"

        return "P"

    #====================位置查询====================

    def unused_nums(self):
        return self.unused

    def active_positions(self):
        return tuple(
            i for i in range(1,2*self.size+1)
            if self.par[i]!=-1
        )

    def status_positions(self,status):
        return tuple(
            i for i in range(1,2*self.size+1)
            if self.status_at(i)==status
        )

    def value_positions(self,value):
        return tuple(
            i for i in range(1,2*self.size+1)
            if self.val[i]==value
        )

    def value_statuses(self,value):
        return tuple(
            self.status_at(i)
            for i in self.value_positions(value)
        )

    def pairs(self):
        return tuple(
            (i,self.par[i])
            for i in range(1,2*self.size+1)
            if self.par[i]>i
        )

    #返回合法交换来源
    def equiv_positions(self,i):
        j = self.par[i]

        if j==-1:
            return ()

        if j==0:
            return self.status_positions("U")

        if j==i:
            return (i,)

        return (i,j)

    #====================状态快照====================

    def snapshot(self):
        return (
            tuple(self.val[1:]),
            tuple(self.par[1:]),
            tuple(
                self.status_at(i)
                for i in range(1,2*self.size+1)
            )
        )

    #====================自动补全====================

    def complete(self):
        count = len(self.unused)

        if count not in (1,2):
            return

        unknown = self.status_positions("U")

        if len(unknown)!=count:
            raise ValueError("未知位置与剩余牌值数量不一致")

        #公共记忆补入推断值
        if not self.real:
            for i,x in zip(unknown,self.unused):
                self.val[i] = x

        #一个未知位置补全为D
        #两个未知位置补全为P
        a,b = unknown[0],unknown[-1]

        self.par[a],self.par[b] = b,a

        self.unused.clear()

    #====================翻牌更新====================

    #解除原关联关系
    def expose(self,i,x):
        j = self.par[i]

        if j==-1:
            raise ValueError("不能翻开已移除位置")

        if j==0:
            self.unused.remove(x)

        elif j!=i:
            if self.val[i]!=x:
                self.val[j] = self.val[i]

            self.par[j] = j

        self.val[i] = x
        self.par[i] = i

    #第一张
    def update_first(self,i,x):
        self.expose(i,x)
        self.complete()

    #第二张
    def update_second(self,a,b,y):
        self.expose(b,y)

        self.par[a],self.par[b] = b,a

        self.complete()

    #完整回合
    def update_full(self,a,x,b,y):
        self.update_first(a,x)
        self.update_second(a,b,y)

    #====================移除====================

    def remove(self,a,b):
        self.par[a] = -1
        self.par[b] = -1

    #====================复制====================

    def copy(self):
        state = copy(self)

        state.val = self.val.copy()
        state.par = self.par.copy()
        state.unused = self.unused.copy()

        return state


#兼容原有其他游戏模式
BoardState = State


#====================玩家接口====================

class Player:
    def __init__(self,state,mode):
        self.state = state
        self.size = state.size
        self.mode = mode

    #====================决策====================

    def choose_first(self,candidates):
        raise NotImplementedError

    def choose_second(self,a,x,candidates):
        raise NotImplementedError

    #====================观察====================

    def observe_first(self,i,x):
        self.state.update_first(i,x)

    def observe_second(self,a,b,y):
        self.state.update_second(a,b,y)

    #====================结算====================

    def remove(self,a,b):
        self.state.remove(a,b)

    def finish_turn(self,a,b,matched):
        if matched:
            self.remove(a,b)


#====================魔女接口====================

class Witch:
    def __init__(self,state,mode):
        self.state = state
        self.mode = mode

    #====================展示====================

    def show(self,i):
        return self.state.val[i]

    def show_first(self,i,candidates):
        raise NotImplementedError

    def show_second(self,a,b,candidates):
        raise NotImplementedError

    #====================结算====================

    def remove(self,a,b):
        self.state.remove(a,b)

    def finish_turn(self,a,b,matched):
        if matched:
            self.remove(a,b)