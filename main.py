"""无限雷霆：无限模式纵版射击。运行：python main.py"""
import json
import os
import random

import pygame

import settings as S
from draw import Renderer, level_rects
from settings import State
from sound import NoSound, Sounds
from spawner import Spawner, difficulty, fire_pattern
from sprites import Gunship, Item, Particle, Player, Starfield, hit


class Score:
    """分数：本局得分，以及各难度的历史最高分。"""
    FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "highscore.json")

    def __init__(self):
        """读取历史最高分，并把本局得分清零。"""
        self.level = S.Difficulty.NORMAL
        self.bests = self.load()
        self.reset()

    def reset(self):
        """清零本局得分，保留最高分。"""
        self.distance = 0.0         
        self.bonus = 0              
        self.new_record = False     

    @property
    def total(self):
        """本局总分 = 飞行距离 + 击毁奖励。
        """
        return int(self.distance) + self.bonus

    @property
    def best(self):
        """当前难度的最高分；练习模式没有纪录，为 0。"""
        return self.bests.get(self.level.key, 0)

    def record(self):
        """若本局总分超过当前难度的最高分，则更新并保存纪录；练习模式不记录。
        """
        if self.level.ranked and self.total > self.best:
            self.bests[self.level.key] = self.total
            self.new_record = True
            self.save()

    def load(self):
        """从文件读取各难度的最高分；文件不存在或内容损坏时全部为 0。"""
        keys = [lv.key for lv in S.Difficulty.ALL if lv.ranked]
        try:
            with open(self.FILE, encoding="utf-8") as f:
                data = json.load(f)["best"]
            if not isinstance(data, dict):      # 旧版只有一个分数，归入普通难度
                data = {S.Difficulty.NORMAL.key: data}
            return {k: int(data.get(k, 0)) for k in keys}
        except (OSError, ValueError, KeyError, TypeError):
            return {k: 0 for k in keys}

    def save(self):
        """把最高分写入文件。
        """
        try:
            with open(self.FILE, "w", encoding="utf-8") as f:
                json.dump({"best": self.bests}, f)
        except OSError:
            pass        # 存不了也不影响游戏


class Objects:
    def __init__(self):
        """创建空的分组。

        输入：无
        输出：无
        """
        self.enemies = []       # 敌机
        self.meteors = []       # 陨石
        self.items = []         # 道具
        self.shots = []         # 玩家子弹
        self.bullets = []       # 敌方子弹
        self.particles = []     # 爆炸粒子

    def update(self, dt):
        """移动除粒子以外的所有物体。

        输入：
            dt: 距上一帧的时间（秒）
        输出：无
        """
        for group in (self.shots, self.bullets, self.enemies, self.meteors, self.items):
            for o in group:
                o.update(dt)

    def update_particles(self, dt):
        """更新粒子并移除消失的；"""
        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.alive]

    def remove_dead(self):
        """移除本帧已失效的物体。"""
        for name in ("shots", "bullets", "enemies", "meteors", "items"):
            setattr(self, name, [o for o in getattr(self, name) if o.alive])


class Game:
    """游戏主体：处理按键和更新。绘制见 draw.py。"""

    def __init__(self, sounds=None):
        """读取最高分，创建星空背景，进入标题界面。

        输入：
            sounds: 播放音效的对象；默认 None，表示无声
        输出：无
        """
        self.sounds = sounds or NoSound()
        self.score = Score()
        self.stars = Starfield()
        self.time = 0
        self.reset()
        self.state = State.TITLE

    def reset(self):
        """开始新的一局：重建玩家和生成器，清空所有物体与分数。
        """
        self.player = Player()
        self.spawner = Spawner(self.score.level)
        self.objs = Objects()
        self.score.reset()
        self.progress = 0.0     # 难度进度，决定当前难度
        self.notice, self.notice_time = "", 0       # 升级提示及其剩余时间
        self.target = None      # 鼠标位置；None 表示用键盘操作
        self.state = State.PLAY

    def key_down(self, key):
        """处理一次按键：选难度、开始、重开、暂停、静音、返回标题或退出。
        """
        if key == pygame.K_ESCAPE:
            return False
        if key == pygame.K_n:
            self.sounds.toggle()
        elif self.state == State.TITLE and key in (pygame.K_RETURN, pygame.K_SPACE):
            self.reset()
        elif self.state == State.TITLE and key in (pygame.K_LEFT, pygame.K_a):
            self.change_level(-1)
        elif self.state == State.TITLE and key in (pygame.K_RIGHT, pygame.K_d):
            self.change_level(1)
        elif self.state in (State.PAUSE, State.OVER) and key == pygame.K_m:
            self.score.record()
            self.state = State.TITLE
        elif self.state != State.TITLE and key == pygame.K_r:
            self.score.record()
            self.reset()
        elif key == pygame.K_p:
            self.state = {State.PLAY: State.PAUSE, State.PAUSE: State.PLAY}.get(self.state, self.state)
        return True

    def change_level(self, step):
        """切换到左边（-1）或右边（1）的难度，到头后不再移动。"""
        levels = S.Difficulty.ALL
        i = levels.index(self.score.level) + step
        self.score.level = levels[min(max(i, 0), len(levels) - 1)]

    def click(self, pos):
        """处理一次鼠标左键：在标题界面点选难度。"""
        if self.state == State.TITLE:
            for level, rect in zip(S.Difficulty.ALL, level_rects()):
                if rect.collidepoint(pos):
                    self.score.level = level

    def mouse_move(self, pos):
        """游戏中移动鼠标：让战机飞向鼠标。"""
        if self.state == State.PLAY:
            self.target = pos

    def update(self, dt, dx=0, dy=0):
        """推进一帧游戏。

        输入：
            dt: 距上一帧的时间（秒）
            dx: 横向移动方向：-1 左，0 不动，1 右
            dy: 纵向移动方向：-1 上，0 不动，1 下
        输出：无
        """
        if self.state == State.PAUSE:
            return
        self.time += dt
        self.stars.update(dt)
        self.objs.update_particles(dt)
        if self.state != State.PLAY:
            return

        if dx or dy:
            self.target = None      # 键盘优先，再次移动鼠标才恢复跟随
        # 飞行距离匀速增加
        self.score.distance += S.World.DISTANCE_RATE * dt
        # 难度进度随火力加快，不影响得分
        self.progress += S.World.DISTANCE_RATE * dt * (1 + S.Difficulty.POWER_BOOST * (self.player.power - 1))
        self.notice_time -= dt
        shots = self.player.update(dt, dx, dy, self.target)
        if shots:
            self.objs.shots += shots
            self.sounds.play("shoot")
        if self.spawner.update(dt, self.progress, self.objs.enemies, self.objs.meteors):
            self.sounds.play("warning")
        self.objs.update(dt)
        self.enemy_fire()
        self.collide()
        self.objs.remove_dead()

    def enemy_fire(self):
        """让所有冷却完毕的敌机开火，同屏敌弹不超过上限。
        """
        d = difficulty(self.progress, self.score.level)
        for e in self.objs.enemies:
            if e.ready():
                room = S.Enemy.MAX_BULLETS - len(self.objs.bullets)
                self.objs.bullets += fire_pattern(e, self.player, d)[:room]

    def collide(self):
        """处理全部碰撞：陨石挡敌弹、玩家子弹打敌机、拾取道具、玩家受击。
        """
        # 陨石击落碰到的敌弹
        for b in self.objs.bullets:
            if any(b.touches(m) for m in self.objs.meteors):
                b.alive = False
                self.explode(b.x, b.y, S.Explosion.BLOCKED, S.Color.GRAY)

        for s in self.objs.shots:
            for m in self.objs.meteors:          # 陨石挡子弹但打不坏
                if hit(s, m):
                    s.alive = False
                    self.explode(s.x, s.y, S.Explosion.BLOCKED, S.Color.GRAY)
                    break
            if not s.alive:
                continue
            for e in self.objs.enemies:
                if e.alive and hit(s, e):
                    s.alive = False
                    e.hp -= 1
                    if e.hp <= 0:
                        self.kill(e)
                    else:
                        e.flash = S.Enemy.FLASH_TIME
                        self.sounds.play("hit")
                    break

        p = self.player
        # 拾取道具，拾取范围比受击判定大
        for it in self.objs.items:
            if hit(p, it, S.Player.PICKUP_RADIUS):
                it.alive = False
                p.heal()
                self.sounds.play("pickup")
                self.explode(it.x, it.y, S.Explosion.PICKUP, S.Color.GREEN)

        # 无敌期间不受伤害
        if p.invincible:
            return
        for group in (self.objs.bullets, self.objs.enemies, self.objs.meteors):
            for o in group:
                if o.alive and o.touches(p):
                    self.hurt(o, group)
                    return

    def hurt(self, source, group):
        """玩家被击中：扣血，清空敌弹，移除撞上的敌机（陨石保留），并判断游戏是否结束。

        输入：
            source: 击中玩家的物体（敌弹、敌机或陨石）
            group: source 所在的列表，用来判断它是哪一类
        输出：无
        """
        p = self.player
        p.take_hit(source.damage)
        self.sounds.play("hurt")
        self.explode(p.x, p.y, S.Explosion.PLAYER_HIT, S.Color.CYAN)
        for b in self.objs.bullets:
            if b.alive:
                b.alive = False
                self.explode(b.x, b.y, S.Explosion.BLOCKED, S.Color.GRAY)
        if group is self.objs.enemies:
            source.alive = False
            self.explode(source.x, source.y, S.Explosion.CRASH, S.Color.ORANGE)
        if p.lives <= 0:
            self.explode(p.x, p.y, S.Explosion.PLAYER_DEAD, S.Color.ORANGE)
            self.sounds.play("over")
            self.score.record()
            self.state = State.OVER

    def kill(self, e):
        """击毁敌机：加分、爆炸、获得经验；玩家缺血时，大飞机有概率掉落红心。

        输入：
            e: 被击毁的敌机（Fighter 或 Gunship）
        输出：无
        """
        e.alive = False
        self.score.bonus += e.score
        big = isinstance(e, Gunship)
        self.explode(e.x, e.y, S.Explosion.GUNSHIP if big else S.Explosion.FIGHTER, S.Color.ORANGE)
        self.sounds.play("gunship" if big else "fighter")
        self.gain_xp(e.xp)
        if big and self.player.lives < S.Player.MAX_LIVES and random.random() < S.Gunship.DROP_CHANCE:
            self.objs.items.append(Item(e.x, e.y))

    def gain_xp(self, n):
        """玩家获得经验；升级且有收获时，显示提示并播放音效。

        输入：
            n: 获得的经验
        输出：无
        """
        p = self.player
        power, lives = p.power, p.lives
        p.gain_xp(n)
        if p.power > power:
            self.notice = "火力升级！"
        elif p.lives > lives:
            self.notice = "生命恢复！"
        else:
            return          # 没升级，或火力和生命都已满
        self.notice_time = S.Player.NOTICE_TIME
        self.explode(p.x, p.y, S.Explosion.LEVEL_UP, S.Color.GREEN)
        self.sounds.play("level_up")

    def explode(self, x, y, n, color):
        """产生爆炸粒子。

        输入：
            x: 爆炸中心的横坐标（像素）
            y: 爆炸中心的纵坐标（像素）
            n: 粒子数量
            color: 粒子的主色 (红, 绿, 蓝)
        输出：无
        """
        self.objs.particles += [Particle(x, y, random.choice((color, S.Color.YELLOW, S.Color.WHITE))) for _ in range(n)]


def main():
    """程序入口：创建窗口，循环执行“处理输入 -> 更新 -> 绘制”，直到退出。
    """
    pygame.init()
    pygame.display.set_caption(S.Screen.TITLE)
    screen = pygame.display.set_mode((S.Screen.WIDTH, S.Screen.HEIGHT), pygame.SCALED | pygame.RESIZABLE)
    pygame.key.stop_text_input()    # 避免中文输入法吞掉 WASD
    clock = pygame.time.Clock()
    game = Game(Sounds())
    renderer = Renderer()
    running = True
    while running:
        # 限制单帧时长，避免卡顿后物体瞬移
        dt = min(clock.tick(S.Screen.FPS) / 1000, S.Screen.MAX_DT)
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            elif e.type == pygame.KEYDOWN:
                running = game.key_down(e.key) and running
            elif e.type == pygame.MOUSEMOTION:
                game.mouse_move(e.pos)
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                game.click(e.pos)
            elif e.type == pygame.WINDOWFOCUSLOST and game.state == State.PLAY:
                game.state = State.PAUSE
        k = pygame.key.get_pressed()
        # 相反方向的键同时按下会互相抵消
        dx = (k[pygame.K_RIGHT] or k[pygame.K_d]) - (k[pygame.K_LEFT] or k[pygame.K_a])
        dy = (k[pygame.K_DOWN] or k[pygame.K_s]) - (k[pygame.K_UP] or k[pygame.K_w])
        game.update(dt, dx, dy)
        renderer.draw(screen, game)
        pygame.display.flip()
    if game.state in (State.PLAY, State.PAUSE):
        game.score.record()         # 中途退出也保留纪录
    pygame.quit()


if __name__ == "__main__":
    main()
