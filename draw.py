"""全部绘制：图形、物体和界面。只负责画，不改变游戏状态。"""
import math
import os
from functools import lru_cache

import pygame

import settings as S
from settings import State
from sprites import Gunship, GunshipBullet, Meteor, Particle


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
        pygame.draw.polygon(s, S.Color.WHITE, [(26, 18), (51, 42), (51, 48), (26, 43), (1, 48), (1, 42)], 2)
        pygame.draw.polygon(s, S.Color.WHITE, [(26, 0), (33, 20), (33, 48), (26, 54), (19, 48), (19, 20)], 2)
        return s
    if name == "fighter":
        s = _surface(36, 36)
        pygame.draw.polygon(s, S.Color.WHITE, [(18, 26), (0, 8), (0, 2), (18, 10), (36, 2), (36, 8)], 2)
        pygame.draw.polygon(s, S.Color.WHITE, [(18, 35), (12, 16), (14, 0), (22, 0), (24, 16)], 2)
        return s
    if name == "gunship":
        s = _surface(72, 56)
        pygame.draw.polygon(s, S.Color.WHITE, [(36, 50), (2, 30), (0, 10), (24, 4), (48, 4), (71, 10), (70, 30)], 2)
        pygame.draw.circle(s, S.Color.WHITE, (36, 28), 11, 2)
        return s
    if name == "gunship_hit":
        s = image("gunship").copy()
        pygame.draw.circle(s, S.Color.WHITE, (36, 28), 11)
        return s
    if name == "player_bullet":
        s = _surface(10, 10)
        pygame.draw.circle(s, S.Color.WHITE, (5, 5), 5, 2)
        return s
    if name == "enemy_bullet":
        s = _surface(12, 12)
        pygame.draw.circle(s, S.Color.WHITE, (6, 6), 6, 2)
        return s
    if name == "gunship_bullet":    # 朝右，发射时再旋转
        s = _surface(26, 6)
        pygame.draw.rect(s, S.Color.WHITE, (0, 0, 26, 6))
        return s
    if name == "heart":
        s = _surface(24, 22)
        pygame.draw.polygon(s, S.Color.WHITE, [(12, 5), (17, 1), (22, 4), (22, 10), (12, 20), (2, 10), (2, 4), (7, 1)], 2)
        return s
    if name == "power":     # 宝箱
        s = _surface(28, 20)
        pygame.draw.rect(s, S.Color.WHITE, (0, 0, 28, 20), 2)
        pygame.draw.line(s, S.Color.WHITE, (0, 8), (28, 8), 2)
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
    pygame.draw.polygon(s, S.Color.WHITE, m.outline, 2)
    for pos, r in m.craters:
        pygame.draw.circle(s, S.Color.WHITE, pos, r, 1)
    return s


def gunship_bullet_picture(b):
    """把长条弹图形旋转到飞行方向。

    输入：
        b: 大飞机的子弹（GunshipBullet）
    输出：
        旋转后的图片（pygame.Surface）
    """
    return pygame.transform.rotate(image("gunship_bullet"), -math.degrees(math.atan2(b.vy, b.vx)))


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
        objs = game.objs
        for o in objs.items + objs.meteors + objs.enemies + objs.shots:
            self.draw_object(surf, o)
        if game.state != State.OVER:
            self.draw_player(surf, game.player, game.time)
        for o in objs.particles + objs.bullets:     # 敌弹画在最上层，保证看得清
            self.draw_object(surf, o)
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
        elif isinstance(o, Gunship) and o.flash > 0:
            blit_center(surf, image("gunship_hit"), o.x, o.y)
        else:
            blit_center(surf, image(o.img), o.x, o.y)

    def draw_player(self, surf, p, t):
        """绘制玩家和判定点；无敌期间闪烁。

        输入：
            surf: 要画到的画布（pygame.Surface）
            p: 玩家（Player）
            t: 游戏累计时间（秒），用于闪烁
        """
        if p.invincible and int(t * 12) % 2:
            return
        blit_center(surf, image("player"), p.x, p.y)
        pygame.draw.circle(surf, S.Color.WHITE, (p.x, p.y), p.radius)

    def draw_meteor(self, surf, m):
        """绘制陨石。

        输入：
            surf: 要画到的画布（pygame.Surface）
            m: 陨石（Meteor）
        """
        if m.picture is None:
            m.picture = meteor_picture(m)
        blit_center(surf, pygame.transform.rotate(m.picture, m.angle), m.x, m.y)

    def draw_particle(self, surf, p):
        """绘制爆炸粒子，随寿命减少逐渐变小。

        输入：
            surf: 要画到的画布（pygame.Surface）
            p: 粒子（Particle）
        """
        r = p.size * max(p.life, 0) / p.max_life
        pygame.draw.circle(surf, S.Color.WHITE, (p.x, p.y), max(r, 1))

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
                pygame.draw.polygon(surf, S.Color.WHITE, [(x - 14, y), (x + 14, y), (x, y + 24)])
                pygame.draw.line(surf, S.Color.BG, (x, y + 4), (x, y + 11), 3)
                pygame.draw.circle(surf, S.Color.BG, (x, y + 16), 2)

    def draw_hud(self, surf, game):
        """绘制顶部信息：生命、得分、最高分和火力等级。

        输入：
            surf: 要画到的画布（pygame.Surface）
            game: 游戏对象（Game），只读取，不修改
        输出：无
        """
        self.text(surf, str(game.score.total), S.FontSize.LARGE, S.Screen.WIDTH // 2, 6, S.Color.WHITE, "midtop")
        for i in range(game.player.lives):
            surf.blit(image("heart"), (12 + i * 26, 14))
        self.text(surf, f"最高 {max(game.score.best, game.score.total)}", S.FontSize.SMALL, S.Screen.WIDTH - 12, 8, S.Color.WHITE, "topright")
        self.text(surf, f"火力 {game.player.power}/{S.Player.MAX_POWER}", S.FontSize.SMALL, S.Screen.WIDTH - 12, 30, S.Color.WHITE, "topright")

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
        self.text(surf, "P 继续    R 重开    Esc 退出", S.FontSize.NORMAL, cx, cy + 40, S.Color.GRAY)

    def draw_over(self, surf, game):
        """绘制游戏结束界面：得分、最高分和操作提示。

        输入：
            surf: 要画到的画布（pygame.Surface）
            game: 游戏对象（Game），只读取，不修改
        """
        cx, cy = S.Screen.WIDTH // 2, S.Screen.HEIGHT // 2
        score = game.score
        self.draw_veil(surf)
        self.text(surf, "游戏结束", S.FontSize.TITLE, cx, cy - 130, S.Color.WHITE)
        self.text(surf, f"得分 {score.total}", S.FontSize.LARGE, cx, cy - 50)
        self.text(surf, f"飞行 {int(score.distance)}    击毁奖励 {score.bonus}", S.FontSize.NORMAL, cx, cy, S.Color.GRAY)
        if score.new_record:
            self.text(surf, "新纪录！", S.FontSize.LARGE, cx, cy + 50, S.Color.WHITE)
        else:
            self.text(surf, f"最高分 {score.best}", S.FontSize.NORMAL, cx, cy + 50, S.Color.WHITE)
        self.text(surf, "R 再来一局    Esc 退出", S.FontSize.NORMAL, cx, cy + 120)
