# 无限雷霆
import json
import math
import os
import random

import pygame

WIDTH = 480
HEIGHT = 720
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
MAX_DT = 1 / 30         # 一帧最长时间，防止卡顿后物体瞬移
FONT = r"C:\Windows\Fonts\msyh.ttc"
SCORE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "highscore.json")

PLAYER_SPEED = 300
PLAYER_W = 24           # 机身宽度的一半
PLAYER_R = 12           # 判定圈，比图形小
MAX_LIVES = 3
MAX_POWER = 3
SAFE_TIME = 2           # 受击后的无敌时间
SHOT_SPEED = 600
SHOT_R = 5
SHOT_TIME = 0.2         # 每隔多少秒发射一次

FIGHTER_SPEED = 200     # 小飞机
FIGHTER_R = 15
GUNSHIP_SPEED = 60      # 大飞机
GUNSHIP_R = 27
GUNSHIP_HP = 4
BULLET_SPEED = 160
BULLET_R = 6
BULLET_HIT_R = 4        # 子弹的判定圈，比图形小
LONG_SPEED = 280        # 长条弹幕
LONG_R = 4
LONG_HALF = 10          # 长条的一半长度
EXIT_Y = 440            # 敌机到这里横向退场
EXIT_SPEED = 260
CHEST_SPEED = 90        # 宝箱
CHEST_R = 14
CHEST_CHANCE = 0.45
METEOR_SPEED = 220      # 陨石

# 图形的顶点，相对于中心的坐标
PLAYER_SHAPE = [(0, -28), (7, -8), (25, 14), (25, 20), (7, 18), (0, 26), (-7, 18), (-25, 20), (-25, 14), (-7, -8)]
FIGHTER_SHAPE = [(0, 18), (-6, 6), (-18, -10), (-18, -16), (-4, -8), (-4, -18),
                 (4, -18), (4, -8), (18, -16), (18, -10), (6, 6)]
GUNSHIP_SHAPE = [(0, 26), (-34, 4), (-36, -16), (-12, -24), (12, -24), (36, -16), (34, 4)]

player = {"x": WIDTH / 2, "y": HEIGHT - 110, "r": PLAYER_R, "cd": 0, "lives": MAX_LIVES, "power": 1, "safe": 0}
shots = []          # 玩家子弹和长条弹幕
enemies = []        # 敌机
bullets = []        # 敌机子弹
meteors = []        # 陨石
chests = []         # 宝箱
timers = []         # 敌机和陨石的出现时间
fonts = {}
game = {"distance": 0, "bonus": 0, "best": 0, "over": False}


def score():
    return int(game["distance"]) + game["bonus"]


def load_best():
    try:
        with open(SCORE_FILE, encoding="utf-8") as f:
            game["best"] = json.load(f)["best"]
    except (OSError, ValueError, KeyError):
        game["best"] = 0


def save_best():
    if score() > game["best"]:
        game["best"] = score()
        with open(SCORE_FILE, "w", encoding="utf-8") as f:
            json.dump({"best": game["best"]}, f)


def start():
    """开始新的一局"""
    player["x"] = WIDTH / 2
    player["y"] = HEIGHT - 110
    player["lives"] = MAX_LIVES
    player["power"] = 1
    player["safe"] = 0
    game["distance"] = 0
    game["bonus"] = 0
    game["over"] = False
    timers.append({"kind": "fighter", "time": 1})
    timers.append({"kind": "gunship", "time": 3})
    timers.append({"kind": "meteor", "time": 6})


def hit(a, b):
    """两个圆是否碰到"""
    return math.hypot(a["x"] - b["x"], a["y"] - b["y"]) < a["r"] + b["r"]


def move(things, dt):
    """移动列表里的所有东西，飞出屏幕的删掉"""
    for t in things[:]:
        t["x"] += t["vx"] * dt
        t["y"] += t["vy"] * dt
        if t["x"] < -60 or t["x"] > WIDTH + 60 or t["y"] < -60 or t["y"] > HEIGHT + 60:
            things.remove(t)


def move_player(dt, keys):
    # 同时按下相反的键会互相抵消
    dx = keys[pygame.K_RIGHT] - keys[pygame.K_LEFT]
    dy = keys[pygame.K_DOWN] - keys[pygame.K_UP]
    player["x"] += dx * PLAYER_SPEED * dt
    player["x"] = max(PLAYER_W, min(WIDTH - PLAYER_W, player["x"]))
    player["y"] += dy * PLAYER_SPEED * dt
    player["y"] = max(30, min(HEIGHT - 30, player["y"]))


def player_fire(dt):
    player["cd"] -= dt
    if player["cd"] <= 0:
        player["cd"] = SHOT_TIME
        # 火力越高，一次发射越多
        if player["power"] == 1:
            vxs = [0]
        elif player["power"] == 2:
            vxs = [-40, 40]
        else:
            vxs = [-110, 0, 110]
        for vx in vxs:
            shots.append({"x": player["x"], "y": player["y"] - 28, "vx": vx, "vy": -SHOT_SPEED, "r": SHOT_R,
                          "long": False})


def move_out():
    """敌机到达 EXIT_Y 后从较近的一侧退场"""
    for e in enemies:
        if e["y"] >= EXIT_Y and e["vx"] == 0:
            e["vy"] = 0
            e["vx"] = -EXIT_SPEED if e["x"] < WIDTH / 2 else EXIT_SPEED


def spawn_fighter():
    enemies.append({"kind": "fighter", "x": random.randint(30, WIDTH - 30), "y": -30, "vx": 0, "vy": FIGHTER_SPEED,
                    "r": FIGHTER_R, "hp": 1, "cd": 0.5})


def spawn_gunship():
    enemies.append({"kind": "gunship", "x": random.randint(50, WIDTH - 50), "y": -40, "vx": 0, "vy": GUNSHIP_SPEED,
                    "r": GUNSHIP_R, "hp": GUNSHIP_HP, "cd": 1})


def spawn_meteor():
    r = random.randint(20, 34)
    # 随机的不规则形状
    shape = []
    for i in range(11):
        a = math.pi * 2 * i / 11
        k = r * random.uniform(0.8, 1)
        shape.append((math.cos(a) * k, math.sin(a) * k))
    meteors.append({"x": random.randint(r, WIDTH - r), "y": -50, "vx": 0, "vy": METEOR_SPEED, "r": r, "shape": shape})


def spawn(dt):
    for t in timers:
        t["time"] -= dt
        if t["time"] <= 0:
            if t["kind"] == "fighter":
                t["time"] = random.uniform(0.7, 1.4)
                spawn_fighter()
            elif t["kind"] == "gunship":
                t["time"] = random.uniform(4, 6)
                spawn_gunship()
            else:
                t["time"] = random.uniform(2, 3)
                spawn_meteor()


def enemy_fire(dt):
    for e in enemies:
        e["cd"] -= dt
        if e["cd"] <= 0 and e["y"] < EXIT_Y:
            e["cd"] = 2
            # 朝玩家发射，大飞机一次三发长条弹幕
            a = math.atan2(player["y"] - e["y"], player["x"] - e["x"])
            if e["kind"] == "gunship":
                for a in (a - 0.3, a, a + 0.3):
                    c, d = math.cos(a), math.sin(a)
                    # 从机头前方发射
                    shots.append({"x": e["x"] + c * 45, "y": e["y"] + d * 45, "vx": c * LONG_SPEED,
                                  "vy": d * LONG_SPEED, "r": LONG_R, "long": True})
            else:
                bullets.append({"x": e["x"], "y": e["y"], "vx": math.cos(a) * BULLET_SPEED,
                                "vy": math.sin(a) * BULLET_SPEED, "r": BULLET_HIT_R})


def hit_long(s, p):
    """长条弹幕是否碰到玩家：看长条上的几个点"""
    for k in (-1, -0.5, 0, 0.5, 1):
        x = s["x"] + s["vx"] / LONG_SPEED * LONG_HALF * k
        y = s["y"] + s["vy"] / LONG_SPEED * LONG_HALF * k
        if hit({"x": x, "y": y, "r": s["r"]}, p):
            return True
    return False


def lose_life():
    """扣一点生命，没有生命就结束"""
    player["lives"] -= 1
    if player["lives"] <= 0:
        game["over"] = True
        save_best()


def hurt():
    """玩家受击，之后短暂无敌"""
    lose_life()
    player["power"] = max(1, player["power"] - 1)
    player["safe"] = SAFE_TIME


def kill(e):
    enemies.remove(e)
    game["bonus"] += 50 if e["kind"] == "gunship" else 10
    # 大飞机有概率掉落宝箱
    if e["kind"] == "gunship" and random.random() < CHEST_CHANCE:
        chests.append({"x": e["x"], "y": e["y"], "vx": 0, "vy": CHEST_SPEED, "r": CHEST_R})


def collide():
    for s in shots[:]:
        if s["long"] and hit_long(s, player):
            shots.remove(s)
            lose_life()
            continue
        # 陨石打不坏，会挡住玩家子弹
        if not s["long"] and any(hit(s, m) for m in meteors):
            shots.remove(s)
            continue
        for e in enemies[:]:
            if hit(s, e):
                shots.remove(s)
                e["hp"] -= 1
                if e["hp"] <= 0:
                    kill(e)
                break
    for c in chests[:]:
        if hit(c, player):
            chests.remove(c)
            player["power"] = min(MAX_POWER, player["power"] + 1)
    for group in (bullets, enemies, meteors):
        for t in group[:]:
            if player["safe"] <= 0 and hit(t, player):
                if group is not meteors:
                    group.remove(t)
                hurt()


def update(dt, keys):
    if game["over"]:
        return
    game["distance"] += 40 * dt
    player["safe"] -= dt
    move_player(dt, keys)
    player_fire(dt)
    spawn(dt)
    move(shots, dt)
    move(enemies, dt)
    move(bullets, dt)
    move(meteors, dt)
    move(chests, dt)
    move_out()
    enemy_fire(dt)
    collide()


def draw_shape(screen, shape, x, y):
    pygame.draw.polygon(screen, WHITE, [(x + px, y + py) for px, py in shape], 2)


def draw_text(screen, text, size, x, y):
    img = fonts[size].render(text, True, WHITE)
    screen.blit(img, img.get_rect(center=(x, y)))


def draw(screen):
    screen.fill(BLACK)
    for m in meteors:
        draw_shape(screen, m["shape"], m["x"], m["y"])
    for e in enemies:
        draw_shape(screen, GUNSHIP_SHAPE if e["kind"] == "gunship" else FIGHTER_SHAPE, e["x"], e["y"])
    for c in chests:
        pygame.draw.rect(screen, WHITE, (c["x"] - 14, c["y"] - 10, 28, 20), 2)
        pygame.draw.line(screen, WHITE, (c["x"] - 14, c["y"] - 2), (c["x"] + 14, c["y"] - 2), 2)
    # 无敌时闪烁
    if player["safe"] <= 0 or int(player["safe"] * 12) % 2 == 0:
        draw_shape(screen, PLAYER_SHAPE, player["x"], player["y"])
    for s in shots:
        if s["long"]:
            dx, dy = s["vx"] / LONG_SPEED * 13, s["vy"] / LONG_SPEED * 13
            pygame.draw.line(screen, WHITE, (s["x"] - dx, s["y"] - dy), (s["x"] + dx, s["y"] + dy), 5)
        else:
            pygame.draw.circle(screen, WHITE, (s["x"], s["y"]), SHOT_R, 2)
    for b in bullets:
        pygame.draw.circle(screen, WHITE, (b["x"], b["y"]), BULLET_R, 2)
    draw_text(screen, f"生命 {player['lives']}", 20, 50, 20)
    draw_text(screen, f"火力 {player['power']}", 20, 50, 48)
    draw_text(screen, f"得分 {score()}", 20, WIDTH / 2, 20)
    draw_text(screen, f"最高 {max(game['best'], score())}", 20, WIDTH - 70, 20)
    if game["over"]:
        draw_text(screen, "游戏结束", 50, WIDTH / 2, 300)
        draw_text(screen, "R 再来一局    Esc 退出", 20, WIDTH / 2, 380)


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("无限雷霆")
    for size in (20, 50):
        fonts[size] = pygame.font.Font(FONT if os.path.exists(FONT) else None, size)
    clock = pygame.time.Clock()
    load_best()
    start()
    running = True
    while running:
        dt = min(clock.tick(60) / 1000, MAX_DT)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r:
                    save_best()
                    start()
        update(dt, pygame.key.get_pressed())
        draw(screen)
        pygame.display.flip()
    save_best()         # 中途退出也保存最高分
    pygame.quit()


if __name__ == "__main__":
    main()
