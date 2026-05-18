"""
VoiceNova 音频处理模块测试
"""

import os
import struct
import sys
import tempfile
import unittest
import wave

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from voicenova.audio import AudioProcessor
from voicenova.models import AudioResult, AudioFormat


class TestAudioProcessor(unittest.TestCase):
    """音频处理器测试"""

    def setUp(self):
        """创建测试用的 WAV 文件"""
        self.temp_dir = tempfile.mkdtemp()
        self.test_wav = os.path.join(self.temp_dir, "test.wav")

        # 创建一个简单的 WAV 文件 (22050Hz, 16-bit, mono, 1秒)
        sample_rate = 22050
        n_samples = sample_rate  # 1 second
        samples = [int(32767 * (i / n_samples)) for i in range(n_samples)]

        with wave.open(self.test_wav, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(struct.pack(f'<{n_samples}h', *samples))

    def tearDown(self):
        """清理临时文件"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_read_wav(self):
        """测试读取 WAV 文件"""
        result = AudioProcessor.read_wav(self.test_wav)
        self.assertEqual(result.format, AudioFormat.WAV)
        self.assertEqual(result.sample_rate, 22050)
        self.assertEqual(result.channels, 1)
        self.assertEqual(result.sample_width, 2)
        self.assertAlmostEqual(result.duration, 1.0, places=1)
        self.assertFalse(result.is_empty)

    def test_read_wav_not_found(self):
        """测试读取不存在的文件"""
        with self.assertRaises(FileNotFoundError):
            AudioProcessor.read_wav("/nonexistent/file.wav")

    def test_write_wav(self):
        """测试写入 WAV 文件"""
        result = AudioProcessor.read_wav(self.test_wav)
        output_path = os.path.join(self.temp_dir, "output.wav")
        AudioProcessor.write_wav(result, output_path)

        self.assertTrue(os.path.exists(output_path))
        self.assertGreater(os.path.getsize(output_path), 0)

        # 验证写入的文件可以读回
        read_back = AudioProcessor.read_wav(output_path)
        self.assertEqual(read_back.sample_rate, result.sample_rate)
        self.assertEqual(read_back.channels, result.channels)
        self.assertEqual(read_back.duration, result.duration)

    def test_normalize_volume_16bit(self):
        """测试 16-bit 音频归一化"""
        # 创建低音量数据
        low_volume_data = struct.pack('<4h', 100, -100, 50, -50)
        normalized = AudioProcessor.normalize_volume(
            low_volume_data, sample_width=2, target_peak=0.9
        )

        # 解包归一化后的数据
        samples = struct.unpack('<4h', normalized)
        # 归一化后最大值应接近 32767 * 0.9
        max_val = max(abs(s) for s in samples)
        expected_max = int(32767 * 0.9)
        self.assertAlmostEqual(max_val, expected_max, delta=100)

    def test_normalize_volume_8bit(self):
        """测试 8-bit 音频归一化"""
        low_volume_data = bytes([130, 126, 129, 127])
        normalized = AudioProcessor.normalize_volume(
            low_volume_data, sample_width=1, target_peak=0.9
        )

        self.assertEqual(len(normalized), 4)
        # 归一化后应该有更大的偏差
        max_dev = max(abs(b - 128) for b in normalized)
        original_max_dev = max(abs(b - 128) for b in low_volume_data)
        self.assertGreater(max_dev, original_max_dev)

    def test_normalize_empty_data(self):
        """测试空数据归一化"""
        result = AudioProcessor.normalize_volume(b"", sample_width=2)
        self.assertEqual(result, b"")

    def test_normalize_zero_data(self):
        """测试全零数据归一化"""
        zero_data = struct.pack('<4h', 0, 0, 0, 0)
        result = AudioProcessor.normalize_volume(zero_data, sample_width=2)
        self.assertEqual(result, zero_data)

    def test_convert_format_sample_rate(self):
        """测试采样率转换"""
        # 创建 44100Hz 数据
        n_samples = 4410
        data = struct.pack(f'<{n_samples}h', *[1000] * n_samples)

        converted = AudioProcessor.convert_format(
            data, source_rate=44100, source_width=2, source_channels=1,
            target_rate=22050, target_width=2, target_channels=1,
        )

        # 降采样后数据量应约为原来的一半
        self.assertLess(len(converted), len(data))
        self.assertGreater(len(converted), 0)

    def test_convert_format_bit_depth(self):
        """测试位深转换 16bit -> 8bit"""
        data = struct.pack('<4h', 1000, -1000, 0, 500)
        converted = AudioProcessor.convert_format(
            data, source_rate=22050, source_width=2, source_channels=1,
            target_rate=22050, target_width=1, target_channels=1,
        )
        self.assertEqual(len(converted), 4)  # 4 个 8-bit 样本

    def test_convert_format_bit_depth_8_to_16(self):
        """测试位深转换 8bit -> 16bit"""
        data = bytes([200, 100, 128, 50])
        converted = AudioProcessor.convert_format(
            data, source_rate=22050, source_width=1, source_channels=1,
            target_rate=22050, target_width=2, target_channels=1,
        )
        self.assertEqual(len(converted), 8)  # 4 个 16-bit 样本

    def test_convert_format_channels_mono_to_stereo(self):
        """测试声道转换 单声道 -> 立体声"""
        data = struct.pack('<4h', 100, -100, 50, -50)
        converted = AudioProcessor.convert_format(
            data, source_rate=22050, source_width=2, source_channels=1,
            target_rate=22050, target_width=2, target_channels=2,
        )
        # 立体声数据量应为单声道的两倍
        self.assertEqual(len(converted), len(data) * 2)

    def test_convert_format_channels_stereo_to_mono(self):
        """测试声道转换 立体声 -> 单声道"""
        data = struct.pack('<8h', 100, 200, -100, -200, 50, 150, -50, -150)
        converted = AudioProcessor.convert_format(
            data, source_rate=22050, source_width=2, source_channels=2,
            target_rate=22050, target_width=2, target_channels=1,
        )
        # 单声道数据量应为立体声的一半
        self.assertEqual(len(converted), len(data) // 2)

    def test_convert_format_empty_data(self):
        """测试空数据格式转换"""
        result = AudioProcessor.convert_format(
            b"", 22050, 2, 1, 44100, 2, 2,
        )
        self.assertEqual(result, b"")

    def test_concat_audio(self):
        """测试音频拼接"""
        result1 = AudioProcessor.read_wav(self.test_wav)
        result2 = AudioProcessor.read_wav(self.test_wav)

        combined = AudioProcessor.concat_audio([result1, result2])
        self.assertAlmostEqual(combined.duration, 2.0, places=1)
        self.assertEqual(combined.sample_rate, 22050)
        self.assertGreater(len(combined.data), len(result1.data))

    def test_concat_audio_empty_list_raises(self):
        """测试空列表拼接抛出异常"""
        with self.assertRaises(ValueError):
            AudioProcessor.concat_audio([])

    def test_concat_audio_single(self):
        """测试单个音频拼接"""
        result = AudioProcessor.read_wav(self.test_wav)
        combined = AudioProcessor.concat_audio([result])
        self.assertEqual(combined.duration, result.duration)

    def test_get_duration(self):
        """测试获取音频时长"""
        data = b'\x00\x00' * 22050  # 22050 个 16-bit 样本
        duration = AudioProcessor.get_duration(data, 22050, 1, 2)
        self.assertAlmostEqual(duration, 1.0, places=1)

    def test_get_duration_empty(self):
        """测试空数据时长"""
        duration = AudioProcessor.get_duration(b"", 22050, 1, 2)
        self.assertEqual(duration, 0.0)

    def test_get_wav_info(self):
        """测试获取 WAV 文件信息"""
        info = AudioProcessor.get_wav_info(self.test_wav)
        self.assertEqual(info["channels"], 1)
        self.assertEqual(info["sample_width"], 2)
        self.assertEqual(info["framerate"], 22050)
        self.assertAlmostEqual(info["duration"], 1.0, places=1)

    def test_create_silence(self):
        """测试创建静音"""
        silence = AudioProcessor.create_silence(0.5, 22050, 1, 2)
        self.assertAlmostEqual(silence.duration, 0.5)
        self.assertEqual(silence.sample_rate, 22050)
        self.assertTrue(silence.is_empty is False)
        # 所有数据应为零
        self.assertEqual(set(silence.data), {0})

    def test_create_silence_stereo(self):
        """测试创建立体声静音"""
        silence = AudioProcessor.create_silence(1.0, 22050, 2, 2)
        self.assertEqual(silence.channels, 2)


if __name__ == "__main__":
    unittest.main()
