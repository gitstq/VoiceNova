"""
VoiceNova TTS 后端抽象基类

定义所有 TTS 后端必须实现的接口规范。
"""

from abc import ABC, abstractmethod
from typing import List, Optional

from voicenova.models import Voice, AudioResult


class TTSEngineBackend(ABC):
    """
    TTS 引擎后端抽象基类

    所有平台特定的 TTS 后端都必须继承此类并实现其抽象方法。
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """
        后端名称标识

        Returns:
            后端名称字符串，如 'macos_say', 'linux_espeak', 'windows_sapi5'
        """
        ...

    @abstractmethod
    def is_available(self) -> bool:
        """
        检查后端是否可用

        检测当前平台是否安装了该后端所需的命令或库。

        Returns:
            后端是否可用
        """
        ...

    @abstractmethod
    def synthesize(self, text: str, voice: Optional[str] = None,
                   speed: float = 1.0, pitch: float = 1.0,
                   output_file: Optional[str] = None) -> AudioResult:
        """
        合成语音

        将文本转换为语音。如果指定了 output_file，则将结果保存到文件。

        Args:
            text: 要合成的文本
            voice: 语音名称（None 使用默认语音）
            speed: 语速倍率（0.5 ~ 2.0）
            pitch: 音调倍率（0.5 ~ 2.0）
            output_file: 输出文件路径（None 则不保存文件）

        Returns:
            AudioResult 对象，包含音频数据和元信息

        Raises:
            RuntimeError: 合成失败时抛出
            ValueError: 参数无效时抛出
        """
        ...

    @abstractmethod
    def list_voices(self) -> List[Voice]:
        """
        列出所有可用的语音

        Returns:
            Voice 对象列表
        """
        ...

    def speak(self, text: str, voice: Optional[str] = None,
              speed: float = 1.0, pitch: float = 1.0) -> None:
        """
        直接播放语音（不保存文件）

        默认实现通过 synthesize 生成临时文件后播放，子类可覆盖此方法
        以提供更高效的直接播放方式。

        Args:
            text: 要播放的文本
            voice: 语音名称
            speed: 语速倍率
            pitch: 音调倍率
        """
        import subprocess
        import tempfile
        import os

        # 生成临时音频文件
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            temp_path = f.name

        try:
            result = self.synthesize(
                text=text,
                voice=voice,
                speed=speed,
                pitch=pitch,
                output_file=temp_path,
            )
            if result.is_empty:
                raise RuntimeError("语音合成结果为空")

            # 根据平台播放音频文件
            platform = self._get_platform()
            if platform == "darwin":
                subprocess.run(["afplay", temp_path], check=True)
            elif platform.startswith("linux"):
                # 尝试常见的 Linux 音频播放器
                player = self._find_linux_player()
                if player:
                    subprocess.run([player, temp_path], check=True)
                else:
                    raise RuntimeError(
                        "未找到音频播放器，请安装 paplay、aplay 或 mpv"
                    )
            elif platform == "win32":
                # Windows 使用 PowerShell 播放
                ps_cmd = (
                    f"(New-Object Media.SoundPlayer '{temp_path}').PlaySync()"
                )
                subprocess.run(
                    ["powershell", "-Command", ps_cmd],
                    check=True,
                )
        finally:
            # 清理临时文件
            try:
                os.remove(temp_path)
            except OSError:
                pass

    def _get_platform(self) -> str:
        """获取当前平台标识"""
        import sys
        return sys.platform

    @staticmethod
    def _find_linux_player() -> Optional[str]:
        """查找 Linux 系统上可用的音频播放器"""
        import shutil
        for player in ["paplay", "aplay", "mpv", "mplayer", "vlc"]:
            if shutil.which(player):
                return player
        return None

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(name={self.name!r})>"
