"""
VoiceNova macOS 后端 - 使用系统 'say' 命令

macOS 内置的 'say' 命令提供了高质量的语音合成能力，
支持多种语言和语音角色。
"""

import os
import re
import subprocess
from typing import List, Optional

from voicenova.backends.base import TTSEngineBackend
from voicenova.models import Voice, AudioResult, AudioFormat, Gender
from voicenova.utils import check_command_exists


class MacOSSayBackend(TTSEngineBackend):
    """
    macOS 'say' 命令后端

    利用 macOS 系统自带的 'say' 命令进行语音合成。
    支持多种内置语音，可通过 -v 参数选择，-r 调整语速，-p 调整音调。

    注意:
        - 输出文件默认为 AIFF 格式
        - 可通过 afplay 或 sox 转换为 WAV
        - 语速范围: 50 ~ 400 words/min（默认约 175）
        - 音调范围: 0 ~ 100（默认 50）
    """

    # macOS 'say' 命令的默认参数范围
    DEFAULT_RATE = 175  # 默认语速 (words/min)
    MIN_RATE = 50
    MAX_RATE = 400
    DEFAULT_PITCH = 50  # 默认音调
    MIN_PITCH = 0
    MAX_PITCH = 100

    @property
    def name(self) -> str:
        return "macos_say"

    def is_available(self) -> bool:
        """检查 'say' 命令是否可用"""
        return check_command_exists("say")

    def synthesize(self, text: str, voice: Optional[str] = None,
                   speed: float = 1.0, pitch: float = 1.0,
                   output_file: Optional[str] = None) -> AudioResult:
        """
        使用 macOS 'say' 命令合成语音

        Args:
            text: 要合成的文本
            voice: 语音名称（如 'Alex', 'Samantha', 'Ting-Ting'）
            speed: 语速倍率（0.5 ~ 2.0）
            pitch: 音调倍率（0.5 ~ 2.0）
            output_file: 输出文件路径

        Returns:
            AudioResult 对象
        """
        if not self.is_available():
            raise RuntimeError(
                "macOS 'say' 命令不可用。请确认当前运行在 macOS 系统上。"
            )

        if not text or not text.strip():
            raise ValueError("文本不能为空")

        # 构建 'say' 命令参数
        cmd = ["say"]

        # 设置语音
        if voice:
            cmd.extend(["-v", voice])

        # 计算实际语速（将倍率转换为 say 命令的 words/min）
        rate = self._calculate_rate(speed)
        cmd.extend(["-r", str(rate)])

        # 计算实际音调
        pitch_value = self._calculate_pitch(pitch)
        cmd.extend(["-p", str(pitch_value)])

        # 设置输出文件
        if output_file:
            # say 命令默认输出 AIFF 格式
            actual_output = output_file
            if not actual_output.endswith(".aiff"):
                actual_output = output_file.rsplit(".", 1)[0] + ".aiff"
            cmd.extend(["-o", actual_output])

        # 添加文本
        cmd.append(text)

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120,  # 2 分钟超时
            )
        except subprocess.TimeoutExpired:
            raise RuntimeError("语音合成超时（超过 120 秒）")
        except FileNotFoundError:
            raise RuntimeError("未找到 'say' 命令")

        if result.returncode != 0:
            error_msg = result.stderr.strip() if result.stderr else "未知错误"
            raise RuntimeError(f"语音合成失败: {error_msg}")

        # 读取输出文件
        audio_data = b""
        actual_format = AudioFormat.AIFF
        if output_file:
            actual_path = output_file
            if not actual_path.endswith(".aiff"):
                actual_path = output_file.rsplit(".", 1)[0] + ".aiff"

            if os.path.exists(actual_path):
                with open(actual_path, "rb") as f:
                    audio_data = f.read()

                # 如果用户要求的是 WAV 格式，尝试转换
                if output_file.endswith(".wav") and audio_data:
                    audio_data = self._convert_aiff_to_wav(audio_data, output_file)
                    actual_format = AudioFormat.WAV

        return AudioResult(
            data=audio_data,
            format=actual_format,
            sample_rate=22050,
            channels=1,
            sample_width=2,
        )

    def list_voices(self) -> List[Voice]:
        """
        列出 macOS 'say' 命令支持的所有语音

        Returns:
            Voice 对象列表
        """
        if not self.is_available():
            return []

        try:
            result = subprocess.run(
                ["say", "-v", "?"],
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
            voice = self._parse_voice_line(line)
            if voice:
                voices.append(voice)

        return voices

    def speak(self, text: str, voice: Optional[str] = None,
              speed: float = 1.0, pitch: float = 1.0) -> None:
        """
        直接使用 'say' 命令播放语音（无需生成临时文件）

        Args:
            text: 要播放的文本
            voice: 语音名称
            speed: 语速倍率
            pitch: 音调倍率
        """
        if not self.is_available():
            raise RuntimeError("macOS 'say' 命令不可用")

        cmd = ["say"]
        if voice:
            cmd.extend(["-v", voice])
        rate = self._calculate_rate(speed)
        cmd.extend(["-r", str(rate)])
        pitch_value = self._calculate_pitch(pitch)
        cmd.extend(["-p", str(pitch_value)])
        cmd.append(text)

        try:
            subprocess.run(cmd, check=True, timeout=120)
        except subprocess.TimeoutExpired:
            raise RuntimeError("语音播放超时")

    def _calculate_rate(self, speed: float) -> int:
        """
        将语速倍率转换为 'say' 命令的 words/min 参数

        Args:
            speed: 语速倍率（0.5 ~ 2.0）

        Returns:
            words/min 值
        """
        rate = int(self.DEFAULT_RATE * speed)
        return max(self.MIN_RATE, min(self.MAX_RATE, rate))

    def _calculate_pitch(self, pitch: float) -> int:
        """
        将音调倍率转换为 'say' 命令的音调参数

        Args:
            pitch: 音调倍率（0.5 ~ 2.0）

        Returns:
            音调值（0 ~ 100）
        """
        pitch_value = int(self.DEFAULT_PITCH * pitch)
        return max(self.MIN_PITCH, min(self.MAX_PITCH, pitch_value))

    def _parse_voice_line(self, line: str) -> Optional[Voice]:
        """
        解析 'say -v ?' 输出的一行语音信息

        输出格式示例:
            "Alex                en_US    # Default"
            "Ting-Ting           zh_CN    # Mandarin (China)"

        Args:
            line: 语音信息行

        Returns:
            Voice 对象，解析失败返回 None
        """
        if not line.strip():
            return None

        # 使用正则匹配语音信息
        # 格式: Name  Language  # Description
        match = re.match(
            r'^\s*(\S+)\s+(\S+)\s*(?:#\s*(.*))?$',
            line.strip()
        )
        if not match:
            return None

        name = match.group(1)
        language = match.group(2)
        description = match.group(3) or ""

        # 尝试推断性别
        gender = self._infer_gender(name, description)

        return Voice(
            name=name,
            language=language,
            gender=gender,
            backend=self.name,
            description=description,
        )

    @staticmethod
    def _infer_gender(name: str, description: str) -> Gender:
        """
        从语音名称和描述中推断性别

        Args:
            name: 语音名称
            description: 语音描述

        Returns:
            推断的性别
        """
        name_lower = name.lower()
        desc_lower = description.lower()

        female_indicators = [
            "female", "woman", "girl", "samantha", "victoria",
            "karen", "moira", "tessa", "fiona", "ting-ting",
            "mei-jia", "sin-ji",
        ]
        male_indicators = [
            "male", "man", "boy", "alex", "daniel", "fred",
            "bruce", "ralph", "tom", "jun-jie",
        ]

        for indicator in female_indicators:
            if indicator in name_lower or indicator in desc_lower:
                return Gender.FEMALE

        for indicator in male_indicators:
            if indicator in name_lower or indicator in desc_lower:
                return Gender.MALE

        return Gender.UNKNOWN

    def _convert_aiff_to_wav(self, aiff_data: bytes,
                             output_path: str) -> bytes:
        """
        将 AIFF 音频数据转换为 WAV 格式

        使用 macOS 自带的 'afconvert' 命令进行转换。

        Args:
            aiff_data: AIFF 格式音频数据
            output_path: 输出 WAV 文件路径

        Returns:
            WAV 格式音频数据
        """
        # 先写入临时 AIFF 文件
        temp_aiff = output_path + ".temp.aiff"
        try:
            with open(temp_aiff, "wb") as f:
                f.write(aiff_data)

            # 使用 afconvert 转换
            result = subprocess.run(
                ["afconvert", "-f", "WAVE", "-d", "LEI16@22050",
                 temp_aiff, output_path],
                capture_output=True,
                timeout=30,
            )

            if result.returncode == 0 and os.path.exists(output_path):
                with open(output_path, "rb") as f:
                    return f.read()
        except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
            pass
        finally:
            try:
                os.remove(temp_aiff)
            except OSError:
                pass

        # 转换失败，返回原始数据
        return aiff_data
