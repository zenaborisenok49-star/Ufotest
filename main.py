from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random
import math

app = Ursina()

# Настройки окна
window.title = 'Voxel Sandbox'
window.borderless = False
window.exit_button.visible = False
window.fps_counter.enabled = True

# Блоки и материалы
BLOCK_TYPES = {
    1: {'name': 'Grass', 'color': color.rgb(85, 160, 60), 'texture': 'white_cube'},
    2: {'name': 'Dirt', 'color': color.rgb(120, 80, 50), 'texture': 'white_cube'},
    3: {'name': 'Brick', 'color': color.rgb(165, 65, 55), 'texture': 'brick'},
    4: {'name': 'Wood', 'color': color.rgb(100, 68, 35), 'texture': 'white_cube'},
    5: {'name': 'Leaves', 'color': color.rgb(45, 115, 45), 'texture': 'white_cube'},
    6: {'name': 'Water', 'color': color.rgba(40, 110, 220, 170), 'texture': 'white_cube'},
    7: {'name': 'Torch', 'color': color.rgb(255, 200, 50), 'texture': 'white_cube'},
}

selected_block = 1
world_blocks = {}
torches = []
animals = []
is_petting = False
pet_timer = 0.0
time_of_day = 6.0  # Утро

# Освещение и небо (День/Ночь)
sky = Sky()
sun = DirectionalLight()
sun.look_at(Vec3(1, -1, 1))
ambient = AmbientLight(color=color.rgba(150, 150, 150, 0.5))


class Voxel(Button):
    def __init__(self, position=(0, 0, 0), block_id=1):
        info = BLOCK_TYPES[block_id]
        is_water = (block_id == 6)
        super().__init__(
            parent=scene,
            position=position,
            model='cube',
            origin_y=0.5,
            texture=info['texture'],
            color=info['color'],
            scale=1 if block_id != 7 else (0.18, 0.65, 0.18),
            collider=None if is_water else 'box',
            highlight_color=color.lime if not is_water else info['color']
        )
        self.block_id = block_id
        if block_id == 7:
            self.light = PointLight(parent=self, color=color.rgb(255, 190, 90), position=(0, 0.5, 0))
            torches.append(self)

    def input(self, key):
        if self.hovered:
            if key == 'right mouse down':
                place_block(self.position + mouse.normal, selected_block)
            elif key == 'left mouse down':
                destroy_block(self.position)


class InteractiveOpening(Button):
    """Интерактивные двери и окна в кирпичных домах"""
    def __init__(self, position, is_door=True):
        super().__init__(
            parent=scene,
            position=position,
            model='cube',
            origin_y=0.5,
            color=color.rgb(110, 65, 30) if is_door else color.rgba(160, 220, 255, 140),
            scale=(1, 2, 0.2) if is_door else (1, 1, 0.15),
            collider='box'
        )
        self.is_door = is_door
        self.is_open = False
        self.closed_rot = 0
        self.open_rot = 90

    def input(self, key):
        if self.hovered and key == 'e':
            self.is_open = not self.is_open
            self.rotation_y = self.open_rot if self.is_open else self.closed_rot


class PeacefulAnimal(Entity):
    """Мирные животные: корова, свинья, овца"""
    def __init__(self, position, species='cow'):
        colors = {
            'cow': color.rgb(90, 65, 50),
            'pig': color.rgb(240, 150, 160),
            'sheep': color.rgb(240, 240, 235)
        }
        super().__init__(
            parent=scene,
            position=position,
            model='cube',
            scale=(0.8, 0.8, 1.3),
            color=colors[species],
            collider='box'
        )
        self.species = species
        self.head = Entity(
            parent=self,
            model='cube',
            position=(0, 0.35, 0.65),
            scale=(0.6, 0.6, 0.5),
            color=colors[species]
        )
        self.move_dir = Vec3(random.uniform(-1, 1), 0, random.uniform(-1, 1)).normalized()
        self.change_dir_timer = random.uniform(2, 5)
        self.is_frozen = False
        animals.append(self)

    def update(self):
        global is_petting
        # Замирает при наведении прицела или во время поглаживания
        if mouse.hovered_entity == self or mouse.hovered_entity == self.head or is_petting:
            self.is_frozen = True
            return

        self.is_frozen = False
        self.change_dir_timer -= time.dt
        if self.change_dir_timer <= 0:
            self.move_dir = Vec3(random.uniform(-1, 1), 0, random.uniform(-1, 1)).normalized()
            self.change_dir_timer = random.uniform(2, 5)

        next_pos = self.position + self.move_dir * time.dt * 1.5
        if abs(next_pos.x) < 14 and abs(next_pos.z) < 14:
            self.position = next_pos
            self.look_at(self.position + self.move_dir)


def place_block(pos, block_id):
    key = (round(pos.x), round(pos.y), round(pos.z))
    if key not in world_blocks:
        world_blocks[key] = Voxel(position=key, block_id=block_id)


def destroy_block(pos):
    key = (round(pos.x), round(pos.y), round(pos.z))
    if key in world_blocks:
        obj = world_blocks.pop(key)
        if obj in torches:
            torches.remove(obj)
        destroy(obj)


def build_tree(x, y, z):
    for h in range(4):
        place_block(Vec3(x, y + h, z), 4)
    for lx in range(-1, 2):
        for lz in range(-1, 2):
            for ly in range(3, 5):
                if not (lx == 0 and lz == 0 and ly == 3):
                    place_block(Vec3(x + lx, y + ly, z + lz), 5)


def build_brick_house(start_x, start_y, start_z):
    width, height, depth = 5, 4, 5
    for x in range(width):
        for y in range(height):
            for z in range(depth):
                wx, wy, wz = start_x + x, start_y + y, start_z + z
                is_wall = (x == 0 or x == width - 1 or z == 0 or z == depth - 1)
                is_roof = (y == height - 1)

                # Проем для двери спереди по центру
                if z == 0 and x == 2 and y in (0, 1):
                    if y == 0:
                        InteractiveOpening(position=(wx, wy, wz), is_door=True)
                    continue
                # Проем для окна сбоку
                if x == 0 and z == 2 and y == 1:
                    InteractiveOpening(position=(wx, wy, wz), is_door=False)
                    continue

                if is_wall or is_roof:
                    place_block(Vec3(wx, wy, wz), 3)


def generate_world():
    # Ландшафт, вода, деревья и кирпичный дом
    for x in range(-15, 16):
        for z in range(-15, 16):
            if 5 <= x <= 10 and 5 <= z <= 10:
                place_block(Vec3(x, -1, z), 2)
                place_block(Vec3(x, 0, z), 6)  # Вода
            else:
                place_block(Vec3(x, -1, z), 2)
                place_block(Vec3(x, 0, z), 1)  # Трава

    build_brick_house(-8, 1, -8)
    build_tree(4, 1, -5)
    build_tree(-5, 1, 6)

    # Мирные животные (без зомби и врагов)
    PeacefulAnimal(position=(2, 1.5, 2), species='cow')
    PeacefulAnimal(position=(-2, 1.5, 4), species='pig')
    PeacefulAnimal(position=(0, 1.5, -2), species='sheep')


generate_world()

# Игрок от первого лица
player = FirstPersonController(position=(0, 2, 0), speed=6)
player.cursor.visible = True

# Обычные левая и правая руки
left_arm = Entity(
    parent=camera.ui,
    model='cube',
    color=color.rgb(220, 175, 140),
    scale=(0.14, 0.45, 0.14),
    position=(-0.55, -0.35, 0.2),
    rotation=(15, -10, -15)
)

right_arm = Entity(
    parent=camera.ui,
    model='cube',
    color=color.rgb(220, 175, 140),
    scale=(0.14, 0.45, 0.14),
    position=(0.55, -0.35, 0.2),
    rotation=(15, 10, 15)
)

# Длинная третья рука строго между левой и правой, чуть ниже и дальше назад, вытянутая вперед
third_arm = Entity(
    parent=camera.ui,
    model='cube',
    color=color.rgb(215, 168, 132),
    scale=(0.12, 0.65, 0.12),
    position=(0.0, -0.44, 0.35),
    rotation=(68, 0, 0)  # Вытянута вперед к подбородку животных, остается полностью неподвижной
)

# Кнопка с буквальными кавычками: "pet"
pet_button = Button(
    text='"pet"',
    scale=(0.16, 0.08),
    position=(0.72, -0.38),
    color=color.rgb(60, 150, 90),
    text_color=color.white
)


def trigger_pet():
    global is_petting, pet_timer
    # Поглаживание работает при наведении на животное
    for animal in animals:
        if (mouse.hovered_entity == animal or mouse.hovered_entity == animal.head) and distance(player.position, animal.position) < 4.5:
            is_petting = True
            pet_timer = 1.6
            break


pet_button.on_click = trigger_pet

# Панель выбора блоков (инвентарь)
hotbar_text = Text(
    text='Selected: [1] Grass  |  E: Door/Window  |  1-7: Blocks',
    position=(-0.85, 0.46),
    scale=1.1,
    color=color.white
)


def update_hotbar():
    hotbar_text.text = f'Selected: [{selected_block}] {BLOCK_TYPES[selected_block]["name"]}  |  1-7: Blocks  |  E: Open'


def input(key):
    global selected_block
    if key in ('1', '2', '3', '4', '5', '6', '7'):
        selected_block = int(key)
        update_hotbar()


def update():
    global time_of_day, is_petting, pet_timer

    # Цикл дня и ночи
    time_of_day = (time_of_day + time.dt * 0.25) % 24
    day_factor = max(0.15, math.sin((time_of_day / 24.0) * math.pi))
    sky.color = color.rgb(int(110 * day_factor), int(175 * day_factor), int(255 * day_factor))
    ambient.color = color.rgba(int(180 * day_factor), int(180 * day_factor), int(190 * day_factor), 0.6)

    # Механика поглаживания: третья рука полностью неподвижна, раскачивается само тело игрока
    if is_petting:
        pet_timer -= time.dt
        rock_angle = math.sin(pet_timer * 14.0) * 6.5
        player.camera_pivot.rotation_x = rock_angle
        player.camera_pivot.position = (0, 2 + math.sin(pet_timer * 14.0) * 0.08, 0)
        if pet_timer <= 0:
            is_petting = False
            player.camera_pivot.rotation_x = 0
            player.camera_pivot.position = (0, 2, 0)


app.run()
