# 贡献指南

感谢你对 VoiceNova 项目的关注！本文档将帮助你了解如何为项目做出贡献。

## 行为准则

请确保你的行为尊重他人，保持友好和建设性的态度。

## 如何贡献

### 报告 Bug

1. 在 GitHub Issues 中搜索是否已有相同的 Bug 报告
2. 如果没有，创建一个新的 Issue，包含以下信息：
   - 问题描述
   - 复现步骤
   - 期望行为
   - 实际行为
   - 系统信息（操作系统、Python 版本等）

### 提交代码

1. Fork 本仓库
2. 创建特性分支：`git checkout -b feature/your-feature-name`
3. 提交更改：`git commit -m 'Add some feature'`
4. 推送分支：`git push origin feature/your-feature-name`
5. 创建 Pull Request

### 开发环境设置

```bash
# 克隆仓库
git clone https://github.com/your-username/voicenova.git
cd voicenova

# 安装开发模式（可编辑安装）
pip install -e .

# 运行测试
python -m pytest tests/

# 运行特定测试
python -m pytest tests/test_engine.py
```

### 代码规范

- 遵循 PEP 8 编码规范
- 所有公共函数和方法应包含文档字符串
- 类型注解优先
- 保持零外部依赖的原则

### 提交信息规范

使用语义化提交信息：

- `feat:` 新功能
- `fix:` Bug 修复
- `docs:` 文档更新
- `refactor:` 代码重构
- `test:` 测试相关
- `chore:` 构建/工具相关

示例：
```
feat(linux): add pico2wave backend support
fix(windows): handle SAPI5 COM initialization error
docs: update README with new CLI examples
```

### 测试要求

- 所有新功能必须包含对应的单元测试
- 测试应使用 `unittest` 框架
- 使用 `unittest.mock` 模拟外部依赖（如 subprocess 调用）
- 确保所有测试通过后再提交 Pull Request

## 项目结构

```
voicenova/
├── src/voicenova/       # 源代码
│   ├── engine.py        # 核心 TTS 引擎
│   ├── backends/        # 平台后端实现
│   ├── audio.py         # 音频后处理
│   ├── ssml.py          # SSML 解析器
│   ├── cli.py           # 命令行接口
│   ├── models.py        # 数据模型
│   └── utils.py         # 工具函数
├── tests/               # 测试文件
└── examples/            # 使用示例
```

## 问题与讨论

如有任何问题或建议，请在 GitHub Issues 中提出。

## 许可证

贡献的代码将采用 MIT 许可证。
