"""Classic 强Bot下半回合策略对拍。"""
import argparse
import copy
import csv
import os
import random
import time

from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor,as_completed
from math import ceil
from pathlib import Path
from statistics import mean

from modes.classic.player import (
    ClassicPlayerState,
    ClassicStrongFullGreedyPlayer
)
from modes.classic.witch import (
    ClassicWitchState,
    ClassicEvaluationWitch
)

#====================基础配置====================

#残局初始牌对数
PAIRS = (3,4,5,6,8,10,12)

#每种规模及生成方式的样本数
SAMPLES = 1000

#随机种子
SEED = 0

#并行进程数
WORKERS = max(1,min(12,(os.cpu_count() or 2)-1))

#单个任务样本数
BATCH_SIZE = 50

#浮点误差
EPS = 1e-9

#输出目录
OUTPUT = Path("results_second")

#残局生成方式
SOURCES = ("random","greedy")

#待测策略
POLICIES = ("old","dynamic","local")

#Case顺序
CASES = (
    "caseDxDx",
    "casePxyDxDy",
    "casePxyPxy",
    "casePxyPxPy",
    "casePxyPx",
    "caseN",
    "casePxyDxPy",
    "casePxyDx"
)

#====================基础工具====================

def average(values):
    return round(mean(values),8) if values else 0

def ratio(a,b):
    return round(a/b,8) if b else 0

def quantile(values,q):
    if not values:
        return 0
    values = sorted(values)
    return values[max(0,ceil(len(values)*q)-1)]

def format_time(seconds):
    seconds = int(seconds)
    h,seconds = divmod(seconds,3600)
    m,s = divmod(seconds,60)
    return f"{h:02d}:{m:02d}:{s:02d}"

#稳定生成独立种子
def make_seed(n,source,index):
    return (
        SEED*1000000000
        +n*10000000
        +SOURCES.index(source)*1000000
        +index
    )

#====================残局生成====================

#创建初始牌局
def create_board(n,seed):
    rng = random.Random(seed)

    values = [
        i
        for i in range(1,n+1)
        for _ in range(2)
    ]

    rng.shuffle(values)

    player = ClassicStrongFullGreedyPlayer(
        ClassicPlayerState(n),
        seed=seed
    )

    board = ClassicWitchState(n,[0]+values)

    return player,board,rng

#随机执行一次合法的魔女展示
def reveal(board,position,rng,first=None):
    candidates = board.equiv_positions(position)

    source = rng.choice(candidates)
    board.swap(position,source)

    value = board.val[position]

    if first is None:
        board.update_first(position,value)
    else:
        board.update_second(first,position,value)

    return value

#随机执行完整回合
def random_turn(player,board,rng,source):
    active = board.active_positions()

    #选择第一张牌
    if source=="greedy":
        first = player.choose_first(active)
    else:
        first = rng.choice(active)

    x = reveal(board,first,rng)
    player.observe_first(first,x)

    #选择第二张牌
    candidates = tuple(i for i in active if i!=first)

    if source=="greedy":
        second = player.choose_second(first,x,candidates)
    else:
        second = rng.choice(candidates)

    y = reveal(board,second,rng,first)
    player.observe_second(first,second,y)

    #结算
    matched = x==y
    player.finish_turn(first,second,matched)

    if matched:
        board.remove(first,second)

#生成合法随机残局
def generate(n,seed,source):
    player,board,rng = create_board(n,seed)

    #随机选择推进深度
    depth = rng.randint(1,3*n)

    #保存沿途合法状态
    states = [
        (copy.deepcopy(player),board.copy())
    ]

    for _ in range(depth):
        if len(board.active_positions())<=2:
            break

        random_turn(player,board,rng,source)

        if len(board.active_positions())>=4:
            states.append((
                copy.deepcopy(player),
                board.copy()
            ))

    #尽量选择已产生有效信息的状态
    if len(states)>1:
        player,board = rng.choice(states[1:])
    else:
        player,board = states[0]

    return player,board,rng

#====================状态验证====================

def check_state(player,board):
    state = player.state

    if state.active_positions()!=board.active_positions():
        raise RuntimeError("玩家与魔女剩余位置不一致")

    if sorted(state.unused)!=sorted(board.unused):
        raise RuntimeError("双方未访问值不一致")

    for i in state.active_positions():
        j = state.par[i]

        if j!=board.par[i]:
            raise RuntimeError(f"配对关系不一致 {i}")

        if j==i:
            if state.val[i]!=board.val[i]:
                raise RuntimeError(f"D状态值不一致 {i}")

        elif j>0:
            if state.par[j]!=i:
                raise RuntimeError(f"P关系不对称 {i} {j}")

            a = sorted((state.val[i],state.val[j]))
            b = sorted((board.val[i],board.val[j]))

            if a!=b:
                raise RuntimeError(f"P状态值不一致 {i} {j}")

#====================下半回合信息====================

class Context:
    def __init__(self,player,first_case,first,first_value,partner):
        self.player = player
        self.state = player.state

        #上半回合
        self.case = first_case
        self.first = first
        self.x = first_value

        #第一张牌原有配对位置
        self.partner = partner

        #被动产生的确定信息
        self.passive = None
        self.y = None

        if partner>0 and partner!=first:
            self.passive = partner
            self.y = self.state.val[partner]

        #合法候选
        self.active = tuple(
            i for i in self.state.active_positions()
            if i!=first
        )

        self.U = tuple(
            i for i in self.active
            if self.state.par[i]==0
        )

        self.D = tuple(
            i for i in self.active
            if self.state.par[i]==i
        )

        self.P = tuple(
            i for i in self.active
            if self.state.par[i]>0 and self.state.par[i]!=i
        )

        #与主动值关联的位置
        self.Dx = tuple(
            i for i in self.D
            if self.state.val[i]==self.x
        )

        self.Px = self.related_pairs(self.x)

        #与被动值关联的位置
        self.Dy = tuple(
            i for i in self.D
            if i!=self.passive and self.state.val[i]==self.y
        )

        self.Py = self.related_pairs(self.y)

    #包含指定值的所有P组
    def related_pairs(self,value):
        if value is None:
            return ()

        result = []

        for i,j in self.state.pairs():
            if value in (self.state.val[i],self.state.val[j]):
                result.append((i,j))

        return tuple(result)

    #选择关联牌组中的位置
    def select_pair(self,pairs):
        i,j = self.player.rng.choice(pairs)
        return self.player.rng.choice((i,j))

    #选择未知位置
    def explore(self):
        return self.player.explore.choose(self.U)

    #判断选择类别
    def category(self,i):
        if i in self.U:
            return "U"

        if i in self.Dx:
            return "Dx"

        if i in self.Dy:
            return "Dy"

        if i==self.passive:
            return "D_passive"

        if i in self.D:
            return "D_other"

        px = any(i in pair for pair in self.Px)
        py = any(i in pair for pair in self.Py)

        if px and py:
            return "Pxy"

        if px:
            return "Px"

        if py:
            return "Py"

        return "P_other"

    #下半回合细分状态
    def branch(self):
        return (
            f"Dx{int(bool(self.Dx))}_"
            f"Px{int(bool(self.Px))}_"
            f"Dy{int(bool(self.Dy))}_"
            f"Py{int(bool(self.Py))}_"
            f"U{int(bool(self.U))}"
        )

#====================原有策略====================

def choose_old(ctx):
    player = copy.deepcopy(ctx.player)

    return player.choose_second(
        ctx.first,
        ctx.x,
        ctx.active
    )

#====================动态贪心策略====================

def choose_dynamic(ctx):
    case = ctx.case

    #确定消除
    if ctx.Dx:
        return ctx.Dx[0]

    #双重Pxy
    if case=="casePxyPxy":
        if ctx.Px:
            return ctx.select_pair(ctx.Px)

    #Pxy同时关联另外两组P
    elif case=="casePxyPxPy":
        if ctx.Px:
            return ctx.select_pair(ctx.Px)

        if ctx.Py:
            return ctx.select_pair(ctx.Py)

    #Pxy与另一组存在公共值
    elif case=="casePxyPx":
        #翻出公共值
        if ctx.Px:
            return ctx.select_pair(ctx.Px)

        #翻出非公共值
        if ctx.Py:
            return ctx.select_pair(ctx.Py)

    #第一张为未知探索
    elif case=="caseN":
        if ctx.U:
            return ctx.explore()

        if ctx.Px:
            return ctx.select_pair(ctx.Px)

    #已经形成两个同值D时保留该结构
    elif case in ("casePxyDxPy","casePxyDx"):
        if ctx.Dy and ctx.U:
            return ctx.explore()

        if ctx.Px:
            return ctx.select_pair(ctx.Px)

    #普通候选回退
    if ctx.Px:
        return ctx.select_pair(ctx.Px)

    if ctx.U:
        return ctx.explore()

    if ctx.Py:
        return ctx.select_pair(ctx.Py)

    if ctx.P:
        return ctx.player.rng.choice(ctx.P)

    return ctx.player.rng.choice(ctx.active)

#====================公开信息局部评估====================

#根据公开信息获取第二张牌可能出现的所有值
def possible_values(state,i):
    j = state.par[i]

    if j==0:
        return tuple(sorted(set(state.unused)))

    if j==i:
        return (state.val[i],)

    return tuple(sorted(set((state.val[i],state.val[j]))))

#根据玩家认知模拟一次下半回合
def public_score(ctx,i,evaluator):
    worst = -float("inf")

    for value in possible_values(ctx.state,i):
        state = ctx.state.copy()
        state.update_second(ctx.first,i,value)

        if value==ctx.x:
            state.remove(ctx.first,i)

        if not state.active_positions():
            score = 0.0
        else:
            score = evaluator.evaluate(state)

        worst = max(worst,score)

    return worst

#生成局部候选
def local_candidates(ctx):
    candidates = []

    #可直接消除的位置
    candidates.extend(ctx.Dx)

    #主动翻出值关联的P
    for i,j in ctx.Px:
        candidates.append(i)

    #被动更新值关联的P
    for i,j in ctx.Py:
        candidates.append(i)

    #所有未知位置只保留一个代表
    if ctx.U:
        candidates.append(ctx.U[0])

    #去重
    candidates = tuple(dict.fromkeys(candidates))

    if candidates:
        return candidates

    #无局部候选时保留其他合法操作
    return ctx.active

#局部MinMax决策
def choose_local(ctx,evaluator):
    #确定消除优先
    if ctx.Dx:
        return ctx.Dx[0]

    candidates = local_candidates(ctx)

    scores = {
        i:public_score(ctx,i,evaluator)
        for i in candidates
    }

    best = min(scores.values())

    optimal = tuple(
        i for i in candidates
        if abs(scores[i]-best)<=EPS
    )

    #同分时优先原有贪心选择
    old = choose_old(ctx)

    if old in optimal:
        return old

    if old in ctx.U and any(i in ctx.U for i in optimal):
        return old

    choice = ctx.player.rng.choice(optimal)

    if choice in ctx.U:
        return ctx.explore()

    return choice

#====================完整评估基准====================

#直接调用现有魔女评估函数
def oracle(board,first,seed):
    evaluator = ClassicEvaluationWitch(
        board.copy(),
        "full",
        seed
    )

    scores = {}

    for second in board.active_positions():
        if second==first:
            continue

        candidates = board.equiv_positions(second)

        score,_ = evaluator.evaluate_Max(
            first,
            second,
            candidates,
            state=board,
            evMinMax=float("inf")
        )

        scores[second] = score

    best = min(scores.values())

    optimal = tuple(
        i for i,value in scores.items()
        if abs(value-best)<=EPS
    )

    return scores,best,optimal

#====================单个残局对拍====================

def compare(n,source,index):
    seed = make_seed(n,source,index)

    player,board,rng = generate(n,seed,source)

    check_state(player,board)

    #固定第一张选择
    first = player.choose_first(board.active_positions())
    first_case = player.case

    #保存上半回合信息
    partner = player.state.par[first]
    before_val = tuple(player.state.val)
    before_par = tuple(player.state.par)

    #固定第一张实际展示值
    x = reveal(board,first,rng)
    player.observe_first(first,x)

    check_state(player,board)

    #建立公共上下文
    ctx = Context(player,first_case,first,x,partner)

    #评估器仅使用evaluate方法
    evaluator = ClassicEvaluationWitch(
        board.copy(),
        "full",
        seed
    )

    #完整评估结果
    scores,best,optimal = oracle(board,first,seed)

    #各版本独立决策
    choices = {
        "old":choose_old(copy.deepcopy(ctx)),
        "dynamic":choose_dynamic(copy.deepcopy(ctx)),
        "local":choose_local(copy.deepcopy(ctx),evaluator)
    }

    #公开信息评估一致性检查
    #所有位置的公开推演结果应与真实状态枚举一致
    mismatch = []

    for i in ctx.active:
        public = public_score(ctx,i,evaluator)

        if abs(public-scores[i])>EPS:
            mismatch.append((i,public,scores[i]))

    old_score = scores[choices["old"]]

    optimal_types = tuple(sorted(set(
        ctx.category(i) for i in optimal
    )))

    #剩余牌对
    remaining = len(board.active_positions())//2

    rows = []
    errors = []

    for policy,choice in choices.items():
        if choice not in scores:
            raise RuntimeError(
                f"非法选择 seed={seed} policy={policy} choice={choice}"
            )

        score = scores[choice]
        regret = max(0.0,score-best)

        if score<old_score-EPS:
            result = "better"
        elif score>old_score+EPS:
            result = "worse"
        else:
            result = "same"

        row = {
            "n":n,
            "remaining":remaining,
            "source":source,
            "index":index,
            "seed":seed,
            "case":first_case,
            "branch":ctx.branch(),
            "policy":policy,
            "first":first,
            "value":x,
            "passive":ctx.passive,
            "passive_value":ctx.y,
            "unknown":len(ctx.U),
            "choice":choice,
            "action":ctx.category(choice),
            "optimal_actions":"|".join(optimal_types),
            "optimal":int(regret<=EPS),
            "score":round(score,10),
            "best":round(best,10),
            "regret":round(regret,10),
            "result":result
        }

        rows.append(row)

        #记录非最优决策
        if regret>EPS:
            errors.append({
                **row,
                "optimal_positions":str(optimal),
                "scores":str({
                    i:round(v,8)
                    for i,v in scores.items()
                }),
                "before_val":str(before_val),
                "before_par":str(before_par),
                "after_val":str(tuple(player.state.val)),
                "after_par":str(tuple(player.state.par)),
                "unused":str(tuple(player.state.unused)),
                "real_val":str(tuple(board.val))
            })

    checks = []

    for i,public,actual in mismatch:
        checks.append({
            "n":n,
            "source":source,
            "index":index,
            "seed":seed,
            "case":first_case,
            "first":first,
            "second":i,
            "public":public,
            "actual":actual,
            "difference":public-actual
        })

    return rows,errors,checks

#====================批量执行====================

def batch(job):
    n,source,start,end,root_seed = job
    global SEED
    SEED = root_seed

    rows = []
    errors = []
    checks = []

    for index in range(start,end):
        try:
            result,detail,mismatch = compare(n,source,index)
        except Exception as exc:
            raise RuntimeError(
                f"n={n} source={source} index={index} "
                f"seed={make_seed(n,source,index)}"
            ) from exc

        rows.extend(result)
        errors.extend(detail)
        checks.extend(mismatch)

    return rows,errors,checks

#====================统计汇总====================

class Stats:
    def __init__(self):
        self.count = 0
        self.optimal = 0
        self.regrets = []
        self.results = Counter()
        self.actions = Counter()
        self.targets = Counter()

    def add(self,row):
        self.count += 1
        self.optimal += row["optimal"]
        self.regrets.append(row["regret"])
        self.results[row["result"]] += 1
        self.actions[row["action"]] += 1
        self.targets[row["optimal_actions"]] += 1

    def export(self):
        return {
            "count":self.count,
            "optimal":self.optimal,
            "optimal_rate":ratio(self.optimal,self.count),
            "mean_regret":average(self.regrets),
            "p95_regret":quantile(self.regrets,.95),
            "max_regret":max(self.regrets,default=0),
            "better":self.results["better"],
            "same":self.results["same"],
            "worse":self.results["worse"],
            "actions":str(dict(self.actions)),
            "optimal_actions":str(dict(self.targets))
        }

#====================输出配置====================

ROW_HEADER = (
    "n",
    "remaining",
    "source",
    "index",
    "seed",
    "case",
    "branch",
    "policy",
    "first",
    "value",
    "passive",
    "passive_value",
    "unknown",
    "choice",
    "action",
    "optimal_actions",
    "optimal",
    "score",
    "best",
    "regret",
    "result"
)

ERROR_HEADER = ROW_HEADER+(
    "optimal_positions",
    "scores",
    "before_val",
    "before_par",
    "after_val",
    "after_par",
    "unused",
    "real_val"
)

CHECK_HEADER = (
    "n",
    "source",
    "index",
    "seed",
    "case",
    "first",
    "second",
    "public",
    "actual",
    "difference"
)

STAT_HEADER = (
    "count",
    "optimal",
    "optimal_rate",
    "mean_regret",
    "p95_regret",
    "max_regret",
    "better",
    "same",
    "worse",
    "actions",
    "optimal_actions"
)

#====================文件操作====================

def open_csv(name,header):
    file = open(
        OUTPUT/name,
        "w",
        newline="",
        encoding="utf-8-sig"
    )

    writer = csv.DictWriter(file,fieldnames=header)
    writer.writeheader()

    return file,writer

def save_stats(name,keys,data):
    file,writer = open_csv(name,keys+STAT_HEADER)

    try:
        for group,stats in sorted(data.items()):
            row = dict(zip(keys,group))
            row.update(stats.export())
            writer.writerow(row)
    finally:
        file.close()

#====================主程序====================

def main():
    global SEED

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--samples",
        type=int,
        default=SAMPLES
    )

    parser.add_argument(
        "--workers",
        type=int,
        default=WORKERS
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=SEED
    )

    parser.add_argument(
        "--pairs",
        type=int,
        nargs="+",
        default=PAIRS
    )

    parser.add_argument(
        "--sources",
        choices=SOURCES,
        nargs="+",
        default=SOURCES
    )

    args = parser.parse_args()

    if args.samples<=0 or args.workers<=0:
        parser.error("samples和workers必须为正数")

    if any(n<2 for n in args.pairs):
        parser.error("牌对数不能小于2")

    SEED = args.seed

    OUTPUT.mkdir(parents=True,exist_ok=True)

    #生成任务
    tasks = []

    for n in args.pairs:
        for source in args.sources:
            for start in range(0,args.samples,BATCH_SIZE):
                end = min(start+BATCH_SIZE,args.samples)
                tasks.append((n,source,start,end,SEED))

    tasks.sort(key=lambda job:job[0],reverse=True)

    #统计容器
    overall = defaultdict(Stats)
    by_case = defaultdict(Stats)
    by_branch = defaultdict(Stats)
    by_size = defaultdict(Stats)
    by_remaining = defaultdict(Stats)

    total = len(args.pairs)*len(args.sources)*args.samples
    finished = 0
    mismatch_count = 0

    print("="*60)
    print(f"残局规模 {args.pairs}")
    print(f"生成方式 {args.sources}")
    print(f"样本数量 {total}")
    print(f"并行进程 {args.workers}")
    print("="*60)

    start_time = time.perf_counter()

    row_file,row_writer = open_csv("games.csv",ROW_HEADER)
    error_file,error_writer = open_csv("errors.csv",ERROR_HEADER)
    check_file,check_writer = open_csv("mismatch.csv",CHECK_HEADER)

    try:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            futures = {
                pool.submit(batch,job):job
                for job in tasks
            }

            for future in as_completed(futures):
                job = futures[future]
                rows,errors,checks = future.result()

                row_writer.writerows(rows)
                error_writer.writerows(errors)
                check_writer.writerows(checks)

                row_file.flush()
                error_file.flush()
                check_file.flush()

                mismatch_count += len(checks)

                for row in rows:
                    policy = row["policy"]
                    case = row["case"]
                    source = row["source"]
                    branch = row["branch"]
                    n = row["n"]
                    remaining = row["remaining"]

                    overall[(policy,)].add(row)
                    by_case[(source,case,policy)].add(row)
                    by_branch[(source,case,branch,policy)].add(row)
                    by_size[(n,source,policy)].add(row)
                    by_remaining[(remaining,source,policy)].add(row)

                finished += job[3]-job[2]

                elapsed = time.perf_counter()-start_time
                eta = elapsed*(total-finished)/finished

                print(
                    f"[{finished:6d}/{total:6d}] "
                    f"{100*finished/total:6.2f}% "
                    f"n={job[0]:2d} "
                    f"{job[1]:6s} "
                    f"mismatch={mismatch_count} "
                    f"elapsed={format_time(elapsed)} "
                    f"eta={format_time(eta)}",
                    flush=True
                )

    finally:
        row_file.close()
        error_file.close()
        check_file.close()

    #保存统计
    save_stats(
        "summary.csv",
        ("policy",),
        overall
    )

    save_stats(
        "cases.csv",
        ("source","case","policy"),
        by_case
    )

    save_stats(
        "branches.csv",
        ("source","case","branch","policy"),
        by_branch
    )

    save_stats(
        "sizes.csv",
        ("n","source","policy"),
        by_size
    )

    save_stats(
        "remaining.csv",
        ("remaining","source","policy"),
        by_remaining
    )

    #输出结果
    print()
    print("="*60)

    for policy in POLICIES:
        row = overall[(policy,)].export()

        print(
            f"{policy:8s} "
            f"optimal={row['optimal_rate']:.4%} "
            f"regret={row['mean_regret']:.6f} "
            f"max={row['max_regret']:.6f} "
            f"better={row['better']} "
            f"worse={row['worse']}"
        )

    print("="*60)
    print(f"一致性异常 {mismatch_count}")
    print(f"总耗时 {format_time(time.perf_counter()-start_time)}")
    print(f"输出目录 {OUTPUT.resolve()}")

if __name__=="__main__":
    main()