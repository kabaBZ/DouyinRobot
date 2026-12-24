"""设备信息调试输出"""

import sys

try:
    from common.auto_adb import AutoAdb
except ImportError as ex:
    print(ex)
    print('请将脚本放在项目根目录中运行')
    print('请检查项目根目录中的 common 文件夹是否存在')
    sys.exit(1)

adb = AutoAdb()


def dump_device_info() -> None:
    """显示设备信息"""
    size_str = adb.get_screen().strip()
    density_str = adb.test_density().strip()
    device_str = adb.test_device_detail().strip()
    phone_os_str = adb.test_device_os().strip()
    print(f"""**********
Screen: {size_str}
Density: {density_str}
Device: {device_str}
Phone OS: {phone_os_str}
Host OS: {sys.platform}
Python: {sys.version}
**********""")
