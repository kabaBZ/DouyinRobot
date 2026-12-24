"""腾讯云人脸识别 DetectFace 客户端（TC3-HMAC-SHA256 签名）

文档：https://cloud.tencent.com/document/product/867/44989
"""

import base64
import hashlib
import hmac
import http.client
import json
import os
import time
import urllib.request
from datetime import UTC, datetime
from typing import TypedDict

HOST = 'iai.tencentcloudapi.com'
SERVICE = 'iai'
ACTION = 'DetectFace'
VERSION = '2018-03-01'
REGION = 'ap-guangzhou'
REQUEST_TIMEOUT = 30

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CREDENTIALS_FILE = os.path.join(ROOT_DIR, 'config', 'credentials.json')


class TencentFaceError(Exception):
    """腾讯云接口或配置错误"""


class Face(TypedDict):
    """人脸检测结果"""

    x: int
    y: int
    width: int
    height: int
    gender: int
    age: int
    beauty: int


def _load_credentials() -> tuple[str, str]:
    secret_id = os.environ.get('TENCENT_SECRET_ID')
    secret_key = os.environ.get('TENCENT_SECRET_KEY')
    if not (secret_id and secret_key) and os.path.isfile(CREDENTIALS_FILE):
        try:
            with open(CREDENTIALS_FILE, encoding='utf-8') as f:
                data = json.load(f)
        except (OSError, ValueError) as ex:
            raise TencentFaceError(f'读取腾讯云密钥文件失败: {ex}') from ex
        secret_id = secret_id or data.get('secret_id')
        secret_key = secret_key or data.get('secret_key')
    if not (secret_id and secret_key):
        raise TencentFaceError(
            '未配置腾讯云密钥：请设置环境变量 TENCENT_SECRET_ID / TENCENT_SECRET_KEY，'
            '或参考 config/credentials.example.json 创建 config/credentials.json'
        )
    return secret_id, secret_key


def _hmac_sha256(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode('utf-8'), hashlib.sha256).digest()


def _sign(secret_id: str, secret_key: str, payload: str, timestamp: int) -> str:
    date = datetime.fromtimestamp(timestamp, UTC).strftime('%Y-%m-%d')
    content_type = 'application/json; charset=utf-8'
    canonical_headers = f'content-type:{content_type}\nhost:{HOST}\n'
    canonical_request = '\n'.join(
        [
            'POST',
            '/',
            '',
            canonical_headers,
            'content-type;host',
            hashlib.sha256(payload.encode('utf-8')).hexdigest(),
        ]
    )
    credential_scope = f'{date}/{SERVICE}/tc3_request'
    string_to_sign = '\n'.join(
        [
            'TC3-HMAC-SHA256',
            str(timestamp),
            credential_scope,
            hashlib.sha256(canonical_request.encode('utf-8')).hexdigest(),
        ]
    )
    secret_date = _hmac_sha256(('TC3' + secret_key).encode('utf-8'), date)
    secret_service = _hmac_sha256(secret_date, SERVICE)
    secret_signing = _hmac_sha256(secret_service, 'tc3_request')
    signature = hmac.new(secret_signing, string_to_sign.encode('utf-8'), hashlib.sha256).hexdigest()
    return (
        f'TC3-HMAC-SHA256 Credential={secret_id}/{credential_scope}, '
        f'SignedHeaders=content-type;host, Signature={signature}'
    )


def detect_faces(image_data: bytes) -> list[Face]:
    """
    检测图片中的人脸并返回属性。
    :param image_data: 图片字节（PNG/JPG，base64 前不超过 5MB）
    :return: 人脸列表，每项包含 x, y, width, height, gender, age, beauty
             gender: [0~49] 为女性，[50~100] 为男性；beauty: 0~100 魅力值
    """
    secret_id, secret_key = _load_credentials()
    payload = json.dumps(
        {
            'Image': base64.b64encode(image_data).decode('ascii'),
            'NeedFaceAttributes': 1,
            'MaxFaceNum': 5,
            'FaceModelVersion': '3.0',
        }
    )
    timestamp = int(time.time())
    headers = {
        'Authorization': _sign(secret_id, secret_key, payload, timestamp),
        'Content-Type': 'application/json; charset=utf-8',
        'Host': HOST,
        'X-TC-Action': ACTION,
        'X-TC-Timestamp': str(timestamp),
        'X-TC-Version': VERSION,
        'X-TC-Region': REGION,
    }
    request = urllib.request.Request(
        'https://' + HOST,
        data=payload.encode('utf-8'),
        headers=headers,
        method='POST',
    )
    try:
        with urllib.request.urlopen(  # noqa: S310 - 仅访问固定的 HTTPS 接口
            request, timeout=REQUEST_TIMEOUT
        ) as response:
            result = json.loads(response.read().decode('utf-8'))
    except (OSError, ValueError, http.client.HTTPException) as ex:
        raise TencentFaceError(f'请求腾讯云接口失败: {ex}') from ex

    data = result.get('Response', {})
    if 'Error' in data:
        error = data['Error']
        raise TencentFaceError(f'{error.get("Code")}: {error.get("Message")}')

    faces: list[Face] = []
    for info in data.get('FaceInfos', []):
        attrs = info.get('FaceAttributesInfo') or {}
        faces.append(
            {
                'x': info['X'],
                'y': info['Y'],
                'width': info['Width'],
                'height': info['Height'],
                'gender': attrs.get('Gender', 100),
                'age': attrs.get('Age', 0),
                'beauty': attrs.get('Beauty', 0),
            }
        )
    return faces
