#!/usr/bin/env python3
"""
VoiceNova 基本使用示例

演示 VoiceNova TTS 引擎的基本功能：
- 初始化引擎
- 播放语音
- 保存为文件
- 列出可用语音
- 自定义参数
"""

import sys
import os

# 确保可以导入 voicenova 包（开发模式）
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from voicenova import VoiceNova


def main():
    """基本使用示例"""

    print("=" * 50)
    print("VoiceNova 基本使用示例")
    print("=" * 50)

    # 1. 初始化引擎（自动检测平台）
    print("\n[1] 初始化引擎...")
    try:
        engine = VoiceNova()
        print(f"    后端: {engine.backend_name}")
        print(f"    状态: {'可用' if engine.is_available else '不可用'}")
    except Exception as e:
        print(f"    错误: {e}")
        print("    请确保已安装对应的 TTS 后端")
        return

    if not engine.is_available:
        print("    当前平台无可用 TTS 后端，示例无法继续")
        return

    # 2. 列出可用语音
    print("\n[2] 列出可用语音...")
    voices = engine.list_voices()
    print(f"    共 {len(voices)} 个语音:")
    for i, voice in enumerate(voices[:10]):  # 只显示前 10 个
        print(f"      {i + 1}. {voice}")
    if len(voices) > 10:
        print(f"      ... 还有 {len(voices) - 10} 个语音")

    # 3. 使用默认语音合成
    print("\n[3] 使用默认语音合成...")
    text = "你好，这是 VoiceNova 语音合成引擎的演示。"
    print(f"    文本: {text}")

    try:
        result = engine.synthesize(text, output_file="output_default.wav")
        print(f"    已保存: output_default.wav")
        print(f"    大小: {result.size} 字节")
        print(f"    时长: {result.duration:.2f} 秒")
    except Exception as e:
        print(f"    错误: {e}")

    # 4. 自定义参数合成
    print("\n[4] 自定义参数合成...")
    text = "This is a faster speech with higher pitch."
    print(f"    文本: {text}")
    print(f"    语速: 1.5x, 音调: 1.2x")

    try:
        result = engine.synthesize(
            text,
            speed=1.5,
            pitch=1.2,
            output_file="output_custom.wav",
        )
        print(f"    已保存: output_custom.wav")
    except Exception as e:
        print(f"    错误: {e}")

    # 5. 使用指定语音合成
    if voices:
        print(f"\n[5] 使用指定语音 '{voices[0].name}' 合成...")
        try:
            result = engine.synthesize(
                "Using a specific voice.",
                voice=voices[0].name,
                output_file="output_voice.wav",
            )
            print(f"    已保存: output_voice.wav")
        except Exception as e:
            print(f"    错误: {e}")

    # 6. 获取引擎信息
    print("\n[6] 引擎信息...")
    info = engine.get_info()
    for key, value in info.items():
        print(f"    {key}: {value}")

    print("\n" + "=" * 50)
    print("示例完成！")
    print("=" * 50)


if __name__ == "__main__":
    main()
