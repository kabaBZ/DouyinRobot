"""从截图中定位抖音右侧操作栏的点赞 / 收藏按钮

竖屏、横屏等不同视频布局下按钮纵向位置会变化，因此每轮从当前截图动态识别。
"""

from dataclasses import dataclass

from PIL import Image

SCAN_X0, SCAN_X1 = 900, 1080
SCAN_Y0, SCAN_Y1 = 100, 1800
LIKE_OFFSET_RATIO = 403 / 1920

# 图标像素颜色阈值
_WHITE_MIN = 220
_YELLOW_MIN_RED = 220
_YELLOW_MIN_GREEN = 150
_YELLOW_MAX_BLUE = 90
_RED_MIN_RED = 190
_RED_MAX_GREEN = 90
_RED_MAX_BLUE = 110

# 收藏星标的尺寸与填充特征范围
STAR_MIN_WIDTH = 85
STAR_MAX_WIDTH = 105
STAR_MIN_HEIGHT = 82
STAR_MAX_HEIGHT = 105
STAR_MIN_AREA = 3500
STAR_MAX_AREA = 5000
STAR_MIN_FILL_RATIO = 0.42
STAR_MAX_FILL_RATIO = 0.58

Point = tuple[int, int]
Buttons = dict[str, Point]


@dataclass(frozen=True)
class _Blob:
    """截图中的一块图标连通区域"""

    left: int
    top: int
    width: int
    height: int
    area: int

    @property
    def center_x(self) -> int:
        return self.left + (self.width - 1) // 2

    @property
    def center_y(self) -> int:
        return self.top + (self.height - 1) // 2

    @property
    def fill_ratio(self) -> float:
        return self.area / (self.width * self.height)


def _is_icon_pixel(r: int, g: int, b: int) -> bool:
    """判断像素是否属于点赞/收藏图标的颜色（白色、黄色、红色）"""
    white = r > _WHITE_MIN and g > _WHITE_MIN and b > _WHITE_MIN
    yellow = r > _YELLOW_MIN_RED and g > _YELLOW_MIN_GREEN and b < _YELLOW_MAX_BLUE
    red = r > _RED_MIN_RED and g < _RED_MAX_GREEN and b < _RED_MAX_BLUE
    return white or yellow or red


def _find_blobs(im: Image.Image) -> list[_Blob]:
    """扫描右侧操作栏，查找图标颜色的连通区域"""
    pixels = im.load()
    image_width, image_height = im.size
    x0, x1 = SCAN_X0, min(SCAN_X1, image_width)
    y0, y1 = SCAN_Y0, min(SCAN_Y1, image_height)
    scan_width = x1 - x0
    seen = bytearray(scan_width * (y1 - y0))
    blobs: list[_Blob] = []

    for y in range(y0, y1):
        for x in range(x0, x1):
            idx = (y - y0) * scan_width + (x - x0)
            if seen[idx]:
                continue
            if not _is_icon_pixel(*pixels[x, y]):
                continue
            stack = [(x, y)]
            seen[idx] = 1
            min_x = max_x = x
            min_y = max_y = y
            area = 0
            while stack:
                cx, cy = stack.pop()
                area += 1
                min_x = min(min_x, cx)
                max_x = max(max_x, cx)
                min_y = min(min_y, cy)
                max_y = max(max_y, cy)
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if x0 <= nx < x1 and y0 <= ny < y1:
                        neighbor = (ny - y0) * scan_width + (nx - x0)
                        if not seen[neighbor] and _is_icon_pixel(*pixels[nx, ny]):
                            seen[neighbor] = 1
                            stack.append((nx, ny))
            blobs.append(
                _Blob(
                    left=min_x,
                    top=min_y,
                    width=max_x - min_x + 1,
                    height=max_y - min_y + 1,
                    area=area,
                )
            )
    return blobs


def find_action_buttons(image_path: str) -> Buttons | None:
    """
    在原始截图（1080x1920）中定位点赞和收藏按钮。
    :return: {'like': (x, y), 'favorite': (x, y)}；定位失败返回 None
    """
    with Image.open(image_path) as img:
        im = img.convert('RGB')
        image_height = img.height
    blobs = _find_blobs(im)

    # 收藏星标：实心五角星，填充率约 0.5、高度约 90px，可与分享箭头（高约 74px）区分
    stars = [
        blob
        for blob in blobs
        if STAR_MIN_WIDTH <= blob.width <= STAR_MAX_WIDTH
        and STAR_MIN_HEIGHT <= blob.height <= STAR_MAX_HEIGHT
        and STAR_MIN_AREA <= blob.area <= STAR_MAX_AREA
        and STAR_MIN_FILL_RATIO <= blob.fill_ratio <= STAR_MAX_FILL_RATIO
    ]
    if not stars:
        return None
    star = min(stars, key=lambda blob: blob.center_y)

    # 点赞心形在星标正上方约 403px（按 1920 高度比例缩放）
    like_dy = round(image_height * LIKE_OFFSET_RATIO)
    return {
        'like': (star.center_x, star.center_y - like_dy),
        'favorite': (star.center_x, star.center_y),
    }
