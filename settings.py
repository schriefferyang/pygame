"""全部可调数值，按用途分成若干类。

用法：import settings as S，然后写 S.Player.SPEED、S.Color.RED 等。
单位：速度为像素/秒，时间为秒，长度为像素。
写成 (小, 大) 的“范围”表示随机取值；写成 (开局, 上限) 的“难度”表示随难度变化，难度为 1 时达到第二个值。
"""
import math


class Screen:
    """窗口与字体。"""
    WIDTH, HEIGHT = 480, 720
    FPS = 60
    MAX_DT = 1 / 30             # 单帧最长时间，防止卡顿后物体瞬移
    TITLE = "无限雷霆"
    FONT_PATH = r"C:\Windows\Fonts\msyh.ttc"


class State:
    """游戏所处的界面。"""
    TITLE = "title"     # 标题
    PLAY = "play"       # 游戏中
    PAUSE = "pause"     # 暂停
    OVER = "over"       # 结束


class FontSize:
    """字号。"""
    SMALL = 16
    NORMAL = 20
    LARGE = 30
    TITLE = 52
    ALL = (SMALL, NORMAL, LARGE, TITLE)


class Color:
    """通用颜色 (红, 绿, 蓝)。"""
    BG = (8, 10, 24)
    WHITE = (240, 245, 255)
    GRAY = (140, 150, 175)
    CYAN = (90, 220, 255)
    RED = (255, 80, 95)
    ORANGE = (255, 165, 60)
    YELLOW = (255, 225, 100)
    GREEN = (110, 235, 150)
    VEIL = (5, 8, 20, 170)      # 暂停/结束时的半透明遮罩


class World:
    """飞行与背景，不随难度变化。"""
    SCROLL_SPEED = 120          # 背景滚动速度
    DISTANCE_RATE = 40          # 每秒飞行距离，即每秒基础分
    STAR_COUNT = 45             # 星星数量，0 为不显示
    STAR_BRIGHTNESS = 80        # 星星亮度，最高 215


class Level:
    """一档难度。"""

    def __init__(self, key, name, scale, start, top, spawn, ranked=True):
        """记录这一档的各项数值。

        输入：
            key: 在最高分文件中的名称
            name: 显示的名称
            scale: 越大，难度上升越慢
            start: 开局时的难度
            top: 难度上限，可以超过 1
            spawn: 敌机出现间隔的倍数，越小敌机越多
            ranked: 是否记录最高分
        输出：无
        """
        self.key, self.name, self.scale, self.start = key, name, scale, start
        self.top, self.spawn, self.ranked = top, spawn, ranked


class Difficulty:
    """难度档位。各对象具体怎么变难，见各类中的“难度”项。"""
    PRACTICE = Level("practice", "练习", scale=5000, start=0, top=0.7, spawn=1.3, ranked=False)
    NORMAL = Level("normal", "普通", scale=3750, start=0, top=1.25, spawn=1)
    HARD = Level("hard", "困难", scale=2900, start=0.2, top=1.5, spawn=0.75)
    ALL = (PRACTICE, NORMAL, HARD)      # 标题界面中从左到右的顺序
    POWER_BOOST = 0.25          # 火力每高一级，难度上升加快的比例


class Player:
    """玩家。"""
    SPEED = 300
    MAX_LIVES = 6               # 初始血量，也是血量上限
    MAX_POWER = 5               # 与 SHOTS 的级数一致
    RADIUS = 5                  # 受击判定，远小于机体
    PICKUP_RADIUS = 28          # 拾取道具的范围
    INVINCIBLE_TIME = 2.0       # 受击后的无敌时间
    MARGIN_X, MARGIN_Y = 26, 30     # 与屏幕边缘的最小距离
    START_BOTTOM = 110          # 出生点距屏幕底部的距离

    FIRE_INTERVAL = 0.14
    BULLET_SPEED = 720
    BULLET_RADIUS = 5
    # 火力等级: [(横向偏移, 横向速度), ...]，每项为一发子弹
    SHOTS = {
        1: [(0, 0)],
        2: [(-9, 0), (9, 0)],
        3: [(-12, -10), (0, 0), (12, 10)],
        4: [(-15, -10), (-5, 0), (5, 0), (15, 10)],
        5: [(-15, -10), (-8, 0), (0, 0), (8, 0), (15, 10)],
    }
    # 火力等级: 升到下一级所需的经验；满级后每攒满一次只恢复生命
    # 每级不要超过前一级的 2 倍，否则受击降级后会立刻升回来
    XP_NEED = {1: 15, 2: 25, 3: 50, 4: 80, 5: 80}
    NOTICE_TIME = 1.0           # 升级提示的显示时间


class Enemy:
    """小飞机和大飞机的共同设置。"""
    MAX_BULLETS = 220           # 同屏敌弹上限
    FIRE_MIN_Y = 20             # 只在这两个高度之间开火，避免贴脸射击
    FIRE_MAX_Y = Screen.HEIGHT * 0.6
    EXIT_Y = 440                # 到此高度开始转为横向退场
    EXIT_SPEED = 260
    EXIT_TURN_TIME = 0.5        # 转向所需时间
    FLASH_TIME = 0.06           # 被击中时闪白的时间


class Fighter:
    """小飞机：发射圆弹。"""
    HP = 3
    SCORE = 10
    XP = 1                      # 击毁后获得的经验
    DAMAGE = 1                  # 子弹或撞击对玩家的伤害
    SPEED = 130
    RADIUS = 15
    FIRST_SPAWN = 1.0           # 开局后多久首次出现
    SPAWN_INTERVAL = (0.7, 1.4)     # 范围：出现间隔
    SPAWN_MARGIN = 30           # 出现位置与左右边缘的最小距离

    FIRST_FIRE = (0.4, 1.0)     # 范围：出现后多久首次开火
    FIRE_INTERVAL = (2.2, 1.2)      # 难度：开火间隔
    FIRE_INTERVAL_MIN = 0.8     # 难度超过 1 后，开火间隔的下限
    BULLET_SPEED = 160          # 应大于 SPEED，否则会追上自己的子弹
    BULLET_RADIUS = 5


class Gunship:
    """大飞机：发射长条弹。"""
    HP = 10
    SCORE = 50
    XP = 15                     # 击毁后获得的经验
    DAMAGE = 1                  # 子弹或撞击对玩家的伤害
    SPEED = 60
    RADIUS = 27
    DROP_CHANCE = 0.6           # 玩家缺血时，击毁后掉落红心的概率
    FIRST_SPAWN = 3.0
    SPAWN_INTERVAL = (2.5, 4.0)     # 范围：出现间隔
    SPAWN_MARGIN = 50
    LIMIT = (1, 3)              # 难度：同屏数量上限
    EXTRA_FROM = 1.15           # 难度达到此值后，同屏上限再加一架

    FIRST_FIRE = 1.0
    FIRE_INTERVAL = (1.4, 0.6)      # 难度：开火间隔
    FIRE_INTERVAL_MIN = 0.45    # 难度超过 1 后，开火间隔的下限
    BULLET_SPEED = 250
    BULLET_RADIUS = 3           # 长条弹的半宽
    BULLET_HALF_LENGTH = 10     # 判定线段的半长
    # 扇形弹幕：(难度低于此值时使用, 子弹数, 相邻子弹夹角)
    FANS = (
        (0.25, 3, math.radians(18)),
        (0.50, 5, math.radians(16)),
        (0.75, 7, math.radians(14)),
    )
    DOUBLE_FROM = 0.3           # 难度达到此值后，扇形弹变为两联发
    DOUBLE_SPACING = 34         # 两联发前后两发的距离
    RING_COUNT = 18             # 难度超过以上全部后，与最后一种扇形交替的环形弹数


class Meteor:
    """陨石：打不坏，只能躲；会挡下双方的子弹。"""
    DAMAGE = 2                  # 撞击对玩家的伤害
    SPEED = (180, 520)          # 难度：下落速度
    RADIUS = (20, 34)           # 范围：半径
    COUNT = (2, 4)              # 范围：每波数量
    GAP = 120                   # 每波至少留出的缺口宽度
    FIRST_SPAWN = 6.0
    SPAWN_INTERVAL = (3.0, 4.5)     # 范围：开局的出现间隔
    SPAWN_INTERVAL_MIN = (1.4, 2.2)     # 范围：难度最高时的出现间隔，再短可能来不及躲
    WARNING_TIME = 0.8          # 落下前的预警时间


class Item:
    """道具：红心。"""
    SPEED = 90
    RADIUS = 14


class Explosion:
    """各种爆炸的粒子数量，以及粒子本身的随机范围。"""
    BLOCKED = 2                 # 子弹被陨石挡下
    PICKUP = 8                  # 拾取道具
    LEVEL_UP = 30               # 升级
    FIGHTER = 14                # 击毁小飞机
    CRASH = 20                  # 敌机撞上玩家
    PLAYER_HIT = 30             # 玩家受击
    GUNSHIP = 34                # 击毁大飞机
    PLAYER_DEAD = 60            # 玩家阵亡

    SPEED = (40, 220)
    LIFE = (0.25, 0.6)
    SIZE = (2, 6)


class Sound:
    """音效音量，0~1。"""
    VOLUME = 0.6                # 总音量
    MIN_INTERVAL = 0.05         # 同一音效的最短间隔，避免刺耳
    LEVELS = {                  # 各音效的相对音量
        "shoot": 0.12,          # 玩家射击
        "hit": 0.15,            # 击中敌机
        "fighter": 0.4,         # 小飞机爆炸
        "gunship": 0.8,         # 大飞机爆炸
        "hurt": 0.9,            # 玩家受击
        "level_up": 0.6,        # 升级
        "pickup": 0.6,          # 拾取红心
        "warning": 0.35,        # 陨石预警
        "over": 0.7,            # 游戏结束
    }
