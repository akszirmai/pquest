import pygame

from src.constants import SCREEN_HEIGHT, SCREEN_WIDTH
from src.location import Location, World
from src.logger import log_event, log_state
from src.player import Player


def main():
    print("Hello from pquest!")
    print(f"Starting pquest with pygame version: {pygame.version.ver}")

    _ = pygame.init()
    clock = pygame.time.Clock()
    dt: float = 0.0

    world = World("./resource/PQU_game_world.json")
    world.load_world()
#    print(world.world_details)
#    print(" ")
    try:
        world.process_read_world()
    except (ValueError, KeyError) as ex:
        print(f"{ex.args[0]} \nWorld loading FAILED !!! Program aborted")
        return


    for loc in world.locations:
        crn_str: str = ""
        for pnt in loc.corners:
            crn_str += f"({pnt.x}, {pnt.y}) "
#        print(f"ID: {loc.id}, imagefile: {loc.loc_img_path}, corner points:{crn_str}")

    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))

    player: Player = Player(0, 0)
    all_sprites = pygame.sprite.Group()
    all_sprites.add(player)

    loc: Location = world.locations[0]
    player.set_current_loc(loc)
    player.set_image_offset()
    player.scale_factor = player.calc_scr_coords()
    player.scale_image(player.scale_factor)

    scr_points: list[tuple[float, float]] = []
    for i in range(4):
        camera_point = loc.project_point_to_screen(loc.corners[i].x, loc.corners[i].y, 0)
#        print(f"Camara points of the {i + 1}. corner: {camera_point}")
        scr_points.append(camera_point["screen"])


 #   all_sprites.add(player)
    centerpoint = loc.project_point_to_screen(0, 0, 0)
    print(f"Centerpoint: ({centerpoint["screen"][0]}, {centerpoint["screen"][1]})")

    while True:
#        log_state()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return

        player.update(dt)
#        print(f"Position {player.position}")
        _ = screen.fill("black")
        world.locations[0].draw(screen)



        all_sprites.draw(screen)
        for i in range(4):
            pygame.draw.circle(screen, "red", pygame.Vector2(scr_points[i][0], scr_points[i][1]), 7, 2)

        #Mark center point

        pygame.draw.circle(screen, "blue", pygame.Vector2(centerpoint["screen"][0], centerpoint["screen"][1]), 7, 2)

        pygame.display.flip()

        dt = clock.tick(60) / 1000   # regulates the running speed by passing the maximum frame-rate and the program will wait if needed.

#---------------------------------------------------------------------

if __name__ == "__main__":
    main()
