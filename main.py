from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
from PIL import Image
import random
import math

app = Ursina()

window.title = 'Voxel Sandbox'
window.borderless = False
window.exit_button.visible = False
window.fps_counter.enabled = True

# Отключаем стандартные шейдерные пересветы для стабильной картинки в эмуляторе
Entity.default_shader = None


def make_pixel_texture(base_rgb, noise_amount=18, pattern=None):
    """Генерирует пиксельную 16x16 текстуру в памяти без внешних файлов"""
    img = Texture(Image.new('RGBA', (16, 16)))
    r0, g0, b0 = base_rgb
    for x in range(16):
        for y in range(16):
            delta = random.randint(-noise_amount, noise_amount)
            r, g, b = r0 + delta, g0 + delta, b0 + delta

            if pattern == 'brick':
                if y in (0, 7, 8, 15) or (y < 7 and x in (0, 8)) or (y > 8 and x in (4, 12)):
                    r, g, b = 195, 190, 185  # Раствор между кирпичами
            elif pattern == 'wood':
                if x % 4 == 0:
                    r, g, b = r0 - 25, g0 - 20, b0 - 15
            elif pattern == 'leaves':
                if (x + y) % 5 == 0:
                    r, g, b = r0 - 25, g0 - 25, b0 - 20

            r = max(0, min(255, r))
            g = max(0, min(255, g))
            b = max(0, min(255, b))
            img.set_pixel(x, y, color.rgb(r, g, b))
    img.apply()
    img.filtering = None  # Четкие пиксели без мыла
    return img


# Генерация процедурных пиксельных текстур
TEXTURES = {
    1: {'name': 'Grass', 'tex': make_pixel_texture((82, 158, 58), 16), 'col': color.white},
    2: {'name': 'Dirt', 'tex': make_pixel_texture((125, 84, 52), 16), 'col': color.white},
    3: {'name': 'Brick', 'tex': make_pixel_texture((168, 66, 56), 12, 'brick'), 'col': color.white},
    4: {'name': 'Wood', 'tex': make_pixel_texture((108, 73, 38), 10, 'wood'), 'col': color.white},
    5: {'name': 'Leaves', 'tex': make_pixel_texture((48, 122, 44), 18, 'leaves'), 'col': color.white},
    6: {'name': 'Water', 'tex': make_pixel_texture((45, 125, 225), 10), 'col': color.rgba(255, 255, 255, 190)},
    7: {'name': 'Torch', 'tex': make_pixel_texture((245, 190, 50), 15), 'col': color.white},
}

selected_block = 1
world_blocks = {}
torches = []
animals = []
is_petting = False
pet_timer = 0.0
time_of_day = 8.0

sky = Sky(color=color.rgb(120, 185, 255))


class Voxel(Button):
    def __init__(self, position=(0, 0, 0), block_id=1):
        info = TEXTURES[block_id]
        is_water = (block_id == 6)
        super().__init__(
            parent=scene,
            position=position,
            model='cube',
            origin_y=0.5,
            texture=info['tex'],
            color=info['col'],
            scale=1 if block_id != 7 else (0.16, 0.65, 0.16),
            collider=None if is_water else 'box',
            highlight_color=color.rgb(210, 255, 210) if not is_water else info['col']
        )
        self.block_id = block_id
        if block_id == 7:
            # Огонёк на конце факела
            Entity(parent=self, model='cube', position=(0, 0.55, 0), scale=(1.2, 0.3, 1.2), color=color.rgb(255, 230, 90))
            torches.append(self)

    def input(self, key):
        if self.hovered:
            if key == 'right mouse down':
                place_block(self.position + mouse.normal, selected_block)
            elif key == 'left mouse down':
                destroy_block(self.position)


class InteractiveOpening(Button):
    def __init__(self, position, is_door=True):
        super().__init__(
            parent=scene,
            position=position,
            model='cube',
            origin_y=0.5,
            texture=TEXTURES[4]['tex'] if is_door else None,
            color=color.rgb(135, 85, 45) if is_door else color.rgba(170, 225, 255, 130),
            scale=(1, 2, 0.18) if is_door else (1, 1, 0.12),
            collider='box'
        )
        self.is_open = False

    def input(self, key):
        if self.hovered and key == 'e':
            self.is_open = not self.is_open
            self.rotation_y = 90 if self.is_open else 0


class PeacefulAnimal(Entity):
    def __init__(self, position, species='cow'):
        body_colors = {
            'cow': color.rgb(88, 62, 48),
            'pig': color.rgb(235, 148, 158),
            'sheep': color.rgb(238, 238, 232)
        }
        head_colors = {
            'cow': color.rgb(75, 52, 40),
            'pig': color.rgb(240, 155, 165),
            'sheep': color.rgb(210, 195, 180)
        }
        super().__init__(
            parent=scene,
            position=position,
            model='cube',
            scale=(0.8, 0.75, 1.25),
            color=body_colors[species],
            collider='box'
        )
        # Ножки
        for lx in (-0.28, 0.28):
            for lz in (-0.38, 0.38):
                Entity(parent=self, model='cube', position=(lx, -0.65, lz), scale=(0.24, 0.5, 0.2), color=head_colors[species])

        # Голова с глазками и мордочкой
        self.head = Entity(
            parent=self,
            model='cube',
            position=(0, 0.35, 0.65),
            scale=(0.62, 0.62, 0.52),
            color=head_colors[species],
            collider='box'
        )
        # Глаза
        Entity(parent=self.head, model='cube', position=(-0.28, 0.12, 0.51), scale=(0.16, 0.16, 0.05), color=color.black)
        Entity(parent=self.head, model='cube', position=(0.28, 0.12, 0.51), scale=(0.16, 0.16, 0.05), color=color.black)
        # Пятачок / морда
        snout_col = color.rgb(215, 115, 130) if species == 'pig' else color.rgb(185, 165, 155)
        Entity(parent=self.head, model='cube', position=(0, -0.15, 0.53), scale=(0.45, 0.32, 0.12), color=snout_col)

        self.move_dir = Vec3(random.uniform(-1, 1), 0, random.uniform(-1, 1)).normalized()
        self.change_dir_timer = random.uniform(2, 5)
        animals.append(self)

    def update(self):
        global is_petting
        if mouse.hovered_entity in (self, self.head) or is_petting:
            return

        self.change_dir_timer -= time.dt
        if self.change_dir_timer <= 0:
            self.move_dir = Vec3(random.uniform(-1, 1), 0, random.uniform(-1, 1)).normalized()
            self.change_dir_timer = random.uniform(2, 5)

        next_pos = self.position + self.move_dir * time.dt * 1.4
        if abs(next_pos.x) < 12 and abs(next_pos.z) < 12:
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

                if z == 0 and x == 2 and y in (0, 1):
                    if y == 0:
                        InteractiveOpening(position=(wx, wy, wz), is_door=True)
                    continue
                if x == 0 and z == 2 and y == 1:
                    InteractiveOpening(position=(wx, wy, wz), is_door=False)
                    continue

                if is_wall or is_roof:
                    place_block(Vec3(wx, wy, wz), 3)


def generate_world():
    # Компактный мир 25x25 для высокого FPS в эмуляторе
    for x in range(-12, 13):
        for z in range(-12, 13):
            if 4 <= x <= 9 and 4 <= z <= 9:
                place_block(Vec3(x, 0, z), 6)
            else:
                place_block(Vec3(x, 0, z), 1)

    build_brick_house(-7, 1, -7)
    build_tree(4, 1, -5)
    build_tree(-5, 1, 5)
    place_block(Vec3(-4, 2, -7), 7)  # Факел у входа в дом

    PeacefulAnimal(position=(2, 1.35, 2), species='cow')
    PeacefulAnimal(position=(-2, 1.35, 3), species='pig')
    PeacefulAnimal(position=(0, 1.35, -2), species='sheep')


generate_world()

player = FirstPersonController(position=(0, 2, 0), speed=6)
player.cursor.visible = True

skin_color = color.rgb(228, 182, 146)
sleeve_color = color.rgb(45, 145, 155)

# Левая и правая руки с рукавами
left_arm = Entity(parent=camera.ui, model='cube', color=skin_color, scale=(0.12, 0.42, 0.12), position=(-0.56, -0.36, 0.2), rotation=(15, -10, -15))
Entity(parent=left_arm, model='cube', color=sleeve_color, scale=(1.08, 0.35, 1.08), position=(0, -0.35, 0))

right_arm = Entity(parent=camera.ui, model='cube', color=skin_color, scale=(0.12, 0.42, 0.12), position=(0.56, -0.36, 0.2), rotation=(15, 10, 15))
Entity(parent=right_arm, model='cube', color=sleeve_color, scale=(1.08, 0.35, 1.08), position=(0, -0.35, 0))

# Длинная третья рука строго по центру, чуть ниже и дальше назад, вытянута вперед и полностью неподвижна
third_arm = Entity(parent=camera.ui, model='cube', color=skin_color, scale=(0.11, 0.62, 0.11), position=(0.0, -0.45, 0.35), rotation=(68, 0, 0))

# Кнопка с буквальными кавычками: "pet"
pet_button = Button(
    text='"pet"',
    scale=(0.16, 0.08),
    position=(0.72, -0.38),
    color=color.rgb(55, 155, 85),
    text_color=color.white
)


def trigger_pet():
    global is_petting, pet_timer
    for animal in animals:
        if mouse.hovered_entity in (animal, animal.head) and distance(player.position, animal.position) < 5.0:
            is_petting = True
            pet_timer = 1.6
            break


pet_button.on_click = trigger_pet

hotbar_text = Text(
    text='Selected: [1] Grass  |  1-7: Blocks  |  E: Door/Window',
    position=(-0.85, 0.46),
    scale=1.05,
    color=color.white
)


def input(key):
    global selected_block
    if key in ('1', '2', '3', '4', '5', '6', '7'):
        selected_block = int(key)
        hotbar_text.text = f'Selected: [{selected_block}] {TEXTURES[selected_block]["name"]}  |  1-7: Blocks  |  E: Open'


def update():
    global time_of_day, is_petting, pet_timer

    time_of_day = (time_of_day + time.dt * 0.2) % 24
    day_factor = max(0.18, math.sin((time_of_day / 24.0) * math.pi))
    sky.color = color.rgb(int(120 * day_factor), int(185 * day_factor), int(255 * day_factor))

    # Неподвижная третья рука, раскачивается тело игрока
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
