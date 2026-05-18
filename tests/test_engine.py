"""
VoiceNova 引擎模块测试

使用 unittest.mock 模拟 subprocess 调用，测试核心引擎功能。
"""

import os
import sys
import unittest
from unittest.mock import MagicMock, patch, PropertyMock

# 确保可以导入 voicenova 包
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from voicenova.models import Voice, AudioResult, AudioFormat, Gender, TTSConfig
from voicenova.engine import VoiceNova
from voicenova.backends.base import TTSEngineBackend


class MockBackend(TTSEngineBackend):
    """用于测试的模拟后端"""

    def __init__(self, name="mock_backend", available=True):
        self._name = name
        self._available = available
        self.synthesize_calls = []
        self.list_voices_result = [
            Voice(name="MockVoice1", language="en_US", gender=Gender.MALE,
                  backend=name),
            Voice(name="MockVoice2", language="zh_CN", gender=Gender.FEMALE,
                  backend=name),
        ]

    @property
    def name(self) -> str:
        return self._name

    def is_available(self) -> bool:
        return self._available

    def synthesize(self, text: str, voice=None, speed=1.0, pitch=1.0,
                   output_file=None) -> AudioResult:
        self.synthesize_calls.append({
            "text": text,
            "voice": voice,
            "speed": speed,
            "pitch": pitch,
            "output_file": output_file,
        })
        return AudioResult(
            data=b"\x00\x00\x00\x00" * 100,
            format=AudioFormat.WAV,
            sample_rate=22050,
            duration=0.5,
            channels=1,
            sample_width=2,
        )

    def list_voices(self):
        return self.list_voices_result


class TestVoiceNova(unittest.TestCase):
    """VoiceNova 核心引擎测试"""

    @patch("voicenova.engine.detect_platform", return_value="linux")
    def test_auto_detect_linux(self, mock_platform):
        """测试 Linux 平台自动检测"""
        mock_backend = MockBackend("linux_espeak")
        with patch("voicenova.engine.LinuxEspeakBackend",
                   return_value=mock_backend):
            engine = VoiceNova()
            self.assertEqual(engine.backend_name, "linux_espeak")
            self.assertTrue(engine.is_available)

    @patch("voicenova.engine.detect_platform", return_value="darwin")
    def test_auto_detect_macos(self, mock_platform):
        """测试 macOS 平台自动检测"""
        mock_backend = MockBackend("macos_say")
        with patch("voicenova.engine.MacOSSayBackend",
                   return_value=mock_backend):
            engine = VoiceNova()
            self.assertEqual(engine.backend_name, "macos_say")

    @patch("voicenova.engine.detect_platform", return_value="win32")
    def test_auto_detect_windows(self, mock_platform):
        """测试 Windows 平台自动检测"""
        mock_backend = MockBackend("windows_sapi5")
        with patch("voicenova.engine.WindowsSAPI5Backend",
                   return_value=mock_backend):
            engine = VoiceNova()
            self.assertEqual(engine.backend_name, "windows_sapi5")

    @patch("voicenova.engine.detect_platform", return_value="darwin")
    def test_no_backend_available(self, mock_platform):
        """测试无可用后端的情况"""
        mock_backend = MockBackend("macos_say", available=False)
        with patch("voicenova.engine.MacOSSayBackend",
                   return_value=mock_backend):
            engine = VoiceNova()
            self.assertFalse(engine.is_available)
            self.assertIsNone(engine.backend_name)

    def test_speak_with_mock_backend(self):
        """测试使用模拟后端进行语音合成"""
        mock_backend = MockBackend()
        engine = VoiceNova()
        engine._backend = mock_backend

        result = engine.speak("Hello, World!")
        self.assertFalse(result.is_empty)
        self.assertEqual(len(mock_backend.synthesize_calls), 1)
        self.assertEqual(mock_backend.synthesize_calls[0]["text"], "Hello, World!")

    def test_speak_with_custom_params(self):
        """测试自定义参数"""
        mock_backend = MockBackend()
        engine = VoiceNova(voice="TestVoice", speed=1.5, pitch=0.8)
        engine._backend = mock_backend

        engine.speak("Test", speed=2.0, pitch=1.2)
        call = mock_backend.synthesize_calls[0]
        self.assertEqual(call["voice"], "TestVoice")
        self.assertEqual(call["speed"], 2.0)
        self.assertEqual(call["pitch"], 1.2)

    def test_speak_with_output_file(self):
        """测试保存到文件"""
        mock_backend = MockBackend()
        engine = VoiceNova()
        engine._backend = mock_backend

        with patch("voicenova.engine.ensure_directory"):
            result = engine.speak("Test", output_file="/tmp/test.wav")
            call = mock_backend.synthesize_calls[0]
            self.assertEqual(call["output_file"], "/tmp/test.wav")

    def test_list_voices(self):
        """测试列出语音"""
        mock_backend = MockBackend()
        engine = VoiceNova()
        engine._backend = mock_backend

        voices = engine.list_voices()
        self.assertEqual(len(voices), 2)
        self.assertEqual(voices[0].name, "MockVoice1")

    def test_list_voices_with_language_filter(self):
        """测试按语言筛选语音"""
        mock_backend = MockBackend()
        engine = VoiceNova()
        engine._backend = mock_backend

        voices = engine.list_voices(language="zh")
        self.assertEqual(len(voices), 1)
        self.assertEqual(voices[0].language, "zh_CN")

    def test_get_info(self):
        """测试获取系统信息"""
        mock_backend = MockBackend()
        engine = VoiceNova()
        engine._backend = mock_backend

        info = engine.get_info()
        self.assertEqual(info["engine"], "VoiceNova")
        self.assertEqual(info["backend"], "mock_backend")
        self.assertEqual(info["available"], "True")
        self.assertIn("voice_count", info)

    def test_speak_ssml(self):
        """测试 SSML 输入"""
        mock_backend = MockBackend()
        engine = VoiceNova()
        engine._backend = mock_backend

        ssml = '<speak><prosody rate="fast">Hello</prosody></speak>'
        result = engine.speak(ssml)
        # SSML 解析后应该调用 synthesize
        self.assertTrue(len(mock_backend.synthesize_calls) >= 1)

    def test_speak_unavailable_raises(self):
        """测试引擎不可用时抛出异常"""
        engine = VoiceNova()
        engine._backend = None

        with self.assertRaises(RuntimeError):
            engine.speak("Test")

    def test_batch_synthesize(self):
        """测试批量合成"""
        mock_backend = MockBackend()
        engine = VoiceNova()
        engine._backend = mock_backend

        texts = ["Hello", "World", "Test"]
        with patch("voicenova.engine.ensure_directory"):
            results = engine.batch_synthesize(
                texts=texts,
                output_dir="/tmp/output",
                max_workers=1,
            )

        self.assertEqual(len(results), 3)
        self.assertEqual(len(mock_backend.synthesize_calls), 3)

    def test_named_backend(self):
        """测试指定后端名称"""
        mock_backend = MockBackend("linux_espeak")
        with patch("voicenova.engine.LinuxEspeakBackend",
                   return_value=mock_backend):
            engine = VoiceNova(backend="linux_espeak")
            self.assertEqual(engine.backend_name, "linux_espeak")

    def test_unknown_backend_raises(self):
        """测试未知后端名称抛出异常"""
        with self.assertRaises(ValueError):
            VoiceNova(backend="unknown_backend")

    def test_repr(self):
        """测试字符串表示"""
        mock_backend = MockBackend()
        engine = VoiceNova(voice="TestVoice", speed=1.2, pitch=0.9)
        engine._backend = mock_backend

        repr_str = repr(engine)
        self.assertIn("VoiceNova", repr_str)
        self.assertIn("TestVoice", repr_str)


class TestTTSEngineBackend(unittest.TestCase):
    """后端基类测试"""

    def test_abstract_methods(self):
        """测试抽象方法必须被实现"""
        with self.assertRaises(TypeError):
            TTSEngineBackend()

    def test_find_linux_player(self):
        """测试 Linux 播放器查找"""
        with patch("shutil.which", return_value="/usr/bin/paplay"):
            player = TTSEngineBackend._find_linux_player()
            self.assertEqual(player, "paplay")

    def test_find_linux_player_none(self):
        """测试无可用播放器"""
        with patch("shutil.which", return_value=None):
            player = TTSEngineBackend._find_linux_player()
            self.assertIsNone(player)


if __name__ == "__main__":
    unittest.main()
