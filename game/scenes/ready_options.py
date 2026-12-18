from modes.tarot_race.config import FATIGUE_INITIAL

#====================玩法配置====================

#玩法分类
GROUPS = {
    "solo": ("classic", "witch", "fool_journey"),
    "multi": ("tarot_duel", "tarot_race", "fate_battle"),
    "online": ("tarot_duel", "tarot_race", "fate_battle"),
}

#玩法名称
TITLES = {
    "classic": "塔罗配对 · 标准",
    "witch": "塔罗配对 · 魔女",
    "fool_journey": "愚者之旅",
    "tarot_duel": "双人对战",
    "tarot_race": "塔罗竞速",
    "fate_battle": "命运对战",
}

#联机模式映射
ONLINE_MODES = {
    "duel": "tarot_duel",
    "race": "tarot_race",
    "fate": "fate_battle",
}


#====================基础选项====================

#卡牌对数
PAIRS = (2, 3, 4, 5, 6, 7, 8, 9, 12, 15, 18, 20, 22)

#观察时间
OBS_TIMES = (0.1, 0.3, 0.5, 1.0, 2.0, 3.0, 5.0, 10.0)

#反应时间
REACTION_TIMES = (1, 2, 3, 5, 10, 20, 30)
NET_REACTION_TIMES = tuple(t * 2 for t in REACTION_TIMES)

#配对方式
PAIRING = ("single", "full")
PAIRING_NAMES = ("单次配对", "完全配对")

#牌面样式
DECK_NAMES = ("简化牌组", "塔罗牌组")

#难度设置
DIFFICULTIES = ("休闲", "简单", "普通", "困难", "地狱")
BOT_TIERS = ("简单", "普通", "困难", "地狱")
RACE_TIERS = BOT_TIERS + ("进度贪心", "关系学习")

#玩家数量
PLAYER_COUNTS = (2, 3, 4)


#====================选项生成====================

# 根据玩法及当前牌对数生成配置项
def options(mode, online = False, players = 2, size = 12):
    if mode not in TITLES:
        raise ValueError(f"未知游戏模式：{mode}")

    if mode == "fool_journey":
        return []

    rows = []

    #添加选项
    def add(key, name, values, default, labels=None, unit=""):
        if labels is None:
            labels = tuple(f"{v:g}{unit}" for v in values)

        rows.append((key, name, values, labels, default))

    #玩法判断
    classic = mode in ("classic", "witch")
    duel = mode == "tarot_duel"
    race = mode == "tarot_race"
    fate = mode == "fate_battle"

    #卡牌数量限制
    pairs = PAIRS if classic or duel else tuple(n for n in PAIRS if n >= 8)
    count = 4 if classic else 22 if fate else 12

    #配对方式
    if classic or duel:
        add("pairing", "配对方式", PAIRING, "single", PAIRING_NAMES)

    #========== 卡牌对数 ==========
    add(
        "n",
        "卡牌对数 n" if race and not online else "卡牌对数",
        pairs,
        count,
        unit = " 对"
    )

    #========== 本地塔罗竞速参数 ==========
    if race and not online:
        add(
            "g",
            "目标分数 g",
            range(1, size+1),
            size//2,
            unit = " 分"
        )

        add(
            "s",
            "命运牌数 s",
            range(size+1),
            0,
            unit = " 对"
        )

        add(
            "M",
            "魔女初始上限 M",
            range(max(22, FATIGUE_INITIAL)+1),
            FATIGUE_INITIAL
        )

    #观察时间
    if mode != "witch":
        add("obs_time", "观察时间", OBS_TIMES, 2.0, unit=" 秒")

    #计时方式
    if mode == "classic" or (online and duel):
        name = "观察模式" if online else "计时方式"
        add("strict", name, (False, True), False, ("标准", "严格"))

    #牌面样式
    if mode == "classic" or (duel and not online):
        add("deck", "牌面样式", (0, 1), 0, DECK_NAMES)

    #反应时间
    if mode == "witch" or duel:
        times = NET_REACTION_TIMES if online else REACTION_TIMES
        add("reaction", "反应时间", times, 6 if online else 3, unit=" 秒")

    #经典模式难度
    if classic:
        name = "玩家难度" if mode == "witch" else "游戏难度"
        add("difficulty", name, range(len(DIFFICULTIES)), 4, DIFFICULTIES)

    #双人对战难度
    elif duel and not online:
        add("player_bot", "对手玩家难度", range(len(DIFFICULTIES)), 2, DIFFICULTIES)
        add("witch_bot", "对手魔女难度", range(len(DIFFICULTIES)), 2, DIFFICULTIES)

    #命运对战人数及难度
    elif fate and not online:
        add("players", "玩家数量", PLAYER_COUNTS, 2, unit=" 人")

        for i in range(players - 1):
            add(f"bot{i}", f"人机 {i + 1} 难度", range(len(BOT_TIERS)), 2, BOT_TIERS)

    #辅助记忆
    add("assist", "辅助记忆", (False, True), False, ("关闭", "开启"))

    return rows