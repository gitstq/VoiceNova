"""
VoiceNova Linux 后端 - 使用 'espeak' 命令

espeak 是一个开源的语音合成引擎，在大多数 Linux 发行版中可通过
包管理器直接安装（如 apt install espeak）。
"""

import os
import re
import subprocess
from typing import List, Optional

from voicenova.backends.base import TTSEngineBackend
from voicenova.models import Voice, AudioResult, AudioFormat, Gender
from voicenova.utils import check_command_exists


class LinuxEspeakBackend(TTSEngineBackend):
    """
    Linux 'espeak' 命令后端

    利用 espeak 语音合成引擎进行语音合成。
    espeak 支持多种语言，轻量高效，适合嵌入式和服务器环境。

    注意:
        - 语速范围: 80 ~ 450 words/min（默认 175）
        - 音调范围: 0 ~ 99（默认 50）
        - 振幅范围: 0 ~ 200（默认 100）
        - 输出 WAV 格式: 22050Hz, 16-bit, 单声道
    """

    # espeak 命令的默认参数范围
    DEFAULT_SPEED = 175
    MIN_SPEED = 80
    MAX_SPEED = 450
    DEFAULT_PITCH = 50
    MIN_PITCH = 0
    MAX_PITCH = 99
    DEFAULT_AMPLITUDE = 100

    @property
    def name(self) -> str:
        return "linux_espeak"

    def is_available(self) -> bool:
        """检查 'espeak' 命令是否可用"""
        return check_command_exists("espeak")

    def synthesize(self, text: str, voice: Optional[str] = None,
                   speed: float = 1.0, pitch: float = 1.0,
                   output_file: Optional[str] = None) -> AudioResult:
        """
        使用 espeak 合成语音

        Args:
            text: 要合成的文本
            voice: 语音/语言名称（如 'zh', 'en', 'en-us', 'cmu_us_slt'）
            speed: 语速倍率（0.5 ~ 2.0）
            pitch: 音调倍率（0.5 ~ 2.0）
            output_file: 输出 WAV 文件路径

        Returns:
            AudioResult 对象
        """
        if not self.is_available():
            raise RuntimeError(
                "'espeak' 命令不可用。请安装 espeak: "
                "sudo apt install espeak (Debian/Ubuntu) 或 "
                "sudo yum install espeak (RHEL/CentOS)"
            )

        if not text or not text.strip():
            raise ValueError("文本不能为空")

        # 构建 espeak 命令参数
        cmd = ["espeak"]

        # 设置语音/语言
        if voice:
            cmd.extend(["-v", voice])

        # 设置语速
        speed_value = self._calculate_speed(speed)
        cmd.extend(["-s", str(speed_value)])

        # 设置音调
        pitch_value = self._calculate_pitch(pitch)
        cmd.extend(["-p", str(pitch_value)])

        # 设置输出文件
        if output_file:
            cmd.extend(["-w", output_file])

        # 添加文本
        cmd.append(text)

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120,
            )
        except subprocess.TimeoutExpired:
            raise RuntimeError("语音合成超时（超过 120 秒）")
        except FileNotFoundError:
            raise RuntimeError("未找到 'espeak' 命令")

        if result.returncode != 0:
            error_msg = result.stderr.strip() if result.stderr else "未知错误"
            raise RuntimeError(f"语音合成失败: {error_msg}")

        # 读取输出文件
        audio_data = b""
        if output_file and os.path.exists(output_file):
            with open(output_file, "rb") as f:
                audio_data = f.read()

        return AudioResult(
            data=audio_data,
            format=AudioFormat.WAV,
            sample_rate=22050,
            channels=1,
            sample_width=2,
        )

    def list_voices(self) -> List[Voice]:
        """
        列出 espeak 支持的所有语音

        Returns:
            Voice 对象列表
        """
        if not self.is_available():
            return []

        try:
            result = subprocess.run(
                ["espeak", "--voices"],
                capture_output=True,
                text=True,
                timeout=30,
            )
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return []

        if result.returncode != 0:
            return []

        voices = []
        for line in result.stdout.strip().split("\n"):
            # 跳过标题行
            if line.startswith("Pty") or line.startswith("Language"):
                continue
            voice = self._parse_voice_line(line)
            if voice:
                voices.append(voice)

        return voices

    def speak(self, text: str, voice: Optional[str] = None,
              speed: float = 1.0, pitch: float = 1.0) -> None:
        """
        直接使用 espeak 播放语音

        Args:
            text: 要播放的文本
            voice: 语音名称
            speed: 语速倍率
            pitch: 音调倍率
        """
        if not self.is_available():
            raise RuntimeError("'espeak' 命令不可用")

        cmd = ["espeak"]
        if voice:
            cmd.extend(["-v", voice])
        speed_value = self._calculate_speed(speed)
        cmd.extend(["-s", str(speed_value)])
        pitch_value = self._calculate_pitch(pitch)
        cmd.extend(["-p", str(pitch_value)])
        cmd.append(text)

        try:
            subprocess.run(cmd, check=True, timeout=120)
        except subprocess.TimeoutExpired:
            raise RuntimeError("语音播放超时")

    def _calculate_speed(self, speed: float) -> int:
        """
        将语速倍率转换为 espeak 的语速参数

        Args:
            speed: 语速倍率（0.5 ~ 2.0）

        Returns:
            espeak 语速值（80 ~ 450）
        """
        value = int(self.DEFAULT_SPEED * speed)
        return max(self.MIN_SPEED, min(self.MAX_SPEED, value))

    def _calculate_pitch(self, pitch: float) -> int:
        """
        将音调倍率转换为 espeak 的音调参数

        Args:
            pitch: 音调倍率（0.5 ~ 2.0）

        Returns:
            espeak 音调值（0 ~ 99）
        """
        value = int(self.DEFAULT_PITCH * pitch)
        return max(self.MIN_PITCH, min(self.MAX_PITCH, value))

    def _parse_voice_line(self, line: str) -> Optional[Voice]:
        """
        解析 'espeak --voices' 输出的一行语音信息

        输出格式示例:
            " 5  zh-CN    zh    Chinese (Mandarin)       male"
            " 3  en       en    English (default)        male"
            " 3  en-US    en-us English (America)        male"

        Args:
            line: 语音信息行

        Returns:
            Voice 对象，解析失败返回 None
        """
        if not line.strip():
            return None

        # 使用正则匹配 espeak --voices 输出
        # 格式: Age Gender VoiceName  Language  Description
        match = re.match(
            r'^\s*\d+\s+(\S+)\s+(\S+)\s+(.+?)(?:\s+(male|female))?\s*$',
            line.strip()
        )
        if not match:
            return None

        language = match.group(1)
        voice_name = match.group(2)
        description = match.group(3).strip()
        gender_str = match.group(4)

        gender = Gender.UNKNOWN
        if gender_str:
            gender = Gender.MALE if gender_str == "male" else Gender.FEMALE

        return Voice(
            name=voice_name,
            language=language,
            gender=gender,
            backend=self.name,
            description=description,
        )
