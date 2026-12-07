"""游戏物体：数据与运动。怎么画见 draw.py。"""
import math
import random

import settings as S


def hit(a, b, ra=None):
    """圆形碰撞检测：两个圆心的距离小于半径之和即为碰到。

    输入：
        a: 第一个物体，需有 x、y、radius
        b: 第二个物体，需有 x、y、radius
        ra: 临时代替 a.radius 的半径；默认 None，表示不代替
    输出：
        True 表示碰到，False 表示没碰到
    """
    r = (a.radius if ra is None else ra) + b.radius
    return (a.x - b.x) ** 2 + (a.y - b.y) ** 2 < r * r


class Thing:
    """沿直线运动的物体，离开屏幕后失效。"""
    img = None
    radius = 8

    def __init__(self, x, y, vx=0, vy=0):
        """设置初始位置和速度。

        输入：
            x: 横坐标（像素，向右为正）
            y: 纵坐标（像素，向下为正）
            vx: 横向速度（像素/秒，向右为正）
            vy: 纵向速度（像素/秒，向下为正）
        输出：无
        """
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.alive = True

    def update(self, dt):
        """按速度移动；飞出屏幕较远后标记为失效。

        输入：
            dt: 距上一帧的时间（秒）
        输出：无
        """
        self.x += self.vx * dt
        self.y += self.vy * dt
        if not (-80 < self.x < S.Screen.WIDTH + 80 and -120 < self.y < S.Screen.HEIGHT + 80):
            self.alive = False

    def touches(self, other):
        """是否碰到另一个圆形物体，默认用圆形判定。

        输入：
            other: 玩家或陨石等，需有 x、y、radius
        输出：
            True 表示碰到，False 表示没碰到
        """
        return hit(other, self)


class PlayerBullet(Thing):
    """玩家的子弹。"""
    img, radius = "player_bullet", S.Player.BULLET_RADIUS

    def update(self, dt):
        """移动子弹，飞出屏幕顶端后失效。

        输入：
            dt: 距上一帧的时间（秒）
        输出：无
        """
        super().update(dt)
        if self.y < -15:        # 不打屏幕外的敌人
            self.alive = False


class EnemyBullet(Thing):
    """小飞机的圆弹。"""
    img, radius = "enemy_bullet", S.Fighter.BULLET_RADIUS
    damage = S.Fighter.DAMAGE


class GunshipBullet(EnemyBullet):
    """大飞机的长条弹，判定为沿飞行方向的线段。"""
    radius = S.Gunship.BULLET_RADIUS
    half_length = S.Gunship.BULLET_HALF_LENGTH
    damage = S.Gunship.DAMAGE

    def __init__(self, x, y, vx, vy):
        """记录飞行方向的单位向量，供命中判定使用。

        输入：
            x: 横坐标（像素，向右为正）
            y: 纵坐标（像素，向下为正）
            vx: 横向速度（像素/秒，向右为正）
            vy: 纵向速度（像素/秒，向下为正）
        输出：无
        """
        super().__init__(x, y, vx, vy)
        speed = math.hypot(vx, vy)
        self.ux, self.uy = vx / speed, vy / speed
        self.picture = None     # 旋转后的图片，首次绘制时由 draw.py 生成

    def touches(self, other):
        """长条判定：求对方到子弹线段的最近距离，小于半径之和即命中。

        输入：
            other: 玩家或陨石等，需有 x、y、radius
        输出：
            True 表示碰到，False 表示没碰到
        """
        dx, dy = other.x - self.x, other.y - self.y
        # 对方在弹身方向上的投影，再限制在线段范围内
        along = dx * self.ux + dy * self.uy
        along = min(max(along, -self.half_length), self.half_length)
        r = other.radius + self.radius
        return (dx - along * self.ux) ** 2 + (dy - along * self.uy) ** 2 < r * r


class Item(Thing):
    """道具：红心，拾取后恢复生命。"""
    img, radius = "heart", S.Item.RADIUS

    def __init__(self, x, y):
        """创建道具，横坐标会限制在屏幕内。

        输入：
            x: 横坐标（像素，向右为正）
            y: 纵坐标（像素，向下为正）
        输出：无
        """
        super().__init__(min(max(x, 24), S.Screen.WIDTH - 24), y, 0, S.Item.SPEED)


class Enemy(Thing):
    """下飞到 EXIT_Y 后转向较近的一侧，水平飞出屏幕。"""
    side = 0        # 退场方向：-1 左，1 右，0 尚未退场
    cooldown = 0    # 距下次开火的时间
    flash = 0       # 受击闪白的剩余时间

    def ready(self):
        """能否开火：冷却完毕，且位于允许开火的高度范围内。

        输入：无
        输出：
            True 表示可以开火，False 表示不能
        """
        return self.cooldown <= 0 and S.Enemy.FIRE_MIN_Y < self.y < S.Enemy.FIRE_MAX_Y

    def update(self, dt):
        """移动并减少开火冷却和闪白时间；到达退场高度后，逐渐由下降转为横飞。

        输入：
            dt: 距上一帧的时间（秒）
        输出：无
        """
        super().update(dt)
        self.cooldown -= dt
        self.flash -= dt
        if not self.side and self.y >= S.Enemy.EXIT_Y:
            self.side = -1 if self.x < S.Screen.WIDTH / 2 else 1
            self.turn = 0
            self.dive_speed = self.vy
        if self.side and self.turn < 1:
            self.turn = min(1, self.turn + dt / S.Enemy.EXIT_TURN_TIME)
            self.vy = self.dive_speed * (1 - self.turn)
            self.vx = self.side * S.Enemy.EXIT_SPEED * self.turn


class Fighter(Enemy):
    """小飞机。"""
    img, radius, score = "fighter", S.Fighter.RADIUS, S.Fighter.SCORE
    xp = S.Fighter.XP
    damage = S.Fighter.DAMAGE

    def __init__(self, x):
        """在屏幕顶端外创建小飞机。

        输入：
            x: 出现位置的横坐标（像素）
        输出：无
        """
        super().__init__(x, -30, 0, S.Fighter.SPEED)
        self.hp = S.Fighter.HP
        self.cooldown = random.uniform(*S.Fighter.FIRST_FIRE)   # 错开首发，避免齐射


class Gunship(Enemy):
    """大飞机。"""
    img, radius, score = "gunship", S.Gunship.RADIUS, S.Gunship.SCORE
    xp = S.Gunship.XP
    damage = S.Gunship.DAMAGE

    def __init__(self, x):
        """在屏幕顶端外创建大飞机。

        输入：
            x: 出现位置的横坐标（像素）
        输出：无
        """
        super().__init__(x, -40, 0, S.Gunship.SPEED)
        self.hp = S.Gunship.HP
        self.cooldown = S.Gunship.FIRST_FIRE
        self.volley = 0         # 已开火的轮数，用于交替弹幕


class Meteor(Thing):
    """陨石。"""
    damage = S.Meteor.DAMAGE

    def __init__(self, x, radius, speed):
        """创建陨石，并随机决定不规则的外形和陨石坑。

        输入：
            x: 出现位置的横坐标（像素）
            radius: 陨石半径（像素）
            speed: 下落速度（像素/秒）
        输出：无
        """
        super().__init__(x, -radius - 10, 0, speed)
        self.radius = radius
        self.size = radius * 2 + 4      # 图片边长
        c = self.size / 2
        self.outline = []               # 外形轮廓的各个顶点
        for i in range(11):
            a = math.tau * i / 11
            r = radius * random.uniform(0.88, 1.0)
            self.outline.append((c + math.cos(a) * r, c + math.sin(a) * r))
        self.craters = []               # 陨石坑，每项为 (圆心, 半径)
        for _ in range(4):
            p = (c + random.uniform(-.5, .5) * radius, c + random.uniform(-.5, .5) * radius)
            self.craters.append((p, random.randint(2, max(3, radius // 5))))
        self.picture = None             # 图片，首次绘制时由 draw.py 生成
        self.angle = 0
        self.spin = random.uniform(-120, 120)

    def update(self, dt):
        """下落并自转。

        输入：
            dt: 距上一帧的时间（秒）
        输出：无
        """
        super().update(dt)
        self.angle += self.spin * dt


class Particle:
    """爆炸粒子。"""

    def __init__(self, x, y, color):
        """创建爆炸粒子，方向、速度、寿命和大小都随机。

        输入：
            x: 横坐标（像素，向右为正）
            y: 纵坐标（像素，向下为正）
            color: 主色 (红, 绿, 蓝)
        输出：无
        """
        a, v = random.uniform(0, math.tau), random.uniform(*S.Explosion.SPEED)
        self.x, self.y = x, y
        self.vx, self.vy = math.cos(a) * v, math.sin(a) * v
        self.color = color
        self.life = self.max_life = random.uniform(*S.Explosion.LIFE)
        self.size = random.uniform(*S.Explosion.SIZE)

    @property
    def alive(self):
        """寿命未耗尽即为存活。

        输入：无
        输出：
            True 表示还在显示，False 表示可以移除
        """
        return self.life > 0

    def update(self, dt):
        """移动粒子并减少寿命。

        输入：
            dt: 距上一帧的时间（秒）
        输出：无
        """
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt


class Player:
    """玩家的战机。"""
    radius = S.Player.RADIUS

    def __init__(self):
        """设置玩家的初始位置、生命、火力和经验。

        输入：无
        输出：无
        """
        self.x, self.y = S.Screen.WIDTH / 2, S.Screen.HEIGHT - S.Player.START_BOTTOM
        self.lives = S.Player.MAX_LIVES
        self.power = 1
        self.xp = 0
        self.cooldown = 0
        self.invincible = 0

    def update(self, dt, dx, dy, target=None):
        """移动玩家，减少无敌和开火冷却时间，并自动射击。

        输入：
            dt: 距上一帧的时间（秒）
            dx: 横向移动方向：-1 左，0 不动，1 右
            dy: 纵向移动方向：-1 上，0 不动，1 下
            target: 鼠标位置 (x, y)，有则飞向该处并忽略 dx、dy；默认 None
        输出：
            本帧发射的子弹列表（PlayerBullet）；冷却中则为空列表
        """
        k = S.Player.SPEED * dt
        if target:
            # 朝鼠标直线飞行；一步之内能到就直接到位，避免来回抖动
            dx, dy = target[0] - self.x, target[1] - self.y
            k = min(1, k / (math.hypot(dx, dy) or 1))
        elif dx and dy:
            k *= math.sqrt(0.5)     # 斜向移动乘 √0.5，使各方向速度一致
        self.x = min(max(self.x + dx * k, S.Player.MARGIN_X), S.Screen.WIDTH - S.Player.MARGIN_X)
        self.y = min(max(self.y + dy * k, S.Player.MARGIN_Y), S.Screen.HEIGHT - S.Player.MARGIN_Y)
        self.invincible = max(0, self.invincible - dt)
        self.cooldown -= dt
        if self.cooldown > 0:
            return []
        self.cooldown += S.Player.FIRE_INTERVAL    # 保留零头，使射速不受帧率影响
        y, v = self.y - 28, -S.Player.BULLET_SPEED
        return [PlayerBullet(self.x + ox, y, vx, v) for ox, vx in S.Player.SHOTS[self.power]]

    @property
    def xp_ratio(self):
        """经验条的进度（0~1）。"""
        return self.xp / S.Player.XP_NEED[self.power]

    def heal(self):
        """恢复一颗心，不超过上限。"""
        self.lives = min(S.Player.MAX_LIVES, self.lives + 1)

    def gain_xp(self, n):
        """获得经验；每攒满一次，火力升一级并恢复一颗心，多余的经验保留。

        输入：
            n: 获得的经验
        输出：
            升级的次数
        """
        self.xp += n
        count = 0
        while self.xp >= S.Player.XP_NEED[self.power]:
            self.xp -= S.Player.XP_NEED[self.power]
            self.power = min(S.Player.MAX_POWER, self.power + 1)
            self.heal()
            count += 1
        return count

    def take_hit(self, damage):
        """受击：扣血，扣半条经验（不够扣则火力降一级），并获得短暂无敌。

        输入：
            damage: 扣除的血量
        输出：无
        """
        self.lives = max(0, self.lives - damage)
        half = S.Player.XP_NEED[self.power] / 2
        if self.xp >= half:
            self.xp -= half
        else:
            self.power = max(1, self.power - 1)     # 降级时保留经验
        self.invincible = S.Player.INVINCIBLE_TIME


class Starfield:
    """滚动的星空背景。"""

    def __init__(self):
        """随机生成星星，每颗为 [x, y, 深度]，深度越大越亮、移动越快。

        输入：无
        输出：无
        """
        # 近处的星更亮；各层速度固定，不随难度变化
        self.stars = [[random.uniform(0, S.Screen.WIDTH), random.uniform(0, S.Screen.HEIGHT), random.choice((.35, .6, 1))]
                      for _ in range(S.World.STAR_COUNT)]

    def update(self, dt):
        """星星向下滚动，落出底部后回到顶端的随机位置。

        输入：
            dt: 距上一帧的时间（秒）
        输出：无
        """
        for st in self.stars:
            st[1] += S.World.SCROLL_SPEED * st[2] * dt
            if st[1] > S.Screen.HEIGHT:
                st[0], st[1] = random.uniform(0, S.Screen.WIDTH), 0
