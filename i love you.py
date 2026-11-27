import sys
import math
import pygame

# Инициализация Pygame
pygame.init()

# Размеры окна
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("3D Rotating Vase with Flowers")

# Цвета
BLACK = (10, 10, 15)
GOLD = (255, 215, 0)
CYAN = (0, 255, 255)
GREEN = (34, 139, 34)
RED = (220, 20, 60)
ORANGE = (255, 69, 0)
PURPLE = (138, 43, 226)

clock = pygame.time.Clock()

def get_vase_radius(y_norm):
    """Математическая формула силуэта вазы (зависит от высоты от -1 до 1)."""
    return 2.0 + 0.5 * math.sin(y_norm * 3.5) + 0.6 * math.cos(y_norm * 1.5) + 0.4 * (y_norm**2)

def generate_scene_points():
    """Генерирует 3D-точки для полноценной вазы, стеблей и цветов."""
    points = [] # Структура: (x, y, z, color_type)
    
    # 1. СТРУКТУРА ВАЗЫ (Точки + линии каркаса для полноты)
    layers = 65
    dots_per_ring = 28
    for i in range(layers):
        y_norm = -1.0 + 2.0 * (i / (layers - 1))
        radius = get_vase_radius(y_norm)
        
        scale_radius = radius * 50
        scale_y = y_norm * 160 + 100  # Сдвигаем вазу чуть ниже центра

        for j in range(dots_per_ring):
            angle = (2 * math.pi * j) / dots_per_ring
            x = scale_radius * math.cos(angle)
            z = scale_radius * math.sin(angle)
            points.append((x, scale_y, z, "vase"))

    # 2. ЦВЕТЫ И СТЕБЛИ
    # Настройки для 3-х цветков: (угол наклона, высота, длина стебля, цвет бутона)
    flower_configs = [
        {"angle": -0.2, "y_start": -60, "length": 140, "color": RED},
        {"angle": 0.1,  "y_start": -60, "length": 170, "color": ORANGE},
        {"angle": 0.4,  "y_start": -60, "length": 130, "color": PURPLE}
    ]

    for f_idx, config in enumerate(flower_configs):
        # Строим изогнутый стебель (набор точек)
        stem_dots = 25
        f_angle = config["angle"]
        base_x = 0
        base_z = 0
        
        # Конечная точка стебля (где будет бутон)
        top_x = base_x + config["length"] * math.sin(f_angle)
        top_y = config["y_start"] - config["length"] * math.cos(f_angle)
        top_z = base_z + (f_idx - 1) * 20  # Небольшое разделение по глубине

        for d in range(stem_dots):
            t = d / (stem_dots - 1)
            # Добавляем легкий изгиб синусоидой
            cx = base_x + (top_x - base_x) * t + math.sin(t * math.pi) * 15
            cy = config["y_start"] + (top_y - config["y_start"]) * t
            cz = base_z + (top_z - base_z) * t
            points.append((cx, cy, cz, "stem"))

        # Центр цветка
        points.append((top_x, top_y, top_z, "flower_center"))

        # Лепестки вокруг центра цветка
        num_petals = 6
        petal_dots = 12
        for p in range(num_petals):
            p_angle = (2 * math.pi * p) / num_petals
            for pt in range(petal_dots):
                dist = 5 + pt * 1.5  # Расстояние от центра
                # Лепестки смотрят «лицом» к камере в базовой проекции
                px = top_x + dist * math.cos(p_angle)
                py = top_y + dist * math.sin(p_angle)
                pz = top_z + math.sin(pt * 0.5) * 2  # Легкий объем лепестка
                points.append((px, py, pz, f"petal_{f_idx}"))

    return points, flower_configs

def rotate_y(x, y, z, angle):
    """Вращение точки вокруг вертикальной оси Y."""
    rad = math.radians(angle)
    cos_a = math.cos(rad)
    sin_a = math.sin(rad)
    return x * cos_a - z * sin_a, y, x * sin_a + z * cos_a

def project_3d_to_2d(x, y, z, fov=450, distance=550):
    """Перспективная проекция 3D координат на 2D экран."""
    if z + distance <= 0:
        return 0, 0
    proj_x = int(WIDTH / 2 + (x * fov) / (z + distance))
    proj_y = int(HEIGHT / 2 + (y * fov) / (z + distance))
    return proj_x, proj_y

# Генерация сцены
base_points, flower_configs = generate_scene_points()
angle = 0

# Главный цикл
running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False

    screen.fill(BLACK)
    angle = (angle + 1) % 360

    # Вращаем все точки и собираем их для сортировки по глубине
    transformed_points = []
    for x, y, z, p_type in base_points:
        rx, ry, rz = rotate_y(x, y, z, angle)
        transformed_points.append((rx, ry, rz, p_type))

    # Сортировка Painter's Algorithm (от дальних объектов к ближним по оси Z)
    # В pygame оси устроены так, что чем больше rz, тем дальше точка от экрана
    transformed_points.sort(key=lambda pt: pt[2], reverse=True)

    # Отрисовка сцены
    # Отрисовка сцены
    for x, y, z, p_type in transformed_points:
        screen_x, screen_y = project_3d_to_2d(x, y, z)

        # Проверка выхода за границы экрана
        if not (0 <= screen_x < WIDTH and 0 <= screen_y < HEIGHT):
            continue

        # Расчет коэффициента освещенности/глубины (от 0.3 до 1.0)
        depth_factor = (z + 200) / 400
        depth_factor = max(0.3, min(1.0, depth_factor))

        # Стилизация элементов в зависимости от их типа с разложением по RGB-каналам
        if p_type == "vase":
            r = int(CYAN[0] * depth_factor + GOLD[0] * (1 - depth_factor))
            g = int(CYAN[1] * depth_factor + GOLD[1] * (1 - depth_factor))
            b = int(CYAN[2] * depth_factor + GOLD[2] * (1 - depth_factor))
            color = (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))
            size = 2 if depth_factor < 0.6 else 1

        elif p_type == "stem":
            r = int(GREEN[0] * (1.3 - depth_factor * 0.5))
            g = int(GREEN[1] * (1.3 - depth_factor * 0.5))
            b = int(GREEN[2] * (1.3 - depth_factor * 0.5))
            color = (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))
            size = 2

        elif p_type == "flower_center":
            color = GOLD
            size = 4

        elif p_type.startswith("petal_"):
            f_idx = int(p_type.split("_")[1])
            base_color = flower_configs[f_idx]["color"]
            r = int(base_color[0] * (1.2 - depth_factor * 0.4))
            g = int(base_color[1] * (1.2 - depth_factor * 0.4))
            b = int(base_color[2] * (1.2 - depth_factor * 0.4))
            color = (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))
            size = 3

        # Отрисовка точки
        pygame.draw.circle(screen, color, (screen_x, screen_y), size)



    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()
