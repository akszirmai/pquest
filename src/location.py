import json
from dataclasses import dataclass
from pickletools import float8
from posix import fsync
from typing import Any

import numpy as np
import numpy.typing as npt
import pygame
from pygame.rect import Rect

from src.constants import (
    LOC_IMAGE_LOAD_FAIL,
    LOC_IMAGE_LOAD_SUCCESS,
    LOC_IMAGE_NOT_FOUND,
)


@dataclass
class Point:
    x: float
    y: float

class Camera:
    def __init__(self, name: str, c_lens: float, c_sens_wid: float, c_resx: int, c_resy: int, view_matrix: list[list[float]]) -> None:
        self.name = name
        self.view_matrix : npt.NDArray[np.float64] = np.array(view_matrix, dtype=float)         # converts the nested list into a matrix object of NumPy. Typehint must specify the datatype of the array entries, otherwise the linter marks this line as an error.
        self.fx: float = c_lens / c_sens_wid * c_resx
        self.fy: float = self.fx                                                          # and not: c_lens / c_sens_wid * c_resy
        self.cx: float = c_resx / 2
        self.cy: float = c_resy / 2
#        self.intrinsic_matrix: np.typing.NDArray = np.array([[self.fx, 0, self.cx], [0, self.fy, self.cy], [0, 0, 1]])
#        print(f"View matrix of the camera: {self.view_matrix} \nand the intrinsic matrix: {self.intrinsic_matrix}")

#------------------------------------------

class Location:
    def __init__(self, id: int, name: str, loc_img_path: str):
        self.id = id
        self.name = name
        self.loc_img_path = loc_img_path
        self.loc_img : pygame.Surface
        self.imagerect : Rect
        self.cp_scr : list[tuple[int, int]]
        self.corners : list[Point] = []
        self.camera : Camera
        self.set_corner_points()
        self.minx = 10000
        self.maxx = -10000
        self.miny = 10000
        self.maxy = -10000


    def load_image(self, img_file: str) -> int:
        try:
            self.loc_img = pygame.image.load(img_file)
        except FileNotFoundError:
            print(f"Location image file: {img_file} cannot be found")
            return LOC_IMAGE_NOT_FOUND
        except Exception as ex:
            template= "Some other type of exception with type {0} occurred. Arguments:\n{1!r}"
            message = template.format(type(ex).__name__, ex.args)
            print(message)
            return LOC_IMAGE_LOAD_FAIL
        self.imagerect = self.loc_img.get_rect()
        return LOC_IMAGE_LOAD_SUCCESS


    def set_corners(self, LL: Point, LR: Point, UR: Point, UL: Point):
        self.corners.append(LL)
        self.corners.append(LR)
        self.corners.append(UR)
        self.corners.append(UL)
        corner: Point
        for corner in self.corners:
            self.maxx = max(self.maxx, corner.x)
            self.minx = min(self.minx, corner.x)
            self.maxy = max(self.maxy, corner.y)
            self.miny = min(self.miny, corner.y)


    def set_camera(self, camera: Camera):
        self.camera = camera

    def set_corner_points(self):
        self.cp_scr = [(98, 855), (1846, 751), (1576, 410), (221, 472)]

    def project_point_to_screen(self, x, y, z) -> dict[str, tuple[float]]:
        world_point = np.array([x, y, z, 1])
        camera_point = np.matmul(self.camera.view_matrix, world_point)
        Xc, Yc, Zc, _ = camera_point
        screen_point: tuple[float] = (self.camera.cx - self.camera.fx * Xc / Zc, self.camera.cy + self.camera.fy * Yc / Zc)
        return {"camera": camera_point, "screen": screen_point}


    def draw(self, screen : pygame.Surface) -> None:
        screen.blit(self.loc_img, self.imagerect)
        for cp in self.cp_scr:
            pygame.draw.circle(screen, "green", pygame.Vector2(cp[0], cp[1]), 5, 2)


class World:

    def __init__(self, world_desc_path: str):
        self.world_desc_path = world_desc_path
        self.world_details: dict[str, Any] = {}
        self.locations : list[Location] = []

    def process_read_world(self):
#        print(self.world_details["locations"])

        for loc_data in self.world_details["locations"]:
            try:
                loc_ID : int = loc_data["ID"]
                loc_name : str = loc_data["name"]
                loc_image_file : str = loc_data["image name"]
            except KeyError as ex:
                raise ValueError(f"Location data detail \"{ex.args[0]}\" is not found")

            location: Location = Location(loc_ID, loc_name, "./resource/" + loc_image_file)
            print(f"Try loading image file from: {loc_image_file}")
            load_res : int = location.load_image(location.loc_img_path) # Later to replace it, no need for the parameter, since it is an already set property

            if load_res != 0:
                print(f"Location {loc_ID} cannot be initiated.")
                raise ValueError(f"Failed to create Location {loc_ID}. Abort")
            self.locations.append(location)

            cp_LL: Point | None = None
            cp_LR: Point | None = None
            cp_UR: Point | None = None
            cp_UL: Point | None = None

            for cornertype, cornerpoint in loc_data["corners"].items():   # cornerpoint - a dictionary of 4 elements: LL, LR, UR and UL
                if cornertype == "LL":
                    cp_LL = Point(cornerpoint["x"], cornerpoint["y"])
                    continue
                if cornertype == "LR":
                    cp_LR = Point(cornerpoint["x"], cornerpoint["y"])
                    continue
                if cornertype == "UR":
                    cp_UR = Point(cornerpoint["x"], cornerpoint["y"])
                    continue
                if cornertype == "UL":
                    cp_UL = Point(cornerpoint["x"], cornerpoint["y"])
                    continue
                raise ValueError(f"Unidentified cornertype {cornertype}")

            if cp_LL == None or cp_LR == None or cp_UR == None or cp_UL == None:
                raise ValueError("At least one corner point value is missing")
            location.set_corners(cp_LL, cp_LR, cp_UR, cp_UL)

            if "camera" in loc_data:
                camera_data = loc_data["camera"]
                c_name = camera_data["name"]
                c_lens = camera_data["lens"]
                c_sens_wid = camera_data["sensor_width"]
                c_resx = camera_data["resolution_x"]
                c_resy = camera_data["resolution_y"]
                try:
                    view_matrix: list[list[float]] = []
                    view_matrix = camera_data["view_matrix"]
                    if len(view_matrix) != 4:
                        raise ValueError(f"View matrix has to have 4 rows, not {len(view_matrix)}")
                    for row in range(4):
                        row_data = view_matrix[row]
                        if len(row_data) != 4:
                            raise ValueError(f"Each row of view matrix has to have 4 entries, not {len(row_data)} as in row {row + 1}") # rows when mentioned are counted from 1
#                    print(f"Raw data: {c_name}, {c_lens}, {c_sens_wid}, {c_resx}, {c_resy}, {view_matrix} ")
                    camera = Camera(c_name, c_lens, c_sens_wid, c_resx, c_resy, view_matrix)
                    location.set_camera(camera)
                except Exception as ex:
                    raise ValueError(f"Camera matrix data is invalid: {type(ex).__name__} error occured with message: {ex.args}")
            else:
                print(f"Camera data for {loc_name} was not found")


    def load_world(self):
        with open(self.world_desc_path, 'r') as f:
            self.world_details = json.load(f)
