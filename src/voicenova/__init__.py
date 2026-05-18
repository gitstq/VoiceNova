"""
VoiceNova - 轻量级跨平台本地TTS（文本转语音）引擎

VoiceNova 是一个零外部依赖的文本转语音库，自动适配 macOS、Linux 和 Windows 平台，
利用各平台原生 TTS 能力提供高质量的语音合成服务。

基本用法:
    >>> from voicenova import VoiceNova
    >>> engine = VoiceNova()
    >>> engine.speak("你好，世界！")
    >>> engine.speak("Save to file", output_file="output.wav")
"""

__version__ = "1.0.0"
__author__ = "VoiceNova Team"
__license__ = "MIT"

from voicenova.models import Voice, TTSConfig, AudioResult
from voicenova.engine import VoiceNova

__all__ = [
    "VoiceNova",
    "Voice",
    "TTSConfig",
    "AudioResult",
    "__version__",
]
