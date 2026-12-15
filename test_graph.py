import time

import benchmark_second as b

from modes.classic.graph import (
    graph,
    component,
    features,
    moves,
    Search
)

#====================基础配置====================

#特征测试
FEATURE_PAIRS = (3,4,5,6,8,12,22)
FEATURE_SAMPLES = 200

#MinMax对拍
SEARCH_PAIRS = (3,4,5,6)
SEARCH_SAMPLES = 50

#性能测试
SPEED_PAIRS = (6,8,12,22)

#随机种子
SEED = 0

#浮点误差
EPS = 1e-9

#====================状态图测试====================

def check_graph(player,board,first=None):
    player_key = graph(player.state,first)
    witch_key = graph(board,first)

    if player_key!=witch_key:
        raise RuntimeError(
            f"状态图不一致\\n"
            f"player={player_key}\\n"
            f"witch={witch_key}"
        )

    original = board.feature_vector()
    abstract = features(player_key)

    if original!=abstract:
        raise RuntimeError(
            f"特征向量不一致\\n"
            f"graph={player_key}\\n"
            f"original={original}\\n"
            f"abstract={abstract}"
        )

    return player_key

#特征向量一致性
def test_features():
    count = 0
    states = set()

    print("="*70)
    print("状态图及特征向量测试")
    print("="*70)

    start = time.perf_counter()

    for n in FEATURE_PAIRS:
        for index in range(FEATURE_SAMPLES):
            seed = SEED+index
            source = b.SOURCES[index%2]

            player,board,rng = b.generate(
                n,
                seed,
                source
            )

            #回合开始
            key = check_graph(player,board)

            states.add(key)
            count += 1

            #随机第一张
            first = rng.choice(board.active_positions())

            x = b.reveal(
                board,
                first,
                rng
            )

            player.observe_first(first,x)

            #上半回合结束
            key = check_graph(
                player,
                board,
                first
            )

            states.add(key)
            count += 1

        print(
            f"n={n:>2} "
            f"checked={count:>6} "
            f"unique={len(states):>6}",
            flush=True
        )

    elapsed = time.perf_counter()-start

    print()
    print(f"检查次数 {count}")
    print(f"不同状态 {len(states)}")
    print(f"耗时 {elapsed:.3f}s")
    print(f"分量缓存 {component.cache_info()}")
    print(f"特征缓存 {features.cache_info()}")

#====================MinMax对拍====================

#将具体位置映射到简并代表位置
def representative(state,i):
    j = state.par[i]

    if j==0:
        return state.status_positions("U")[0]

    return min(i,j)

#单组残局对拍
def compare(n,seed,source,search):
    player,board,rng = b.generate(
        n,
        seed,
        source
    )

    witch = b.ClassicEvaluationWitch(
        board,
        "full",
        seed
    )

    key = check_graph(player,board)

    #状态图四层搜索
    scores = search.solve(player.state)

    original = {}

    #原版逐位置搜索
    for i in board.active_positions():
        j = representative(player.state,i)

        value,_ = witch.evaluate_MaxMinMax(
            i,
            board.equiv_positions(i)
        )

        original[i] = value

        if abs(scores[j]-value)>EPS:
            raise RuntimeError(
                f"MinMax评估不一致\\n"
                f"n={n} seed={seed} source={source}\\n"
                f"position={i} representative={j}\\n"
                f"graph={key}\\n"
                f"old={value}\\n"
                f"new={scores[j]}\\n"
                f"val={player.state.val}\\n"
                f"par={player.state.par}\\n"
                f"unused={player.state.unused}"
            )

    #检查最优值
    old_best = min(original.values())
    new_best = min(scores.values())

    if abs(old_best-new_best)>EPS:
        raise RuntimeError(
            f"最优值不一致 seed={seed}"
        )

    #检查最优动作集合
    old_optimal = {
        representative(player.state,i)
        for i,v in original.items()
        if abs(v-old_best)<=EPS
    }

    new_optimal = {
        i for i,v in scores.items()
        if abs(v-new_best)<=EPS
    }

    if old_optimal!=new_optimal:
        raise RuntimeError(
            f"最优动作集合不一致\\n"
            f"seed={seed}\\n"
            f"old={old_optimal}\\n"
            f"new={new_optimal}"
        )

    return len(original),len(scores)

#批量MinMax对拍
def test_search():
    print()
    print("="*70)
    print("MinMax一致性测试")
    print("="*70)

    _,board,_ = b.create_board(3,SEED)

    witch = b.ClassicEvaluationWitch(
        board,
        "full",
        SEED
    )

    search = Search(witch.weights)

    total = 0
    reduced = 0
    samples = 0

    start = time.perf_counter()

    for n in SEARCH_PAIRS:
        for index in range(SEARCH_SAMPLES):
            seed = SEED+index
            source = b.SOURCES[index%2]

            a,b_count = compare(
                n,
                seed,
                source,
                search
            )

            total += a
            reduced += b_count
            samples += 1

        print(
            f"n={n:>2} "
            f"samples={samples:>5} "
            f"original={total:>6} "
            f"reduced={reduced:>6} "
            f"cache={len(search.cache):>6}",
            flush=True
        )

    elapsed = time.perf_counter()-start

    print()
    print(f"残局数量 {samples}")
    print(f"原始候选 {total}")
    print(f"简并候选 {reduced}")
    print(f"候选保留率 {reduced/total:.4%}")
    print(f"缓存状态 {len(search.cache)}")
    print(f"评估异常 0")
    print(f"耗时 {elapsed:.3f}s")

#====================初始局面性能测试====================

def test_speed():
    print()
    print("="*80)
    print("初始局面性能测试")
    print("="*80)

    for n in SPEED_PAIRS:
        player,board,rng = b.create_board(n,SEED)

        witch = b.ClassicEvaluationWitch(
            board,
            "full",
            SEED
        )

        search = Search(witch.weights)

        #清理跨测试缓存
        features.cache_clear()
        component.cache_clear()

        #原版三层搜索
        start = time.perf_counter()

        old,_ = witch.evaluate_MaxMinMax(
            1,
            board.equiv_positions(1)
        )

        old_time = time.perf_counter()-start

        #状态图四层搜索
        start = time.perf_counter()

        scores = search.solve(player.state)
        new = min(scores.values())

        new_time = time.perf_counter()-start

        if abs(old-new)>EPS:
            raise RuntimeError(
                f"初始局面评估不一致 n={n}"
            )

        #缓存重复搜索
        start = time.perf_counter()

        for _ in range(100):
            search.solve(player.state)

        cached_time = (
            time.perf_counter()-start
        )/100

        print(
            f"n={n:>2} "
            f"old={old_time*1000:>10.4f}ms "
            f"new={new_time*1000:>9.4f}ms "
            f"cached={cached_time*1000:>9.4f}ms "
            f"speedup={old_time/max(new_time,1e-12):>8.2f}x",
            flush=True
        )

#====================状态展示====================

def show_graph():
    print()
    print("="*70)
    print("随机状态图示例")
    print("="*70)

    for seed in range(5):
        player,board,rng = b.generate(
            12,
            seed,
            "random"
        )

        key = graph(player.state)

        first = player.choose_first(
            board.active_positions()
        )

        x = b.reveal(
            board,
            first,
            rng
        )

        player.observe_first(first,x)

        after = graph(player.state,first)

        print()
        print(f"seed={seed}")
        print(f"回合开始 {key}")
        print(f"第一张位置 {first}")
        print(f"第一张数值 {x}")
        print(f"上半回合 {after}")
        print(f"特征向量 {features(after)}")

#====================程序入口====================

def main():
    start = time.perf_counter()

    test_features()
    test_search()
    test_speed()
    show_graph()

    elapsed = time.perf_counter()-start

    print()
    print("="*70)
    print("全部测试通过")
    print(f"总耗时 {elapsed:.3f}s")
    print("="*70)

if __name__=="__main__":
    main()