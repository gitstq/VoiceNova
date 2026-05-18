<p align="center">
  <img src="https://img.shields.io/badge/Version-1.0.0-blue.svg" alt="Version" />
  <img src="https://img.shields.io/badge/Python-3.8+-green.svg" alt="Python" />
  <img src="https://img.shields.io/badge/License-MIT-orange.svg" alt="License" />
  <img src="https://img.shields.io/badge/Platform-macOS%20%7C%20Linux%20%7C%20Windows-lightgrey.svg" alt="Platform" />
  <img src="https://img.shields.io/badge/Dependencies-Zero-success.svg" alt="Zero Dependencies" />
</p>

<h1 align="center">🔊 VoiceNova</h1>

<p align="center">
  <strong>Lightweight Cross-Platform Local TTS Engine</strong><br/>
  轻量级跨平台本地文本转语音引擎
</p>

<p align="center">
  <a href="#简体中文">简体中文</a> ·
  <a href="#繁體中文">繁體中文</a> ·
  <a href="#english">English</a>
</p>

---

<a id="简体中文"></a>

## 🇨🇳 简体中文

### 🎉 项目介绍

**VoiceNova** 是一款轻量级跨平台本地文本转语音（TTS）引擎。它能够将文本内容转换为自然流畅的语音输出，完全在本地运行，无需联网，充分保障用户隐私。

**解决的核心痛点：**
- 🔒 现有云端TTS服务存在隐私泄露风险，用户敏感数据需要上传至第三方服务器
- 📦 主流TTS库依赖庞大（如ONNX Runtime、PyTorch），安装复杂、占用资源多
- 🖥️ 不同操作系统的TTS接口差异巨大，开发者需要为每个平台单独适配
- 🎵 缺乏轻量级的音频后处理能力，生成音频后还需额外工具进行格式转换

**自研差异化亮点：**
- ✅ **真正零依赖** — 仅使用Python标准库，无需安装任何第三方包
- ✅ **智能平台适配** — 自动检测操作系统并选择最佳TTS后端
- ✅ **SSML标记支持** — 精确控制语速、音调、停顿等语音参数
- ✅ **内置音频后处理** — 音量归一化、格式转换、音频拼接一站式完成
- ✅ **双模式使用** — 既是Python库，也是命令行工具

### ✨ 核心特性

| 特性 | 说明 |
|------|------|
| 🌍 **跨平台支持** | 自动适配 macOS（`say`）、Linux（`espeak`）、Windows（SAPI5） |
| 📦 **零外部依赖** | 纯Python标准库实现，`pip install` 即可使用 |
| 🎤 **SSML解析** | 支持 `<prosody>`、`<break>`、`<emphasis>`、`<say-as>` 等标签 |
| 🔊 **音频后处理** | 音量归一化、采样率转换、声道转换、音频拼接 |
| ⚡ **批量处理** | 线程安全的批量合成引擎，支持进度回调 |
| 🖥️ **CLI工具** | 功能完整的命令行接口，支持管道操作 |
| 🧪 **高质量测试** | 87个单元测试，覆盖所有核心模块 |

### 🚀 快速开始

#### 环境要求

- **Python** >= 3.8
- **macOS**：系统内置 `say` 命令
- **Linux**：需安装 `espeak`（`sudo apt install espeak`）
- **Windows**：系统内置 SAPI5 语音引擎

#### 安装

```bash
# 从PyPI安装（推荐）
pip install voicenova

# 或从源码安装
git clone https://github.com/gitstq/VoiceNova.git
cd VoiceNova
pip install -e .
```

#### Python库使用

```python
from voicenova import VoiceNova

# 初始化引擎（自动检测平台）
engine = VoiceNova()

# 播放语音
engine.speak("你好，世界！")

# 保存为音频文件
engine.speak("Hello, World!", output_file="hello.wav")

# 自定义语音参数
engine.speak(
    "这是一段测试语音",
    voice="zh-CN",
    speed=1.2,    # 语速倍率
    pitch=0.9     # 音调倍率
)

# 列出所有可用语音
for voice in engine.list_voices():
    print(f"  {voice.name} | {voice.language} | {voice.gender}")
```

#### 命令行使用

```bash
# 播放语音
voicenova speak "你好，世界！"

# 保存为文件
voicenova speak "Hello" --output hello.wav --speed 1.2

# 使用SSML
voicenova speak "<speak><prosody rate='slow'>慢慢说</prosody></speak>" --ssml

# 列出可用语音
voicenova voices

# 批量转换
voicenova batch --input texts.txt --output-dir ./audio --format wav

# 查看系统信息
voicenova info
```

### 📖 详细使用指南

#### SSML语音合成标记

VoiceNova支持SSML（Speech Synthesis Markup Language），可以精确控制语音输出：

```python
from voicenova import VoiceNova

engine = VoiceNova()

ssml_text = """
<speak>
    欢迎使用 VoiceNova。
    <break time="500ms"/>
    <prosody rate="fast" pitch="high">
        这段话语速较快，音调较高。
    </prosody>
    <break time="300ms"/>
    <emphasis level="strong">
        这段话会被强调。
    </emphasis>
</speak>
"""

engine.speak(ssml_text, ssml=True)
```

#### 音频后处理

```python
from voicenova.audio import AudioProcessor

processor = AudioProcessor()

# 音量归一化
processor.normalize_volume("input.wav", "normalized.wav")

# 格式转换（采样率、位深、声道）
processor.convert_format(
    "input.wav", "output.wav",
    sample_rate=16000,
    sample_width=2,    # 16-bit
    channels=1         # 单声道
)

# 音频拼接
processor.concat_audio(["part1.wav", "part2.wav", "part3.wav"], "merged.wav")

# 获取音频时长
duration = processor.get_duration("audio.wav")
print(f"音频时长: {duration:.2f} 秒")
```

#### 批量处理

```python
from voicenova import VoiceNova

engine = VoiceNova()

texts = [
    "第一段文本内容",
    "第二段文本内容",
    "第三段文本内容",
]

# 批量合成，带进度回调
results = engine.batch_synthesize(
    texts,
    output_dir="./output",
    format="wav",
    callback=lambda i, total: print(f"进度: {i+1}/{total}")
)
```

### 💡 设计思路与迭代规划

**设计理念：**
- **简约至上**：零外部依赖，一个 `pip install` 搞定一切
- **平台无感**：开发者无需关心底层TTS引擎差异，统一API调用
- **可扩展性**：后端架构设计支持轻松添加新的TTS引擎

**技术选型原因：**
- Python标准库 `wave` 模块提供完整的WAV文件读写能力
- `subprocess` 模块实现跨平台命令调用，无需平台特定依赖
- `xml.etree.ElementTree` 提供轻量级SSML解析能力

**后续迭代计划：**
- [ ] 添加更多TTS后端（如Azure Cognitive Services、Google TTS可选后端）
- [ ] 支持更多音频格式输出（MP3、OGG、FLAC）
- [ ] 添加实时流式语音合成
- [ ] 开发Web界面
- [ ] 集成语音识别（STT）形成完整的语音工具链

### 📦 打包与部署指南

VoiceNova是纯Python工具库，无需打包为可执行文件。

```bash
# 安装为用户级工具
pip install --user voicenova

# 在虚拟环境中使用
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install voicenova

# 从源码安装最新版
pip install git+https://github.com/gitstq/VoiceNova.git
```

### 🤝 贡献指南

欢迎贡献代码！请遵循以下步骤：

1. Fork 本仓库
2. 创建特性分支：`git checkout -b feature/amazing-feature`
3. 提交更改：`git commit -m 'feat: add amazing feature'`
4. 推送分支：`git push origin feature/amazing-feature`
5. 提交 Pull Request

**提交规范：** 使用 Angular 提交格式（`feat:`、`fix:`、`docs:`、`refactor:`、`test:`、`chore:`）

### 📄 开源协议

本项目基于 [MIT License](LICENSE) 开源。

---

<a id="繁體中文"></a>

## 🇹🇼 繁體中文

### 🎉 專案介紹

**VoiceNova** 是一款輕量級跨平台本地文字轉語音（TTS）引擎。它能夠將文字內容轉換為自然流暢的語音輸出，完全在本地運行，無需連網，充分保障使用者隱私。

**解決的核心痛點：**
- 🔒 現有雲端TTS服務存在隱私洩露風險，使用者敏感資料需要上傳至第三方伺服器
- 📦 主流TTS函式庫依賴龐大（如ONNX Runtime、PyTorch），安裝複雜、佔用資源多
- 🖥️ 不同作業系統的TTS介面差異巨大，開發者需要為每個平台單獨適配
- 🎵 缺乏輕量級的音訊後處理能力，產生音訊後還需額外工具進行格式轉換

**自研差異化亮點：**
- ✅ **真正零依賴** — 僅使用Python標準函式庫，無需安裝任何第三方套件
- ✅ **智慧平台適配** — 自動偵測作業系統並選擇最佳TTS後端
- ✅ **SSML標記支援** — 精確控制語速、音調、停頓等語音參數
- ✅ **內建音訊後處理** — 音量歸一化、格式轉換、音訊拼接一站式完成
- ✅ **雙模式使用** — 既是Python函式庫，也是命令列工具

### ✨ 核心特性

| 特性 | 說明 |
|------|------|
| 🌍 **跨平台支援** | 自動適配 macOS（`say`）、Linux（`espeak`）、Windows（SAPI5） |
| 📦 **零外部依賴** | 純Python標準函式庫實現，`pip install` 即可使用 |
| 🎤 **SSML解析** | 支援 `<prosody>`、`<break>`、`<emphasis>`、`<say-as>` 等標籤 |
| 🔊 **音訊後處理** | 音量歸一化、取樣率轉換、聲道轉換、音訊拼接 |
| ⚡ **批次處理** | 執行緒安全的批次合成引擎，支援進度回呼 |
| 🖥️ **CLI工具** | 功能完整的命令列介面，支援管道操作 |
| 🧪 **高品質測試** | 87個單元測試，覆蓋所有核心模組 |

### 🚀 快速開始

#### 環境要求

- **Python** >= 3.8
- **macOS**：系統內建 `say` 命令
- **Linux**：需安裝 `espeak`（`sudo apt install espeak`）
- **Windows**：系統內建 SAPI5 語音引擎

#### 安裝

```bash
# 從PyPI安裝（推薦）
pip install voicenova

# 或從原始碼安裝
git clone https://github.com/gitstq/VoiceNova.git
cd VoiceNova
pip install -e .
```

#### Python函式庫使用

```python
from voicenova import VoiceNova

# 初始化引擎（自動偵測平台）
engine = VoiceNova()

# 播放語音
engine.speak("你好，世界！")

# 儲存為音訊檔案
engine.speak("Hello, World!", output_file="hello.wav")

# 自訂語音參數
engine.speak(
    "這是一段測試語音",
    voice="zh-TW",
    speed=1.2,    # 語速倍率
    pitch=0.9     # 音調倍率
)

# 列出所有可用語音
for voice in engine.list_voices():
    print(f"  {voice.name} | {voice.language} | {voice.gender}")
```

#### 命令列使用

```bash
# 播放語音
voicenova speak "你好，世界！"

# 儲存為檔案
voicenova speak "Hello" --output hello.wav --speed 1.2

# 使用SSML
voicenova speak "<speak><prosody rate='slow'>慢慢說</prosody></speak>" --ssml

# 列出可用語音
voicenova voices

# 批次轉換
voicenova batch --input texts.txt --output-dir ./audio --format wav

# 查看系統資訊
voicenova info
```

### 📖 詳細使用指南

#### SSML語音合成標記

VoiceNova支援SSML（Speech Synthesis Markup Language），可以精確控制語音輸出：

```python
from voicenova import VoiceNova

engine = VoiceNova()

ssml_text = """
<speak>
    歡迎使用 VoiceNova。
    <break time="500ms"/>
    <prosody rate="fast" pitch="high">
        這段話語速較快，音調較高。
    </prosody>
    <break time="300ms"/>
    <emphasis level="strong">
        這段話會被強調。
    </emphasis>
</speak>
"""

engine.speak(ssml_text, ssml=True)
```

#### 音訊後處理

```python
from voicenova.audio import AudioProcessor

processor = AudioProcessor()

# 音量歸一化
processor.normalize_volume("input.wav", "normalized.wav")

# 格式轉換（取樣率、位深度、聲道）
processor.convert_format(
    "input.wav", "output.wav",
    sample_rate=16000,
    sample_width=2,    # 16-bit
    channels=1         # 單聲道
)

# 音訊拼接
processor.concat_audio(["part1.wav", "part2.wav", "part3.wav"], "merged.wav")

# 取得音訊時長
duration = processor.get_duration("audio.wav")
print(f"音訊時長: {duration:.2f} 秒")
```

#### 批次處理

```python
from voicenova import VoiceNova

engine = VoiceNova()

texts = [
    "第一段文字內容",
    "第二段文字內容",
    "第三段文字內容",
]

# 批次合成，帶進度回呼
results = engine.batch_synthesize(
    texts,
    output_dir="./output",
    format="wav",
    callback=lambda i, total: print(f"進度: {i+1}/{total}")
)
```

### 💡 設計思路與迭代規劃

**設計理念：**
- **簡約至上**：零外部依賴，一個 `pip install` 搞定一切
- **平台無感**：開發者無需關心底層TTS引擎差異，統一API呼叫
- **可擴展性**：後端架構設計支援輕鬆新增新的TTS引擎

**後續迭代計畫：**
- [ ] 新增更多TTS後端（如Azure Cognitive Services、Google TTS可選後端）
- [ ] 支援更多音訊格式輸出（MP3、OGG、FLAC）
- [ ] 新增即時串流語音合成
- [ ] 開發Web介面
- [ ] 整合語音辨識（STT）形成完整的語音工具鏈

### 📦 打包與部署指南

VoiceNova是純Python工具函式庫，無需打包為可執行檔。

```bash
# 安裝為使用者級工具
pip install --user voicenova

# 在虛擬環境中使用
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install voicenova

# 從原始碼安裝最新版
pip install git+https://github.com/gitstq/VoiceNova.git
```

### 🤝 貢獻指南

歡迎貢獻程式碼！請遵循以下步驟：

1. Fork 本倉庫
2. 建立特性分支：`git checkout -b feature/amazing-feature`
3. 提交變更：`git commit -m 'feat: add amazing feature'`
4. 推送分支：`git push origin feature/amazing-feature`
5. 提交 Pull Request

**提交規範：** 使用 Angular 提交格式（`feat:`、`fix:`、`docs:`、`refactor:`、`test:`、`chore:`）

### 📄 開源協議

本專案基於 [MIT License](LICENSE) 開源。

---

<a id="english"></a>

## 🇬🇧 English

### 🎉 Introduction

**VoiceNova** is a lightweight cross-platform local Text-to-Speech (TTS) engine. It converts text content into natural, fluent speech output, running entirely on your local machine with no internet connection required — ensuring complete privacy.

**Core Problems Solved:**
- 🔒 Cloud-based TTS services pose privacy risks by requiring sensitive data to be uploaded to third-party servers
- 📦 Mainstream TTS libraries have heavy dependencies (ONNX Runtime, PyTorch), making installation complex and resource-intensive
- 🖥️ TTS interfaces vary significantly across operating systems, requiring platform-specific adaptation
- 🎵 Lack of lightweight audio post-processing — generated audio often requires additional tools for format conversion

**Differentiated Advantages:**
- ✅ **Truly Zero Dependencies** — Built entirely with Python standard library, no third-party packages needed
- ✅ **Smart Platform Adaptation** — Automatically detects OS and selects the optimal TTS backend
- ✅ **SSML Support** — Fine-grained control over speech rate, pitch, pauses, and emphasis
- ✅ **Built-in Audio Post-Processing** — Volume normalization, format conversion, and audio concatenation in one place
- ✅ **Dual-Mode Usage** — Works as both a Python library and a command-line tool

### ✨ Core Features

| Feature | Description |
|---------|-------------|
| 🌍 **Cross-Platform** | Auto-adapts to macOS (`say`), Linux (`espeak`), Windows (SAPI5) |
| 📦 **Zero Dependencies** | Pure Python standard library, ready with just `pip install` |
| 🎤 **SSML Parsing** | Supports `<prosody>`, `<break>`, `<emphasis>`, `<say-as>` tags |
| 🔊 **Audio Post-Processing** | Volume normalization, sample rate conversion, channel conversion, concatenation |
| ⚡ **Batch Processing** | Thread-safe batch synthesis engine with progress callbacks |
| 🖥️ **CLI Tool** | Full-featured command-line interface with pipe support |
| 🧪 **Well-Tested** | 87 unit tests covering all core modules |

### 🚀 Quick Start

#### Requirements

- **Python** >= 3.8
- **macOS**: Built-in `say` command
- **Linux**: Install `espeak` (`sudo apt install espeak`)
- **Windows**: Built-in SAPI5 speech engine

#### Installation

```bash
# Install from PyPI (recommended)
pip install voicenova

# Or install from source
git clone https://github.com/gitstq/VoiceNova.git
cd VoiceNova
pip install -e .
```

#### Python Library Usage

```python
from voicenova import VoiceNova

# Initialize engine (auto-detects platform)
engine = VoiceNova()

# Speak text aloud
engine.speak("Hello, World!")

# Save to audio file
engine.speak("Hello, World!", output_file="hello.wav")

# Custom voice parameters
engine.speak(
    "This is a test",
    voice="en-US",
    speed=1.2,    # Speech rate multiplier
    pitch=0.9     # Pitch multiplier
)

# List all available voices
for voice in engine.list_voices():
    print(f"  {voice.name} | {voice.language} | {voice.gender}")
```

#### Command-Line Usage

```bash
# Speak text aloud
voicenova speak "Hello, World!"

# Save to file
voicenova speak "Hello" --output hello.wav --speed 1.2

# Use SSML
voicenova speak "<speak><prosody rate='slow'>Speak slowly</prosody></speak>" --ssml

# List available voices
voicenova voices

# Batch conversion
voicenova batch --input texts.txt --output-dir ./audio --format wav

# Show system info
voicenova info
```

### 📖 Detailed Usage Guide

#### SSML Speech Synthesis Markup

VoiceNova supports SSML (Speech Synthesis Markup Language) for precise control over speech output:

```python
from voicenova import VoiceNova

engine = VoiceNova()

ssml_text = """
<speak>
    Welcome to VoiceNova.
    <break time="500ms"/>
    <prosody rate="fast" pitch="high">
        This part is faster and higher in pitch.
    </prosody>
    <break time="300ms"/>
    <emphasis level="strong">
        This part is emphasized.
    </emphasis>
</speak>
"""

engine.speak(ssml_text, ssml=True)
```

#### Audio Post-Processing

```python
from voicenova.audio import AudioProcessor

processor = AudioProcessor()

# Normalize volume
processor.normalize_volume("input.wav", "normalized.wav")

# Format conversion (sample rate, bit depth, channels)
processor.convert_format(
    "input.wav", "output.wav",
    sample_rate=16000,
    sample_width=2,    # 16-bit
    channels=1         # Mono
)

# Concatenate audio files
processor.concat_audio(["part1.wav", "part2.wav", "part3.wav"], "merged.wav")

# Get audio duration
duration = processor.get_duration("audio.wav")
print(f"Duration: {duration:.2f} seconds")
```

#### Batch Processing

```python
from voicenova import VoiceNova

engine = VoiceNova()

texts = [
    "First text content",
    "Second text content",
    "Third text content",
]

# Batch synthesis with progress callback
results = engine.batch_synthesize(
    texts,
    output_dir="./output",
    format="wav",
    callback=lambda i, total: print(f"Progress: {i+1}/{total}")
)
```

### 💡 Design Philosophy & Roadmap

**Design Principles:**
- **Simplicity First**: Zero external dependencies — one `pip install` is all you need
- **Platform Agnostic**: Developers don't need to worry about underlying TTS engine differences
- **Extensibility**: Backend architecture designed for easy addition of new TTS engines

**Why These Tech Choices:**
- Python standard library `wave` module provides complete WAV file read/write capabilities
- `subprocess` module enables cross-platform command invocation without platform-specific dependencies
- `xml.etree.ElementTree` offers lightweight SSML parsing

**Roadmap:**
- [ ] Add more TTS backends (Azure Cognitive Services, Google TTS as optional backends)
- [ ] Support more audio output formats (MP3, OGG, FLAC)
- [ ] Real-time streaming speech synthesis
- [ ] Web UI development
- [ ] Integrate Speech-to-Text (STT) for a complete voice toolkit

### 📦 Packaging & Deployment

VoiceNova is a pure Python library — no executable packaging needed.

```bash
# Install as user-level tool
pip install --user voicenova

# Use in a virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install voicenova

# Install latest from source
pip install git+https://github.com/gitstq/VoiceNova.git
```

### 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork this repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Commit your changes: `git commit -m 'feat: add amazing feature'`
4. Push to the branch: `git push origin feature/amazing-feature`
5. Submit a Pull Request

**Commit Convention:** Use Angular commit format (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`)

### 📄 License

This project is licensed under the [MIT License](LICENSE).

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>
