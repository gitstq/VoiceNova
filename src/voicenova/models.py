"""
VoiceNova 数据模型定义

定义了 TTS 引擎中使用的核心数据结构，包括语音信息、配置和音频结果。
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class AudioFormat(Enum):
    """支持的音频格式"""
    WAV = "wav"
    AIFF = "aiff"
    RAW = "raw"


class Gender(Enum):
    """语音性别"""
    MALE = "male"
    FEMALE = "female"
    NEUTRAL = "neutral"
    UNKNOWN = "unknown"


@dataclass
class Voice:
    """
    语音信息模型

    Attributes:
        name: 语音标识名称（如 'Alex', 'zh', 'Microsoft David'）
        language: 语言代码（如 'en_US', 'zh_CN'）
        gender: 语音性别
        backend: 提供该语音的后端名称
        description: 语音描述信息
    """
    name: str
    language: str = "unknown"
    gender: Gender = Gender.UNKNOWN
    backend: str = "unknown"
    description: str = ""

    def __str__(self) -> str:
        """返回语音的可读字符串表示"""
        parts = [self.name]
        if self.language != "unknown":
            parts.append(f"({self.language})")
        if self.gender != Gender.UNKNOWN:
            parts.append(f"[{self.gender.value}]")
        return " ".join(parts)

    def __repr__(self) -> str:
        return (
            f"Voice(name={self.name!r}, language={self.language!r}, "
            f"gender={self.gender}, backend={self.backend!r})"
        )

    def matches(self, language: Optional[str] = None,
                gender: Optional[Gender] = None) -> bool:
        """
        检查语音是否匹配给定的筛选条件

        Args:
            language: 目标语言代码（支持前缀匹配，如 'zh' 匹配 'zh_CN'）
            gender: 目标性别

        Returns:
            是否匹配所有非 None 的筛选条件
        """
        if language is not None:
            if not (self.language == language or
                    self.language.startswith(language + "_") or
                    self.language.startswith(language.lower() + "_")):
                return False
        if gender is not None and self.gender != gender:
            return False
        return True


@dataclass
class TTSConfig:
    """
    TTS 配置模型

    Attributes:
        voice: 语音名称（为 None 时使用系统默认语音）
        speed: 语速倍率（0.5 ~ 2.0，默认 1.0）
        pitch: 音调倍率（0.5 ~ 2.0，默认 1.0）
        volume: 音量倍率（0.0 ~ 1.0，默认 1.0）
        output_format: 输出音频格式
        sample_rate: 输出采样率（Hz）
    """
    voice: Optional[str] = None
    speed: float = 1.0
    pitch: float = 1.0
    volume: float = 1.0
    output_format: AudioFormat = AudioFormat.WAV
    sample_rate: int = 22050

    def __post_init__(self):
        """初始化后验证参数范围"""
        self.speed = max(0.1, min(3.0, self.speed))
        self.pitch = max(0.1, min(2.0, self.pitch))
        self.volume = max(0.0, min(1.0, self.volume))

    def __repr__(self) -> str:
        return (
            f"TTSConfig(voice={self.voice!r}, speed={self.speed}, "
            f"pitch={self.pitch}, volume={self.volume}, "
            f"output_format={self.output_format}, sample_rate={self.sample_rate})"
        )


@dataclass
class AudioResult:
    """
    音频结果模型

    Attributes:
        data: 原始音频数据（bytes）
        format: 音频格式
        sample_rate: 采样率（Hz）
        duration: 音频时长（秒）
        channels: 声道数
        sample_width: 采样位宽（字节）
    """
    data: bytes
    format: AudioFormat = AudioFormat.WAV
    sample_rate: int = 22050
    duration: float = 0.0
    channels: int = 1
    sample_width: int = 2

    def __repr__(self) -> str:
        return (
            f"AudioResult(format={self.format}, "
            f"sample_rate={self.sample_rate}, duration={self.duration:.2f}s, "
            f"channels={self.channels}, size={len(self.data)} bytes)"
        )

    @property
    def size(self) -> int:
        """返回音频数据大小（字节）"""
        return len(self.data)

    @property
    def is_empty(self) -> bool:
        """检查音频数据是否为空"""
        return len(self.data) == 0
