#!/bin/bash
# Git AI Commit 安装脚本

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

check_dependencies() {
    echo "检查依赖..."

    # 检查Python3
    if ! command -v python3 >/dev/null 2>&1; then
        print_error "Python3未找到，请先安装Python3"
        exit 1
    fi
    print_success "Python3 已安装"

    # 检查git
    if ! command -v git >/dev/null 2>&1; then
        print_error "Git未找到，请先安装Git"
        exit 1
    fi
    print_success "Git 已安装"

    # 检查requests库
    if ! python3 -c "import requests" 2>/dev/null; then
        print_warning "requests库未安装，正在安装..."
        pip3 install requests || print_warning "requests安装失败，API功能可能不可用"
    fi
}

install_global() {
    echo "开始全局安装..."

    INSTALL_DIR="$HOME/.git-ai-commit"

    # 创建安装目录
    mkdir -p "$INSTALL_DIR"

    # 复制文件
    cp "$SCRIPT_DIR/ai-commit.py" "$INSTALL_DIR/"
    cp "$SCRIPT_DIR/prepare-commit-msg" "$INSTALL_DIR/"

    # 设置执行权限
    chmod +x "$INSTALL_DIR/ai-commit.py"
    chmod +x "$INSTALL_DIR/prepare-commit-msg"

    # 创建默认配置文件
    if [ ! -f "$INSTALL_DIR/config.json" ]; then
        cp "$SCRIPT_DIR/config.json" "$INSTALL_DIR/" 2>/dev/null || create_default_config "$INSTALL_DIR/config.json"
    fi

    # 设置全局git模板目录
    TEMPLATE_DIR="$INSTALL_DIR/template"
    mkdir -p "$TEMPLATE_DIR/hooks"
    cp "$INSTALL_DIR/prepare-commit-msg" "$TEMPLATE_DIR/hooks/"

    # 配置git使用模板目录
    git config --global init.templateDir "$TEMPLATE_DIR"

    print_success "全局安装完成！"
    echo ""
    echo "配置步骤："
    echo "1. 编辑配置文件: $INSTALL_DIR/config.json"
    echo "2. 设置API密钥"
    echo "3. 对于新项目: git init 时会自动应用hook"
    echo "4. 对于现有项目: 运行 'git-ai-commit install' 安装hook"

    # 创建命令行工具
    create_cli_tool
}

install_project() {
    echo "开始项目安装..."

    # 检查是否在git仓库中
    if ! git rev-parse --git-dir >/dev/null 2>&1; then
        print_error "当前目录不是git仓库"
        exit 1
    fi

    GIT_DIR=$(git rev-parse --git-dir)
    HOOKS_DIR="$GIT_DIR/hooks"
    PROJECT_CONFIG_DIR=".git-ai-commit"

    # 创建项目配置目录
    mkdir -p "$PROJECT_CONFIG_DIR"

    # 复制文件到项目目录
    cp "$SCRIPT_DIR/ai-commit.py" "$PROJECT_CONFIG_DIR/"

    # 复制配置文件
    if [ ! -f "$PROJECT_CONFIG_DIR/config.json" ]; then
        cp "$SCRIPT_DIR/config.json" "$PROJECT_CONFIG_DIR/" 2>/dev/null || create_default_config "$PROJECT_CONFIG_DIR/config.json"
    fi

    # 安装hook
    mkdir -p "$HOOKS_DIR"

    if [ -f "$HOOKS_DIR/prepare-commit-msg" ]; then
        print_warning "prepare-commit-msg hook已存在，备份为prepare-commit-msg.backup"
        mv "$HOOKS_DIR/prepare-commit-msg" "$HOOKS_DIR/prepare-commit-msg.backup"
    fi

    cp "$SCRIPT_DIR/prepare-commit-msg" "$HOOKS_DIR/"
    chmod +x "$HOOKS_DIR/prepare-commit-msg"

    print_success "项目安装完成！"
    echo ""
    echo "配置文件位置: $PROJECT_CONFIG_DIR/config.json"
    echo "现在可以使用 'git commit' 自动生成commit消息"
}

create_default_config() {
    local config_file="$1"
    cat > "$config_file" << 'EOF'
{
    "api_url": "https://api.openai.com/v1/chat/completions",
    "api_key": "",
    "model": "gpt-3.5-turbo",
    "language": "zh",
    "max_tokens": 100,
    "temperature": 0.3,
    "signed_off_by": true,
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
EOF
}

create_cli_tool() {
    local cli_script="$HOME/.local/bin/git-ai-commit"
    mkdir -p "$(dirname "$cli_script")"

    cat > "$cli_script" << 'EOF'
#!/bin/bash
# Git AI Commit CLI工具

case "$1" in
    "install")
        if [ -f "$HOME/.git-ai-commit/prepare-commit-msg" ]; then
            if git rev-parse --git-dir >/dev/null 2>&1; then
                GIT_DIR=$(git rev-parse --git-dir)
                HOOKS_DIR="$GIT_DIR/hooks"
                mkdir -p "$HOOKS_DIR"

                if [ -f "$HOOKS_DIR/prepare-commit-msg" ]; then
                    echo "备份现有hook..."
                    mv "$HOOKS_DIR/prepare-commit-msg" "$HOOKS_DIR/prepare-commit-msg.backup"
                fi

                cp "$HOME/.git-ai-commit/prepare-commit-msg" "$HOOKS_DIR/"
                chmod +x "$HOOKS_DIR/prepare-commit-msg"
                echo "✓ Hook安装完成"
            else
                echo "✗ 当前目录不是git仓库"
                exit 1
            fi
        else
            echo "✗ 请先运行全局安装"
            exit 1
        fi
        ;;
    "config")
        if [ -f "$HOME/.git-ai-commit/config.json" ]; then
            ${EDITOR:-nano} "$HOME/.git-ai-commit/config.json"
        else
            echo "✗ 配置文件不存在，请先运行全局安装"
        fi
        ;;
    "test")
        if [ -f "$HOME/.git-ai-commit/ai-commit.py" ]; then
            python3 "$HOME/.git-ai-commit/ai-commit.py"
        else
            echo "✗ 脚本不存在，请先运行安装"
        fi
        ;;
    *)
        echo "Git AI Commit 工具"
        echo ""
        echo "用法:"
        echo "  git-ai-commit install  - 为当前仓库安装hook"
        echo "  git-ai-commit config   - 编辑配置文件"
        echo "  git-ai-commit test     - 测试当前仓库的commit消息生成"
        ;;
esac
EOF

    chmod +x "$cli_script"

    # 检查PATH中是否包含~/.local/bin
    if [[ ":$PATH:" != *":$HOME/.local/bin:"* ]]; then
        print_warning "请将 ~/.local/bin 添加到PATH环境变量"
        echo "echo 'export PATH=\"\$HOME/.local/bin:\$PATH\"' >> ~/.bashrc"
    fi
}

uninstall() {
    echo "开始卸载..."

    # 删除全局文件
    if [ -d "$HOME/.git-ai-commit" ]; then
        rm -rf "$HOME/.git-ai-commit"
        print_success "删除全局配置目录"
    fi

    # 删除CLI工具
    if [ -f "$HOME/.local/bin/git-ai-commit" ]; then
        rm "$HOME/.local/bin/git-ai-commit"
        print_success "删除CLI工具"
    fi

    # 重置git配置
    git config --global --unset init.templateDir 2>/dev/null || true

    print_success "卸载完成"
}

show_usage() {
    echo "Git AI Commit 安装脚本"
    echo ""
    echo "用法:"
    echo "  ./install.sh [选项]"
    echo ""
    echo "选项:"
    echo "  -g, --global    全局安装"
    echo "  -u, --uninstall 卸载"
    echo "  -h, --help      显示帮助"
    echo ""
    echo "示例:"
    echo "  ./install.sh --global    # 全局安装"
}

main() {
    check_dependencies

    case "${1:-}" in
        "-g"|"--global")
            install_global
            ;;
        "-p"|"--project")
            install_project
            ;;
        "-u"|"--uninstall")
            uninstall
            ;;
        "-h"|"--help"|"")
            show_usage
            ;;
        *)
            print_error "未知选项: $1"
            show_usage
            exit 1
            ;;
    esac
}

main "$@"
