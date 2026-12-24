"""配置加载与屏幕分辨率识别"""

import json
import os
import re

from common.auto_adb import AutoAdb

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
adb = AutoAdb()


def _get_screen_size() -> str:
    """获取手机屏幕大小，返回 高x宽"""
    size_str = adb.get_screen()
    match = re.search(r'(\d+)x(\d+)', size_str)
    if match:
        return f'{match.group(2)}x{match.group(1)}'
    return '1920x1080'


def open_accordant_config() -> dict:
    """按屏幕分辨率加载配置文件，找不到时回退到默认配置"""
    config_file = os.path.join(BASE_DIR, 'config', _get_screen_size(), 'config.json')
    if os.path.exists(config_file):
        print(f'正在从 {config_file} 加载配置文件')
        with open(config_file, encoding='utf-8') as f:
            return json.load(f)
    print('Load default config')
    with open(os.path.join(BASE_DIR, 'config', 'default.json'), encoding='utf-8') as f:
        return json.load(f)
