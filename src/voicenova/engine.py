"""
VoiceNova 核心 TTS 引擎

VoiceNova 是一个跨平台的文本转语音引擎，自动检测当前操作系统并
选择最佳的后端实现。提供统一的 API 接口，支持流式输出、回调和
线程安全的批量处理。
"""

import logging
import os
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Callable, Dict, List, Optional, Tuple

from voicenova.audio import AudioProcessor
from voicenova.backends.base import TTSEngineBackend
from voicenova.backends.macos import MacOSSayBackend
from voicenova.backends.linux import LinuxEspeakBackend
from voicenova.backends.windows import WindowsSAPI5Backend
from voicenova.models import AudioResult, TTSConfig, Voice
from voicenova.ssml import SSMLParser, SSMLSegment
from voicenova.utils import (
    detect_platform,
    ensure_directory,
    format_duration,
    generate_temp_filename,
    safe_remove,
    split_text_by_length,
    validate_text,
)

logger = logging.getLogger(__name__)


class VoiceNova:
    """
    VoiceNova TTS 引擎主类

    自动检测平台并选择最佳后端，提供统一的语音合成接口。

    基本用法:
        >>> engine = VoiceNova()
        >>> engine.speak("你好，世界！")
        >>> result = engine.synthesize("Hello", output_file="hello.wav")

    高级用法:
        >>> engine = VoiceNova(voice="Alex", speed=1.2)
        >>> engine.speak("This is a test.")
        >>> for voice in engine.list_voices():
        ...     print(voice)
    """

    def __init__(self, voice: Optional[str] = None,
                 speed: float = 1.0, pitch: float = 1.0,
                 volume: float = 1.0, backend: Optional[str] = None):
        """
        初始化 VoiceNova 引擎

        Args:
            voice: 默认语音名称（None 使用系统默认）
            speed: 默认语速倍率（0.5 ~ 2.0）
            pitch: 默认音调倍率（0.5 ~ 2.0）
            volume: 默认音量（0.0 ~ 1.0）
            backend: 指定后端名称（None 自动检测）
        """
        self._config = TTSConfig(
            voice=voice,
            speed=speed,
            pitch=pitch,
            volume=volume,
        )
        self._backend: Optional[TTSEngineBackend] = None
        self._ssml_parser = SSMLParser()
        self._lock = threading.Lock()

        # 初始化后端
        if backend:
            self._backend = self._create_named_backend(backend)
        else:
            self._backend = self._auto_detect_backend()

        if self._backend is None:
            logger.warning("未找到可用的 TTS 后端")

    @property
    def config(self) -> TTSConfig:
        """获取当前配置"""
        return self._config

    @property
    def backend(self) -> Optional[TTSEngineBackend]:
        """获取当前后端"""
        return self._backend

    @property
    def backend_name(self) -> Optional[str]:
        """获取当前后端名称"""
        return self._backend.name if self._backend else None

    @property
    def is_available(self) -> bool:
        """检查引擎是否可用"""
        return self._backend is not None and self._backend.is_available()

    def speak(self, text: str, voice: Optional[str] = None,
              speed: Optional[float] = None, pitch: Optional[float] = None,
              output_file: Optional[str] = None) -> AudioResult:
        """
        合成并播放/保存语音

        这是 VoiceNova 的主要接口方法。如果指定了 output_file，则将
        语音保存到文件；否则直接播放。

        Args:
            text: 要合成的文本（支持 SSML）
            voice: 语音名称（覆盖默认值）
            speed: 语速倍率（覆盖默认值）
            pitch: 音调倍率（覆盖默认值）
            output_file: 输出文件路径（None 则直接播放）

        Returns:
            AudioResult 对象

        Raises:
            RuntimeError: 引擎不可用或合成失败时
            ValueError: 文本为空或参数无效时
        """
        self._check_available()

        # 使用实例默认值填充未指定的参数
        actual_voice = voice or self._config.voice
        actual_speed = speed if speed is not None else self._config.speed
        actual_pitch = pitch if pitch is not None else self._config.pitch

        # 检测是否为 SSML 输入
        is_ssml = self._is_ssml(text)

        if is_ssml:
            return self._speak_ssml(
                text, voice=actual_voice, speed=actual_speed,
                pitch=actual_pitch, output_file=output_file,
            )
        else:
            # 验证和清理文本
            cleaned_text = validate_text(text)

            # 如果文本过长，进行分段处理
            segments = split_text_by_length(cleaned_text)
            if len(segments) == 1:
                return self._backend.synthesize(
                    text=segments[0],
                    voice=actual_voice,
                    speed=actual_speed,
                    pitch=actual_pitch,
                    output_file=output_file,
                )
            else:
                return self._synthesize_segments(
                    segments, actual_voice, actual_speed,
                    actual_pitch, output_file,
                )

    def synthesize(self, text: str, voice: Optional[str] = None,
                   speed: Optional[float] = None,
                   pitch: Optional[float] = None,
                   output_file: Optional[str] = None) -> AudioResult:
        """
        合成语音（不自动播放）

        与 speak() 相同，但语义更明确地表示只合成不播放。

        Args:
            text: 要合成的文本
            voice: 语音名称
            speed: 语速倍率
            pitch: 音调倍率
            output_file: 输出文件路径

        Returns:
            AudioResult 对象
        """
        return self.speak(text, voice=voice, speed=speed,
                          pitch=pitch, output_file=output_file)

    def list_voices(self, language: Optional[str] = None) -> List[Voice]:
        """
        列出所有可用的语音

        Args:
            language: 按语言筛选（如 'zh', 'en'）

        Returns:
            Voice 对象列表
        """
        self._check_available()

        voices = self._backend.list_voices()

        if language:
            voices = [v for v in voices if v.matches(language=language)]

        return voices

    def batch_synthesize(
        self,
        texts: List[str],
        output_dir: str,
        voice: Optional[str] = None,
        speed: Optional[float] = None,
        pitch: Optional[float] = None,
        max_workers: int = 3,
        callback: Optional[Callable[[int, int, str, Optional[str]], None]] = None,
    ) -> List[Tuple[str, Optional[str]]]:
        """
        批量合成语音

        线程安全地批量将文本列表转换为音频文件。

        Args:
            texts: 文本列表
            output_dir: 输出目录
            voice: 语音名称
            speed: 语速倍率
            pitch: 音调倍率
            max_workers: 最大并发线程数
            callback: 进度回调函数 callback(index, total, text, output_path)

        Returns:
            (文本, 输出文件路径) 元组列表
        """
        self._check_available()
        ensure_directory(output_dir)

        actual_voice = voice or self._config.voice
        actual_speed = speed if speed is not None else self._config.speed
        actual_pitch = pitch if pitch is not None else self._config.pitch

        results: List[Tuple[str, Optional[str]]] = []
        total = len(texts)

        def process_item(index: int, text: str) -> Tuple[str, Optional[str]]:
            """处理单个文本项"""
            try:
                output_path = os.path.join(
                    output_dir, f"output_{index + 1:04d}.wav"
                )
                self._backend.synthesize(
                    text=text,
                    voice=actual_voice,
                    speed=actual_speed,
                    pitch=actual_pitch,
                    output_file=output_path,
                )
                if callback:
                    callback(index, total, text, output_path)
                return (text, output_path)
            except Exception as e:
                logger.error(f"批量合成第 {index + 1} 项失败: {e}")
                if callback:
                    callback(index, total, text, None)
                return (text, None)

        # 使用线程池进行批量处理
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {
                executor.submit(process_item, i, text): i
                for i, text in enumerate(texts)
            }

            for future in as_completed(futures):
                result = future.result()
                results.append(result)

        # 按原始顺序排序
        results.sort(key=lambda x: texts.index(x[0]) if x[0] in texts else 0)
        return results

    def get_info(self) -> Dict[str, str]:
        """
        获取引擎和系统信息

        Returns:
            包含系统信息的字典
        """
        info = {
            "engine": "VoiceNova",
            "version": "1.0.0",
            "platform": detect_platform(),
            "backend": self.backend_name or "none",
            "available": str(self.is_available),
        }

        if self._backend and self._backend.is_available():
            voices = self._backend.list_voices()
            info["voice_count"] = str(len(voices))

        return info

    def _check_available(self) -> None:
        """检查引擎是否可用，不可用则抛出异常"""
        if not self.is_available:
            platform = detect_platform()
            raise RuntimeError(
                f"VoiceNova 在当前平台 ({platform}) 上不可用。"
                f"请安装对应的 TTS 后端:\n"
                f"  - macOS: 系统自带 'say' 命令\n"
                f"  - Linux: sudo apt install espeak\n"
                f"  - Windows: 系统自带 SAPI5"
            )

    def _is_ssml(self, text: str) -> bool:
        """
        检测文本是否为 SSML 格式

        Args:
            text: 输入文本

        Returns:
            是否为 SSML
        """
        text = text.strip()
        return text.startswith("<speak") or text.startswith("<?xml")

    def _speak_ssml(self, ssml_text: str, voice: Optional[str],
                    speed: float, pitch: float,
                    output_file: Optional[str]) -> AudioResult:
        """
        处理 SSML 输入

        Args:
            ssml_text: SSML 文本
            voice: 语音名称
            speed: 基础语速
            pitch: 基础音调
            output_file: 输出文件路径

        Returns:
            AudioResult 对象
        """
        segments = self._ssml_parser.parse(ssml_text)

        if not segments:
            raise ValueError("SSML 解析结果为空")

        if len(segments) == 1:
            seg = segments[0]
            if not seg.text:
                return AudioResult(data=b"")

            return self._backend.synthesize(
                text=seg.text,
                voice=seg.voice or voice,
                speed=speed * seg.speed,
                pitch=pitch * seg.pitch,
                output_file=output_file,
            )

        # 多个片段，分别合成后拼接
        audio_results = []
        for seg in segments:
            if not seg.text:
                # 纯停顿片段，生成静音
                if seg.break_ms > 0:
                    silence = AudioProcessor.create_silence(
                        seg.break_ms / 1000.0
                    )
                    audio_results.append(silence)
                continue

            result = self._backend.synthesize(
                text=seg.text,
                voice=seg.voice or voice,
                speed=speed * seg.speed,
                pitch=pitch * seg.pitch,
            )
            audio_results.append(result)

            # 添加停顿
            if seg.break_ms > 0:
                silence = AudioProcessor.create_silence(
                    seg.break_ms / 1000.0
                )
                audio_results.append(silence)

        # 拼接所有音频
        combined = AudioProcessor.concat_audio(audio_results)

        # 保存到文件
        if output_file and not combined.is_empty:
            ensure_directory(os.path.dirname(output_file) or ".")
            AudioProcessor.write_wav(combined, output_file)

        return combined

    def _synthesize_segments(self, segments: List[str], voice: Optional[str],
                             speed: float, pitch: float,
                             output_file: Optional[str]) -> AudioResult:
        """
        合成多个文本片段并拼接

        Args:
            segments: 文本片段列表
            voice: 语音名称
            speed: 语速倍率
            pitch: 音调倍率
            output_file: 输出文件路径

        Returns:
            拼接后的 AudioResult
        """
        audio_results = []

        for seg_text in segments:
            result = self._backend.synthesize(
                text=seg_text,
                voice=voice,
                speed=speed,
                pitch=pitch,
            )
            audio_results.append(result)

            # 片段间添加短暂停顿
            silence = AudioProcessor.create_silence(0.1)
            audio_results.append(silence)

        combined = AudioProcessor.concat_audio(audio_results)

        if output_file and not combined.is_empty:
            ensure_directory(os.path.dirname(output_file) or ".")
            AudioProcessor.write_wav(combined, output_file)

        return combined

    def _auto_detect_backend(self) -> Optional[TTSEngineBackend]:
        """
        自动检测并创建最佳后端

        根据当前平台按优先级尝试创建后端。

        Returns:
            可用的后端实例，无可用后端返回 None
        """
        platform = detect_platform()
        backends_to_try: List[TTSEngineBackend] = []

        if platform == "darwin":
            backends_to_try = [MacOSSayBackend()]
        elif platform.startswith("linux"):
            backends_to_try = [LinuxEspeakBackend()]
        elif platform in ("win32", "cygwin"):
            backends_to_try = [WindowsSAPI5Backend()]
        else:
            # 未知平台，尝试所有后端
            logger.warning(f"未知平台: {platform}，尝试所有后端")
            backends_to_try = [
                MacOSSayBackend(),
                LinuxEspeakBackend(),
                WindowsSAPI5Backend(),
            ]

        for backend in backends_to_try:
            if backend.is_available():
                logger.info(f"使用后端: {backend.name}")
                return backend

        return None

    def _create_named_backend(self, name: str) -> Optional[TTSEngineBackend]:
        """
        根据名称创建指定后端

        Args:
            name: 后端名称

        Returns:
            后端实例

        Raises:
            ValueError: 未知后端名称
        """
        name = name.lower()
        backend_map = {
            "macos_say": MacOSSayBackend,
            "macos": MacOSSayBackend,
            "say": MacOSSayBackend,
            "linux_espeak": LinuxEspeakBackend,
            "linux": LinuxEspeakBackend,
            "espeak": LinuxEspeakBackend,
            "windows_sapi5": WindowsSAPI5Backend,
            "windows": WindowsSAPI5Backend,
            "sapi5": WindowsSAPI5Backend,
        }

        if name not in backend_map:
            available = ", ".join(sorted(backend_map.keys()))
            raise ValueError(
                f"未知后端: {name}。可用后端: {available}"
            )

        backend = backend_map[name]()
        if not backend.is_available():
            raise RuntimeError(
                f"后端 '{name}' 在当前系统上不可用"
            )

        logger.info(f"使用指定后端: {backend.name}")
        return backend

    def __repr__(self) -> str:
        return (
            f"VoiceNova(backend={self.backend_name!r}, "
            f"voice={self._config.voice!r}, "
            f"speed={self._config.speed}, pitch={self._config.pitch})"
        )
