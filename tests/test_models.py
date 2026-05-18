"""
VoiceNova 数据模型测试
"""

import unittest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from voicenova.models import (
    Voice, TTSConfig, AudioResult, AudioFormat, Gender,
)


class TestVoice(unittest.TestCase):
    """Voice 模型测试"""

    def test_create_voice(self):
        """测试创建 Voice"""
        voice = Voice(name="Alex", language="en_US", gender=Gender.MALE)
        self.assertEqual(voice.name, "Alex")
        self.assertEqual(voice.language, "en_US")
        self.assertEqual(voice.gender, Gender.MALE)

    def test_voice_default_values(self):
        """测试 Voice 默认值"""
        voice = Voice(name="Test")
        self.assertEqual(voice.language, "unknown")
        self.assertEqual(voice.gender, Gender.UNKNOWN)
        self.assertEqual(voice.backend, "unknown")
        self.assertEqual(voice.description, "")

    def test_voice_str(self):
        """测试 Voice 字符串表示"""
        voice = Voice(name="Alex", language="en_US", gender=Gender.MALE)
        str_repr = str(voice)
        self.assertIn("Alex", str_repr)
        self.assertIn("en_US", str_repr)
        self.assertIn("male", str_repr)

    def test_voice_str_unknown(self):
        """测试未知 Voice 字符串表示"""
        voice = Voice(name="Test")
        str_repr = str(voice)
        self.assertEqual(str_repr, "Test")

    def test_voice_repr(self):
        """测试 Voice repr"""
        voice = Voice(name="Alex", language="en_US")
        repr_str = repr(voice)
        self.assertIn("Alex", repr_str)
        self.assertIn("en_US", repr_str)

    def test_voice_matches_language(self):
        """测试语音语言匹配"""
        voice = Voice(name="Test", language="zh_CN")
        self.assertTrue(voice.matches(language="zh"))
        self.assertTrue(voice.matches(language="zh_CN"))
        self.assertFalse(voice.matches(language="en"))

    def test_voice_matches_gender(self):
        """测试语音性别匹配"""
        voice = Voice(name="Test", gender=Gender.FEMALE)
        self.assertTrue(voice.matches(gender=Gender.FEMALE))
        self.assertFalse(voice.matches(gender=Gender.MALE))

    def test_voice_matches_none(self):
        """测试无筛选条件时匹配"""
        voice = Voice(name="Test", language="zh_CN", gender=Gender.MALE)
        self.assertTrue(voice.matches())
        self.assertTrue(voice.matches(language=None))
        self.assertTrue(voice.matches(gender=None))


class TestTTSConfig(unittest.TestCase):
    """TTSConfig 模型测试"""

    def test_create_config(self):
        """测试创建配置"""
        config = TTSConfig(voice="Alex", speed=1.5, pitch=0.8)
        self.assertEqual(config.voice, "Alex")
        self.assertEqual(config.speed, 1.5)
        self.assertEqual(config.pitch, 0.8)

    def test_config_defaults(self):
        """测试配置默认值"""
        config = TTSConfig()
        self.assertIsNone(config.voice)
        self.assertEqual(config.speed, 1.0)
        self.assertEqual(config.pitch, 1.0)
        self.assertEqual(config.volume, 1.0)
        self.assertEqual(config.output_format, AudioFormat.WAV)
        self.assertEqual(config.sample_rate, 22050)

    def test_config_speed_clamping(self):
        """测试语速范围限制"""
        config = TTSConfig(speed=5.0)
        self.assertEqual(config.speed, 3.0)

        config = TTSConfig(speed=-1.0)
        self.assertEqual(config.speed, 0.1)

    def test_config_pitch_clamping(self):
        """测试音调范围限制"""
        config = TTSConfig(pitch=5.0)
        self.assertEqual(config.pitch, 2.0)

        config = TTSConfig(pitch=-1.0)
        self.assertEqual(config.pitch, 0.1)

    def test_config_volume_clamping(self):
        """测试音量范围限制"""
        config = TTSConfig(volume=2.0)
        self.assertEqual(config.volume, 1.0)

        config = TTSConfig(volume=-1.0)
        self.assertEqual(config.volume, 0.0)

    def test_config_repr(self):
        """测试配置 repr"""
        config = TTSConfig(voice="Alex")
        repr_str = repr(config)
        self.assertIn("Alex", repr_str)
        self.assertIn("TTSConfig", repr_str)


class TestAudioResult(unittest.TestCase):
    """AudioResult 模型测试"""

    def test_create_result(self):
        """测试创建音频结果"""
        result = AudioResult(
            data=b"\x00\x00" * 100,
            format=AudioFormat.WAV,
            sample_rate=22050,
            duration=1.0,
            channels=1,
            sample_width=2,
        )
        self.assertEqual(result.format, AudioFormat.WAV)
        self.assertEqual(result.sample_rate, 22050)
        self.assertAlmostEqual(result.duration, 1.0)

    def test_result_defaults(self):
        """测试默认值"""
        result = AudioResult(data=b"\x00\x00")
        self.assertEqual(result.format, AudioFormat.WAV)
        self.assertEqual(result.sample_rate, 22050)
        self.assertEqual(result.duration, 0.0)
        self.assertEqual(result.channels, 1)
        self.assertEqual(result.sample_width, 2)

    def test_result_size(self):
        """测试 size 属性"""
        result = AudioResult(data=b"\x00" * 100)
        self.assertEqual(result.size, 100)

    def test_result_is_empty(self):
        """测试 is_empty 属性"""
        empty = AudioResult(data=b"")
        self.assertTrue(empty.is_empty)

        non_empty = AudioResult(data=b"\x00\x00")
        self.assertFalse(non_empty.is_empty)

    def test_result_repr(self):
        """测试 repr"""
        result = AudioResult(
            data=b"\x00" * 100,
            duration=0.5,
        )
        repr_str = repr(result)
        self.assertIn("AudioResult", repr_str)
        self.assertIn("0.50s", repr_str)
        self.assertIn("100 bytes", repr_str)


class TestAudioFormat(unittest.TestCase):
    """AudioFormat 枚举测试"""

    def test_format_values(self):
        """测试格式枚举值"""
        self.assertEqual(AudioFormat.WAV.value, "wav")
        self.assertEqual(AudioFormat.AIFF.value, "aiff")
        self.assertEqual(AudioFormat.RAW.value, "raw")


class TestGender(unittest.TestCase):
    """Gender 枚举测试"""

    def test_gender_values(self):
        """测试性别枚举值"""
        self.assertEqual(Gender.MALE.value, "male")
        self.assertEqual(Gender.FEMALE.value, "female")
        self.assertEqual(Gender.NEUTRAL.value, "neutral")
        self.assertEqual(Gender.UNKNOWN.value, "unknown")


if __name__ == "__main__":
    unittest.main()
