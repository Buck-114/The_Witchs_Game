#benchmark.py
#放置于项目根目录, 与main.py同级
#运行方式: python benchmark.py

import csv
import os
import time
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from math import ceil
from pathlib import Path
from statistics import mean,median,pstdev
from modes.rng import RNG
from modes.classic.player import ClassicPlayerState,ClassicGreedyPlayer,ClassicStrongFullGreedyPlayer,Explore
from modes.classic.witch import ClassicWitchState,ClassicEvaluationWitch

#====================基础配置====================

#测试模式
MODES = ("single","full")

#测试牌组
PAIRS = (4,8,12,18,22)

#全部前端牌组
#PAIRS = (2,3,4,5,6,7,8,9,12,15,18,20,22)

#每组参数测试局数
GAMES = 30

#起始种子
SEED = 0

#异常对局检测上限
MAX_TURNS = 2000

#并行进程数
WORKERS = max(1,min(8,(os.cpu_count() or 2)-1))

#输出目录
OUTPUT = Path("results/classic")

#测试项目
#player: 玩家遗忘参数拉表
#witch: 魔女决策参数拉表
#matrix: 双方难度交叉拉表
TASKS = ("player","witch","matrix")

#====================玩家参数====================

#长期记忆槽
SLOTS = (2,4,6,8)

#短期记忆时长
LIMITS = (0,1,2,3,5)

#短期记忆遗忘概率
PROBS = (0,.1,.2,.4)

#玩家拉表时使用的魔女
PLAYER_TARGETS = ("D1","D5")

#====================魔女参数====================

#回合末交换概率
SWAPS = (0,.1,.2,.3,.4,.5,.6,.7,.8,.9,1)

#搜索决策失误概率
BLUNDERS = (0,.1,.2,.3,.4,.5,.6,.7,.8,.9,1)

#====================难度初始配置====================

#仅用于交叉测试, 后续根据拉表结果调整
#玩家参数格式为(slots,limit,prob)
#None表示普通完全记忆
#strong表示强化完全记忆
PLAYERS = {
    "single":(
        (2,0,0),
        (2,1,.4),
        (4,2,.2),
        (6,3,.1),
        None
    ),
    "full":(
        (2,0,0),
        (2,1,.4),
        (4,2,.2),
        None,
        "strong"
    )
}

#plain表示回合末交换
#search表示MaxMinMax搜索
WITCHES = {
    "D1":("plain",0),
    "D2":("plain",.5),
    "D3":("search",.5),
    "D4":("search",.2),
    "D5":("search",0)
}

#====================探索统计====================

class CountExplore(Explore):
    #====================初始化====================

    def __init__(self, size: int, rng: RNG):
        super().__init__(size,rng)
        self.cycles = 0
        self.empty = 0
        self.matches = 0
        self.start = 0
        self.started = False

    #====================探索====================

    #统计完整排列及不含消除的排列
    def choose(self, candidates: tuple[int,...]) -> int:
        available = set(candidates)
        if not available or min(available)<1 or max(available)>self.size:
            raise ValueError("探索候选位置无效")
        while True:
            if not self.positions:
                if self.started:
                    self.finish_cycle()
                self.positions = self.rng.permutation(self.size)
                self.start = self.matches
                self.started = True
            position = self.positions.pop()
            if position in available:
                return position

    #结束探索周期
    def finish_cycle(self) -> None:
        self.cycles += 1
        self.empty += self.matches == self.start
        self.started = False

#====================魔女测试接口====================

class TestWitch(ClassicEvaluationWitch):
    #====================初始化====================

    def __init__(self, state: ClassicWitchState, mode: str, seed: int, kind: str, rate: float):
        super().__init__(state,mode,seed)
        root = RNG(seed)
        self.rng = root.fork("witch")
        self.gate = root.fork("gate")
        self.action = root.fork("action")
        self.kind = kind
        self.rate = rate
        self.decisions = 0
        self.blunders = 0
        self.swaps = 0

    #====================失误判定====================

    #仅在存在多个合法候选位置时进行失误判定
    def mistake(self, candidates: tuple[int,...]) -> bool:
        if len(candidates)<2:
            return False
        self.decisions += 1
        if self.gate.random()<self.rate:
            self.blunders += 1
            return True
        return False

    #====================翻牌决策====================

    #展示第一张牌
    def show_first(self, position_first: int, candidates: tuple[int,...]) -> int:
        if self.kind == "search":
            if not self.mistake(candidates):
                return super().show_first(position_first,candidates)
            position_swap = self.action.choice(candidates)
            self.state.swap(position_first,position_swap)
        value_first = self.show(position_first)
        self.state.update_first(position_first,value_first)
        return value_first

    #展示第二张牌
    def show_second(self, position_first: int, position_second: int, candidates: tuple[int,...]) -> int:
        if self.kind == "search":
            if not self.mistake(candidates):
                return super().show_second(position_first,position_second,candidates)
            position_swap = self.action.choice(candidates)
            self.state.swap(position_second,position_swap)
        value_second = self.show(position_second)
        self.state.update_second(position_first,position_second,value_second)
        return value_second

    #====================回合结算====================

    #普通魔女仅在配对失败后尝试交换本轮两张牌
    def finish_turn(self, first: int, second: int, matched: bool) -> None:
        if self.kind == "plain" and not matched and self.gate.random()<self.rate:
            self.state.swap(first,second)
            self.swaps += 1
        super().finish_turn(first,second,matched)

#====================参数生成====================

#生成所有测试配置
def configs(mode: str, n: int):
    #玩家遗忘参数
    if "player" in TASKS:
        for target in PLAYER_TARGETS:
            for slots,limit,prob in product(SLOTS,LIMITS,PROBS):
                #排除超出牌组大小的长期记忆槽
                if slots>2*n:
                    continue
                #limit为0时所有未刷新短期记忆直接失效
                if limit==0 and prob!=0:
                    continue
                #长期记忆槽已覆盖全部位置时无需重复测试
                if slots==2*n and (limit!=0 or prob!=0):
                    continue
                yield "player","memory",(slots,limit,prob),target,WITCHES[target]
            #普通完全记忆基准组
            yield "player","classic",None,target,WITCHES[target]
            #强化完全记忆基准组
            if mode=="full":
                yield "player","strong","strong",target,WITCHES[target]
    #魔女决策参数
    if "witch" in TASKS:
        for rate in SWAPS:
            yield "witch","classic",None,"plain",("plain",rate)
        for rate in BLUNDERS:
            yield "witch","classic",None,"search",("search",rate)
    #双方难度交叉测试
    if "matrix" in TASKS:
        for difficulty,params in enumerate(PLAYERS[mode],1):
            if isinstance(params,tuple):
                slots,limit,prob = params
                params = (min(slots,2*n),limit,prob)
            for target,witch in WITCHES.items():
                yield "matrix",f"D{difficulty}",params,target,witch

#====================对局初始化====================

#初始化牌组
def create_deck(n: int, seed: int) -> list[int]:
    rng = RNG(seed).fork("deck")
    values = [i for i in range(1,n+1) for _ in range(2)]
    rng.shuffle(values)
    return [0]+values

#初始化玩家
def create_player(n: int, mode: str, seed: int, params):
    state = ClassicPlayerState(n)

    if params=="strong":
        player = ClassicStrongFullGreedyPlayer(state,seed=seed)

    elif params is None:
        player = ClassicGreedyPlayer(state,mode,seed=seed)

    else:
        if len(params)==3:
            p,limit,prob = params
            d = 1
        else:
            p,d,limit,prob = params

        player = ClassicGreedyPlayer.from_difficulty(
            state,mode,
            P_slots=p,
            D_slots=d,
            limit=limit,
            prob=prob,
            seed=seed
        )

    player.explore = CountExplore(n,RNG(seed).fork("explore"))
    return player

#初始化魔女
def create_witch(n: int, mode: str, seed: int, kind: str, rate: float):
    values = create_deck(n,seed)
    state = ClassicWitchState(n,values)
    return TestWitch(state,mode,seed,kind,rate)

#====================状态检查====================

def check_state(player, witch) -> None:
    state = player.state
    board = witch.state
    forget = player.forget

    #双方剩余位置一致
    if state.active_positions()!=board.active_positions():
        raise RuntimeError("双方剩余位置不一致")

    #未访问数组长度一致
    if len(state.unused)!=state.par[1:].count(0):
        raise RuntimeError("未访问数组长度异常")

    #未访问数组值合法
    if 0 in state.unused:
        raise RuntimeError("未访问数组中存在0")

    #配对关系对称
    for position in range(1,2*state.size+1):
        partner = state.par[position]
        if partner>0 and state.par[partner]!=position:
            raise RuntimeError(f"配对关系异常 {position} {partner}")

    if forget is None:
        return

    #长期记忆槽数量一致
    if forget.slot_cnt!=forget.types.count("long"):
        raise RuntimeError("长期记忆槽计数异常")

    if not 0<=forget.slot_cnt<=forget.slots:
        raise RuntimeError("长期记忆槽数量越界")

    #认知与记忆模型一致
    for position in range(1,2*state.size+1):
        if forget.memories[position]!=(state.par[position]>0):
            raise RuntimeError(f"记忆状态异常 {position}")

#====================单局测试====================

def play(mode: str, n: int, seed: int, params, kind: str, rate: float):
    player = create_player(n,mode,seed,params)
    witch = create_witch(n,mode,seed,kind,rate)
    explore = player.explore
    board = witch.state

    #case统计
    counts = Counter()
    waits = defaultdict(list)
    pending = []

    #回合统计
    last = 0
    longest = 0
    done = False

    #记忆统计
    forgotten = 0
    memory_total = 0
    long_total = 0
    short_total = 0

    for turn in range(1,MAX_TURNS+1):
        #选择第一张牌
        active = board.active_positions()
        first = player.choose_first(active)
        first_case = player.case

        #展示第一张牌
        candidates = board.equiv_positions(first)
        first_value = witch.show_first(first,candidates)
        player.observe_first(first,first_value)

        #选择第二张牌
        candidates = tuple(i for i in active if i!=first)
        second = player.choose_second(first,first_value,candidates)
        second_case = player.case

        #展示第二张牌
        candidates = board.equiv_positions(second)
        second_value = witch.show_second(first,second,candidates)
        player.observe_second(first,second,second_value)

        #配对判定
        matched = first_value==second_value

        #记录结算前已知位置
        if player.forget is not None:
            before = {
                i for i in range(1,2*n+1)
                if player.forget.memories[i]
            }

        #双方结算
        player.finish_turn(first,second,matched)
        witch.finish_turn(first,second,matched)

        #统计记忆变化
        if player.forget is not None:
            forget = player.forget
            if matched:
                before.discard(first)
                before.discard(second)
            forgotten += sum(
                not forget.memories[i]
                for i in before
            )
            memory_total += sum(forget.memories)
            long_total += forget.slot_cnt
            short_total += forget.types.count("short")
        else:
            memory_total += sum(
                player.state.par[i]>0
                for i in range(1,2*n+1)
            )

        #记录case
        counts.update((first_case,second_case))
        pending.append((turn,first_case,second_case))

        #统计最长消除间隔
        longest = max(longest,turn-last)

        #统计case至下一次消除所需的追加回合
        if matched:
            explore.matches += 1
            last = turn
            for start,case1,case2 in pending:
                waits[case1].append(turn-start)
                waits[case2].append(turn-start)
            pending.clear()

        #结算完整探索周期
        if explore.started and not explore.positions:
            explore.finish_cycle()

        #检查状态
        try:
            check_state(player,witch)
        except RuntimeError as exc:
            raise RuntimeError(
                f"{exc} mode={mode} n={n} seed={seed} "
                f"params={params} witch={kind} rate={rate} turn={turn}"
            ) from exc

        #结束判定
        if matched and (mode=="single" or explore.matches==n):
            done = True
            break

    #单局结果
    row = (
        seed,
        turn,
        int(done),
        explore.matches,
        longest,
        explore.cycles,
        explore.empty,
        witch.decisions,
        witch.blunders,
        witch.swaps,
        forgotten,
        round(memory_total/turn,4),
        round(long_total/turn,4),
        round(short_total/turn,4)
    )
    return row,counts,waits

#====================统计计算====================

#最近秩分位数
def quantile(values, q: float):
    if not values:
        return ""
    return values[ceil(len(values)*q)-1]

#安全除法
def ratio(a, b):
    return round(a/b,6) if b else 0

#平均值
def average(values):
    return round(mean(values),4) if values else ""

#单组参数测试
def batch(job):
    mode,n,params,witch = job
    rows = []
    counts = Counter()
    waits = defaultdict(list)
    start_time = time.perf_counter()

    #遍历相同种子组
    for seed in range(SEED,SEED+GAMES):
        row,cases,delay = play(mode,n,seed,params,*witch)
        rows.append(row)
        counts.update(cases)
        for case,values in delay.items():
            waits[case].extend(values)

    elapsed = time.perf_counter()-start_time

    #仅使用正常结束的对局统计回合分布
    turns = sorted(row[1] for row in rows if row[2])

    #总体统计
    stats = [
        len(rows),
        len(turns),
        len(rows)-len(turns),
        ratio(len(rows)-len(turns),len(rows))
    ]

    #回合统计
    if turns:
        stats.extend([
            average(turns),
            median(turns),
            round(pstdev(turns),4),
            min(turns),
            quantile(turns,.9),
            quantile(turns,.95),
            quantile(turns,.99),
            max(turns),
            round(mean(turns)/n,4)
        ])
    else:
        stats.extend([""]*9)

    #极端情况
    longest = max(rows,key=lambda row:row[1])
    stats.extend([
        longest[0],
        max(row[4] for row in rows)
    ])

    #探索统计
    cycles = sum(row[5] for row in rows)
    empty = sum(row[6] for row in rows)
    stats.extend([
        cycles,
        empty,
        ratio(empty,cycles)
    ])

    #魔女统计
    decisions = sum(row[7] for row in rows)
    blunders = sum(row[8] for row in rows)
    swaps = sum(row[9] for row in rows)
    stats.extend([
        decisions,
        blunders,
        ratio(blunders,decisions),
        swaps
    ])

    #记忆统计
    stats.extend([
        average([row[10] for row in rows]),
        average([row[11] for row in rows]),
        average([row[12] for row in rows]),
        average([row[13] for row in rows])
    ])

    #耗时统计
    stats.extend([
        round(elapsed,4),
        round(elapsed/len(rows),6)
    ])

    #case统计
    details = []
    for case,total in sorted(counts.items()):
        values = sorted(waits[case])
        details.append((
            case,
            total,
            total-len(values),
            values.count(0),
            ratio(values.count(0),total),
            average(values),
            quantile(values,.95),
            max(values,default="")
        ))

    return job,stats,rows,details

#====================文件输出====================

BASE_HEADER = (
    "测试项目",
    "模式",
    "牌对数",
    "玩家",
    "slots",
    "limit",
    "prob",
    "魔女",
    "魔女类型",
    "交换率或失误率"
)

SUMMARY_HEADER = BASE_HEADER+(
    "总局数",
    "完成局数",
    "超限局数",
    "超限率",
    "平均回合",
    "中位回合",
    "标准差",
    "最少回合",
    "P90",
    "P95",
    "P99",
    "最大回合",
    "平均回合除以牌对数",
    "最长对局种子",
    "最长消除间隔",
    "完整探索周期数",
    "无消除探索周期数",
    "无消除探索周期占比",
    "可随机决策次数",
    "随机决策分支次数",
    "实际随机分支率",
    "回合末交换次数",
    "平均每局净遗忘位置数",
    "平均记忆位置数",
    "平均长期记忆数",
    "平均短期记忆数",
    "总耗时秒",
    "平均每局耗时秒"
)

GAME_HEADER = BASE_HEADER+(
    "seed",
    "回合数",
    "正常完成",
    "消除对数",
    "最长消除间隔",
    "完整探索周期数",
    "无消除探索周期数",
    "可随机决策次数",
    "随机决策分支次数",
    "回合末交换次数",
    "净遗忘位置数",
    "平均记忆位置数",
    "平均长期记忆数",
    "平均短期记忆数"
)

CASE_HEADER = BASE_HEADER+(
    "case",
    "触发次数",
    "未观察到后续消除次数",
    "当回合消除次数",
    "当回合消除率",
    "平均追加回合",
    "追加回合P95",
    "最大追加回合"
)

#创建CSV文件
def open_csv(name: str):
    return (OUTPUT/name).open("w",encoding="utf-8-sig",newline="")

#====================批量拉表====================

def main():
    OUTPUT.mkdir(parents=True,exist_ok=True)

    #合并重复测试配置
    jobs = defaultdict(list)

    for n,mode in product(PAIRS,MODES):
        for task,label,params,target,witch in configs(mode,n):
            memory = params if isinstance(params,tuple) else ("","","")
            key = (mode,n,params,witch)
            prefix = (task,mode,n,label,*memory,target,*witch)
            jobs[key].append(prefix)

    total = len(jobs)
    start_time = time.perf_counter()

    print("="*60)
    print(f"测试项目 {TASKS}")
    print(f"测试模式 {MODES}")
    print(f"牌组规模 {PAIRS}")
    print(f"每组局数 {GAMES}")
    print(f"独立参数组数 {total}")
    print(f"预计对局数 {total*GAMES}")
    print(f"并行进程数 {WORKERS}")
    print(f"输出目录 {OUTPUT.resolve()}")
    print("="*60)

    with open_csv("summary.csv") as a,open_csv("games.csv") as b,open_csv("cases.csv") as c:
        summary = csv.writer(a)
        raw = csv.writer(b)
        cases = csv.writer(c)

        #写入表头
        summary.writerow(SUMMARY_HEADER)
        raw.writerow(GAME_HEADER)
        cases.writerow(CASE_HEADER)

        #并行测试
        with ProcessPoolExecutor(max_workers=WORKERS) as pool:
            for index,result in enumerate(pool.map(batch,jobs,chunksize=1),1):
                job,stats,rows,details = result
                mode,n,params,witch = job

                #写入测试结果
                for prefix in jobs[job]:
                    summary.writerow((*prefix,*stats))
                    raw.writerows((*prefix,*row) for row in rows)
                    cases.writerows((*prefix,*row) for row in details)

                #保存当前进度
                a.flush()
                b.flush()
                c.flush()

                #进度显示
                elapsed = time.perf_counter()-start_time
                remaining = elapsed/index*(total-index)
                progress = index/total*100

                print(
                    f"[{index}/{total}] "
                    f"{progress:6.2f}% | "
                    f"{mode:6s} | "
                    f"n={n:2d} | "
                    f"player={str(params):18s} | "
                    f"witch={str(witch):18s} | "
                    f"avg={str(stats[4]):8s} | "
                    f"max={str(stats[11]):4s} | "
                    f"timeout={stats[2]} | "
                    f"ETA={remaining/60:.1f}min",
                    flush=True
                )

    elapsed = time.perf_counter()-start_time

    print("="*60)
    print("全部测试完成")
    print(f"总耗时 {elapsed/60:.2f} min")
    print(f"汇总结果 {OUTPUT/'summary.csv'}")
    print(f"逐局结果 {OUTPUT/'games.csv'}")
    print(f"策略统计 {OUTPUT/'cases.csv'}")
    print("="*60)

if __name__ == "__main__":
    main()