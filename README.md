# Git AI Commit - 智能Git提交消息生成器

基于AI自动分析代码变更并生成规范commit消息的工具，支持代码规范化。

## ✨ 特性

- 🤖 **智能分析** - 自动分析代码变更类型和范围
- 📝 **规范格式** - 遵循Conventional Commits规范
- 🔄 **无缝集成** - 通过git hook透明集成，无需改变工作流
- ⚙️ **高度配置** - 支持自定义API、模型参数和commit类型
- 🌐 **双语支持** - 支持中英文commit消息

## 🚀 快速开始

### 安装

```bash
# 克隆项目
git clone https://github.com/meilizz/git-ai-commit.git git-ai-commit
cd git-ai-commit

# 全局安装
./install.sh --global
```

### 配置API密钥

编辑配置文件：
```bash
# 全局配置
vim ~/.git-ai-commit/config.json
```

添加你的API密钥：
```json
{
    "api_key": "your-claude-api-key-here",
    "model": "claude-3-5-sonnet"
}
```

### 使用

安装完成后，正常使用git即可：

```bash
# 添加文件到暂存区
git add .

# 提交时自动生成commit消息
git commit
```

系统会自动生成类似的消息：
```
feat(auth): add OAuth2 login integration

- implement OAuth2 authentication flow
- add user session management

fix(api): handle null response in user service

- add null check for user data
- improve error handling logic
```

## 📁 项目结构

```
git-ai-commit/
├── ai-commit.py          # 核心分析逻辑
├── prepare-commit-msg    # Git hook脚本
├── install.sh           # 安装脚本
├── config.json          # 配置文件模板
└── README.md            # 使用说明
```

## ⚙️ 配置说明

### 基础配置

```json
{
    "api_url": "https://api.anthropic.com/v1/messages",
    "api_key": "your-api-key",
    "model": "claude-3-5-sonnet",
    "language": "zh",
    "max_tokens": 100,
    "temperature": 0.3
}
```

**注意：** 当前版本仅支持Claude API，使用Anthropic的消息格式。如需支持其他AI服务，请修改代码中的API调用逻辑。

### 自定义commit类型

```json
{
    "commit_types": {
        "feat": "新功能",
        "fix": "修复bug",
        "docs": "文档更新",
        "style": "代码格式修改",
        "refactor": "重构代码",
        "perf": "性能优化",
        "test": "测试相关",
        "build": "构建相关",
        "ci": "CI/CD相关",
        "chore": "其他修改"
    }
}
```

## 🛠️ 命令行工具

全局安装后可使用`git-ai-commit`命令：

```bash
# 为当前仓库安装hook
git-ai-commit install

# 编辑全局配置
git-ai-commit config

# 测试当前仓库的消息生成
git-ai-commit test
```

## 📋 安装选项

### 全局安装
- 安装位置：`~/.git-ai-commit/`
- 作用范围：所有新建的git仓库
- 命令：`./install.sh --global`

## 🔧 工作原理

1. **触发时机** - 执行`git commit`时自动触发prepare-commit-msg hook
2. **变更分析** - 获取暂存区文件变更和diff内容
3. **智能分类** - 根据文件类型、修改内容判断commit类型
4. **增强分析** - 可选调用API生成更精确的描述
5. **消息生成** - 输出符合Conventional Commits格式的消息

## 📊 Commit类型识别

| 变更类型 | 识别规则 | 示例 |
|---------|---------|------|
| feat | 新增文件较多 | 新功能开发 |
| fix | 修改现有文件 | Bug修复 |
| docs | 仅修改文档文件 | README更新 |
| test | 修改测试文件 | 单元测试 |
| build | 修改构建配置 | package.json |
| style | 修改样式文件 | CSS更新 |

## 🔄 备用机制

- **无API密钥** - 使用规则引擎生成基础消息
- **API失败** - 自动降级到本地规则
- **无网络** - 完全离线工作
- **异常情况** - 生成默认消息确保commit正常进行

## 🚫 跳过条件

以下情况会跳过生成：
- Merge commit
- Amend commit
- 已有commit消息
- 无暂存区变更

## 📝 使用建议

### 1. 统一配置
创建配置模板，确保commit格式一致。

### 2. 自定义规则
根据项目特点调整commit_types配置。

### 3. Hook备份
工具会自动备份现有hook为`.backup`文件。

## 🔍 故障排查

### Hook不生效
```bash
# 检查hook文件权限
ls -la .git/hooks/prepare-commit-msg

# 手动测试脚本
python3 ~/.git-ai-commit/ai-commit.py
```

### API调用失败
```bash
# 检查配置文件
cat ~/.git-ai-commit/config.json

# 测试API连接
curl -X POST https://api.anthropic.com/v1/messages \
  -H "x-api-key: your-api-key" \
  -H "Content-Type: application/json" \
  -d '{"model":"claude-3-5-sonnet","max_tokens":10,"messages":[{"role":"user","content":"test"}]}'
```

### 依赖问题
```bash
# 安装Python依赖
pip3 install requests

# 检查Python版本
python3 --version
```

## 🔄 卸载

```bash
# 完全卸载
./install.sh --uninstall

# 或手动清理
rm -rf ~/.git-ai-commit
rm ~/.local/bin/git-ai-commit
git config --global --unset init.templateDir
```

## 🤝 贡献

欢迎提交Issue和Pull Request！

## 📄 许可证

MIT License
