"""无限生成、难度曲线与敌方弹幕。"""
import math
import random

import settings as S
from sprites import EnemyBullet, Fighter, Gunship, GunshipBullet, Meteor


def difficulty(progress, level):
    """根据难度进度计算难度，平滑上升且有上限。

    输入：
        progress: 难度进度，随时间增加，火力越高增加越快
        level: 难度档位（S.Level）
    输出：
        当前难度（越大越难，不超过 level.top）
    """
    return lerp((level.start, level.top), 1 - math.exp(-progress / level.scale))


def lerp(pair, d):
    """线性插值"""
    return pair[0] + (pair[1] - pair[0]) * d


def gunship_limit(d):
    """当前难度下，同屏最多允许的大飞机数量。"""
    lo, hi = S.Gunship.LIMIT
    return min(hi, lo + int(d * (hi - lo + 1))) + (d >= S.Gunship.EXTRA_FROM)


def _fan(x, y, angle, count, spread):
    """生成扇形弹幕中每发子弹的位置和角度。
    输入：
        x: 发射点的横坐标（像素）
        y: 发射点的纵坐标（像素）
        angle: 扇形中心的角度（弧度，0 为向右，π/2 为向下）
        count: 子弹数量
        spread: 相邻两发的夹角（弧度）
    输出：
        list，每项为一发子弹的 (横坐标, 纵坐标, 角度)
    """
    # 最左侧一发的角度
    start = angle - spread * (count - 1) / 2
    return [(x, y, start + spread * i) for i in range(count)]


def fire_pattern(ship, player, d):
    """按难度生成敌机这一轮的子弹。
    输入：
        ship: 开火的敌机（Fighter 或 Gunship），其开火冷却会被重置
        player: 玩家对象（Player），作为瞄准目标
        d: 当前难度
    输出：
        本轮发射的子弹列表：小飞机为 EnemyBullet，大飞机为 GunshipBullet
    """
    x, y = ship.x, ship.y
    # 从敌机指向玩家的角度
    aim = math.atan2(player.y - y, player.x - x)
    if isinstance(ship, Fighter):
        ship.cooldown = max(S.Fighter.FIRE_INTERVAL_MIN, lerp(S.Fighter.FIRE_INTERVAL, d))
        v = S.Fighter.BULLET_SPEED
        return [EnemyBullet(x, y, math.cos(aim) * v, math.sin(aim) * v)]
    # 选出当前难度对应的扇形；超过全部难度后保持最后一种
    for limit, count, spread in S.Gunship.FANS:
        if d < limit:
            break
    # 最高难度下，扇形与环形交替
    ring = d >= limit and ship.volley % 2 == 0
    if ring:
        count, spread = S.Gunship.RING_COUNT, math.tau / S.Gunship.RING_COUNT
    shots = _fan(x, y, aim, count, spread)
    # 两联发：每个方向在前方再加一发；环形弹不加，避免无处可躲
    if d >= S.Gunship.DOUBLE_FROM and not ring:
        gap = S.Gunship.DOUBLE_SPACING
        shots += [(sx + math.cos(t) * gap, sy + math.sin(t) * gap, t) for sx, sy, t in shots]
    ship.volley += 1
    ship.cooldown = max(S.Gunship.FIRE_INTERVAL_MIN, lerp(S.Gunship.FIRE_INTERVAL, d))
    v = S.Gunship.BULLET_SPEED
    return [GunshipBullet(sx, sy, math.cos(t) * v, math.sin(t) * v) for sx, sy, t in shots]


def make_meteor_wave(d):
    """生成一波陨石：先随机选定缺口，再把陨石放在缺口以外。

    输入：
        d: 当前难度
    输出：
        陨石列表（Meteor）
    """
    gap = random.uniform(0, S.Screen.WIDTH - S.Meteor.GAP)
    speed = lerp(S.Meteor.SPEED, d)
    wave = []
    count = random.randint(*S.Meteor.COUNT)
    for _ in range(60):
        if len(wave) == count:
            break
        r = random.randint(*S.Meteor.RADIUS)
        x = random.uniform(r, S.Screen.WIDTH - r)
        # 落在缺口内，重新选位置
        if gap - r < x < gap + S.Meteor.GAP + r:
            continue
        # 与同一波的其他陨石重叠，重新选位置
        if any(abs(x - m.x) < r + m.radius for m in wave):
            continue
        wave.append(Meteor(x, r, speed))
    return wave


class Spawner:
    """按倒计时不断生成敌机和陨石。"""

    def __init__(self, level):
        """设置小飞机、大飞机和陨石首次出现的倒计时。

        输入：
            level: 难度档位（S.Level）
        输出：无
        """
        self.level = level
        self.fighter_t = S.Fighter.FIRST_SPAWN
        self.gunship_t = S.Gunship.FIRST_SPAWN
        self.meteor_t = S.Meteor.FIRST_SPAWN
        self.warnings = []      # [剩余时间, 陨石列表]

    def update(self, dt, progress, enemies, meteors):
        """倒计时结束时生成敌机；陨石先进入预警，预警结束才落下。

        输入：
            dt: 距上一帧的时间（秒）
            progress: 难度进度，见 difficulty
            enemies: 敌机列表，新敌机会直接加入其中
            meteors: 陨石列表，预警结束的陨石会直接加入其中
        输出：
            True 表示本帧出现了新的陨石预警
        """
        warned = False
        d = difficulty(progress, self.level)
        self.fighter_t -= dt
        self.gunship_t -= dt
        self.meteor_t -= dt
        if self.fighter_t <= 0:
            self.fighter_t = random.uniform(*S.Fighter.SPAWN_INTERVAL) * self.level.spawn
            margin = S.Fighter.SPAWN_MARGIN
            enemies.append(Fighter(random.uniform(margin, S.Screen.WIDTH - margin)))
        if self.gunship_t <= 0:
            ships = [e for e in enemies if isinstance(e, Gunship)]
            if len(ships) < gunship_limit(d):
                margin = S.Gunship.SPAWN_MARGIN
                x = random.uniform(margin, S.Screen.WIDTH - margin)
                # 不与刚入场的炮艇重叠
                if all(abs(x - s.x) > 80 or s.y > 60 for s in ships):
                    self.gunship_t = random.uniform(*S.Gunship.SPAWN_INTERVAL) * self.level.spawn
                    enemies.append(Gunship(x))
        if self.meteor_t <= 0:
            # 难度越高，陨石来得越频繁；按难度 1 封顶，再快就躲不开了
            d = min(d, 1)
            start, end = S.Meteor.SPAWN_INTERVAL, S.Meteor.SPAWN_INTERVAL_MIN
            self.meteor_t = random.uniform(lerp((start[0], end[0]), d), lerp((start[1], end[1]), d))
            self.warnings.append([S.Meteor.WARNING_TIME, make_meteor_wave(d)])
            warned = True
        for w in self.warnings:
            w[0] -= dt
            if w[0] <= 0:
                meteors.extend(w[1])
        self.warnings = [w for w in self.warnings if w[0] > 0]
        return warned
