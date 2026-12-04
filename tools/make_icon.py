from __future__ import annotations

import math
import struct
import sys
from pathlib import Path


SIZE = 64


def inside_polygon(x: float, y: float, points: tuple[tuple[int, int], ...]) -> bool:
    inside = False
    previous_x, previous_y = points[-1]
    for current_x, current_y in points:
        if (current_y > y) != (previous_y > y):
            crossing_x = (previous_x - current_x) * (y - current_y) / (previous_y - current_y) + current_x
            if x < crossing_x:
                inside = not inside
        previous_x, previous_y = current_x, current_y
    return inside


def create_icon(path: Path) -> None:
    pixels = bytearray(SIZE * SIZE * 4)
    cube_top = ((32, 11), (53, 22), (32, 34), (11, 22))
    cube_left = ((11, 22), (32, 34), (32, 57), (11, 45))
    cube_right = ((32, 34), (53, 22), (53, 45), (32, 57))

    for y in range(SIZE):
        for x in range(SIZE):
            edge_x = min(x, SIZE - 1 - x)
            edge_y = min(y, SIZE - 1 - y)
            if edge_x < 5 and edge_y < 5 and math.hypot(5 - edge_x, 5 - edge_y) > 5:
                continue

            blend = (x + y) / (2 * (SIZE - 1))
            red = round(9 + 12 * blend)
            green = round(34 + 35 * blend)
            blue = round(64 + 49 * blend)
            color = (red, green, blue, 255)

            if inside_polygon(x + 0.5, y + 0.5, cube_left):
                color = (33, 190, 132, 255)
            if inside_polygon(x + 0.5, y + 0.5, cube_right):
                color = (16, 145, 111, 255)
            if inside_polygon(x + 0.5, y + 0.5, cube_top):
                color = (137, 255, 201, 255)
            offset = (y * SIZE + x) * 4
            pixels[offset:offset + 4] = bytes(color)

    # ICO stores a doubled-height 32-bit DIB followed by a 1-bit transparency mask.
    dib_header = struct.pack(
        "<IIIHHIIIIII",
        40, SIZE, SIZE * 2, 1, 32, 0, len(pixels), 0, 0, 0, 0,
    )
    bgra = bytearray()
    mask = bytearray(((SIZE + 31) // 32) * 4 * SIZE)
    mask_stride = len(mask) // SIZE
    for y in range(SIZE - 1, -1, -1):
        for x in range(SIZE):
            offset = (y * SIZE + x) * 4
            red, green, blue, alpha = pixels[offset:offset + 4]
            bgra.extend((blue, green, red, alpha))
            if alpha == 0:
                mask[y * mask_stride + x // 8] |= 1 << (7 - x % 8)

    image = dib_header + bgra + mask
    directory = struct.pack("<HHH", 0, 1, 1)
    entry = struct.pack("<BBBBHHII", SIZE, SIZE, 0, 0, 1, 32, len(image), 22)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(directory + entry + image)


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("assets/app.ico")
    create_icon(output)
