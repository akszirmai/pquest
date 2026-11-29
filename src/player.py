from numpy._core.numerictypes import int16
import pygame

from pygame.sprite import Sprite
from pygame.surface import SurfaceType
from src.location import Location

PLAYER_HEIGHT = 1.2
PLAYER_WIDTH = 0.3
PLAYER_DEPTH = 0.3
FOOT_OFFSET_RATIO = 0.5

class Player(Sprite):                                             # later to separate the Player object from the graphical Sprite object
    def __init__(self, w_x, w_y):
        Sprite.__init__(self)

        filename = "./resource/Player_char_1.png"
        try:
            self.base_image = pygame.image.load(filename).convert_alpha()
        except FileNotFoundError:
            print(f"Player image file: {filename} cannot be found")
            return 1
        self.real_rect = self.base_image.get_bounding_rect()   # real rectangle witout the transparent parts
        self.base_height = self.real_rect.height               # real height of the image at the starting position
        self.base_width = self.real_rect.width
        self.base_footoffset = self.base_image.get_height() - self.real_rect.bottom     # difference between the
        self.base_midaxis_height = 0                                # just a declaration for the original position
        self.object_height = PLAYER_HEIGHT                          # height of the player in the Blender world
#        self.act_proj_height = 0                                    # just a declaration
#        self.actual_proj_height = 0
        self.projected_offset = 0                                   # just a declaration
        self.thickness_offset: int = 0                              # just a declaration
        self.position = pygame.Vector2(w_x, w_y)                    # initial position in room coordinates
        self.loc: Location = None
        print(f"Image properties: full rectangle width: {self.base_image.get_width()}  height: {self.base_image.get_height()}")
        print(f"                  real rectangle width: {self.base_width}  height: {self.base_height}")
        self.base_image = self.base_image.subsurface(self.real_rect).copy()        # base image cropped to its real size
        self.image: pygame.Surface = None
        self.rect: pygame.Rect = None
        self.scale_factor: float = 1.0


    def set_current_loc(self, loc: Location):
        self.loc = loc

    #---------------------------------------------------------------------------------------------------
    #       Calculates the vertical offset of the original bitmap.
    # Since the objects has a width, and their closest bottom point and farther top point overstretches their middle vertical axis. So there should be an
    # offset, which is calculated from the difference between the real height of the bitmap and the calculated middle vertical axis height.
    # This need to be done only once, from the loaded image. The offset will later be proportional to the shrink or stretch of the bitmap
    # --------------------------------------------------------------------------------------------------
    def set_image_offset(self):
        print(f"Player - Set image offset)\n")
        foot_camera_point: dict[str, tuple[float]] = self.loc.project_point_to_screen(0, 0, 0)
        top_camera_point: dict[str, tuple[float]] = self.loc.project_point_to_screen(0, 0, self.object_height)
        print(f"foot point: {foot_camera_point["screen"]}   top point: {top_camera_point["screen"]}")
        self.base_midaxis_height = top_camera_point["screen"][1] - foot_camera_point["screen"][1]

#        self.actual_proj_height = 602 - 384
        self.projected_offset = self.base_height - self.base_midaxis_height
        self.base_thickness_offset = int(round(self.projected_offset * FOOT_OFFSET_RATIO))          # Let the bottom offset be 50% of the total offset
        print(f"Image properties in room {self.loc.id} - calculated height: {self.base_midaxis_height}, measured height: {self.base_height}, offset: {self.projected_offset},  foot offset: {self.thickness_offset}")

    #---------------------------------------------------------------------------------------------------
    #     Calculates the screen
    def calc_scr_coords(self) -> float:
        print("Player - Calculate screen coordinates")
        print(f"Position of the character: ({self.position.x}, {self.position.y})")
        foot_camera_point: dict[str, tuple[float]] = self.loc.project_point_to_screen(self.position.x, self.position.y, 0)
        top_camera_point: dict[str, tuple[float]] = self.loc.project_point_to_screen(self.position.x, self.position.y, self.object_height)
        actual_midaxis_height: float = top_camera_point["screen"][1] - foot_camera_point["screen"][1]
        scale_factor: float = actual_midaxis_height / self.base_midaxis_height
        print(f"Foot Y: {foot_camera_point["screen"][1]}, top Y: {top_camera_point["screen"][1]} Actual midaxis height: {actual_midaxis_height}")

        self.scx: int = round(foot_camera_point["screen"][0])
        self.scy: int = round(foot_camera_point["screen"][1] + self.thickness_offset * scale_factor)
        print(f"\nCalculated coordinates - projection of foot ({int(round(foot_camera_point["screen"][0]))}, {int(round(foot_camera_point["screen"][1]))})), after offset align: ({self.scx}, {self.scy}),   scale_factor: {scale_factor}")
        return scale_factor


    def scale_image(self, scale_factor: float):
        print(f"Player - scale image)\n")
        self.image = pygame.transform.scale(self.base_image, (scale_factor * self.base_width, scale_factor * self.base_height))
        self.rect = self.image.get_rect(midbottom=(self.scx, self.scy))
        print(f"Converted rect coordinates - left: {self.rect.left}, top: {self.rect.top}    width: {self.rect.width}, height: {self.rect.height}")


    def update(self, dt: float) -> None:
        keys = pygame.key.get_pressed()
        dirvect: pygame.Vector2()
        dx = 0
        dy = 0

        if keys[pygame.K_a]:
            dy = -1
        if keys[pygame.K_d]:
            dy = 1
        if keys[pygame.K_w]:
            dx = -1
        if keys[pygame.K_s]:
            dx = 1
        if abs(dx) + abs(dy) != 0:
            len = ((dx * dx + dy * dy) ** 0.5)
            dirvect = pygame.Vector2(dx / len, dy / len)
            self.move(dirvect * dt)

    def move(self, dirvect: pygame.Vector2) -> None:
        print(f"Direction vector: {dirvect}")
        self.position += dirvect * 10
        self.position.x = max(self.position.x, self.loc.minx + PLAYER_WIDTH)
        self.position.y = max(self.position.y, self.loc.miny + PLAYER_DEPTH)
        self.position.x = min(self.position.x, self.loc.maxx - PLAYER_WIDTH)
        self.position.y = min(self.position.y, self.loc.maxy - PLAYER_DEPTH)
        self.scale_factor = self.calc_scr_coords()
        self.scale_image(self.scale_factor)


    def draw(self):
        print("WTF")
