#!/usr/bin/env python3
"""
VoiceNova SSML 使用示例

演示如何使用 SSML（语音合成标记语言）来精细控制语音合成效果。
SSML 支持语速、音调、音量、停顿、强调等控制。
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from voicenova import VoiceNova
from voicenova.ssml import SSMLParser


def main():
    """SSML 使用示例"""

    print("=" * 50)
    print("VoiceNova SSML 使用示例")
    print("=" * 50)

    # 1. SSML 基本结构
    print("\n[1] SSML 基本结构")
    ssml_basic = """
    <speak>
        这是一个 SSML 基本示例。
    </speak>
    """
    print(f"    SSML: {ssml_basic.strip()}")

    # 2. 语速控制
    print("\n[2] 语速控制 (prosody rate)")
    ssml_rate = """
    <speak>
        <prosody rate="slow">这段话语速较慢。</prosody>
        <prosody rate="fast">这段话语速较快。</prosody>
        <prosody rate="150%">这段话语速为正常的一点五倍。</prosody>
    </speak>
    """
    print(f"    SSML: {ssml_rate.strip()}")

    # 3. 音调控制
    print("\n[3] 音调控制 (prosody pitch)")
    ssml_pitch = """
    <speak>
        <prosody pitch="low">这段话音调较低。</prosody>
        <prosody pitch="high">这段话音调较高。</prosody>
    </speak>
    """
    print(f"    SSML: {ssml_pitch.strip()}")

    # 4. 音量控制
    print("\n[4] 音量控制 (prosody volume)")
    ssml_volume = """
    <speak>
        <prosody volume="soft">这段话音量较小。</prosody>
        <prosody volume="loud">这段话音量较大。</prosody>
    </speak>
    """
    print(f"    SSML: {ssml_volume.strip()}")

    # 5. 停顿控制
    print("\n[5] 停顿控制 (break)")
    ssml_break = """
    <speak>
        第一句话之后<break time="500ms"/>停顿了半秒钟。
        这句话之后<break strength="strong"/>有一个较长的停顿。
    </speak>
    """
    print(f"    SSML: {ssml_break.strip()}")

    # 6. 强调控制
    print("\n[6] 强调控制 (emphasis)")
    ssml_emphasis = """
    <speak>
        请注意，<emphasis level="strong">这非常重要</emphasis>。
        <emphasis level="reduced">这部分不太重要。</emphasis>
    </speak>
    """
    print(f"    SSML: {ssml_emphasis.strip()}")

    # 7. 文本类型指定
    print("\n[7] 文本类型 (say-as)")
    ssml_sayas = """
    <speak>
        我的电话号码是 <say-as interpret-as="telephone">13800138000</say-as>。
        日期是 <say-as interpret-as="date">2024年1月1日</say-as>。
    </speak>
    """
    print(f"    SSML: {ssml_sayas.strip()}")

    # 8. 综合示例
    print("\n[8] 综合示例")
    ssml_combined = """
    <speak>
        <prosody rate="slow" pitch="low">欢迎来到 VoiceNova 语音合成演示。</prosody>
        <break time="300ms"/>
        VoiceNova 是一个<emphasis level="strong">轻量级</emphasis>、
        <emphasis level="strong">跨平台</emphasis>的文本转语音引擎。
        <break time="200ms"/>
        <prosody rate="fast">支持语速、音调、音量的精细控制。</prosody>
        <break time="500ms"/>
        感谢使用！
    </speak>
    """
    print(f"    SSML: {ssml_combined.strip()}")

    # 9. 解析 SSML（不实际合成）
    print("\n[9] SSML 解析演示")
    parser = SSMLParser()
    segments = parser.parse(ssml_combined.strip())
    print(f"    解析为 {len(segments)} 个片段:")
    for i, seg in enumerate(segments):
        if seg.text:
            print(f"      片段 {i + 1}: text={seg.text[:30]!r}, "
                  f"speed={seg.speed:.1f}, pitch={seg.pitch:.1f}, "
                  f"volume={seg.volume:.1f}")
        if seg.break_ms > 0:
            print(f"      停顿: {seg.break_ms}ms")

    # 10. 实际合成（如果引擎可用）
    print("\n[10] 实际合成 SSML")
    try:
        engine = VoiceNova()
        if engine.is_available:
            result = engine.speak(
                ssml_combined.strip(),
                output_file="output_ssml.wav",
            )
            print(f"    已保存: output_ssml.wav")
            print(f"    大小: {result.size} 字节")
        else:
            print("    引擎不可用，跳过实际合成")
    except Exception as e:
        print(f"    合成失败: {e}")

    print("\n" + "=" * 50)
    print("示例完成！")
    print("=" * 50)


if __name__ == "__main__":
    main()
