"""ADB 命令封装"""

import os
import platform
import subprocess
import sys


class AutoAdb:
    """查找可用的 adb 可执行文件并执行命令"""

    def __init__(self) -> None:
        self.adb_path = self._find_adb()

    @staticmethod
    def _find_adb() -> str:
        """优先使用 PATH 中的 adb，Windows 下回退到 Tools/adb.exe"""
        candidates = ['adb']
        if platform.system() == 'Windows':
            candidates.append(os.path.join('Tools', 'adb.exe'))
        for candidate in candidates:
            try:
                subprocess.run(  # noqa: S603 - 固定参数列表，不经过 shell
                    [candidate, 'version'],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=False,
                )
                return candidate
            except OSError:
                continue
        print('请安装 ADB 及驱动并配置环境变量')
        sys.exit(1)

    def _exec(self, raw_command: str) -> subprocess.CompletedProcess:
        """执行 adb 子命令（不打印命令）"""
        return subprocess.run(  # noqa: S603 - 固定参数列表，不经过 shell
            [self.adb_path, *raw_command.split()],
            capture_output=True,
            text=True,
            check=False,
        )

    def run(self, raw_command: str) -> str:
        """执行 adb 子命令并返回标准输出"""
        print(raw_command)
        result = self._exec(raw_command)
        if result.stderr:
            print(result.stderr.strip())
        return result.stdout

    def get_screen(self) -> str:
        """获取屏幕物理分辨率"""
        return self._exec('shell wm size').stdout

    def test_density(self) -> str:
        """获取屏幕密度"""
        return self._exec('shell wm density').stdout

    def test_device_detail(self) -> str:
        """获取设备型号"""
        return self._exec('shell getprop ro.product.device').stdout

    def test_device_os(self) -> str:
        """获取设备 Android 版本"""
        return self._exec('shell getprop ro.build.version.release').stdout

    def test_device(self) -> None:
        """检查是否有设备连接，没有则退出"""
        print('检查设备是否连接...')
        result = self._exec('devices')
        output = result.stdout
        lines = [line.strip() for line in output.splitlines()[1:] if line.strip()]
        if not lines:
            print('未找到设备')
            print('adb 输出:')
            if output:
                print(output)
            if result.stderr:
                print(result.stderr)
            sys.exit(1)
        print('设备已连接')
        print('adb 输出:')
        print(output)
