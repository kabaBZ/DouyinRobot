# 如何在抖音上找到漂亮小姐姐----抖音机器人

[![Open Source Love](https://badges.frapsoft.com/os/v1/open-source.svg?v=103)](https://github.com/ellerbrock/open-source-badge/) [![MIT Licence](https://badges.frapsoft.com/os/mit/mit.svg?v=103)](https://opensource.org/licenses/mit-license.php)      

最近沉迷于抖音无法自拔，常常花好几个小时在抖音**漂亮小姐姐**身上。

为了**高效、直接**地找到漂亮小姐姐，我用 Python + ADB 做了一个 Python 抖音机器人 Douyin-Bot。

![](screenshot/demo.gif)

##  特性

- [x] **自动翻页**
- [x] **颜值检测**
- [x] **人脸识别**
- [x] **自动点赞**
- [x] **自动收藏**
- [x] 随机防 Ban

##  原理

- 打开《抖音短视频》APP，进入主界面
- 获取手机截图，先从截图定位右侧点赞/收藏按钮（不同竖屏/横屏布局位置自动识别），定位不到通常是直播，直接跳过；
- 对截图进行压缩 (Size < 1MB)；
- 请求 [腾讯云人脸识别 API](https://cloud.tencent.com/product/fr)（DetectFace）；
- 解析返回的人脸 Json 信息，对人脸检测切割；
- 当画面中所有人脸都是男性且年龄在 18~40 岁之间（单人或多人都可，其中有任意一张不符合则跳过）时：取最高颜值，大于 `BEAUTY_THRESHOLD`（80）且小于 `FAVORITE_THRESHOLD`（90）点赞，大于等于 `FAVORITE_THRESHOLD`（90）收藏；
- 下一页，返回第一步；

## 使用教程
- Python 版本：3.11 及以上，依赖使用 [uv](https://docs.astral.sh/uv/) 管理
- 确保电脑已安装 `adb`（Windows 未安装时会自动使用 `Tools/adb.exe`），并开启手机 USB 调试
- 在 [腾讯云人脸识别控制台](https://console.cloud.tencent.com/aiface) 开通「人脸识别」服务，获取 `SecretId` 和 `SecretKey`（每月有 1 万次免费调用额度；注意不是需要企业认证的「人脸核身」）
- 复制 `config/credentials.example.json` 为 `config/credentials.json` 并填入 `secret_id` 和 `secret_key`；也可以设置环境变量 `TENCENT_SECRET_ID` 和 `TENCENT_SECRET_KEY`
1. 获取源码：`git clone https://github.com/wangshub/Douyin-Bot.git`
2. 进入源码目录： `cd Douyin-Bot`
3. 安装依赖： `uv sync`
4. 运行程序：`uv run python douyin-bot.py`
5. 代码检查与格式化：`uv run ruff check .`、`uv run ruff format .`

> Windows 下如未配置 `adb` 环境变量，程序会自动使用 `Tools/adb.exe`。

## 注意

- 目前暂时只适配了 一加5(1920x1080 分辨率)，如果手机不是该分辨率，请修改 `config/` 文件夹下面的配置文件；
- 点赞 / 收藏按钮位置每轮从截图中自动识别，无需在配置里填写；
- `config.json`配置文件参考：
    - `center_point`: 屏幕中心点`(x, y)`，区域范围 `rx, ry`
    

## 脸部截取

![](./screenshot/faces.png)


