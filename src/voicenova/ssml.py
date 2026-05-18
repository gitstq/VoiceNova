"""
VoiceNova SSML 解析器

解析 SSML（Speech Synthesis Markup Language）标签，将其转换为
TTS 引擎可理解的参数和文本片段。

支持的标签:
    - <speak>: 根元素
    - <prosody>: 语速、音调、音量控制
    - <break>: 停顿/间隔
    - <emphasis>: 强调级别
    - <say-as>: 指定文本类型（日期、数字等）
    - <voice>: 切换语音
    - <p>: 段落（添加额外停顿）
    - <s>: 句子
"""

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from voicenova.utils import validate_text


@dataclass
class SSMLSegment:
    """
    SSML 解析后的文本片段

    Attributes:
        text: 文本内容
        speed: 语速倍率
        pitch: 音调倍率
        volume: 音量倍率
        emphasis: 强调级别 (None, 'reduced', 'moderate', 'strong')
        break_ms: 片段后的停顿时长（毫秒）
        voice: 语音名称
        say_as: 文本类型（如 'date', 'number', 'spell-out'）
    """
    text: str = ""
    speed: float = 1.0
    pitch: float = 1.0
    volume: float = 1.0
    emphasis: Optional[str] = None
    break_ms: int = 0
    voice: Optional[str] = None
    say_as: Optional[str] = None


class SSMLParser:
    """
    SSML 解析器

    将 SSML 标记语言解析为引擎可处理的文本片段列表。
    支持嵌套标签和属性继承。
    """

    # SSML 命名空间
    SSML_NS = "http://www.w3.org/2001/10/synthesis"

    # 时间字符串到毫秒的转换正则
    TIME_PATTERN = re.compile(r'^(\d+(?:\.\d+)?)\s*(s|ms)$')

    def parse(self, ssml_text: str) -> List[SSMLSegment]:
        """
        解析 SSML 文本

        Args:
            ssml_text: SSML 格式的文本

        Returns:
            SSMLSegment 对象列表

        Raises:
            ValueError: SSML 格式无效时
        """
        if not ssml_text or not ssml_text.strip():
            raise ValueError("SSML 文本不能为空")

        # 清理输入
        cleaned = ssml_text.strip()

        # 如果不是以 <speak> 开头，视为纯文本
        if not cleaned.startswith("<speak") and not cleaned.startswith("<speak>"):
            return [SSMLSegment(text=cleaned)]

        try:
            # 移除命名空间前缀以简化解析
            cleaned = self._strip_namespace(cleaned)

            root = ET.fromstring(cleaned)
            segments = self._parse_element(root, SSMLSegment())
            return segments
        except ET.ParseError as e:
            raise ValueError(f"SSML 解析错误: {e}")

    def _strip_namespace(self, text: str) -> str:
        """
        移除 XML 命名空间声明，简化解析

        Args:
            text: 包含命名空间的 XML 文本

        Returns:
            移除命名空间后的 XML 文本
        """
        # 移除 xmlns 声明
        text = re.sub(r'\s+xmlns\s*=\s*"[^"]*"', '', text)
        text = re.sub(r"\s+xmlns\s*=\s*'[^']*'", '', text)
        return text

    def _parse_element(self, element: ET.Element,
                       parent: SSMLSegment) -> List[SSMLSegment]:
        """
        递归解析 XML 元素

        Args:
            element: XML 元素
            parent: 父级片段（继承属性）

        Returns:
            SSMLSegment 列表
        """
        tag = element.tag.lower() if element.tag else ""
        segments = []

        if tag == "speak":
            # 根元素，先处理自身文本，再解析子元素
            if element.text and element.text.strip():
                seg = SSMLSegment(
                    text=element.text.strip(),
                    speed=parent.speed,
                    pitch=parent.pitch,
                    volume=parent.volume,
                    voice=parent.voice,
                )
                segments.append(seg)
            for child in element:
                segments.extend(self._parse_element(child, parent))

        elif tag == "prosody":
            # 语速、音调、音量控制
            current = self._apply_prosody(element, parent)
            for child in element:
                segments.extend(self._parse_element(child, current))
            # 如果 prosody 内有文本
            if element.text and element.text.strip():
                seg = SSMLSegment(
                    text=element.text.strip(),
                    speed=current.speed,
                    pitch=current.pitch,
                    volume=current.volume,
                    voice=current.voice,
                )
                segments.append(seg)

        elif tag == "break":
            # 停顿 - 总是创建一个停顿 segment
            break_ms = self._parse_break_time(element)
            segments.append(SSMLSegment(text="", break_ms=break_ms))

        elif tag == "emphasis":
            # 强调
            level = element.get("level", "moderate").lower()
            current = SSMLSegment(
                speed=parent.speed,
                pitch=parent.pitch,
                volume=parent.volume,
                emphasis=level,
                voice=parent.voice,
            )

            # 根据强调级别调整参数
            if level == "strong":
                current.speed = parent.speed * 0.9
                current.volume = parent.volume * 1.2
                current.pitch = parent.pitch * 1.1
            elif level == "reduced":
                current.speed = parent.speed * 1.1
                current.volume = parent.volume * 0.7
                current.pitch = parent.pitch * 0.95

            for child in element:
                segments.extend(self._parse_element(child, current))
            if element.text and element.text.strip():
                seg = SSMLSegment(
                    text=element.text.strip(),
                    speed=current.speed,
                    pitch=current.pitch,
                    volume=current.volume,
                    emphasis=level,
                    voice=current.voice,
                )
                segments.append(seg)

        elif tag == "say-as":
            # 指定文本类型
            interpret_as = element.get("interpret-as", "")
            text_content = element.text or ""
            text_content = text_content.strip()

            if text_content:
                processed = self._process_say_as(text_content, interpret_as)
                seg = SSMLSegment(
                    text=processed,
                    speed=parent.speed,
                    pitch=parent.pitch,
                    volume=parent.volume,
                    voice=parent.voice,
                    say_as=interpret_as,
                )
                segments.append(seg)

        elif tag == "voice":
            # 切换语音
            voice_name = element.get("name", element.get("xml:lang", ""))
            current = SSMLSegment(
                speed=parent.speed,
                pitch=parent.pitch,
                volume=parent.volume,
                voice=voice_name or parent.voice,
            )
            for child in element:
                segments.extend(self._parse_element(child, current))
            if element.text and element.text.strip():
                seg = SSMLSegment(
                    text=element.text.strip(),
                    speed=current.speed,
                    pitch=current.pitch,
                    volume=current.volume,
                    voice=current.voice,
                )
                segments.append(seg)

        elif tag == "p":
            # 段落
            for child in element:
                segments.extend(self._parse_element(child, parent))
            if element.text and element.text.strip():
                seg = SSMLSegment(
                    text=element.text.strip(),
                    speed=parent.speed,
                    pitch=parent.pitch,
                    volume=parent.volume,
                    voice=parent.voice,
                )
                segments.append(seg)
            # 段落结束后添加停顿
            if segments:
                segments[-1].break_ms += 500

        elif tag == "s":
            # 句子
            for child in element:
                segments.extend(self._parse_element(child, parent))
            if element.text and element.text.strip():
                seg = SSMLSegment(
                    text=element.text.strip(),
                    speed=parent.speed,
                    pitch=parent.pitch,
                    volume=parent.volume,
                    voice=parent.voice,
                )
                segments.append(seg)
            # 句子结束后添加短停顿
            if segments:
                segments[-1].break_ms += 200

        else:
            # 未知标签，作为普通文本处理
            if element.text and element.text.strip():
                seg = SSMLSegment(
                    text=element.text.strip(),
                    speed=parent.speed,
                    pitch=parent.pitch,
                    volume=parent.volume,
                    voice=parent.voice,
                )
                segments.append(seg)
            for child in element:
                segments.extend(self._parse_element(child, parent))

        # 处理 tail 文本（标签后的文本）
        if element.tail and element.tail.strip():
            seg = SSMLSegment(
                text=element.tail.strip(),
                speed=parent.speed,
                pitch=parent.pitch,
                volume=parent.volume,
                voice=parent.voice,
            )
            segments.append(seg)

        return segments

    def _apply_prosody(self, element: ET.Element,
                       parent: SSMLSegment) -> SSMLSegment:
        """
        应用 <prosody> 标签的属性

        Args:
            element: prosody XML 元素
            parent: 父级片段

        Returns:
            应用了 prosody 属性的新片段
        """
        current = SSMLSegment(
            speed=parent.speed,
            pitch=parent.pitch,
            volume=parent.volume,
            voice=parent.voice,
        )

        # 解析 rate 属性
        rate = element.get("rate")
        if rate:
            current.speed = self._parse_prosody_value(
                rate, parent.speed, default_range=(0.5, 2.0)
            )

        # 解析 pitch 属性
        pitch = element.get("pitch")
        if pitch:
            current.pitch = self._parse_prosody_value(
                pitch, parent.pitch, default_range=(0.5, 2.0)
            )

        # 解析 volume 属性
        volume = element.get("volume")
        if volume:
            current.volume = self._parse_volume_value(volume, parent.volume)

        return current

    def _parse_prosody_value(self, value: str, parent_value: float,
                             default_range: Tuple[float, float] = (0.5, 2.0)
                             ) -> float:
        """
        解析 prosody 属性值

        支持以下格式:
        - 百分比: "50%", "200%"
        - 倍率: "1.5", "0.8"
        - 预设值: "slow", "medium", "fast", "low", "medium", "high"

        Args:
            value: 属性值字符串
            parent_value: 父级值
            default_range: 值范围

        Returns:
            解析后的数值
        """
        value = value.strip().lower()

        # 预设值映射
        presets = {
            # rate 预设
            "x-slow": 0.5, "slow": 0.7, "medium": 1.0,
            "fast": 1.3, "x-fast": 1.8,
            # pitch 预设
            "x-low": 0.5, "low": 0.7, "default": 1.0,
            "high": 1.3, "x-high": 1.8,
        }

        if value in presets:
            return presets[value]

        # 百分比
        if value.endswith("%"):
            try:
                percentage = float(value[:-1]) / 100.0
                return max(default_range[0],
                           min(default_range[1], parent_value * percentage))
            except ValueError:
                return parent_value

        # 数值
        try:
            num = float(value)
            return max(default_range[0], min(default_range[1], num))
        except ValueError:
            return parent_value

    def _parse_volume_value(self, value: str, parent_volume: float) -> float:
        """
        解析 volume 属性值

        支持格式:
        - 百分比: "50%", "100%"
        - 预设值: "silent", "x-soft", "soft", "medium", "loud", "x-loud"

        Args:
            value: 属性值字符串
            parent_volume: 父级音量

        Returns:
            音量值（0.0 ~ 1.0）
        """
        value = value.strip().lower()

        volume_presets = {
            "silent": 0.0,
            "x-soft": 0.2,
            "soft": 0.4,
            "medium": 0.6,
            "loud": 0.8,
            "x-loud": 1.0,
        }

        if value in volume_presets:
            return volume_presets[value]

        if value.endswith("%"):
            try:
                return max(0.0, min(1.0, float(value[:-1]) / 100.0))
            except ValueError:
                return parent_volume

        try:
            return max(0.0, min(1.0, float(value)))
        except ValueError:
            return parent_volume

    def _parse_break_time(self, element: ET.Element) -> int:
        """
        解析 <break> 标签的时间属性

        支持属性: time (如 "500ms", "1s"), strength (如 "weak", "medium", "strong")

        Args:
            element: break XML 元素

        Returns:
            停顿时长（毫秒）
        """
        # 优先使用 time 属性
        time_str = element.get("time")
        if time_str:
            return self._time_to_ms(time_str)

        # 使用 strength 属性
        strength = element.get("strength", "medium").lower()
        strength_map = {
            "none": 0,
            "x-weak": 50,
            "weak": 100,
            "medium": 200,
            "strong": 400,
            "x-strong": 750,
        }
        return strength_map.get(strength, 200)

    def _time_to_ms(self, time_str: str) -> int:
        """
        将时间字符串转换为毫秒

        Args:
            time_str: 时间字符串（如 "500ms", "1.5s", "200"）

        Returns:
            毫秒数
        """
        time_str = time_str.strip()

        match = self.TIME_PATTERN.match(time_str)
        if match:
            value = float(match.group(1))
            unit = match.group(2)
            if unit == "s":
                return int(value * 1000)
            else:
                return int(value)

        # 默认视为毫秒
        try:
            return int(float(time_str))
        except ValueError:
            return 200  # 默认 200ms

    def _process_say_as(self, text: str, interpret_as: str) -> str:
        """
        根据 say-as 类型处理文本

        Args:
            text: 原始文本
            interpret_as: 文本类型

        Returns:
            处理后的文本
        """
        interpret_as = interpret_as.lower()

        if interpret_as == "spell-out" or interpret_as == "characters":
            # 逐字朗读，添加空格分隔
            return " ".join(text)

        elif interpret_as == "date":
            # 日期朗读，添加提示
            return text

        elif interpret_as == "number" or interpret_as == "digits":
            # 数字朗读
            return text

        elif interpret_as == "telephone":
            # 电话号码
            return " ".join(text)

        elif interpret_as == "currency":
            return text

        return text

    def segments_to_text(self, segments: List[SSMLSegment]) -> str:
        """
        将解析后的片段列表合并为纯文本

        Args:
            segments: SSMLSegment 列表

        Returns:
            合并后的纯文本
        """
        parts = []
        for seg in segments:
            if seg.text:
                parts.append(seg.text)
            if seg.break_ms > 0:
                # 添加停顿标记
                parts.append("...")
        return " ".join(parts).strip()
