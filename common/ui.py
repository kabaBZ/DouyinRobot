# -*- coding: utf-8 -*-
"""
从截图中定位抖音右侧操作栏的点赞 / 收藏按钮。
竖屏、横屏等不同视频布局下按钮纵向位置会变化，因此每轮从当前截图动态识别。
"""
from PIL import Image

SCAN_X0, SCAN_X1 = 900, 1080
SCAN_Y0, SCAN_Y1 = 100, 1800


def _is_icon_pixel(r, g, b):
    white = r > 220 and g > 220 and b > 220
    yellow = r > 220 and g > 150 and b < 90
    red = r > 190 and g < 90 and b < 110
    return white or yellow or red


def _find_blobs(im):
    px = im.load()
    w, h = im.size
    x0, x1 = SCAN_X0, min(SCAN_X1, w)
    y0, y1 = SCAN_Y0, min(SCAN_Y1, h)
    seen = bytearray((x1 - x0) * (y1 - y0))
    blobs = []
    for y in range(y0, y1):
        for x in range(x0, x1):
            idx = (y - y0) * (x1 - x0) + (x - x0)
            if seen[idx]:
                continue
            r, g, b = px[x, y]
            if not _is_icon_pixel(r, g, b):
                continue
            stack = [(x, y)]
            seen[idx] = 1
            min_x = max_x = x
            min_y = max_y = y
            area = 0
            while stack:
                cx, cy = stack.pop()
                area += 1
                if cx < min_x:
                    min_x = cx
                if cx > max_x:
                    max_x = cx
                if cy < min_y:
                    min_y = cy
                if cy > max_y:
                    max_y = cy
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if x0 <= nx < x1 and y0 <= ny < y1:
                        ni = (ny - y0) * (x1 - x0) + (nx - x0)
                        if not seen[ni]:
                            rr, gg, bb = px[nx, ny]
                            if _is_icon_pixel(rr, gg, bb):
                                seen[ni] = 1
                                stack.append((nx, ny))
            blobs.append({
                'left': min_x, 'right': max_x, 'top': min_y, 'bottom': max_y,
                'width': max_x - min_x + 1, 'height': max_y - min_y + 1,
                'area': area,
                'cx': (min_x + max_x) // 2, 'cy': (min_y + max_y) // 2,
            })
    return blobs


def find_action_buttons(image_path):
    """
    在原始截图（1080x1920）中定位点赞和收藏按钮。
    :return: {'like': (x, y), 'favorite': (x, y)}；定位失败返回 None
    """
    with Image.open(image_path) as img:
        im = img.convert('RGB')
    blobs = _find_blobs(im)

    # 收藏星标：实心五角星，填充率约 0.5、高度约 90px，可与分享箭头（高约 74px）区分
    stars = [b for b in blobs
             if 85 <= b['width'] <= 105 and 82 <= b['height'] <= 105
             and 3500 <= b['area'] <= 5000
             and 0.42 <= b['area'] / float(b['width'] * b['height']) <= 0.58]
    if not stars:
        return None
    star = min(stars, key=lambda b: b['cy'])

    # 点赞心形在星标正上方约 403px 处
    like_dy = int(round(403 * im.height / 1920.0))
    return {
        'like': (star['cx'], star['cy'] - like_dy),
        'favorite': (star['cx'], star['cy']),
    }
