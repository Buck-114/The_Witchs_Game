from hashlib import blake2s
from secrets import randbits

class RNG:
    #====================初始化====================

    MOD = 2147483647
    MUL = 48271

    def __init__(self, seed: int | None = None):
        self.seed = randbits(64) if seed is None else seed
        self.state = (self.seed-1)%(self.MOD-1)+1

    #按用途派生种子, 不消耗当前随机序列
    def fork(self, name: str):
        data = f"{self.seed}:{name}".encode()
        return RNG(int.from_bytes(blake2s(data).digest(),"big"))

    #====================基础随机====================

    #生成下一个随机整数
    def next(self) -> int:
        self.state = self.state*self.MUL%self.MOD
        return self.state

    #生成[0,1)随机数
    def random(self) -> float:
        return (self.next()-1)/(self.MOD-1)

    #生成[0,n)随机整数, 拒绝采样消除取模偏差
    def randrange(self, n: int) -> int:
        if not 0 < n < self.MOD:
            raise ValueError("随机范围超出限制")
        limit = (self.MOD-1)//n*n
        while True:
            value = self.next()-1
            if value < limit:
                return value%n

    #====================序列随机====================

    #随机选择一个元素
    def choice(self, values):
        if not values:
            raise IndexError("候选集合为空")
        return values[self.randrange(len(values))]

    #Fisher-Yates洗牌
    def shuffle(self, values: list) -> None:
        for i in range(len(values)-1,0,-1):
            j = self.randrange(i+1)
            values[i],values[j] = values[j],values[i]

    #生成1至size的随机排列
    def permutation(self, size: int) -> list[int]:
        positions = list(range(1,size+1))
        self.shuffle(positions)
        return positions