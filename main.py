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
METEOR_SPEED = 220      # 陨石

# 图形的顶点，相对于中心的坐标
PLAYER_SHAPE = [(0, -28), (7, -8), (25, 14), (25, 20), (7, 18), (0, 26), (-7, 18), (-25, 20), (-25, 14), (-7, -8)]
FIGHTER_SHAPE = [(0, 18), (-6, 6), (-18, -10), (-18, -16), (-4, -8), (-4, -18),
                 (4, -18), (4, -8), (18, -16), (18, -10), (6, 6)]
GUNSHIP_SHAPE = [(0, 26), (-34, 4), (-36, -16), (-12, -24), (12, -24), (36, -16), (34, 4)]

player = {"x": WIDTH / 2, "y": HEIGHT - 110, "r": PLAYER_R, "cd": 0, "lives": MAX_LIVES}
shots = []          # 玩家子弹
enemies = []        # 敌机
bullets = []        # 敌机子弹
meteors = []        # 陨石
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
    player["lives"] = MAX_LIVES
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
    # 同时按下左右键会互相抵消
    dx = keys[pygame.K_RIGHT] - keys[pygame.K_LEFT]
    player["x"] += dx * PLAYER_SPEED * dt
    player["x"] = max(PLAYER_W, min(WIDTH - PLAYER_W, player["x"]))


def player_fire(dt):
    player["cd"] -= dt
    if player["cd"] <= 0:
        player["cd"] = SHOT_TIME
        shots.append({"x": player["x"], "y": player["y"] - 28, "vx": 0, "vy": -SHOT_SPEED, "r": SHOT_R})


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
        if e["cd"] <= 0:
            e["cd"] = 2
            # 朝玩家发射，大飞机一次三发
            a = math.atan2(player["y"] - e["y"], player["x"] - e["x"])
            if e["kind"] == "gunship":
                angles = [a - 0.3, a, a + 0.3]
            else:
                angles = [a]
            for a in angles:
                bullets.append({"x": e["x"], "y": e["y"], "vx": math.cos(a) * BULLET_SPEED,
                                "vy": math.sin(a) * BULLET_SPEED, "r": BULLET_HIT_R})


def hurt():
    """玩家受击，没有生命就结束"""
    player["lives"] -= 1
    if player["lives"] <= 0:
        game["over"] = True
        save_best()


def kill(e):
    enemies.remove(e)
    game["bonus"] += 50 if e["kind"] == "gunship" else 10


def collide():
    for s in shots[:]:
        # 陨石打不坏，会挡住子弹
        if any(hit(s, m) for m in meteors):
            shots.remove(s)
            continue
        for e in enemies[:]:
            if hit(s, e):
                shots.remove(s)
                e["hp"] -= 1
                if e["hp"] <= 0:
                    kill(e)
                break
    for group in (bullets, enemies, meteors):
        for t in group[:]:
            if hit(t, player):
                group.remove(t)
                hurt()


def update(dt, keys):
    if game["over"]:
        return
    game["distance"] += 40 * dt
    move_player(dt, keys)
    player_fire(dt)
    spawn(dt)
    move(shots, dt)
    move(enemies, dt)
    move(bullets, dt)
    move(meteors, dt)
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
    draw_shape(screen, PLAYER_SHAPE, player["x"], player["y"])
    for s in shots:
        pygame.draw.circle(screen, WHITE, (s["x"], s["y"]), SHOT_R, 2)
    for b in bullets:
        pygame.draw.circle(screen, WHITE, (b["x"], b["y"]), BULLET_R, 2)
    draw_text(screen, f"生命 {player['lives']}", 20, 50, 20)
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
