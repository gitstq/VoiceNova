# VoiceNova

轻量级跨平台本地TTS（文本转语音）引擎。

> 零外部依赖，自动适配 macOS、Linux 和 Windows 平台。

## 安装

```bash
pip install voicenova
```

## 快速开始

```python
from voicenova import VoiceNova

engine = VoiceNova()

# 播放语音
engine.speak("你好，世界！")

# 保存为文件
engine.speak("Hello, World!", output_file="output.wav")

# 列出可用语音
for voice in engine.list_voices():
    print(f"{voice.name} ({voice.language})")
```

## 命令行使用

```bash
# 播放语音
voicenova speak "你好，世界！"

# 保存为文件
voicenova speak "Hello" --output hello.wav

# 列出可用语音
voicenova voices

# 查看系统信息
voicenova info
```

## 特性

- 零外部依赖，仅使用 Python 标准库
- 自动检测平台并选择最佳 TTS 后端
- 支持 SSML（语音合成标记语言）
- 支持批量文本转换
- 线程安全的批量处理
- 音频后处理（归一化、格式转换、拼接）

## 许可证

MIT License
