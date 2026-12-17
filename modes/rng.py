from hashlib import blake2s
from secrets import randbits


#====================独立随机源====================

class RNG:
    MOD = 2147483647
    MUL = 48271

    #====================初始化====================

    def __init__(self,seed=None):
        self.seed = randbits(64) if seed is None else seed
        self.state = (self.seed-1)%(self.MOD-1)+1

    #派生独立随机源
    def fork(self,name):
        data = f"{self.seed}:{name}".encode()

        seed = int.from_bytes(
            blake2s(data).digest(),
            "big"
        )

        return RNG(seed)

    #====================基础随机====================

    def next(self):
        self.state = self.state*self.MUL%self.MOD

        return self.state

    def random(self):
        return (self.next()-1)/(self.MOD-1)

    def randrange(self,n):
        if not 0<n<self.MOD:
            raise ValueError("随机范围超出限制")

        limit = (self.MOD-1)//n*n

        while True:
            value = self.next()-1

            if value<limit:
                return value%n

    #====================序列随机====================

    def choice(self,values):
        if not values:
            raise IndexError("候选集合为空")

        return values[self.randrange(len(values))]

    def shuffle(self,values):
        for i in range(len(values)-1,0,-1):
            j = self.randrange(i+1)

            values[i],values[j] = values[j],values[i]

    def permutation(self,size):
        positions = list(range(1,size+1))

        self.shuffle(positions)

        return positions