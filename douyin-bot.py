"""抖音机器人：自动翻页、人脸检测、按颜值自动点赞/收藏"""

import os
import random
import sys
import time

from PIL import Image

try:
    from common import config, debug, tencent_face, ui
    from common.auto_adb import AutoAdb
    from common.compression import resize_image
    from common.screenshot import Screenshot
    from common.tencent_face import Face
except ImportError as ex:
    print(ex)
    print('请将脚本放在项目根目录中运行')
    print('请检查项目根目录中的 common 文件夹是否存在')
    sys.exit(1)

VERSION = '0.0.1'
FACE_PATH = 'face/'
OPTIMIZED_FILE = 'optimized.png'
MAX_IMAGE_SIZE = 1024 * 1024

# 审美标准：颜值 > BEAUTY_THRESHOLD 且 < FAVORITE_THRESHOLD 点赞，>= FAVORITE_THRESHOLD 收藏
BEAUTY_THRESHOLD = 80
FAVORITE_THRESHOLD = 90

# 目标性别：'male'（男性，gender 50~100）或 'female'（女性，gender 0~49）
TARGET_GENDER = 'male'
MALE_GENDER_MIN = 50
FEMALE_GENDER_MAX = 49

# 年龄限制（含边界）
MIN_AGE = 18
MAX_AGE = 40

# 最多命中次数（点赞 + 收藏），0 表示不限制；可通过环境变量 MAX_HITS 设置
MAX_HITS = int(os.environ.get('MAX_HITS', '0'))


class DouyinBot:
    """自动翻页、识别人脸并按颜值点赞/收藏的抖音机器人"""

    def __init__(self) -> None:
        self.adb = AutoAdb()
        self.adb.test_device()
        self.config = config.open_accordant_config()
        self.screenshot = Screenshot()
        self.like_count = 0
        self.favorite_count = 0
        self.hits = 0

    @staticmethod
    def _random_bias(num: int) -> int:
        return random.randint(-num, num)  # noqa: S311 - 仅用于点击坐标抖动

    def next_page(self) -> None:
        """上滑翻到下一条视频"""
        center = self.config['center_point']
        cmd = (
            f'shell input swipe {center["x"]} {center["y"] + center["ry"]} '
            f'{center["x"]} {center["y"]} 200'
        )
        self.adb.run(cmd)
        time.sleep(1.5)

    def tap(self, point: tuple[int, int]) -> None:
        """点击屏幕坐标（带随机偏移）"""
        x = point[0] + self._random_bias(10)
        y = point[1] + self._random_bias(10)
        self.adb.run(f'shell input tap {x} {y}')
        time.sleep(0.5)

    @staticmethod
    def is_target_gender(face: Face) -> bool:
        """性别判断：[0~49] 为女性，[50~100] 为男性"""
        if TARGET_GENDER == 'male':
            return face['gender'] >= MALE_GENDER_MIN
        return face['gender'] <= FEMALE_GENDER_MAX

    @staticmethod
    def is_target_age(face: Face) -> bool:
        """年龄判断：MIN_AGE ~ MAX_AGE 岁（含边界）"""
        return MIN_AGE <= face['age'] <= MAX_AGE

    @staticmethod
    def choose_action(beauty: int) -> str | None:
        """颜值 >= 90 收藏，80 < 颜值 < 90 点赞，否则不操作"""
        if beauty >= FAVORITE_THRESHOLD:
            return 'favorite'
        if beauty > BEAUTY_THRESHOLD:
            return 'like'
        return None

    @staticmethod
    def save_face_crops(faces: list[Face]) -> None:
        """保存画面中每张人脸的区域截图"""
        timestamp = int(time.time() * 1000)
        with Image.open(OPTIMIZED_FILE) as img:
            for i, face in enumerate(faces):
                box = (
                    face['x'],
                    face['y'],
                    face['x'] + face['width'],
                    face['y'] + face['height'],
                )
                img.crop(box).convert('RGB').save(f'{FACE_PATH}{timestamp}_{i}.png')

    def handle_faces(self, faces: list[Face], buttons: ui.Buttons) -> bool:
        """
        处理当前视频的人脸检测结果，符合条件时执行点赞/收藏。
        :return: 是否已达到 MAX_HITS 上限
        """
        if not faces:
            return False
        print(faces)

        # 单人或多人都可，但所有检测到的人脸都必须为目标性别且年龄在限制范围内
        if not all(self.is_target_gender(face) and self.is_target_age(face) for face in faces):
            print(
                f'检测到 {len(faces)} 张人脸，'
                f'并非全部为目标性别且年龄在 {MIN_AGE}-{MAX_AGE} 岁，跳过'
            )
            return False

        self.save_face_crops(faces)

        # 多人时取最高颜值作为该作品的评分
        face = max(faces, key=lambda item: item['beauty'])
        action = self.choose_action(face['beauty'])
        if action is None:
            return False

        action_name = '收藏' if action == 'favorite' else '点赞'
        print(f'发现符合条件的目标（年龄 {face["age"]}，颜值 {face["beauty"]}），{action_name}！')
        print(buttons)
        self.tap(buttons[action])
        if action == 'like':
            self.like_count += 1
        else:
            self.favorite_count += 1
        print(f'当前已点赞 {self.like_count} 个作品，已收藏 {self.favorite_count} 个作品')

        self.hits += 1
        if MAX_HITS and self.hits >= MAX_HITS:
            print(
                f'已累计 {self.hits} 次操作'
                f'（点赞 {self.like_count} / 收藏 {self.favorite_count}），退出'
            )
            return True
        return False

    def run(self) -> None:
        """主循环"""
        print(f'程序版本号：{VERSION}')
        print('激活窗口并按 CONTROL + C 组合键退出')
        debug.dump_device_info()
        self.screenshot.check()
        os.makedirs(FACE_PATH, exist_ok=True)
        print(f'当前已点赞 {self.like_count} 个作品，已收藏 {self.favorite_count} 个作品')

        while True:
            self.next_page()
            time.sleep(1)
            self.screenshot.pull()

            # 先定位点赞/收藏按钮，找不到的通常是直播或特殊界面，直接跳过，不调用人脸识别
            buttons = ui.find_action_buttons(self.screenshot.file)
            if not buttons:
                print('未能定位点赞/收藏按钮，可能是直播，跳过')
                continue

            resize_image(self.screenshot.file, OPTIMIZED_FILE, MAX_IMAGE_SIZE)
            image_data = _read_file(OPTIMIZED_FILE)

            try:
                faces = tencent_face.detect_faces(image_data)
            except tencent_face.TencentFaceError as ex:
                print(ex)
                continue

            if self.handle_faces(faces, buttons):
                return


def _read_file(path: str) -> bytes:
    with open(path, 'rb') as bin_data:
        return bin_data.read()


def main() -> None:
    """程序入口"""
    DouyinBot().run()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('谢谢使用')
        sys.exit(0)
