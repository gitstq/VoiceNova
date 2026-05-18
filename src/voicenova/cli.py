"""
VoiceNova 命令行接口

提供命令行方式使用 VoiceNova TTS 引擎。

用法:
    voicenova speak "文本" [--voice VOICE] [--speed SPEED] [--output FILE] [--ssml]
    voicenova voices [--language LANG]
    voicenova batch --input INPUT_FILE --output-dir DIR [--format FMT]
    voicenova info
"""

import argparse
import logging
import os
import sys
from typing import List, Optional

from voicenova import __version__


def create_parser() -> argparse.ArgumentParser:
    """
    创建命令行参数解析器

    Returns:
        配置好的 ArgumentParser 实例
    """
    parser = argparse.ArgumentParser(
        prog="voicenova",
        description="VoiceNova - 轻量级跨平台本地TTS引擎",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  voicenova speak "你好，世界！"
  voicenova speak "Hello" --voice Alex --speed 1.2 --output hello.wav
  voicenova voices --language zh
  voicenova batch --input texts.txt --output-dir ./output
  voicenova info
        """,
    )

    parser.add_argument(
        "-v", "--version",
        action="version",
        version=f"VoiceNova {__version__}",
    )

    subparsers = parser.add_subparsers(
        dest="command",
        help="可用命令",
    )

    # speak 命令
    speak_parser = subparsers.add_parser(
        "speak",
        help="合成语音",
        description="将文本转换为语音并播放或保存为文件",
    )
    speak_parser.add_argument(
        "text",
        help="要合成的文本",
    )
    speak_parser.add_argument(
        "--voice", "-V",
        type=str,
        default=None,
        help="语音名称（默认使用系统默认语音）",
    )
    speak_parser.add_argument(
        "--speed", "-s",
        type=float,
        default=1.0,
        help="语速倍率（0.5 ~ 2.0，默认 1.0）",
    )
    speak_parser.add_argument(
        "--pitch", "-p",
        type=float,
        default=1.0,
        help="音调倍率（0.5 ~ 2.0，默认 1.0）",
    )
    speak_parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="输出文件路径（不指定则直接播放）",
    )
    speak_parser.add_argument(
        "--ssml",
        action="store_true",
        default=False,
        help="将输入文本作为 SSML 解析",
    )

    # voices 命令
    voices_parser = subparsers.add_parser(
        "voices",
        help="列出可用语音",
        description="列出当前系统上所有可用的 TTS 语音",
    )
    voices_parser.add_argument(
        "--language", "-l",
        type=str,
        default=None,
        help="按语言筛选（如 'zh', 'en'）",
    )

    # batch 命令
    batch_parser = subparsers.add_parser(
        "batch",
        help="批量合成语音",
        description="从文本文件批量合成语音",
    )
    batch_parser.add_argument(
        "--input", "-i",
        type=str,
        required=True,
        help="输入文本文件路径（每行一段文本）",
    )
    batch_parser.add_argument(
        "--output-dir", "-o",
        type=str,
        required=True,
        help="输出目录",
    )
    batch_parser.add_argument(
        "--voice", "-V",
        type=str,
        default=None,
        help="语音名称",
    )
    batch_parser.add_argument(
        "--speed", "-s",
        type=float,
        default=1.0,
        help="语速倍率",
    )
    batch_parser.add_argument(
        "--workers", "-w",
        type=int,
        default=3,
        help="最大并发线程数（默认 3）",
    )

    # info 命令
    subparsers.add_parser(
        "info",
        help="显示系统信息",
        description="显示 VoiceNova 引擎和系统信息",
    )

    return parser


def cmd_speak(args: argparse.Namespace) -> int:
    """
    执行 speak 命令

    Args:
        args: 命令行参数

    Returns:
        退出码（0 成功，非 0 失败）
    """
    from voicenova.engine import VoiceNova

    try:
        engine = VoiceNova(voice=args.voice, speed=args.speed, pitch=args.pitch)

        text = args.text
        if args.ssml:
            text = f"<speak>{text}</speak>"

        result = engine.speak(
            text=text,
            voice=args.voice,
            speed=args.speed,
            pitch=args.pitch,
            output_file=args.output,
        )

        if args.output:
            print(f"已保存到: {args.output}")
            print(f"格式: {result.format.value}, "
                  f"采样率: {result.sample_rate}Hz, "
                  f"大小: {result.size} 字节")
        else:
            if not result.is_empty:
                print("播放完成")
            else:
                print("未生成音频", file=sys.stderr)
                return 1

        return 0

    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        return 1


def cmd_voices(args: argparse.Namespace) -> int:
    """
    执行 voices 命令

    Args:
        args: 命令行参数

    Returns:
        退出码
    """
    from voicenova.engine import VoiceNova

    try:
        engine = VoiceNova()
        voices = engine.list_voices(language=args.language)

        if not voices:
            print("未找到可用的语音")
            return 1

        print(f"共 {len(voices)} 个可用语音:\n")
        print(f"{'名称':<30} {'语言':<12} {'性别':<10} {'后端':<20}")
        print("-" * 72)

        for voice in voices:
            print(
                f"{voice.name:<30} {voice.language:<12} "
                f"{voice.gender.value:<10} {voice.backend:<20}"
            )

        return 0

    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        return 1


def cmd_batch(args: argparse.Namespace) -> int:
    """
    执行 batch 命令

    Args:
        args: 命令行参数

    Returns:
        退出码
    """
    from voicenova.engine import VoiceNova

    try:
        # 读取输入文件
        if not os.path.exists(args.input):
            print(f"输入文件不存在: {args.input}", file=sys.stderr)
            return 1

        with open(args.input, "r", encoding="utf-8") as f:
            texts = [
                line.strip() for line in f
                if line.strip()
            ]

        if not texts:
            print("输入文件为空", file=sys.stderr)
            return 1

        print(f"共 {len(texts)} 段文本待处理")

        engine = VoiceNova(voice=args.voice, speed=args.speed)

        def progress_callback(index: int, total: int, text: str,
                              output_path: Optional[str]) -> None:
            status = "OK" if output_path else "FAIL"
            preview = text[:30] + "..." if len(text) > 30 else text
            print(f"  [{index + 1}/{total}] {status} - {preview}")

        results = engine.batch_synthesize(
            texts=texts,
            output_dir=args.output_dir,
            voice=args.voice,
            speed=args.speed,
            max_workers=args.workers,
            callback=progress_callback,
        )

        success = sum(1 for _, path in results if path)
        failed = len(results) - success

        print(f"\n完成: {success} 成功, {failed} 失败")
        print(f"输出目录: {args.output_dir}")

        return 0 if failed == 0 else 1

    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        return 1


def cmd_info(args: argparse.Namespace) -> int:
    """
    执行 info 命令

    Args:
        args: 命令行参数

    Returns:
        退出码
    """
    from voicenova.engine import VoiceNova
    from voicenova.utils import detect_platform

    try:
        engine = VoiceNova()
        info = engine.get_info()

        print("VoiceNova 系统信息")
        print("=" * 40)
        print(f"引擎版本:   {info['version']}")
        print(f"操作系统:   {info['platform']}")
        print(f"当前后端:   {info['backend']}")
        print(f"引擎状态:   {'可用' if info['available'] == 'True' else '不可用'}")

        if "voice_count" in info:
            print(f"可用语音:   {info['voice_count']} 个")

        # 显示 Python 版本
        print(f"Python:     {sys.version.split()[0]}")

        return 0

    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        return 1


def main(argv: Optional[List[str]] = None) -> int:
    """
    CLI 主入口函数

    Args:
        argv: 命令行参数列表（None 使用 sys.argv）

    Returns:
        退出码
    """
    parser = create_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        return 0

    # 配置日志
    logging.basicConfig(
        level=logging.WARNING,
        format="%(levelname)s: %(message)s",
    )

    # 命令分发
    command_handlers = {
        "speak": cmd_speak,
        "voices": cmd_voices,
        "batch": cmd_batch,
        "info": cmd_info,
    }

    handler = command_handlers.get(args.command)
    if handler:
        return handler(args)
    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())
