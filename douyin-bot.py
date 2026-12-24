# -*- coding: utf-8 -*-
import os
import sys
import random
import time
from PIL import Image


if sys.version_info.major != 3:
    print('Please run under Python3')
    exit(1)
try:
    from common import debug, config, screenshot, tencent_face, ui
    from common.auto_adb import auto_adb
    from common.compression import resize_image
except Exception as ex:
    print(ex)
    print('请将脚本放在项目根目录中运行')
    print('请检查项目根目录中的 common 文件夹是否存在')
    exit(1)

VERSION = "0.0.1"

FACE_PATH = 'face/'

adb = auto_adb()
adb.test_device()
config = config.open_accordant_config()

# 审美标准
BEAUTY_THRESHOLD = 80

# 目标性别：'male'（男性，gender 50~100）或 'female'（女性，gender 0~49）
TARGET_GENDER = 'male'

# 最多命中次数（点赞 + 收藏），0 表示不限制；可通过环境变量 MAX_HITS 设置
MAX_HITS = int(os.environ.get('MAX_HITS', '0'))


def _random_bias(num):
    """
    random bias
    :param num:
    :return:
    """
    return random.randint(-num, num)


def next_page():
    """
    翻到下一页
    :return:
    """
    cmd = 'shell input swipe {x1} {y1} {x2} {y2} {duration}'.format(
        x1=config['center_point']['x'],
        y1=config['center_point']['y']+config['center_point']['ry'],
        x2=config['center_point']['x'],
        y2=config['center_point']['y'],
        duration=200
    )
    adb.run(cmd)
    time.sleep(1.5)


def tap(point):
    """
    点击屏幕坐标（带随机偏移）
    :param point: (x, y)
    :return:
    """
    cmd = 'shell input tap {x} {y}'.format(
        x=point[0] + _random_bias(10),
        y=point[1] + _random_bias(10)
    )
    adb.run(cmd)
    time.sleep(0.5)


def main():
    """
    main
    :return:
    """
    print('程序版本号：{}'.format(VERSION))
    print('激活窗口并按 CONTROL + C 组合键退出')
    debug.dump_device_info()
    screenshot.check_screenshot()
    os.makedirs(FACE_PATH, exist_ok=True)

    hits = 0
    while True:
        next_page()

        time.sleep(1)
        screenshot.pull_screenshot()

        resize_image(screenshot.SCREENSHOT_FILE, 'optimized.png', 1024*1024)

        with open('optimized.png', 'rb') as bin_data:
            image_data = bin_data.read()

        try:
            faces = tencent_face.detect_faces(image_data)
        except tencent_face.TencentFaceError as ex:
            print(ex)
            continue

        # 只处理单人画面
        if len(faces) != 1:
            if len(faces) > 1:
                print('检测到 {} 张人脸，不是单人画面，跳过'.format(len(faces)))
            continue

        face = faces[0]
        print(face)
        face_area = (face['x'], face['y'], face['x']+face['width'], face['y']+face['height'])
        with Image.open("optimized.png") as img:
            cropped_img = img.crop(face_area).convert('RGB')
        cropped_img.save('{}{}_0.png'.format(FACE_PATH, int(time.time() * 1000)))

        # 性别判断：[0~49] 为女性，[50~100] 为男性
        is_target_gender = face['gender'] >= 50 if TARGET_GENDER == 'male' else face['gender'] < 50

        # 单人、目标性别且颜值超过阈值：点赞 + 收藏
        if is_target_gender and face['beauty'] > BEAUTY_THRESHOLD:
            # 不同视频布局（竖屏/横屏）按钮纵向位置会变化，从当前截图动态定位
            buttons = ui.find_action_buttons(screenshot.SCREENSHOT_FILE)
            if not buttons:
                print('未能定位点赞/收藏按钮，跳过')
                continue
            print('发现符合条件的目标，点赞 + 收藏！')
            print(buttons)
            tap(buttons['like'])
            tap(buttons['favorite'])
            hits += 1
            if MAX_HITS and hits >= MAX_HITS:
                print('已累计 {} 次点赞 + 收藏，退出'.format(hits))
                return


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        adb.run('kill-server')
        print('谢谢使用')
        exit(0)
