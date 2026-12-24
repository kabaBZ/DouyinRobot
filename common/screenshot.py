"""手机屏幕截图"""

import subprocess
import sys
from io import BytesIO
from pathlib import Path

from PIL import Image, UnidentifiedImageError

try:
    from common.auto_adb import AutoAdb
except ImportError as ex:
    print(ex)
    print('请将脚本放在项目根目录中运行')
    print('请检查项目根目录中的 common 文件夹是否存在')
    sys.exit(1)

SCREENSHOT_FILE = 'current.png'
MAX_SCREENSHOT_WAY = 3
CRLF_SCREENSHOT_WAY = 2
CR_SCREENSHOT_WAY = 1
_SCREENSHOT_ERRORS = (OSError, ValueError, UnidentifiedImageError)


class Screenshot:
    """获取屏幕截图，自动从 3 到 0 选择可用的截图方式"""

    def __init__(self) -> None:
        self.adb = AutoAdb()
        self.way = MAX_SCREENSHOT_WAY
        self.file = SCREENSHOT_FILE

    def pull(self) -> Image.Image:
        """获取屏幕截图，目前有 0 1 2 3 四种方法，按效率及适用性由高到低排序"""
        if 1 <= self.way <= MAX_SCREENSHOT_WAY:
            result = subprocess.run(  # noqa: S603 - 固定参数列表，不经过 shell
                [self.adb.adb_path, 'shell', 'screencap', '-p'],
                capture_output=True,
                check=False,
            )
            binary_screenshot = result.stdout
            if self.way == CRLF_SCREENSHOT_WAY:
                binary_screenshot = binary_screenshot.replace(b'\r\n', b'\n')
            elif self.way == CR_SCREENSHOT_WAY:
                binary_screenshot = binary_screenshot.replace(b'\r\r\n', b'\n')
            Path(self.file).write_bytes(binary_screenshot)
            return Image.open(BytesIO(binary_screenshot))
        self.adb.run(f'shell screencap -p /sdcard/{self.file}')
        self.adb.run(f'pull /sdcard/{self.file} .')
        return Image.open('./' + self.file)

    def check(self) -> None:
        """检查获取截图的方式，自动选择可用的方法"""
        Path(self.file).unlink(missing_ok=True)
        while self.way >= 0:
            try:
                with self.pull() as im:
                    im.load()
                print(f'采用方式 {self.way} 获取截图')
                return
            except _SCREENSHOT_ERRORS:
                self.way -= 1
        print('暂不支持当前设备')
        sys.exit()
