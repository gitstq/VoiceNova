"""
VoiceNova 音频后处理模块

提供音频文件的读写、归一化、格式转换和拼接等功能。
所有操作使用 Python 标准库实现，零外部依赖。
"""

import struct
import wave
from typing import BinaryIO, List, Optional, Tuple

from voicenova.models import AudioResult, AudioFormat


class AudioProcessor:
    """
    音频后处理器

    使用 Python 标准库 wave 模块处理 WAV 格式音频文件。
    支持归一化、格式转换、拼接和时长获取等操作。
    """

    @staticmethod
    def read_wav(filepath: str) -> AudioResult:
        """
        读取 WAV 文件

        Args:
            filepath: WAV 文件路径

        Returns:
            AudioResult 对象

        Raises:
            FileNotFoundError: 文件不存在
            ValueError: 文件不是有效的 WAV 格式
        """
        with wave.open(filepath, 'rb') as wf:
            n_frames = wf.getnframes()
            sample_rate = wf.getframerate()
            channels = wf.getnchannels()
            sample_width = wf.getsampwidth()
            audio_data = wf.readframes(n_frames)
            duration = n_frames / sample_rate if sample_rate > 0 else 0.0

        return AudioResult(
            data=audio_data,
            format=AudioFormat.WAV,
            sample_rate=sample_rate,
            duration=duration,
            channels=channels,
            sample_width=sample_width,
        )

    @staticmethod
    def write_wav(result: AudioResult, filepath: str) -> None:
        """
        将 AudioResult 写入 WAV 文件

        Args:
            result: AudioResult 对象
            filepath: 输出文件路径
        """
        with wave.open(filepath, 'wb') as wf:
            wf.setnchannels(result.channels)
            wf.setsampwidth(result.sample_width)
            wf.setframerate(result.sample_rate)
            wf.writeframes(result.data)

    @staticmethod
    def normalize_volume(data: bytes, sample_width: int = 2,
                         target_peak: float = 0.9) -> bytes:
        """
        音量归一化

        将音频数据的峰值归一化到目标值。支持 8-bit 和 16-bit PCM 数据。

        Args:
            data: 原始 PCM 音频数据
            sample_width: 采样位宽（字节），支持 1 (8-bit) 或 2 (16-bit)
            target_peak: 目标峰值（0.0 ~ 1.0）

        Returns:
            归一化后的 PCM 音频数据
        """
        if not data:
            return data

        if sample_width == 1:
            return AudioProcessor._normalize_8bit(data, target_peak)
        elif sample_width == 2:
            return AudioProcessor._normalize_16bit(data, target_peak)
        else:
            # 不支持的位宽，返回原始数据
            return data

    @staticmethod
    def _normalize_8bit(data: bytes, target_peak: float) -> bytes:
        """归一化 8-bit 音频数据"""
        samples = list(data)

        if not samples:
            return data

        # 8-bit 音频是无符号的 (0-255)，中心值 128
        # 计算相对于中心的峰值
        max_deviation = max(
            max(abs(s - 128) for s in samples),
            1  # 避免除零
        )

        target_deviation = int(128 * target_peak)
        if max_deviation == 0:
            return data

        scale = target_deviation / max_deviation

        normalized = bytearray(len(samples))
        for i, s in enumerate(samples):
            centered = s - 128
            scaled = int(centered * scale)
            # 限制范围
            scaled = max(-128, min(127, scaled))
            normalized[i] = scaled + 128

        return bytes(normalized)

    @staticmethod
    def _normalize_16bit(data: bytes, target_peak: float) -> bytes:
        """归一化 16-bit 音频数据"""
        if len(data) < 2:
            return data

        # 解包为 16-bit 有符号整数（小端序）
        n_samples = len(data) // 2
        samples = struct.unpack(f'<{n_samples}h', data[:n_samples * 2])

        if not samples:
            return data

        # 找到绝对值最大的样本
        max_abs = max(abs(s) for s in samples)
        if max_abs == 0:
            return data

        # 计算缩放因子
        target_value = int(32767 * target_peak)
        scale = target_value / max_abs

        # 应用缩放
        normalized_samples = []
        for s in samples:
            scaled = int(s * scale)
            # 限制在 16-bit 有符号范围内
            scaled = max(-32768, min(32767, scaled))
            normalized_samples.append(scaled)

        return struct.pack(f'<{len(normalized_samples)}h',
                           *normalized_samples)

    @staticmethod
    def convert_format(data: bytes, source_rate: int, source_width: int,
                       source_channels: int, target_rate: int,
                       target_width: int,
                       target_channels: int) -> bytes:
        """
        音频格式转换

        支持采样率、位深和声道的转换。使用简单的线性插值进行重采样。

        Args:
            data: 原始 PCM 音频数据
            source_rate: 源采样率
            source_width: 源采样位宽（字节）
            source_channels: 源声道数
            target_rate: 目标采样率
            target_width: 目标采样位宽（字节）
            target_channels: 目标声道数

        Returns:
            转换后的 PCM 音频数据
        """
        if not data:
            return data

        # 第一步：重采样
        converted = data
        if source_rate != target_rate:
            converted = AudioProcessor._resample(
                converted, source_rate, target_rate,
                source_width, source_channels
            )

        # 第二步：位深转换
        if source_width != target_width:
            converted = AudioProcessor._convert_bit_depth(
                converted, source_width, target_width
            )

        # 第三步：声道转换
        if source_channels != target_channels:
            converted = AudioProcessor._convert_channels(
                converted, target_width, source_channels, target_channels
            )

        return converted

    @staticmethod
    def _resample(data: bytes, source_rate: int, target_rate: int,
                  sample_width: int, channels: int) -> bytes:
        """
        简单线性插值重采样

        Args:
            data: 原始 PCM 数据
            source_rate: 源采样率
            target_rate: 目标采样率
            sample_width: 采样位宽
            channels: 声道数

        Returns:
            重采样后的 PCM 数据
        """
        if source_rate == target_rate:
            return data

        bytes_per_sample = sample_width * channels
        n_source_samples = len(data) // bytes_per_sample

        if n_source_samples == 0:
            return data

        n_target_samples = int(n_source_samples * target_rate / source_rate)
        if n_target_samples == 0:
            return data

        result = bytearray()

        for i in range(n_target_samples):
            # 计算在源数据中的浮点位置
            src_pos = i * (n_source_samples - 1) / (n_target_samples - 1) \
                if n_target_samples > 1 else 0
            src_idx = int(src_pos)
            frac = src_pos - src_idx

            # 线性插值
            if src_idx + 1 < n_source_samples:
                for ch in range(channels):
                    for b in range(sample_width):
                        offset = src_idx * bytes_per_sample + ch * sample_width + b
                        next_offset = (src_idx + 1) * bytes_per_sample + ch * sample_width + b
                        val = data[offset] * (1 - frac) + data[next_offset] * frac
                        result.append(int(val))
            else:
                start = src_idx * bytes_per_sample
                end = start + bytes_per_sample
                result.extend(data[start:end])

        return bytes(result)

    @staticmethod
    def _convert_bit_depth(data: bytes, source_width: int,
                           target_width: int) -> bytes:
        """
        位深转换

        Args:
            data: 原始 PCM 数据
            source_width: 源位宽
            target_width: 目标位宽

        Returns:
            转换后的 PCM 数据
        """
        if source_width == target_width:
            return data

        if source_width == 1 and target_width == 2:
            # 8-bit -> 16-bit
            result = bytearray()
            for b in data:
                # 8-bit 无符号 (0-255) -> 16-bit 有符号
                sample_16 = (int(b) - 128) * 256
                result.extend(struct.pack('<h', sample_16))
            return bytes(result)

        elif source_width == 2 and target_width == 1:
            # 16-bit -> 8-bit
            n_samples = len(data) // 2
            samples = struct.unpack(f'<{n_samples}h', data)
            result = bytearray()
            for s in samples:
                # 16-bit 有符号 -> 8-bit 无符号
                sample_8 = max(0, min(255, (s // 256) + 128))
                result.append(sample_8)
            return bytes(result)

        return data

    @staticmethod
    def _convert_channels(data: bytes, sample_width: int,
                          source_channels: int,
                          target_channels: int) -> bytes:
        """
        声道数转换

        Args:
            data: 原始 PCM 数据
            sample_width: 采样位宽
            source_channels: 源声道数
            target_channels: 目标声道数

        Returns:
            转换后的 PCM 数据
        """
        if source_channels == target_channels:
            return data

        bytes_per_sample = sample_width
        bytes_per_frame = bytes_per_sample * source_channels
        n_frames = len(data) // bytes_per_frame

        if source_channels == 1 and target_channels == 2:
            # 单声道 -> 立体声（复制到两个声道）
            result = bytearray()
            for i in range(n_frames):
                sample = data[i * bytes_per_sample:(i + 1) * bytes_per_sample]
                result.extend(sample)  # 左声道
                result.extend(sample)  # 右声道
            return bytes(result)

        elif source_channels == 2 and target_channels == 1:
            # 立体声 -> 单声道（取平均值）
            result = bytearray()
            for i in range(n_frames):
                offset = i * bytes_per_frame
                left = data[offset:offset + bytes_per_sample]
                right = data[offset + bytes_per_sample:offset + 2 * bytes_per_sample]

                if sample_width == 2:
                    left_val = struct.unpack('<h', left)[0]
                    right_val = struct.unpack('<h', right)[0]
                    avg_val = (left_val + right_val) // 2
                    result.extend(struct.pack('<h', avg_val))
                elif sample_width == 1:
                    avg_val = (left[0] + right[0]) // 2
                    result.append(avg_val)
                else:
                    # 不支持的位宽，取左声道
                    result.extend(left)
            return bytes(result)

        return data

    @staticmethod
    def concat_audio(audio_results: List[AudioResult]) -> AudioResult:
        """
        拼接多个音频片段

        所有音频片段必须具有相同的采样率、位深和声道数。
        如果格式不同，将尝试转换到第一个片段的格式。

        Args:
            audio_results: AudioResult 对象列表

        Returns:
            拼接后的 AudioResult 对象

        Raises:
            ValueError: 当列表为空时
        """
        if not audio_results:
            raise ValueError("音频列表不能为空")

        if len(audio_results) == 1:
            return audio_results[0]

        # 使用第一个片段的格式作为目标格式
        target = audio_results[0]
        concatenated_data = bytearray(target.data)

        for result in audio_results[1:]:
            if result.is_empty:
                continue

            # 如果格式不同，进行转换
            if (result.sample_rate != target.sample_rate or
                    result.sample_width != target.sample_width or
                    result.channels != target.channels):
                converted = AudioProcessor.convert_format(
                    result.data,
                    result.sample_rate, result.sample_width, result.channels,
                    target.sample_rate, target.sample_width, target.channels,
                )
                concatenated_data.extend(converted)
            else:
                concatenated_data.extend(result.data)

        total_duration = sum(r.duration for r in audio_results)

        return AudioResult(
            data=bytes(concatenated_data),
            format=target.format,
            sample_rate=target.sample_rate,
            duration=total_duration,
            channels=target.channels,
            sample_width=target.sample_width,
        )

    @staticmethod
    def get_duration(data: bytes, sample_rate: int, channels: int,
                     sample_width: int) -> float:
        """
        计算音频时长

        Args:
            data: PCM 音频数据
            sample_rate: 采样率
            channels: 声道数
            sample_width: 采样位宽（字节）

        Returns:
            音频时长（秒）
        """
        if not data or sample_rate <= 0:
            return 0.0

        bytes_per_sample = sample_width * channels
        if bytes_per_sample <= 0:
            return 0.0

        n_samples = len(data) / bytes_per_sample
        return n_samples / sample_rate

    @staticmethod
    def get_wav_info(filepath: str) -> dict:
        """
        获取 WAV 文件的基本信息

        Args:
            filepath: WAV 文件路径

        Returns:
            包含音频信息的字典
        """
        with wave.open(filepath, 'rb') as wf:
            return {
                "channels": wf.getnchannels(),
                "sample_width": wf.getsampwidth(),
                "framerate": wf.getframerate(),
                "n_frames": wf.getnframes(),
                "duration": wf.getnframes() / wf.getframerate()
                if wf.getframerate() > 0 else 0.0,
            }

    @staticmethod
    def create_silence(duration: float, sample_rate: int = 22050,
                       channels: int = 1,
                       sample_width: int = 2) -> AudioResult:
        """
        创建静音音频

        Args:
            duration: 静音时长（秒）
            sample_rate: 采样率
            channels: 声道数
            sample_width: 采样位宽

        Returns:
            包含静音数据的 AudioResult
        """
        n_samples = int(duration * sample_rate)
        n_bytes = n_samples * channels * sample_width
        silence_data = b'\x00' * n_bytes

        return AudioResult(
            data=silence_data,
            format=AudioFormat.WAV,
            sample_rate=sample_rate,
            duration=duration,
            channels=channels,
            sample_width=sample_width,
        )
