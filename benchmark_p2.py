import csv
import time
from pathlib import Path
from copy import deepcopy
from multiprocessing import Pool

import benchmark_second as b

#====================基础配置====================

#测试策略
POLICIES = (
    "old",
    "local",
    "local_p2",
    "local_all",
    "greedy_p2",
    "global"
)

#残局规模
PAIRS = (3,4,5,6,8,10,12)

#完整对局规模
GAME_PAIRS = (6,8,12,22)

#残局测试数量，每种规模及生成方式
SAMPLES = 5000

#完整对局数量，每种规模及魔女
GAMES = 100

#完整对局魔女
WITCHES = ("random","minmax")

#并行进程
WORKERS = 7

#随机种子
ROOT = 0

#最大回合倍数
TURN_LIMIT = 10

#输出目录
OUT = Path("results_p2")

#浮点误差
EPS = b.EPS

#====================候选分类====================

#获取无关P2
def p2(c):
    unused = set(c.state.unused)
    val = c.state.val

    return tuple(
        i for i,j in c.state.pairs()
        if val[i] in unused
        and val[j] in unused
        and c.category(i)=="P_other"
    )

#获取无关P的具体类型
def p_type(c,i):
    if c.category(i)!="P_other":
        return c.category(i)

    j = c.state.par[i]
    unused = set(c.state.unused)
    val = c.state.val

    count = int(val[i] in unused)+int(val[j] in unused)

    return f"P{count}"

#获取所有P的代表位置
def all_p(c):
    return tuple(i for i,j in c.state.pairs())

#====================第二张牌策略====================

#执行原有策略
def choose_old(c):
    return c.player.choose_second(
        c.first,
        c.x,
        c.active
    )

#纯贪心P2
def choose_greedy_p2(c):
    #直接配对
    if c.Dx:
        return c.Dx[0]

    #主动关联P
    if c.Px:
        return c.select_pair(c.Px)

    #无关P2
    extra = p2(c)

    if extra:
        return extra[0]

    #沿用原策略
    return choose_old(c)

#生成评估候选
def candidates(c,name):
    if name=="global":
        return c.active

    pool = tuple(b.local_candidates(c))

    if name=="local_p2":
        pool += p2(c)[:1]

    if name=="local_all":
        pool += all_p(c)

    return tuple(dict.fromkeys(pool))

#评估策略
def choose_evaluation(c,name,evaluator):
    #保留确定消除优先
    if name!="global" and c.Dx:
        return c.Dx[0]

    pool = candidates(c,name)

    scores = {
        i:b.public_score(c,i,evaluator)
        for i in pool
    }

    best = min(scores.values())

    optimal = tuple(
        i for i,value in scores.items()
        if value<=best+EPS
    )

    #同分优先原有策略
    old = b.choose_old(c)

    if old in optimal:
        return choose_old(c)

    #所有U等价
    if old in c.U and any(i in c.U for i in optimal):
        return choose_old(c)

    choice = c.player.rng.choice(optimal)

    if choice in c.U:
        return c.explore()

    return choice

#统一决策接口
def choose(c,name,evaluator):
    if name=="old":
        return choose_old(c)

    if name=="greedy_p2":
        return choose_greedy_p2(c)

    return choose_evaluation(c,name,evaluator)

#====================残局对拍====================

#生成固定上半回合
def create_context(n,source,index):
    seed = ROOT*1000000000+b.make_seed(n,source,index)

    player,board,rng = b.generate(n,seed,source)

    b.check_state(player,board)

    first = player.choose_first(board.active_positions())
    first_case = player.case
    partner = player.state.par[first]

    x = b.reveal(board,first,rng)
    player.observe_first(first,x)

    b.check_state(player,board)

    ctx = b.Context(
        player,
        first_case,
        first,
        x,
        partner
    )

    return seed,ctx,board

#单组残局
def sample(n,source,index):
    seed,c,board = create_context(n,source,index)

    evaluator = b.ClassicEvaluationWitch(
        board.copy(),
        "full",
        seed
    )

    #魔女真实状态完整评估
    scores,best,optimal = b.oracle(
        board,
        c.first,
        seed
    )

    #公开信息一致性校验
    for i in c.active:
        public = b.public_score(c,i,evaluator)

        if abs(public-scores[i])>EPS:
            raise RuntimeError(
                f"评估不一致 seed={seed} "
                f"position={i} public={public} "
                f"real={scores[i]}"
            )

    #P2信息
    extra = p2(c)
    extra_set = set(extra)

    for i in extra:
        extra_set.add(c.state.par[i])

    p2_score = scores[extra[0]] if extra else None

    #最优动作分类
    best_actions = "|".join(sorted({
        p_type(c,i) for i in optimal
    }))

    #各策略独立决策
    choices = {
        name:choose(deepcopy(c),name,evaluator)
        for name in POLICIES
    }

    old_score = scores[choices["old"]]
    local_score = scores[choices["local"]]

    rows = []
    errors = []

    for name,j in choices.items():
        if j not in scores:
            raise RuntimeError(
                f"非法选择 seed={seed} "
                f"policy={name} choice={j}"
            )

        score = scores[j]
        loss = max(0.0,score-best)

        #相对old
        if score<old_score-EPS:
            result = "better"
        elif score>old_score+EPS:
            result = "worse"
        else:
            result = "same"

        #相对local
        if score<local_score-EPS:
            local_result = "better"
        elif score>local_score+EPS:
            local_result = "worse"
        else:
            local_result = "same"

        row = {
            "n":n,
            "source":source,
            "index":index,
            "seed":seed,
            "remaining":len(board.active_positions())//2,
            "case":c.case,
            "branch":c.branch(),
            "policy":name,
            "first":c.first,
            "value":c.x,
            "passive":c.passive,
            "passive_value":c.y,
            "unknown":len(c.U),
            "Dx":len(c.Dx),
            "Px":len(c.Px),
            "Py":len(c.Py),
            "P":len(c.state.pairs()),
            "P2":len(extra),
            "choice":j,
            "action":p_type(c,j),
            "used_p2":int(j in extra_set),
            "p2_best":int(extra[0] in optimal) if extra else "",
            "p2_score":p2_score,
            "p2_regret":max(0.0,p2_score-best) if extra else "",
            "p2_vs_local":p2_score-local_score if extra else "",
            "optimal":int(j in optimal),
            "optimal_actions":best_actions,
            "score":score,
            "best":best,
            "regret":loss,
            "result":result,
            "local_result":local_result
        }

        rows.append(row)

        #保留新策略失误及P2反例
        failed = (
            name in ("local_p2","local_all","greedy_p2")
            and loss>EPS
        )

        counter = (
            name=="local"
            and extra
            and not c.Dx
            and not c.Px
            and p2_score>local_score+EPS
        )

        if failed or counter:
            detail = row.copy()

            detail.update({
                "reason":"p2_counter" if counter else "nonoptimal",
                "p2_positions":extra,
                "optimal_positions":optimal,
                "scores":{
                    i:round(value,9)
                    for i,value in scores.items()
                },
                "val":tuple(c.state.val),
                "par":tuple(c.state.par),
                "unused":tuple(c.state.unused),
                "real_val":tuple(board.val)
            })

            errors.append(detail)

    return rows,errors

#====================完整对局====================

#记录公开局面
def state_key(state):
    return (
        tuple(state.par),
        tuple(state.val)
    )

#单种策略完整对局
def play(n,source,seed,name):
    player,board,rng = b.create_board(n,seed)

    witch = b.ClassicEvaluationWitch(
        board,
        "full",
        seed
    )

    seen = set()

    turns = 0
    repeat = 0
    elapsed = 0
    matched_count = 0
    max_stall = 0
    stall = 0

    limit = TURN_LIMIT*n

    while board.active_positions() and turns<limit:
        #检测重复局面
        key = state_key(player.state)

        if key in seen:
            repeat += 1

        seen.add(key)

        #上半回合
        first = player.choose_first(
            board.active_positions()
        )

        first_case = player.case
        partner = player.state.par[first]

        if source=="minmax":
            x = witch.show_first(
                first,
                board.equiv_positions(first)
            )
        else:
            x = b.reveal(board,first,rng)

        player.observe_first(first,x)

        #下半回合计时
        start = time.perf_counter_ns()

        c = b.Context(
            player,
            first_case,
            first,
            x,
            partner
        )

        second = choose(c,name,witch)

        elapsed += time.perf_counter_ns()-start

        if second not in c.active:
            raise RuntimeError(
                f"非法选择 seed={seed} "
                f"policy={name} position={second}"
            )

        #魔女展示第二张
        if source=="minmax":
            y = witch.show_second(
                first,
                second,
                board.equiv_positions(second)
            )
        else:
            y = b.reveal(
                board,
                second,
                rng,
                first
            )

        player.observe_second(first,second,y)

        #回合结算
        matched = x==y

        player.finish_turn(first,second,matched)
        witch.finish_turn(first,second,matched)

        turns += 1

        if matched:
            matched_count += 1
            stall = 0
        else:
            stall += 1
            max_stall = max(max_stall,stall)

    done = not board.active_positions()

    return {
        "n":n,
        "source":source,
        "seed":seed,
        "policy":name,
        "done":int(done),
        "turns":turns,
        "matched":matched_count,
        "remaining":n-matched_count,
        "over":int(turns>3*n-2),
        "repeat":repeat,
        "max_stall":max_stall,
        "decision_us":elapsed/1000/turns
    }

#同一初始牌局比较所有策略
def game(n,source,index):
    seed = (
        ROOT*1000000000
        +n*10000000
        +3000000
        +index
    )

    rows = [
        play(n,source,seed,name)
        for name in POLICIES
    ]

    old = rows[0]

    for row in rows:
        row["index"] = index

        if row["done"] and old["done"]:
            delta = row["turns"]-old["turns"]

            row["delta"] = delta

            if delta<0:
                row["result"] = "better"
            elif delta>0:
                row["result"] = "worse"
            else:
                row["result"] = "same"
        else:
            row["delta"] = ""
            row["result"] = "unfinished"

    return rows,[]

#====================残局统计====================

def summary_sample(path):
    import pandas as pd

    data = pd.read_csv(path)

    #基础辅助字段
    data["better"] = (data.result=="better").astype(int)
    data["worse"] = (data.result=="worse").astype(int)

    data["local_better"] = (
        data.local_result=="better"
    ).astype(int)

    data["local_worse"] = (
        data.local_result=="worse"
    ).astype(int)

    def summary(keys):
        return data.groupby(keys).agg(
            count=("optimal","size"),
            optimal=("optimal","mean"),
            mean_regret=("regret","mean"),
            max_regret=("regret","max"),
            better=("better","sum"),
            worse=("worse","sum"),
            local_better=("local_better","sum"),
            local_worse=("local_worse","sum"),
            used_p2=("used_p2","sum")
        )

    #总体统计
    table = summary(["policy"])

    table.to_csv(
        OUT/"summary.csv",
        encoding="utf-8-sig"
    )

    print()
    print("="*100)
    print("残局对拍")
    print("="*100)
    print(table.to_string())

    #分组统计
    groups = {
        "cases.csv":["source","case","policy"],
        "branches.csv":["case","branch","policy"],
        "sizes.csv":["n","source","policy"],
        "remaining.csv":["remaining","policy"],
        "unknown.csv":["unknown","policy"]
    }

    for filename,keys in groups.items():
        summary(keys).to_csv(
            OUT/filename,
            encoding="utf-8-sig"
        )

    #P2条件分析
    p = data[
        (data.policy=="local")
        &(data.P2>0)
        &(data.Dx==0)
        &(data.Px==0)
    ].copy()

    p["p2_better"] = (
        p.p2_vs_local < -EPS
    ).astype(int)

    p["p2_worse"] = (
        p.p2_vs_local > EPS
    ).astype(int)

    p["p2_same"] = (
        p.p2_vs_local.abs()<=EPS
    ).astype(int)

    def p2_summary(keys):
        return p.groupby(keys).agg(
            count=("p2_best","size"),
            optimal=("p2_best","mean"),
            mean_regret=("p2_regret","mean"),
            max_regret=("p2_regret","max"),
            better=("p2_better","sum"),
            same=("p2_same","sum"),
            worse=("p2_worse","sum")
        )

    table = p2_summary(["case","action"])

    print()
    print("="*100)
    print("无Dx及Px时的P2表现")
    print("="*100)
    print(table.to_string())

    table.to_csv(
        OUT/"p2_summary.csv",
        encoding="utf-8-sig"
    )

    p2_summary(
        ["case","remaining","unknown","P","P2"]
    ).to_csv(
        OUT/"p2_conditions.csv",
        encoding="utf-8-sig"
    )

    #P2退化反例
    p[p.p2_worse==1].to_csv(
        OUT/"p2_counter.csv",
        index=False,
        encoding="utf-8-sig"
    )

    #新策略未取得最优解的样本
    failed = data[
        data.policy.isin(("local_p2","local_all"))
        &(data.optimal==0)
    ]

    failed.to_csv(
        OUT/"evaluation_errors.csv",
        index=False,
        encoding="utf-8-sig"
    )

    #验证global
    mismatch = data[
        (data.policy=="global")
        &(data.optimal==0)
    ]

    print()
    print(f"global非最优数量 {len(mismatch)}")
    print(f"P2退化数量 {int(p.p2_worse.sum())}")

#====================完整对局统计====================

def summary_game(path):
    import pandas as pd

    data = pd.read_csv(path)

    #未完成对局不纳入平均完成回合
    data["finished_turns"] = data.turns.where(
        data.done==1
    )

    data["better"] = (
        data.result=="better"
    ).astype(int)

    data["worse"] = (
        data.result=="worse"
    ).astype(int)

    data["unfinished"] = 1-data.done

    table = data.groupby(
        ["n","source","policy"]
    ).agg(
        count=("done","size"),
        unfinished=("unfinished","sum"),
        mean_turns=("finished_turns","mean"),
        max_turns=("finished_turns","max"),
        over_rate=("over","mean"),
        mean_repeat=("repeat","mean"),
        max_repeat=("repeat","max"),
        mean_stall=("max_stall","mean"),
        max_stall=("max_stall","max"),
        better=("better","sum"),
        worse=("worse","sum"),
        mean_delta=("delta","mean"),
        decision_us=("decision_us","mean")
    )

    table.to_csv(
        OUT/"full.csv",
        encoding="utf-8-sig"
    )

    print()
    print("="*100)
    print("完整对局")
    print("="*100)
    print(table.to_string())

    #超长对局及未完成对局
    abnormal = data[
        (data.done==0)
        |(data.over==1)
        |(data.repeat>0)
    ]

    abnormal.to_csv(
        OUT/"abnormal.csv",
        index=False,
        encoding="utf-8-sig"
    )

#====================并行任务====================

def worker(task):
    fn,args = task

    try:
        return fn(*args)
    except Exception as exc:
        raise RuntimeError(
            f"任务失败 {fn.__name__} {args}"
        ) from exc

#执行测试
def run(fn,pairs,sources,count):
    if count<=0:
        return

    jobs = [
        (n,source,index)
        for n in pairs
        for source in sources
        for index in range(count)
    ]

    total = len(jobs)
    chunksize = 8 if fn==sample else 1
    interval = 500 if fn==sample else 10

    path = OUT/f"{fn.__name__}.csv"
    error_path = OUT/f"{fn.__name__}_errors.csv"

    print()
    print("="*80)
    print(f"测试模块 {fn.__name__}")
    print(f"测试规模 {pairs}")
    print(f"测试来源 {sources}")
    print(f"样本数量 {total}")
    print(f"策略数量 {len(POLICIES)}")
    print(f"并行进程 {WORKERS}")
    print("="*80)

    start = time.perf_counter()

    writer = None
    error_writer = None

    with (
        Pool(WORKERS) as pool,
        path.open("w",encoding="utf-8-sig",newline="") as f,
        error_path.open("w",encoding="utf-8-sig",newline="") as ef
    ):
        tasks = (
            (fn,args) for args in jobs
        )

        results = pool.imap_unordered(
            worker,
            tasks,
            chunksize=chunksize
        )

        for t,(rows,errors) in enumerate(results,1):
            if writer is None:
                writer = csv.DictWriter(
                    f,
                    fieldnames=rows[0].keys()
                )
                writer.writeheader()

            writer.writerows(rows)

            if errors:
                if error_writer is None:
                    error_writer = csv.DictWriter(
                        ef,
                        fieldnames=errors[0].keys()
                    )
                    error_writer.writeheader()

                error_writer.writerows(errors)

            if t%interval==0 or t==total:
                elapsed = time.perf_counter()-start
                eta = elapsed*(total-t)/t

                row = rows[0]

                print(
                    f"[{t:>7}/{total:>7}] "
                    f"{100*t/total:6.2f}% "
                    f"n={row['n']:>2} "
                    f"{row['source']:<7} "
                    f"elapsed={b.format_time(elapsed)} "
                    f"eta={b.format_time(eta)}",
                    flush=True
                )

                f.flush()
                ef.flush()

    if fn==sample:
        summary_sample(path)
    else:
        summary_game(path)

#====================程序入口====================

def main():
    OUT.mkdir(parents=True,exist_ok=True)

    start = time.perf_counter()

    #残局对拍
    run(
        sample,
        PAIRS,
        b.SOURCES,
        SAMPLES
    )

    #完整对局
    run(
        game,
        GAME_PAIRS,
        WITCHES,
        GAMES
    )

    elapsed = time.perf_counter()-start

    print()
    print("="*80)
    print(f"总耗时 {b.format_time(elapsed)}")
    print("="*80)

if __name__=="__main__":
    main()