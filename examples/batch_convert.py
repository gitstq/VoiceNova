#!/usr/bin/env python3
"""
VoiceNova 批量转换示例

演示如何使用 VoiceNova 批量将文本文件转换为语音文件。
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from voicenova import VoiceNova


def main():
    """批量转换示例"""

    print("=" * 50)
    print("VoiceNova 批量转换示例")
    print("=" * 50)

    # 1. 准备文本数据
    texts = [
        "这是第一段文本，用于演示批量转换功能。",
        "这是第二段文本，VoiceNova 支持并发处理。",
        "这是第三段文本，批量转换可以显著提高效率。",
        "这是第四段文本，每段文本会保存为单独的文件。",
        "这是第五段文本，转换完成后会显示统计信息。",
    ]

    print(f"\n共 {len(texts)} 段文本待转换")

    # 2. 创建输出目录
    output_dir = os.path.join(os.path.dirname(__file__), "batch_output")
    os.makedirs(output_dir, exist_ok=True)
    print(f"输出目录: {output_dir}")

    # 3. 初始化引擎
    print("\n初始化引擎...")
    try:
        engine = VoiceNova()
        if not engine.is_available:
            print("当前平台无可用 TTS 后端")
            return
        print(f"后端: {engine.backend_name}")
    except Exception as e:
        print(f"初始化失败: {e}")
        return

    # 4. 定义进度回调
    def on_progress(index, total, text, output_path):
        """进度回调函数"""
        preview = text[:20] + "..." if len(text) > 20 else text
        status = "成功" if output_path else "失败"
        print(f"  [{index + 1}/{total}] {status} - {preview}")

    # 5. 执行批量转换
    print("\n开始批量转换...")
    try:
        results = engine.batch_synthesize(
            texts=texts,
            output_dir=output_dir,
            max_workers=2,
            callback=on_progress,
        )

        # 6. 统计结果
        success = sum(1 for _, path in results if path)
        failed = len(results) - success

        print(f"\n转换完成:")
        print(f"  成功: {success}")
        print(f"  失败: {failed}")
        print(f"  输出目录: {output_dir}")

        # 列出生成的文件
        print(f"\n生成的文件:")
        for text, path in results:
            if path:
                filename = os.path.basename(path)
                print(f"  - {filename}")

    except Exception as e:
        print(f"批量转换失败: {e}")

    print("\n" + "=" * 50)
    print("示例完成！")
    print("=" * 50)


if __name__ == "__main__":
    main()
