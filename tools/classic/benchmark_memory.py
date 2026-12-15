#benchmark_memory.py
#放置于项目根目录, 与benchmark.py同级

import argparse
import csv
import os
import time
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor,as_completed
from itertools import product
from math import ceil
from pathlib import Path
from statistics import mean,median,pstdev
from . import benchmark as engine

#====================基础配置====================

#测试模式
MODES = ("single","full")

#测试牌组
PAIRS = (6,8,12,22)

#起始种子
SEED = 0

#异常回合上限
MAX_TURNS = 2000

#并行进程数
WORKERS = max(1,min(12,(os.cpu_count() or 2)-1))

#输出目录
OUTPUT = Path("results_memory")

#是否保存每局数据
SAVE_GAMES = True

#====================长期记忆测试====================

P_SLOTS = (0,2,4,6,8,12)
D_SLOTS = (0,1,2,4)

SLOT_WITCHES = ("D1","D2")
SLOT_GAMES = 500

#====================短期记忆测试====================

MEMORIES = (
    (0,0),
    (0,1),
    (2,0),
    (2,1),
    (2,2),
    (4,1),
    (6,1)
)

LIMITS = (1,2,3,4,6)
PROBS = (0,.25,.5,.75)

MEMORY_WITCHES = ("D2",)
MEMORY_GAMES = 300

#====================搜索魔女测试====================

SEARCH_PARAMS = (
    (0,0,0,0),
    (0,1,0,0),
    (2,0,0,0),
    (2,1,0,0),
    (2,2,0,0),
    (4,1,0,0),
    (6,1,0,0),
    (8,2,0,0),
    (2,1,1,0),
    (2,1,2,.5),
    (4,1,2,0),
    (4,1,4,.25)
)

SEARCH_WITCHES = ("D3","D4","D5")

SEARCH_GAMES = {
    6:100,
    8:50,
    12:20,
    22:3
}

#====================Case配置====================

CASES = (
    "caseDxDx",
    "casePxyDxDy",
    "casePxyPxy",
    "casePxyDxPy",
    "casePxyDx",
    "casePxyPxPy",
    "casePxyPx",
    "caseN",
    "caseCxDx",
    "caseCxPx",
    "caseCxN"
)

#各Case理论追加回合上限
CASE_LIMITS = {
    "caseDxDx":0,
    "casePxyDxDy":0,
    "casePxyPxy":1,
    "casePxyDxPy":2,
    "casePxyDx":1,
    "casePxyPxPy":2,
    "casePxyPx":2,
    "caseCxDx":0,
    "caseCxPx":2
}

#====================输出字段====================

PREFIX = (
    "stage",
    "mode",
    "n",
    "witch",
    "player",
    "P_slots",
    "D_slots",
    "limit",
    "prob"
)

SUMMARY_HEADER = PREFIX+(
    "games",
    "done",
    "timeout",
    "success_rate",
    "mean",
    "median",
    "std",
    "min",
    "p90",
    "p95",
    "p99",
    "max",
    "worst_seed",
    "turns_per_pair",
    "max_gap",
    "mean_gap",
    "mean_cycles",
    "empty_cycles",
    "empty_games",
    "mean_forgotten",
    "mean_memory",
    "mean_long",
    "mean_short",
    "mean_swaps",
    "mean_decisions",
    "mean_blunders",
    "case_delay",
    "delay_games",
    "seconds"
)

GAME_HEADER = PREFIX+(
    "seed",
    "turns",
    "done",
    "matches",
    "max_gap",
    "cycles",
    "empty_cycles",
    "decisions",
    "blunders",
    "swaps",
    "forgotten",
    "memory",
    "long",
    "short",
    "case_delay"
)

CASE_HEADER = PREFIX+(
    "case",
    "count",
    "resolved",
    "mean_wait",
    "max_wait",
    "wait_0",
    "wait_1",
    "wait_2",
    "wait_more",
    "expected_limit",
    "delay",
    "delay_rate"
)

ERROR_HEADER = PREFIX+(
    "seed",
    "event",
    "detail"
)

#====================统计工具====================

def average(values):
    return round(mean(values),6) if values else 0

def ratio(a,b):
    return round(a/b,6) if b else 0

def quantile(values,q):
    if not values:
        return 0
    return values[max(0,ceil(len(values)*q)-1)]

def format_time(seconds):
    seconds = int(seconds)
    h,seconds = divmod(seconds,3600)
    m,s = divmod(seconds,60)
    return f"{h:02d}:{m:02d}:{s:02d}"

#====================参数生成====================

#初始化参数
def configs(stage,n):
    if stage=="slots":
        for p,d in product(P_SLOTS,D_SLOTS):
            if p>2*n or d>2*n:
                continue
            yield "memory",(p,d,0,0)

    elif stage=="memory":
        for (p,d),limit,prob in product(MEMORIES,LIMITS,PROBS):
            if p>2*n or d>2*n:
                continue
            yield "memory",(p,d,limit,prob)

    elif stage=="search":
        for p,d,limit,prob in SEARCH_PARAMS:
            if p>2*n or d>2*n:
                continue
            yield "memory",(p,d,limit,prob)

    #完全记忆经典Bot
    yield "classic",None

#各阶段魔女
def witches(stage):
    if stage=="slots":
        return SLOT_WITCHES
    if stage=="memory":
        return MEMORY_WITCHES
    return SEARCH_WITCHES

#各阶段局数
def game_count(stage,n):
    if stage=="slots":
        return SLOT_GAMES
    if stage=="memory":
        return MEMORY_GAMES
    return SEARCH_GAMES[n]

#参数前缀
def prefix(stage,mode,n,witch,player,params):
    if player=="memory":
        p,d,limit,prob = params
    else:
        p,d,limit,prob = "","","",""

    return (
        stage,
        mode,
        n,
        witch,
        player,
        p,
        d,
        limit,
        prob
    )

#生成测试任务
def jobs(stage,modes,pairs,games,seed):
    for n in pairs:
        for mode in modes:
            for witch in witches(stage):
                count = games if games is not None else game_count(stage,n)

                for player,params in configs(stage,n):
                    yield (
                        stage,
                        mode,
                        n,
                        witch,
                        player,
                        params,
                        count,
                        seed
                    )

                #强Bot只参与full模式
                if mode=="full":
                    yield (
                        stage,
                        mode,
                        n,
                        witch,
                        "strong",
                        "strong",
                        count,
                        seed
                    )

#====================Case统计====================

def case_stats(counts,waits):
    rows = []

    for case in CASES:
        values = waits[case]
        total = counts[case]
        resolved = len(values)
        expected = CASE_LIMITS.get(case)

        delay = 0
        if expected is not None:
            delay = sum(t>expected for t in values)

        rows.append((
            case,
            total,
            resolved,
            average(values),
            max(values,default=0),
            values.count(0),
            values.count(1),
            values.count(2),
            sum(t>2 for t in values),
            expected if expected is not None else "",
            delay,
            ratio(delay,resolved) if expected is not None else ""
        ))

    return rows

#====================批量模拟====================

def batch(job):
    stage,mode,n,witch,player,params,games,seed = job

    engine.MAX_TURNS = MAX_TURNS

    kind,rate = engine.WITCHES[witch]
    info = prefix(stage,mode,n,witch,player,params)

    start = time.perf_counter()

    rows = []
    completed = []
    errors = []

    counts = Counter()
    waits = defaultdict(list)

    delay_total = 0
    delay_games = 0

    for current in range(seed,seed+games):
        try:
            row,cases,delay = engine.play(
                mode,
                n,
                current,
                params,
                kind,
                rate
            )
        except Exception as exc:
            raise RuntimeError(
                f"stage={stage} mode={mode} n={n} "
                f"witch={witch} player={player} "
                f"params={params} seed={current}"
            ) from exc

        counts.update(cases)

        #Case延迟
        abnormal = 0

        for case,values in delay.items():
            waits[case].extend(values)

            if case not in CASE_LIMITS:
                continue

            limit = CASE_LIMITS[case]
            amount = sum(t>limit for t in values)

            if amount:
                abnormal += amount
                errors.append((
                    current,
                    "case_delay",
                    f"{case} count={amount} max={max(values)}"
                ))

        delay_total += abnormal
        delay_games += int(abnormal>0)

        #超时与空探索周期记录
        if not row[2]:
            errors.append((
                current,
                "timeout",
                row[1]
            ))
        else:
            completed.append(row)

        if row[6]:
            errors.append((
                current,
                "empty_cycle",
                row[6]
            ))

        rows.append((*row,abnormal))

    #回合统计
    turns = sorted(row[1] for row in completed)
    done = len(completed)

    worst = max(completed,key=lambda row:row[1],default=None)

    #基础统计
    summary = (
        games,
        done,
        games-done,
        ratio(done,games),
        average(turns),
        median(turns) if turns else "",
        round(pstdev(turns),6) if turns else "",
        min(turns,default=""),
        quantile(turns,.90),
        quantile(turns,.95),
        quantile(turns,.99),
        max(turns,default=""),
        worst[0] if worst else "",
        ratio(sum(turns),done*n) if mode=="full" else "",
        max((row[4] for row in rows),default=0),
        average([row[4] for row in completed]),
        average([row[5] for row in completed]),
        sum(row[6] for row in rows),
        sum(row[6]>0 for row in rows),
        average([row[10] for row in completed]),
        average([row[11] for row in completed]),
        average([row[12] for row in completed]),
        average([row[13] for row in completed]),
        average([row[9] for row in completed]),
        average([row[7] for row in completed]),
        average([row[8] for row in completed]),
        delay_total,
        delay_games,
        round(time.perf_counter()-start,3)
    )

    details = case_stats(counts,waits)

    return (
        info,
        summary,
        rows if SAVE_GAMES else [],
        details,
        errors
    )

#====================文件操作====================

def open_csv(path,header):
    file = open(path,"w",newline="",encoding="utf-8-sig")
    writer = csv.writer(file)
    writer.writerow(header)
    return file,writer

#====================执行测试====================

def run(stage,args):
    output = OUTPUT/stage
    output.mkdir(parents=True,exist_ok=True)

    tasks = list(jobs(
        stage,
        args.modes,
        args.pairs,
        args.games,
        args.seed
    ))

    #优先提交预计耗时较长的任务
    tasks.sort(key=lambda job:job[2],reverse=True)

    total = len(tasks)
    total_games = sum(job[6] for job in tasks)

    print()
    print("="*60)
    print(f"测试阶段 {stage}")
    print(f"测试模式 {args.modes}")
    print(f"测试牌组 {args.pairs}")
    print(f"任务数量 {total}")
    print(f"总对局数 {total_games}")
    print(f"并行进程 {args.workers}")
    print(f"起始种子 {args.seed}")
    print("="*60)

    summary_file,summary = open_csv(
        output/"summary.csv",
        SUMMARY_HEADER
    )
    game_file,games = open_csv(
        output/"games.csv",
        GAME_HEADER
    )
    case_file,cases = open_csv(
        output/"cases.csv",
        CASE_HEADER
    )
    error_file,errors = open_csv(
        output/"errors.csv",
        ERROR_HEADER
    )

    start = time.perf_counter()

    finished = 0
    finished_games = 0

    try:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            futures = {
                pool.submit(batch,job):job
                for job in tasks
            }

            for future in as_completed(futures):
                job = futures[future]
                info,row,records,details,abnormal = future.result()

                #写入数据
                summary.writerow((*info,*row))

                if SAVE_GAMES:
                    games.writerows(
                        (*info,*record)
                        for record in records
                    )

                cases.writerows(
                    (*info,*detail)
                    for detail in details
                )

                errors.writerows(
                    (*info,*error)
                    for error in abnormal
                )

                #每组完成后立即保存
                summary_file.flush()
                game_file.flush()
                case_file.flush()
                error_file.flush()

                finished += 1
                finished_games += job[6]

                elapsed = time.perf_counter()-start
                eta = elapsed*(total-finished)/finished

                #输出进度
                print(
                    f"[{finished:04d}/{total:04d}] "
                    f"{100*finished/total:6.2f}% "
                    f"{info[1]:6s} "
                    f"n={info[2]:2d} "
                    f"{info[3]} "
                    f"{info[4]:7s} "
                    f"P={str(info[5]):>2s} "
                    f"D={str(info[6]):>2s} "
                    f"L={str(info[7]):>2s} "
                    f"p={str(info[8]):>4s} "
                    f"mean={row[4]:8.3f} "
                    f"timeout={row[2]} "
                    f"delay={row[26]} "
                    f"elapsed={format_time(elapsed)} "
                    f"eta={format_time(eta)}",
                    flush=True
                )

    finally:
        summary_file.close()
        game_file.close()
        case_file.close()
        error_file.close()

    print()
    print(f"完成对局 {finished_games}/{total_games}")
    print(f"总耗时 {format_time(time.perf_counter()-start)}")
    print(f"汇总数据 {output/'summary.csv'}")
    print(f"逐局数据 {output/'games.csv'}")
    print(f"策略数据 {output/'cases.csv'}")
    print(f"异常数据 {output/'errors.csv'}")

#====================程序入口====================

def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--stage",
        choices=("slots","memory","search","all"),
        default="slots"
    )

    parser.add_argument(
        "--workers",
        type=int,
        default=WORKERS
    )

    parser.add_argument(
        "--games",
        type=int,
        default=None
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
        choices=PAIRS,
        default=PAIRS
    )

    parser.add_argument(
        "--modes",
        nargs="+",
        choices=MODES,
        default=MODES
    )

    args = parser.parse_args()

    if args.workers<1:
        parser.error("workers必须大于0")

    if args.games is not None and args.games<1:
        parser.error("games必须大于0")

    if args.stage=="all":
        for stage in ("slots","memory","search"):
            run(stage,args)
    else:
        run(args.stage,args)

if __name__=="__main__":
    main()