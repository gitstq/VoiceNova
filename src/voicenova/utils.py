"""
VoiceNova 工具函数模块

提供平台检测、命令检查、文本验证等通用工具函数。
"""

import os
import re
import shutil
import sys
import time
from typing import Optional


def detect_platform() -> str:
    """
    检测当前操作系统平台

    Returns:
        平台标识字符串: 'darwin' (macOS), 'linux', 'windows'
    """
    return sys.platform.lower()


def is_macos() -> bool:
    """检查当前是否为 macOS 平台"""
    return sys.platform == "darwin"


def is_linux() -> bool:
    """检查当前是否为 Linux 平台"""
    return sys.platform.startswith("linux")


def is_windows() -> bool:
    """检查当前是否为 Windows 平台"""
    return sys.platform == "win32" or sys.platform == "cygwin"


def check_command_exists(command: str) -> bool:
    """
    检查系统命令是否存在

    Args:
        command: 要检查的命令名称

    Returns:
        命令是否存在
    """
    return shutil.which(command) is not None


def format_duration(seconds: float) -> str:
    """
    格式化音频时长为可读字符串

    Args:
        seconds: 时长（秒）

    Returns:
        格式化后的时长字符串，如 '1m 23s' 或 '0.5s'
    """
    if seconds < 0:
        return "0s"
    if seconds < 1:
        return f"{seconds:.1f}s"
    minutes = int(seconds // 60)
    secs = seconds % 60
    if minutes > 0:
        return f"{minutes}m {secs:.1f}s"
    return f"{secs:.1f}s"


def validate_text(text: str) -> str:
    """
    验证并清理输入文本

    去除文本中的控制字符和不可打印字符，保留普通空白字符。
    同时将连续多个空白字符压缩为单个空格。

    Args:
        text: 输入文本

    Returns:
        清理后的文本

    Raises:
        ValueError: 当文本为空或仅包含空白字符时
    """
    if not text or not text.strip():
        raise ValueError("文本不能为空")

    # 移除控制字符（保留换行符和制表符）
    cleaned = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)

    # 将连续空白压缩为单个空格（保留换行）
    cleaned = re.sub(r'[^\S\n]+', ' ', cleaned)

    # 去除首尾空白
    cleaned = cleaned.strip()

    if not cleaned:
        raise ValueError("清理后文本为空")

    return cleaned


def truncate_text(text: str, max_length: int = 4000) -> str:
    """
    截断过长的文本

    某些 TTS 后端对输入文本长度有限制，此函数在句子边界处截断文本。

    Args:
        text: 输入文本
        max_length: 最大长度限制

    Returns:
        截断后的文本
    """
    if len(text) <= max_length:
        return text

    # 在最后一个句号、感叹号、问号或换行处截断
    truncated = text[:max_length]
    last_sentence_end = max(
        truncated.rfind('。'),
        truncated.rfind('！'),
        truncated.rfind('？'),
        truncated.rfind('.'),
        truncated.rfind('!'),
        truncated.rfind('?'),
        truncated.rfind('\n'),
    )

    if last_sentence_end > max_length // 2:
        return truncated[:last_sentence_end + 1]

    return truncated


def ensure_directory(path: str) -> None:
    """
    确保目录存在，不存在则创建

    Args:
        path: 目录路径
    """
    os.makedirs(path, exist_ok=True)


def generate_temp_filename(prefix: str = "voicenova_",
                          suffix: str = ".wav") -> str:
    """
    生成临时文件名

    Args:
        prefix: 文件名前缀
        suffix: 文件名后缀（含扩展名）

    Returns:
        临时文件路径
    """
    timestamp = str(int(time.time() * 1000))
    temp_dir = os.environ.get("TEMP", os.environ.get("TMP", "/tmp"))
    return os.path.join(temp_dir, f"{prefix}{timestamp}{suffix}")


def safe_remove(filepath: str) -> bool:
    """
    安全删除文件，忽略不存在的文件

    Args:
        filepath: 文件路径

    Returns:
        是否成功删除
    """
    try:
        if os.path.exists(filepath):
            os.remove(filepath)
            return True
    except OSError:
        pass
    return False


def split_text_by_length(text: str, max_length: int = 2000) -> list:
    """
    按长度分割文本为多个片段，优先在句子边界处分割

    Args:
        text: 输入文本
        max_length: 每个片段的最大长度

    Returns:
        文本片段列表
    """
    if len(text) <= max_length:
        return [text]

    segments = []
    remaining = text

    while remaining:
        if len(remaining) <= max_length:
            segments.append(remaining)
            break

        # 在 max_length 范围内寻找句子边界
        chunk = remaining[:max_length]
        split_pos = max(
            chunk.rfind('。'),
            chunk.rfind('！'),
            chunk.rfind('？'),
            chunk.rfind('. '),
            chunk.rfind('! '),
            chunk.rfind('? '),
            chunk.rfind('\n'),
            chunk.rfind('，'),
            chunk.rfind(', '),
        )

        if split_pos > max_length // 2:
            segments.append(remaining[:split_pos + 1])
            remaining = remaining[split_pos + 1:].strip()
        else:
            # 无法找到合适的分割点，强制分割
            segments.append(chunk)
            remaining = remaining[max_length:].strip()

    return segments
