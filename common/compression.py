"""图片压缩工具"""

import math
import os

from PIL import Image


def resize_image(origin_img: str, optimize_img: str, threshold: int) -> None:
    """
    按文件大小压缩图片：超过阈值时等比缩小到阈值以内
    :param origin_img: 原始图片路径
    :param optimize_img: 压缩后图片路径
    :param threshold: 字节阈值
    """
    file_size = os.path.getsize(origin_img)
    with Image.open(origin_img) as im:
        if file_size <= threshold:
            im.save(optimize_img)
            return
        width, height = im.size
        if width >= height:
            new_width = int(math.sqrt(threshold / 2))
            new_height = int(new_width * height / width)
        else:
            new_height = int(math.sqrt(threshold / 2))
            new_width = int(new_height * width / height)
        im.resize((new_width, new_height)).save(optimize_img)
