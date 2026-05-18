"""
VoiceNova Windows 后端 - 使用 PowerShell + SAPI5 COM

Windows 系统内置了 SAPI5（Speech API 5.1+）语音合成引擎，
可通过 PowerShell 调用 COM 接口进行语音合成。
"""

import os
import re
import subprocess
from typing import List, Optional

from voicenova.backends.base import TTSEngineBackend
from voicenova.models import Voice, AudioResult, AudioFormat, Gender
from voicenova.utils import check_command_exists


class WindowsSAPI5Backend(TTSEngineBackend):
    """
    Windows SAPI5 后端

    通过 PowerShell 调用 Windows SAPI5 COM 接口进行语音合成。
    支持所有已安装的 SAPI5 兼容语音引擎。

    注意:
        - 语速范围: -10 ~ 10（默认 0）
        - 音调范围: -10 ~ 10（默认 0）
        - 输出为 WAV 格式
        - 需要 PowerShell 5.0+
    """

    # SAPI5 参数范围
    DEFAULT_RATE = 0
    MIN_RATE = -10
    MAX_RATE = 10
    DEFAULT_PITCH = 0
    MIN_PITCH = -10
    MAX_PITCH = 10

    @property
    def name(self) -> str:
        return "windows_sapi5"

    def is_available(self) -> bool:
        """检查 Windows SAPI5 是否可用"""
        if not check_command_exists("powershell"):
            return False
        try:
            result = subprocess.run(
                ["powershell", "-Command",
                 "try { $null = New-Object -ComObject SAPI.SpVoice; "
                 "Write-Output 'OK' } catch { Write-Output 'FAIL' }"],
                capture_output=True,
                text=True,
                timeout=15,
            )
            return result.stdout.strip() == "OK"
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False

    def synthesize(self, text: str, voice: Optional[str] = None,
                   speed: float = 1.0, pitch: float = 1.0,
                   output_file: Optional[str] = None) -> AudioResult:
        """
        使用 SAPI5 合成语音

        Args:
            text: 要合成的文本
            voice: 语音名称（如 'Microsoft David Desktop'）
            speed: 语速倍率（0.5 ~ 2.0）
            pitch: 音调倍率（0.5 ~ 2.0）
            output_file: 输出 WAV 文件路径

        Returns:
            AudioResult 对象
        """
        if not self.is_available():
            raise RuntimeError(
                "Windows SAPI5 不可用。请确认当前运行在 Windows 系统上，"
                "且已安装 PowerShell。"
            )

        if not text or not text.strip():
            raise ValueError("文本不能为空")

        if output_file:
            # 使用 PowerShell 脚本将语音保存为 WAV 文件
            return self._synthesize_to_file(
                text, voice, speed, pitch, output_file
            )
        else:
            # 仅合成到内存（通过临时文件）
            return self._synthesize_to_memory(text, voice, speed, pitch)

    def list_voices(self) -> List[Voice]:
        """
        列出系统上所有已安装的 SAPI5 语音

        Returns:
            Voice 对象列表
        """
        if not self.is_available():
            return []

        ps_script = (
            "$voices = (New-Object -ComObject SAPI.SpVoice).GetVoices(); "
            "for ($i = 0; $i -lt $voices.Count; $i++) { "
            "  $v = $voices.Item($i); "
            "  Write-Output \"$($v.GetDescription())|$($v.Id)\"; "
            "}"
        )

        try:
            result = subprocess.run(
                ["powershell", "-Command", ps_script],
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
        使用 SAPI5 直接播放语音

        Args:
            text: 要播放的文本
            voice: 语音名称
            speed: 语速倍率
            pitch: 音调倍率
        """
        if not self.is_available():
            raise RuntimeError("Windows SAPI5 不可用")

        rate = self._calculate_rate(speed)
        pitch_value = self._calculate_pitch(pitch)

        # 转义文本中的特殊字符
        escaped_text = text.replace("'", "''")

        voice_part = ""
        if voice:
            escaped_voice = voice.replace("'", "''")
            voice_part = (
                f"$voice = $synth.GetVoices() | "
                f"Where-Object {{ $_.GetDescription() -like '*{escaped_voice}*' }}; "
                f"if ($voice) {{ $synth.Voice = $voice.Item(0) }}; "
            )

        ps_script = (
            f"$synth = New-Object -ComObject SAPI.SpVoice; "
            f"{voice_part}"
            f"$synth.Rate = {rate}; "
            f"$synth.Speak('{escaped_text}', 1) | Out-Null; "
            f"$synth.WaitUntilDone(30000)"
        )

        try:
            result = subprocess.run(
                ["powershell", "-Command", ps_script],
                capture_output=True,
                text=True,
                timeout=120,
            )
        except subprocess.TimeoutExpired:
            raise RuntimeError("语音播放超时")

        if result.returncode != 0:
            error_msg = result.stderr.strip() if result.stderr else "未知错误"
            raise RuntimeError(f"语音播放失败: {error_msg}")

    def _synthesize_to_file(self, text: str, voice: Optional[str],
                            speed: float, pitch: float,
                            output_file: str) -> AudioResult:
        """
        使用 SAPI5 将语音保存为 WAV 文件

        通过 SpFileStream 接口将语音输出到 WAV 文件。

        Args:
            text: 要合成的文本
            voice: 语音名称
            speed: 语速倍率
            pitch: 音调倍率
            output_file: 输出文件路径

        Returns:
            AudioResult 对象
        """
        rate = self._calculate_rate(speed)
        pitch_value = self._calculate_pitch(pitch)

        # 转义路径和文本
        abs_path = os.path.abspath(output_file).replace("\\", "/")
        escaped_text = text.replace("'", "''").replace('"', '\\"')

        voice_part = ""
        if voice:
            escaped_voice = voice.replace("'", "''")
            voice_part = (
                f"$voice = $synth.GetVoices() | "
                f"Where-Object {{ $_.GetDescription() -like '*{escaped_voice}*' }}; "
                f"if ($voice) {{ $synth.Voice = $voice.Item(0) }}; "
            )

        ps_script = (
            f"$synth = New-Object -ComObject SAPI.SpVoice; "
            f"{voice_part}"
            f"$synth.Rate = {rate}; "
            f"$stream = New-Object -ComObject SAPI.SpFileStream; "
            f"$stream.Open('{abs_path}', 3, $false); "
            f"$synth.AudioOutputStream = $stream; "
            f"$synth.Speak('{escaped_text}', 1) | Out-Null; "
            f"$synth.WaitUntilDone(30000); "
            f"$stream.Close(); "
            f"Write-Output 'DONE'"
        )

        try:
            result = subprocess.run(
                ["powershell", "-Command", ps_script],
                capture_output=True,
                text=True,
                timeout=120,
            )
        except subprocess.TimeoutExpired:
            raise RuntimeError("语音合成超时")

        if result.returncode != 0 or "DONE" not in result.stdout:
            error_msg = result.stderr.strip() if result.stderr else "未知错误"
            raise RuntimeError(f"语音合成失败: {error_msg}")

        # 读取生成的 WAV 文件
        audio_data = b""
        if os.path.exists(output_file):
            with open(output_file, "rb") as f:
                audio_data = f.read()

        return AudioResult(
            data=audio_data,
            format=AudioFormat.WAV,
            sample_rate=22050,
            channels=1,
            sample_width=2,
        )

    def _synthesize_to_memory(self, text: str, voice: Optional[str],
                              speed: float, pitch: float) -> AudioResult:
        """
        使用 SAPI5 合成语音到内存（通过临时文件）

        Args:
            text: 要合成的文本
            voice: 语音名称
            speed: 语速倍率
            pitch: 音调倍率

        Returns:
            AudioResult 对象
        """
        import tempfile

        with tempfile.NamedTemporaryFile(
            suffix=".wav", delete=False
        ) as f:
            temp_path = f.name

        try:
            result = self._synthesize_to_file(
                text, voice, speed, pitch, temp_path
            )
            return result
        finally:
            # 清理临时文件（数据已在 AudioResult.data 中）
            try:
                os.remove(temp_path)
            except OSError:
                pass

    def _calculate_rate(self, speed: float) -> int:
        """
        将语速倍率转换为 SAPI5 的 Rate 参数

        Args:
            speed: 语速倍率（0.5 ~ 2.0）

        Returns:
            SAPI5 Rate 值（-10 ~ 10）
        """
        # 线性映射: 1.0 -> 0, 0.5 -> -10, 2.0 -> 10
        rate = int((speed - 1.0) * 10)
        return max(self.MIN_RATE, min(self.MAX_RATE, rate))

    def _calculate_pitch(self, pitch: float) -> int:
        """
        将音调倍率转换为 SAPI5 的音调参数

        注意: SAPI5 标准接口不直接支持音调调节，
        此处返回 0，音调调节需要通过 SSML 实现。

        Args:
            pitch: 音调倍率

        Returns:
            SAPI5 音调值（固定为 0）
        """
        # SAPI5 不直接支持 pitch 参数，通过 SSML 可实现
        return 0

    def _parse_voice_line(self, line: str) -> Optional[Voice]:
        """
        解析 PowerShell 输出的语音信息行

        格式: Description|Id

        Args:
            line: 语音信息行

        Returns:
            Voice 对象，解析失败返回 None
        """
        if not line.strip() or "|" not in line:
            return None

        parts = line.strip().split("|", 1)
        if len(parts) != 2:
            return None

        description = parts[0].strip()
        voice_id = parts[1].strip()

        # 从 ID 中提取语言信息
        language = self._extract_language(voice_id)

        # 从描述中推断性别
        gender = self._infer_gender(description)

        return Voice(
            name=description,
            language=language,
            gender=gender,
            backend=self.name,
            description=description,
        )

    @staticmethod
    def _extract_language(voice_id: str) -> str:
        """
        从 SAPI5 语音 ID 中提取语言代码

        Args:
            voice_id: 语音标识符

        Returns:
            语言代码
        """
        # SAPI5 语音 ID 通常包含语言信息，如:
        # HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech\Voices\Tokens\TTS_MS_ZH-CN_XIAOXIANG_11.0
        match = re.search(r'([A-Za-z]{2}(?:-[A-Za-z]{2})?)', voice_id)
        if match:
            return match.group(1).replace("-", "_")
        return "unknown"

    @staticmethod
    def _infer_gender(description: str) -> Gender:
        """
        从语音描述中推断性别

        Args:
            description: 语音描述

        Returns:
            推断的性别
        """
        desc_lower = description.lower()

        female_keywords = ["female", "woman", "zira", "hazel", "susan",
                          "heera", "irina", "linda"]
        male_keywords = ["male", "man", "david", "mark", "james",
                        "george", "richard"]

        for keyword in female_keywords:
            if keyword in desc_lower:
                return Gender.FEMALE

        for keyword in male_keywords:
            if keyword in desc_lower:
                return Gender.MALE

        return Gender.UNKNOWN
