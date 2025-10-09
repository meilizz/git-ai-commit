#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Git AI Commit Message Generator
自动分析git变更并生成规范的commit消息
"""

import os
import re
import sys
import json
import subprocess
from typing import Dict, List, Tuple, Optional
import requests
from pathlib import Path

class GitAICommit:
    def __init__(self, config_path: str = None):
        self.config_path = config_path or os.path.expanduser("~/.git-ai-commit/config.json")
        self.config = self.load_config()

    def load_config(self) -> Dict:
        """加载配置文件"""
        default_config = {
            "api_url": "https://api.anthropic.com/v1/messages",
            "api_key": "",
            "model": "claude-3-5-sonnet	",
            "language": "zh",
            "max_tokens": 100,
            "temperature": 0.3,
            "signed_off_by": True,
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

        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    user_config = json.load(f)
                    default_config.update(user_config)
            return default_config
        except Exception as e:
            print(f"配置文件加载失败: {e}")
            return default_config

    def get_staged_changes(self) -> Tuple[str, List[str]]:
        """获取暂存区的变更信息"""
        try:
            # 获取文件列表
            result = subprocess.run(['git', 'diff', '--cached', '--name-status'],
                                  capture_output=True, text=True, check=True,
                                  encoding='utf-8')
            files = result.stdout.strip().split('\n') if result.stdout.strip() else []

            # 获取详细diff
            result = subprocess.run(['git', 'diff', '--cached'],
                                  capture_output=True, text=True, check=True,
                                  encoding='utf-8')
            diff_content = result.stdout

            return diff_content, files
        except subprocess.CalledProcessError as e:
            print(f"获取git变更失败: {e}")
            return "", []

    def get_git_user_signature(self) -> str:
        """获取Git用户签名信息用于Signed-off-by"""
        try:
            # 获取git用户名和邮箱
            name_result = subprocess.run(['git', 'config', 'user.name'],
                                       capture_output=True, text=True, check=True,
                                       encoding='utf-8')
            email_result = subprocess.run(['git', 'config', 'user.email'],
                                        capture_output=True, text=True, check=True,
                                        encoding='utf-8')

            name = name_result.stdout.strip()
            email = email_result.stdout.strip()

            if name and email:
                return f"Signed-off-by: {name} <{email}>"
            else:
                print("警告: Git用户名或邮箱未配置，跳过Signed-off-by")
                return ""
        except subprocess.CalledProcessError:
            print("警告: 无法获取Git用户信息，跳过Signed-off-by")
            return ""

    def analyze_changes(self, diff_content: str, files: List[str]) -> Dict:
        """分析代码变更"""
        if not diff_content or not files:
            return {"type": "chore", "scope": "", "description": "空提交"}

        analysis = {
            "files": [],
            "file_types": set(),
            "operations": {"added": 0, "modified": 0, "deleted": 0},
            "changes": {"additions": 0, "deletions": 0}
        }

        # 分析文件变更
        for file_line in files:
            if not file_line:
                continue
            parts = file_line.split('\t')
            if len(parts) >= 2:
                status, filename = parts[0], parts[1]
                analysis["files"].append({"status": status, "name": filename})

                # 统计操作类型
                if status == 'A':
                    analysis["operations"]["added"] += 1
                elif status == 'M':
                    analysis["operations"]["modified"] += 1
                elif status == 'D':
                    analysis["operations"]["deleted"] += 1

                # 分析文件类型
                ext = Path(filename).suffix.lower()
                if ext:
                    analysis["file_types"].add(ext)

        # 统计增删行数
        for line in diff_content.split('\n'):
            if line.startswith('+') and not line.startswith('+++'):
                analysis["changes"]["additions"] += 1
            elif line.startswith('-') and not line.startswith('---'):
                analysis["changes"]["deletions"] += 1

        return analysis

    def determine_commit_type(self, analysis: Dict) -> str:
        """根据分析结果确定commit类型"""
        files = analysis.get("files", [])
        file_types = analysis.get("file_types", set())
        operations = analysis.get("operations", {})

        # 新文件较多，可能是新功能
        if operations.get("added", 0) > 0:
            return "feat"

        # 只有文档文件
        if file_types and all(ext in ['.md', '.txt', '.rst'] for ext in file_types):
            return "docs"

        # 只有测试文件
        if any('test' in f["name"].lower() or 'spec' in f["name"].lower() for f in files):
            return "test"

        # 配置文件修改
        if any(f["name"] in ['package.json', 'Cargo.toml', 'requirements.txt', 'pom.xml'] for f in files):
            return "build"

        # 样式文件
        if file_types and all(ext in ['.css', '.scss', '.less'] for ext in file_types):
            return "style"

        # 默认为修复
        return "fix"

    def generate_scope(self, analysis: Dict) -> str:
        """生成作用域"""
        files = analysis.get("files", [])
        if not files:
            return ""

        # 提取目录或模块名
        dirs = set()
        for file_info in files:
            path_parts = file_info["name"].split('/')
            if len(path_parts) > 1:
                dirs.add(path_parts[0])

        if len(dirs) == 1:
            return dirs.pop()
        elif len(dirs) <= 3:
            return ",".join(sorted(dirs))
        else:
            return ""

    def call_ai_api(self, prompt: str) -> Optional[str]:
        """调用AI API生成commit消息"""
        if not self.config.get("api_key"):
            print("警告: 未配置API密钥，使用规则生成")
            return None

        headers = {
            "x-api-key": self.config["api_key"],
            "Content-Type": "application/json"
        }

        # 根据配置的语言设置提示词
        language = self.config.get("language", "zh")
        if language == "en":
            system_prompt = "You are a professional Git commit message generator. Generate concise, standard commit messages based on code changes. Use conventional commits format: type(scope): description\n\n1. main implementation logic points\n\nDo not wrap the output in code blocks or backticks."
        else:
            system_prompt = "你是一个专业的Git提交消息生成助手。请根据代码变更生成简洁、规范的commit消息。使用conventional commits格式: type(scope): description\n\n1. 主要实现逻辑要点\n\n请不要在输出上下加```代码块标记。"

        full_prompt = f"{system_prompt}\n\n{prompt}"

        data = {
            "model": self.config["model"],
            "max_tokens": self.config["max_tokens"],
            "messages": [
                {
                    "role": "user",
                    "content": full_prompt
                }
            ]
        }

        try:
            response = requests.post(self.config["api_url"],
                                   headers=headers,
                                   json=data,
                                   timeout=30)
            response.raise_for_status()

            result = response.json()
            # 处理Claude API响应格式
            if "content" in result and result["content"]:
                for content_item in result["content"]:
                    if content_item.get("type") == "text" and "text" in content_item:
                        return content_item["text"].strip()
            elif "text" in result:
                return result["text"].strip()
            else:
                print(f"未知的响应格式，使用默认消息")
                return None
        except Exception as e:
            print(f"AI API调用失败: {e}")
            return None

    def generate_commit_message(self) -> str:
        """生成commit消息"""
        diff_content, files = self.get_staged_changes()
        if not diff_content and not files:
            empty_commit = "chore: empty commit"
            return self.add_signed_off_by(empty_commit)

        analysis = self.analyze_changes(diff_content, files)
        commit_type = self.determine_commit_type(analysis)
        scope = self.generate_scope(analysis)

        # 构建AI提示
        language = self.config.get("language", "zh")
        if language == "en":
            prompt = f"""
Analyze the following Git changes and generate a commit message:

Files changed:
{json.dumps([f["name"] for f in analysis["files"]], ensure_ascii=False)}

Change statistics:
- Files added: {analysis["operations"]["added"]}
- Files modified: {analysis["operations"]["modified"]}
- Files deleted: {analysis["operations"]["deleted"]}
- Lines added: {analysis["changes"]["additions"]}
- Lines deleted: {analysis["changes"]["deletions"]}

Diff snippet (first 500 characters):
{diff_content[:500]}

Generate a concise commit message in format: type(scope): description

Use numbered list (1. 2. 3.) instead of dashes (-) for implementation details and code changes.

Type priority: feat > fix > refactor > docs > style > test > build > ci > chore
"""
        else:
            prompt = f"""
请分析以下Git变更并生成commit消息:

文件变更:
{json.dumps([f["name"] for f in analysis["files"]], ensure_ascii=False)}

变更统计:
- 新增文件: {analysis["operations"]["added"]}
- 修改文件: {analysis["operations"]["modified"]}
- 删除文件: {analysis["operations"]["deleted"]}
- 增加行数: {analysis["changes"]["additions"]}
- 删除行数: {analysis["changes"]["deletions"]}

Diff片段(前500字符):
{diff_content[:500]}

请生成一个简洁的commit消息，格式为: type(scope): description

请使用数字列表(1. 2. 3.)而不是破折号(-)来列举实现细节和代码变更内容。

类型优先级: feat > fix > refactor > docs > style > test > build > ci > chore
"""

        # 尝试调用AI API
        ai_message = self.call_ai_api(prompt)
        if ai_message:
            return self.add_signed_off_by(ai_message)

        # 备用规则生成
        scope_str = f"({scope})" if scope else ""

        # 生成描述
        if analysis["operations"]["added"] > 0:
            description = f"add {analysis['operations']['added']} files"
        elif analysis["operations"]["deleted"] > 0:
            description = f"remove {analysis['operations']['deleted']} files"
        elif analysis["operations"]["modified"] > 0:
            description = f"update {analysis['operations']['modified']} files"
        else:
            description = "misc changes"

        fallback_message = f"{commit_type}{scope_str}: {description}"
        return self.add_signed_off_by(fallback_message)

    def add_signed_off_by(self, commit_message: str) -> str:
        """为commit消息添加Signed-off-by行"""
        if not self.config.get("signed_off_by", False):
            return commit_message

        signature = self.get_git_user_signature()
        if not signature:
            return commit_message

        # 检查是否已经有Signed-off-by行，避免重复
        if "Signed-off-by:" in commit_message:
            return commit_message

        # 在消息末尾添加空行和签名
        return f"{commit_message}\n\n{signature}"

def main():
    """主函数"""
    # 确保输出编码正确
    import sys
    if sys.stdout.encoding != 'utf-8':
        sys.stdout = open(sys.stdout.fileno(), mode='w', encoding='utf-8', buffering=1)

    try:
        generator = GitAICommit()
        commit_message = generator.generate_commit_message()
        print(commit_message)
    except Exception as e:
        print(f"chore: automated commit (error: {e})")
        sys.exit(0)

if __name__ == "__main__":
    main()
