"""全部绘制：图形、物体和界面。只负责画，不改变游戏状态。"""
import math
import os
from functools import lru_cache

import pygame

import settings as S
from settings import State
from sprites import Enemy, Gunship, GunshipBullet, Meteor, Particle


# ==================== 图形 ====================
def _surface(w, h):
    """创建一张透明画布。

    输入：
        w: 宽度（像素）
        h: 高度（像素）
    输出：
        新建的透明画布（pygame.Surface）
    """
    return pygame.Surface((w, h), pygame.SRCALPHA)


@lru_cache(maxsize=None)
def image(name):
    """按名称绘制并返回图形；lru_cache 会缓存结果，每种只画一次。

    输入：
        name: 图形名称，如 "player"、"fighter"、"heart"
    输出：
        画好的图形（pygame.Surface）；名称不存在时抛出 KeyError
    """
    if name == "player":
        s = _surface(52, 56)
        pygame.draw.polygon(s, (45, 85, 150), [(26, 18), (51, 42), (51, 48), (26, 43), (1, 48), (1, 42)])
        pygame.draw.polygon(s, S.Color.CYAN, [(26, 18), (51, 42), (51, 48), (26, 43), (1, 48), (1, 42)], 2)
        pygame.draw.polygon(s, (205, 220, 240), [(26, 0), (33, 20), (33, 48), (26, 54), (19, 48), (19, 20)])
        pygame.draw.ellipse(s, (40, 120, 210), (22, 15, 8, 16))
        pygame.draw.rect(s, S.Color.RED, (7, 38, 4, 8))
        pygame.draw.rect(s, S.Color.RED, (41, 38, 4, 8))
        return s
    if name == "fighter":
        s = _surface(36, 36)
        pygame.draw.polygon(s, (150, 45, 65), [(18, 26), (0, 8), (0, 2), (18, 10), (36, 2), (36, 8)])
        pygame.draw.polygon(s, (235, 110, 115), [(18, 36), (12, 16), (14, 0), (22, 0), (24, 16)])
        pygame.draw.circle(s, S.Color.YELLOW, (18, 18), 3)
        return s
    if name == "gunship":
        s = _surface(72, 56)
        pygame.draw.polygon(s, (75, 60, 115), [(36, 50), (2, 30), (0, 10), (24, 4), (48, 4), (72, 10), (70, 30)])
        pygame.draw.polygon(s, (165, 130, 230), [(36, 50), (2, 30), (0, 10), (24, 4), (48, 4), (72, 10), (70, 30)], 2)
        pygame.draw.rect(s, (115, 95, 165), (24, 0, 24, 44), border_radius=8)
        pygame.draw.circle(s, (40, 30, 60), (36, 28), 11)
        pygame.draw.circle(s, S.Color.ORANGE, (36, 28), 6)
        return s
    if name.endswith("_hit"):       # 受击闪白，如 "gunship_hit"
        s = image(name.removesuffix("_hit")).copy()
        s.fill((110, 110, 110, 0), special_flags=pygame.BLEND_RGBA_ADD)
        return s
    if name == "player_bullet":
        s = _surface(6, 20)
        pygame.draw.ellipse(s, S.Color.CYAN, (0, 0, 6, 20))
        pygame.draw.ellipse(s, S.Color.WHITE, (2, 2, 2, 14))
        return s
    if name == "enemy_bullet":
        s = _surface(18, 18)
        pygame.draw.circle(s, (255, 70, 120, 70), (9, 9), 9)
        pygame.draw.circle(s, (255, 90, 130), (9, 9), 6)
        pygame.draw.circle(s, S.Color.WHITE, (9, 9), 3)
        return s
    if name == "gunship_bullet":    # 朝右，发射时再旋转
        s = _surface(26, 6)
        pygame.draw.rect(s, (255, 190, 40), (0, 0, 26, 6), border_radius=3)
        pygame.draw.rect(s, (255, 250, 210), (5, 2, 18, 2))
        return s
    if name == "heart":
        s = _surface(24, 22)
        pygame.draw.circle(s, S.Color.RED, (7, 7), 6)
        pygame.draw.circle(s, S.Color.RED, (17, 7), 6)
        pygame.draw.polygon(s, S.Color.RED, [(1, 9), (23, 9), (12, 21)])
        return s
    raise KeyError(name)


def blit_center(surf, img, x, y):
    """以指定位置为中心画一张图片。

    输入：
        surf: 要画到的画布（pygame.Surface）
        img: 要画的图片（pygame.Surface）
        x: 图片中心的横坐标（像素）
        y: 图片中心的纵坐标（像素）
    输出：无
    """
    surf.blit(img, img.get_rect(center=(round(x), round(y))))


def meteor_picture(m):
    """按陨石的外形和陨石坑画出图片。

    输入：
        m: 陨石（Meteor）
    输出：
        陨石图片（pygame.Surface）
    """
    s = _surface(m.size, m.size)
    pygame.draw.polygon(s, (105, 88, 78), m.outline)
    pygame.draw.polygon(s, (165, 140, 120), m.outline, 2)
    for pos, r in m.craters:
        pygame.draw.circle(s, (75, 62, 56), pos, r)
    return s


def gunship_bullet_picture(b):
    """把长条弹图形旋转到飞行方向。

    输入：
        b: 大飞机的子弹（GunshipBullet）
    输出：
        旋转后的图片（pygame.Surface）
    """
    return pygame.transform.rotate(image("gunship_bullet"), -math.degrees(math.atan2(b.vy, b.vx)))


def level_rects():
    """标题界面中各难度按钮的区域，绘制和鼠标点选共用。

    输入：无
    输出：
        list，每项为一个按钮的区域（pygame.Rect），顺序同 S.Difficulty.ALL
    """
    w, h, gap = 110, 44, 20
    n = len(S.Difficulty.ALL)
    left = (S.Screen.WIDTH - n * w - (n - 1) * gap) // 2
    return [pygame.Rect(left + i * (w + gap), 330, w, h) for i in range(n)]


# ==================== 画面 ====================
class Renderer:
    """把游戏的当前状态画到屏幕上。"""

    def __init__(self):
        """加载各种字号的字体。"""
        path = S.Screen.FONT_PATH if os.path.exists(S.Screen.FONT_PATH) else None
        self.fonts = {n: pygame.font.Font(path, n) for n in S.FontSize.ALL}

    def draw(self, surf, game):
        """绘制整个画面；后画的物体会盖住先画的。

        输入：
            surf: 要画到的画布（pygame.Surface）
            game: 游戏对象（Game），只读取，不修改
        """
        surf.fill(S.Color.BG)
        self.draw_stars(surf, game.stars)
        if game.sounds.muted:
            self.text(surf, "已静音 (N)", S.FontSize.SMALL, S.Screen.WIDTH - 12, 52, S.Color.GRAY, "topright")
        if game.state == State.TITLE:
            self.draw_title(surf, game)
            return
        objs = game.objs
        for o in objs.items + objs.meteors + objs.enemies + objs.shots:
            self.draw_object(surf, o)
        if game.state != State.OVER:
            self.draw_player(surf, game.player, game.time)
        for o in objs.particles + objs.bullets:     # 敌弹画在最上层，保证看得清
            self.draw_object(surf, o)
        if game.state != State.OVER:
            self.draw_warnings(surf, game)
        self.draw_hud(surf, game)
        if game.state == State.PAUSE:
            self.draw_pause(surf)
        elif game.state == State.OVER:
            self.draw_over(surf, game)

    # ---------- 物体 ----------
    def draw_object(self, surf, o):
        """按种类绘制一个物体；没有特殊画法的直接贴图。

        输入：
            surf: 要画到的画布（pygame.Surface）
            o: 要画的物体（敌机、子弹、陨石、道具或粒子）
        """
        if isinstance(o, Meteor):
            self.draw_meteor(surf, o)
        elif isinstance(o, Particle):
            self.draw_particle(surf, o)
        elif isinstance(o, GunshipBullet):
            if o.picture is None:
                o.picture = gunship_bullet_picture(o)
            blit_center(surf, o.picture, o.x, o.y)
        elif isinstance(o, Enemy):
            blit_center(surf, image(o.img + "_hit" if o.flash > 0 else o.img), o.x, o.y)
            if isinstance(o, Gunship):
                self.draw_hp_bar(surf, o)
        else:
            blit_center(surf, image(o.img), o.x, o.y)

    def draw_hp_bar(self, surf, ship):
        """在大飞机上方绘制血条，血量越低颜色越危险。

        输入：
            surf: 要画到的画布（pygame.Surface）
            ship: 大飞机（Gunship）
        """
        w, h = 56, 5
        ratio = max(ship.hp, 0) / S.Gunship.HP
        color = S.Color.GREEN if ratio > 0.6 else S.Color.YELLOW if ratio >= 0.3 else S.Color.RED
        x, y = round(ship.x) - w // 2, round(ship.y) - 38
        pygame.draw.rect(surf, (60, 65, 85), (x, y, w, h))
        pygame.draw.rect(surf, color, (x, y, round(w * ratio), h))

    def draw_player(self, surf, p, t):
        """绘制玩家、尾焰和判定点；无敌期间闪烁。

        输入：
            surf: 要画到的画布（pygame.Surface）
            p: 玩家（Player）
            t: 游戏累计时间（秒），用于闪烁和尾焰动画
        """
        if p.invincible and int(t * 12) % 2:
            return
        flame = 10 + 6 * math.sin(t * 40)
        pygame.draw.polygon(surf, S.Color.ORANGE, [(p.x - 6, p.y + 22), (p.x + 6, p.y + 22),
                                                   (p.x, p.y + 28 + flame)])
        blit_center(surf, image("player"), p.x, p.y)
        pygame.draw.circle(surf, S.Color.RED, (p.x, p.y), p.radius)
        pygame.draw.circle(surf, S.Color.WHITE, (p.x, p.y), p.radius - 2)

    def draw_meteor(self, surf, m):
        """绘制陨石和尾焰，速度越快尾焰越长。

        输入：
            surf: 要画到的画布（pygame.Surface）
            m: 陨石（Meteor）
        """
        if m.picture is None:
            m.picture = meteor_picture(m)
        tail = min(m.vy * 0.15, 70)
        r = m.radius
        pygame.draw.polygon(surf, (110, 50, 25), [(m.x - r * .8, m.y - r * .4), (m.x + r * .8, m.y - r * .4),
                                                  (m.x, m.y - r - tail)])
        blit_center(surf, pygame.transform.rotate(m.picture, m.angle), m.x, m.y)

    def draw_particle(self, surf, p):
        """绘制爆炸粒子，随寿命减少逐渐变小。

        输入：
            surf: 要画到的画布（pygame.Surface）
            p: 粒子（Particle）
        """
        r = p.size * max(p.life, 0) / p.max_life
        pygame.draw.circle(surf, p.color, (p.x, p.y), max(r, 1))

    def draw_stars(self, surf, starfield):
        """把每颗星画成一个像素点。

        输入：
            surf: 要画到的画布（pygame.Surface）
            starfield: 星空（Starfield）
        """
        for x, y, depth in starfield.stars:
            c = int(S.World.STAR_BRIGHTNESS * depth)
            surf.set_at((int(x), int(y)), (c, c, c + 40))

    # ---------- 界面 ----------
    def text(self, surf, s, size, x, y, color=S.Color.WHITE, align="center"):
        """在画布上写字。

        输入：
            surf: 要画到的画布（pygame.Surface）
            s: 要显示的文字
            size: 字号，取 S.FontSize 中的值
            x: 定位点的横坐标（像素）
            y: 定位点的纵坐标（像素）
            color: 文字颜色 (红, 绿, 蓝)，默认白色
            align: 定位点在文字的哪个位置，如 "center"（正中，默认）、"topright"（右上角）
        输出：无
        """
        img = self.fonts[size].render(s, True, color)
        surf.blit(img, img.get_rect(**{align: (x, y)}))

    def draw_title(self, surf, game):
        """绘制标题界面：游戏名、难度选择、最高分和操作说明。

        输入：
            surf: 要画到的画布（pygame.Surface）
            game: 游戏对象（Game），只读取，不修改
        输出：无
        """
        cx = S.Screen.WIDTH // 2
        self.text(surf, S.Screen.TITLE, S.FontSize.TITLE, cx, 140, S.Color.CYAN)
        blit_center(surf, pygame.transform.scale2x(image("player")), cx, 250)
        for level, rect in zip(S.Difficulty.ALL, level_rects()):
            color = S.Color.CYAN if level is game.score.level else S.Color.GRAY
            pygame.draw.rect(surf, color, rect, 2 if level is game.score.level else 1, border_radius=8)
            self.text(surf, level.name, S.FontSize.NORMAL, *rect.center, color)
        best = f"最高分 {game.score.best}" if game.score.level.ranked else "练习模式不计最高分"
        self.text(surf, best, S.FontSize.NORMAL, cx, 404, S.Color.YELLOW)
        for i, line in enumerate(("左右键或鼠标点击选择难度", "鼠标 / 方向键 / WASD 移动，自动射击", "飞得越远、击毁越多，得分越高",
                                  "陨石打不坏，看到顶部预警就躲开")):
            self.text(surf, line, S.FontSize.NORMAL, cx, 460 + i * 34, S.Color.GRAY)
        if int(game.time * 2) % 2 == 0:
            self.text(surf, "按 空格 或 回车 开始", S.FontSize.LARGE, cx, 630)

    def draw_warnings(self, surf, game):
        """在屏幕顶端闪烁显示陨石即将落下的位置。

        输入：
            surf: 要画到的画布（pygame.Surface）
            game: 游戏对象（Game），只读取，不修改
        输出：无
        """
        if int(game.time * 10) % 2:
            return
        for _, wave in game.spawner.warnings:
            for m in wave:
                x, y = m.x, 62
                pygame.draw.polygon(surf, S.Color.ORANGE, [(x - 14, y), (x + 14, y), (x, y + 24)])
                pygame.draw.line(surf, S.Color.BG, (x, y + 4), (x, y + 11), 3)
                pygame.draw.circle(surf, S.Color.BG, (x, y + 16), 2)

    def draw_hud(self, surf, game):
        """绘制顶部信息：生命、经验、得分、最高分和火力等级，以及升级提示。

        输入：
            surf: 要画到的画布（pygame.Surface）
            game: 游戏对象（Game），只读取，不修改
        输出：无
        """
        self.text(surf, str(game.score.total), S.FontSize.LARGE, S.Screen.WIDTH // 2, 6, S.Color.WHITE, "midtop")
        for i in range(game.player.lives):
            surf.blit(image("heart"), (12 + i * 26, 14))
        pygame.draw.rect(surf, (60, 65, 85), (12, 42, 154, 6))
        pygame.draw.rect(surf, S.Color.CYAN, (12, 42, round(154 * game.player.xp_ratio), 6))
        if game.notice_time > 0 and game.state != State.OVER:
            # 限制横坐标，避免贴边时文字出界
            x = min(max(game.player.x, 60), S.Screen.WIDTH - 60)
            self.text(surf, game.notice, S.FontSize.NORMAL, x, max(game.player.y - 50, 90), S.Color.GREEN)
        best = f"最高 {max(game.score.best, game.score.total)}" if game.score.level.ranked else "练习"
        self.text(surf, best, S.FontSize.SMALL, S.Screen.WIDTH - 12, 8, S.Color.YELLOW, "topright")
        self.text(surf, f"火力 {game.player.power}/{S.Player.MAX_POWER}", S.FontSize.SMALL, S.Screen.WIDTH - 12, 30, S.Color.GREEN, "topright")

    def draw_veil(self, surf):
        """盖上一层半透明遮罩，突出上面的文字。

        输入：
            surf: 要画到的画布（pygame.Surface）
        """
        veil = _surface(S.Screen.WIDTH, S.Screen.HEIGHT)
        veil.fill(S.Color.VEIL)
        surf.blit(veil, (0, 0))

    def draw_pause(self, surf):
        """绘制暂停界面。

        输入：
            surf: 要画到的画布（pygame.Surface）
        """
        cx, cy = S.Screen.WIDTH // 2, S.Screen.HEIGHT // 2
        self.draw_veil(surf)
        self.text(surf, "暂停", S.FontSize.TITLE, cx, cy - 30)
        self.text(surf, "P 继续   R 重开   M 返回标题   N 静音   Esc 退出", S.FontSize.NORMAL, cx, cy + 40, S.Color.GRAY)

    def draw_over(self, surf, game):
        """绘制游戏结束界面：得分、最高分和操作提示。

        输入：
            surf: 要画到的画布（pygame.Surface）
            game: 游戏对象（Game），只读取，不修改
        """
        cx, cy = S.Screen.WIDTH // 2, S.Screen.HEIGHT // 2
        score = game.score
        self.draw_veil(surf)
        self.text(surf, "游戏结束", S.FontSize.TITLE, cx, cy - 130, S.Color.RED)
        self.text(surf, f"得分 {score.total}", S.FontSize.LARGE, cx, cy - 50)
        self.text(surf, f"飞行 {int(score.distance)}    击毁奖励 {score.bonus}", S.FontSize.NORMAL, cx, cy, S.Color.GRAY)
        if score.new_record:
            self.text(surf, "新纪录！", S.FontSize.LARGE, cx, cy + 50, S.Color.YELLOW)
        else:
            best = f"最高分 {score.best}" if score.level.ranked else "练习模式不计最高分"
            self.text(surf, best, S.FontSize.NORMAL, cx, cy + 50, S.Color.YELLOW)
        self.text(surf, "R 再来一局    M 返回标题    Esc 退出", S.FontSize.NORMAL, cx, cy + 120)
