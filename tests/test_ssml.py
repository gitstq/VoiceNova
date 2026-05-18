"""
VoiceNova SSML 解析器测试
"""

import unittest

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from voicenova.ssml import SSMLParser, SSMLSegment


class TestSSMLParser(unittest.TestCase):
    """SSML 解析器测试"""

    def setUp(self):
        """设置测试解析器"""
        self.parser = SSMLParser()

    def test_plain_text(self):
        """测试纯文本输入"""
        segments = self.parser.parse("Hello, World!")
        self.assertEqual(len(segments), 1)
        self.assertEqual(segments[0].text, "Hello, World!")

    def test_empty_input_raises(self):
        """测试空输入抛出异常"""
        with self.assertRaises(ValueError):
            self.parser.parse("")

    def test_whitespace_only_raises(self):
        """测试纯空白输入抛出异常"""
        with self.assertRaises(ValueError):
            self.parser.parse("   ")

    def test_simple_speak(self):
        """测试简单 speak 标签"""
        ssml = "<speak>Hello</speak>"
        segments = self.parser.parse(ssml)
        self.assertEqual(len(segments), 1)
        self.assertEqual(segments[0].text, "Hello")

    def test_prosody_rate(self):
        """测试 prosody rate 属性"""
        ssml = '<speak><prosody rate="fast">Hello</prosody></speak>'
        segments = self.parser.parse(ssml)
        self.assertEqual(len(segments), 1)
        self.assertEqual(segments[0].speed, 1.3)

    def test_prosody_rate_percentage(self):
        """测试 prosody rate 百分比"""
        ssml = '<speak><prosody rate="150%">Hello</prosody></speak>'
        segments = self.parser.parse(ssml)
        self.assertEqual(len(segments), 1)
        self.assertAlmostEqual(segments[0].speed, 1.5)

    def test_prosody_pitch(self):
        """测试 prosody pitch 属性"""
        ssml = '<speak><prosody pitch="high">Hello</prosody></speak>'
        segments = self.parser.parse(ssml)
        self.assertEqual(len(segments), 1)
        self.assertEqual(segments[0].pitch, 1.3)

    def test_prosody_volume(self):
        """测试 prosody volume 属性"""
        ssml = '<speak><prosody volume="loud">Hello</prosody></speak>'
        segments = self.parser.parse(ssml)
        self.assertEqual(len(segments), 1)
        self.assertEqual(segments[0].volume, 0.8)

    def test_prosody_volume_percentage(self):
        """测试 prosody volume 百分比"""
        ssml = '<speak><prosody volume="50%">Hello</prosody></speak>'
        segments = self.parser.parse(ssml)
        self.assertEqual(len(segments), 1)
        self.assertAlmostEqual(segments[0].volume, 0.5)

    def test_break_time_ms(self):
        """测试 break 时间（毫秒）"""
        ssml = '<speak>Hello<break time="500ms"/>World</speak>'
        segments = self.parser.parse(ssml)
        # Hello segment, break segment (empty text), World segment (tail)
        self.assertTrue(len(segments) >= 3)
        self.assertEqual(segments[0].text, "Hello")
        # Find the break segment
        break_segments = [s for s in segments if s.text == "" and s.break_ms > 0]
        self.assertTrue(len(break_segments) > 0)
        self.assertEqual(break_segments[0].break_ms, 500)
        # World is the tail of break element
        world_segments = [s for s in segments if s.text == "World"]
        self.assertTrue(len(world_segments) > 0)

    def test_break_time_seconds(self):
        """测试 break 时间（秒）"""
        ssml = '<speak>Hello<break time="1s"/>World</speak>'
        segments = self.parser.parse(ssml)
        # Find the break segment
        break_segments = [s for s in segments if s.text == "" and s.break_ms > 0]
        self.assertTrue(len(break_segments) > 0)
        self.assertEqual(break_segments[0].break_ms, 1000)

    def test_break_strength(self):
        """测试 break strength 属性"""
        ssml = '<speak>Hello<break strength="strong"/>World</speak>'
        segments = self.parser.parse(ssml)
        # Find the break segment
        break_segments = [s for s in segments if s.text == "" and s.break_ms > 0]
        self.assertTrue(len(break_segments) > 0)
        self.assertEqual(break_segments[0].break_ms, 400)

    def test_emphasis_strong(self):
        """测试 strong 强调"""
        ssml = '<speak><emphasis level="strong">Important</emphasis></speak>'
        segments = self.parser.parse(ssml)
        self.assertEqual(len(segments), 1)
        self.assertEqual(segments[0].emphasis, "strong")
        self.assertLess(segments[0].speed, 1.0)
        self.assertGreater(segments[0].volume, 1.0)

    def test_emphasis_reduced(self):
        """测试 reduced 强调"""
        ssml = '<speak><emphasis level="reduced">Quiet</emphasis></speak>'
        segments = self.parser.parse(ssml)
        self.assertEqual(segments[0].emphasis, "reduced")
        self.assertLess(segments[0].volume, 1.0)

    def test_say_as_spell_out(self):
        """测试 say-as spell-out"""
        ssml = '<speak><say-as interpret-as="spell-out">hello</say-as></speak>'
        segments = self.parser.parse(ssml)
        self.assertEqual(len(segments), 1)
        self.assertEqual(segments[0].say_as, "spell-out")
        self.assertEqual(segments[0].text, "h e l l o")

    def test_say_as_date(self):
        """测试 say-as date"""
        ssml = '<speak><say-as interpret-as="date">2024-01-01</say-as></speak>'
        segments = self.parser.parse(ssml)
        self.assertEqual(segments[0].say_as, "date")

    def test_voice_switch(self):
        """测试 voice 切换"""
        ssml = '<speak><voice name="Alex">Hello</voice></speak>'
        segments = self.parser.parse(ssml)
        self.assertEqual(len(segments), 1)
        self.assertEqual(segments[0].voice, "Alex")

    def test_paragraph_break(self):
        """测试段落停顿"""
        ssml = '<speak><p>First paragraph</p><p>Second paragraph</p></speak>'
        segments = self.parser.parse(ssml)
        # 段落结束后应有停顿
        self.assertTrue(any(s.break_ms >= 500 for s in segments))

    def test_sentence_break(self):
        """测试句子停顿"""
        ssml = '<speak><s>First sentence</s><s>Second sentence</s></speak>'
        segments = self.parser.parse(ssml)
        # 句子结束后应有停顿
        self.assertTrue(any(s.break_ms >= 200 for s in segments))

    def test_nested_prosody(self):
        """测试嵌套 prosody"""
        ssml = '<speak><prosody rate="fast"><prosody pitch="high">Hello</prosody></prosody></speak>'
        segments = self.parser.parse(ssml)
        self.assertEqual(len(segments), 1)
        self.assertGreater(segments[0].speed, 1.0)
        self.assertGreater(segments[0].pitch, 1.0)

    def test_multiple_segments(self):
        """测试多片段"""
        ssml = '<speak>Hello <break time="200ms"/> World</speak>'
        segments = self.parser.parse(ssml)
        self.assertTrue(len(segments) >= 2)

    def test_segments_to_text(self):
        """测试片段转纯文本"""
        segments = [
            SSMLSegment(text="Hello"),
            SSMLSegment(text="", break_ms=500),
            SSMLSegment(text="World"),
        ]
        text = self.parser.segments_to_text(segments)
        self.assertIn("Hello", text)
        self.assertIn("World", text)

    def test_invalid_ssml_raises(self):
        """测试无效 SSML 抛出异常"""
        with self.assertRaises(ValueError):
            self.parser.parse("<speak><unclosed>")

    def test_mixed_content(self):
        """测试混合内容"""
        ssml = '<speak>Normal <prosody rate="slow">slow</prosody> text</speak>'
        segments = self.parser.parse(ssml)
        texts = [s.text for s in segments if s.text]
        self.assertIn("Normal", texts)
        self.assertIn("slow", texts)
        self.assertIn("text", texts)
        # "slow" segment should have modified speed
        slow_seg = next(s for s in segments if s.text == "slow")
        self.assertEqual(slow_seg.speed, 0.7)

    def test_time_to_ms(self):
        """测试时间转换"""
        self.assertEqual(self.parser._time_to_ms("500ms"), 500)
        self.assertEqual(self.parser._time_to_ms("1s"), 1000)
        self.assertEqual(self.parser._time_to_ms("1.5s"), 1500)
        self.assertEqual(self.parser._time_to_ms("200"), 200)

    def test_prosody_presets(self):
        """测试 prosody 预设值"""
        test_cases = [
            ("x-slow", 0.5),
            ("slow", 0.7),
            ("medium", 1.0),
            ("fast", 1.3),
            ("x-fast", 1.8),
        ]
        for preset, expected in test_cases:
            with self.subTest(preset=preset):
                ssml = f'<speak><prosody rate="{preset}">Test</prosody></speak>'
                segments = self.parser.parse(ssml)
                self.assertAlmostEqual(segments[0].speed, expected)


if __name__ == "__main__":
    unittest.main()
