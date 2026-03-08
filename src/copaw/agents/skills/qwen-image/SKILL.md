---
name: qwen-image
description: |
  使用阿里云百炼千问模型（qwen-image-2.0-pro）进行文生图。
  支持中英文提示词，可自定义图像分辨率、negative_prompt等参数。
  生成的图像URL有效期为24小时，请及时保存。
metadata:
  {
    "copaw": {
      "emoji": "🎨",
      "requires": { "env": ["DASHSCOPE_API_KEY"] },
      "primaryEnv": "DASHSCOPE_API_KEY"
    }
  }
---

# 千问文生图 (qwen-image)

使用阿里云百炼千问图像模型生成图片。

## Agent 调用方式

**重要**：此 Skill 不会自动创建函数，需要在 Agent 中通过 Shell 命令调用 Python 脚本。

### 环境变量设置

在执行命令前必须先设置环境变量 `DASHSCOPE_API_KEY`：

```powershell
# Windows PowerShell（推荐写法，兼容性最好）
$env:DASHSCOPE_API_KEY="sk-你的API密钥"
```

```bash
# Linux/Mac
export DASHSCOPE_API_KEY="sk-你的API密钥"
```

### 调用命令模板

**方式一：使用 `uv` 运行（推荐，用于 `irm ... | iex` 安装的用户）**

```powershell
# 切换到 skill 目录后执行
cd {skill_dir}/scripts
$env:DASHSCOPE_API_KEY="sk-你的API密钥"
uv run python generate_image.py --prompt "你的描述" --download --output ./output
```

**方式二：直接使用 `python`（用于 pip/conda 安装的用户）**

```powershell
# 切换到 skill 目录后执行
cd {skill_dir}/scripts
$env:DASHSCOPE_API_KEY="sk-你的API密钥"
python generate_image.py --prompt "你的描述" --download --output ./output
```

## 参数说明

| 参数 | 简写 | 说明 | 默认值 |
|------|------|------|--------|
| `--prompt` | `-p` | 正向提示词（必填） | - |
| `--negative-prompt` | `-n` | 反向提示词 | 低分辨率，低画质，肢体畸形... |
| `--size` | `-s` | 分辨率 | 1024*1024 |
| `--num` | `-c` | 生成数量 (1-6) | 1 |
| `--seed` | - | 随机种子 | 随机 |
| `--download` | `-d` | 自动下载图片到本地 | 否（仅返回URL） |
| `--output` | `-o` | 输出目录 | ./output |
| `--no-prompt-extend` | - | 关闭智能改写 | 开启 |
| `--watermark` | - | 添加水印 | 否 |
| `--model` | - | 模型名称 | qwen-image-2.0-pro |

## 分辨率选项

| 尺寸 | 比例 |
|------|------|
| 1024*1024 | 1:1 |
| 1664*928 | 16:9 |
| 1472*1104 | 4:3 |
| 1328*1328 | 1:1 |
| 1104*1472 | 3:4 |
| 928*1664 | 9:16 |

## 使用示例

### 1. 基本用法（只返回图片URL）

**uv 方式（推荐）：**
```powershell
cd {skill_dir}/scripts
$env:DASHSCOPE_API_KEY="sk-你的API密钥"
uv run python generate_image.py --prompt "一只橘黄色的猫，表情愉悦，活泼可爱"
```

**python 方式：**
```powershell
cd {skill_dir}/scripts
$env:DASHSCOPE_API_KEY="sk-你的API密钥"
python generate_image.py --prompt "一只橘黄色的猫，表情愉悦，活泼可爱"
```

输出：
```
正在生成图片...
提示词: 一只橘黄色的猫，表情愉悦，活泼可爱
分辨率: 1024*1024

✓ 生成成功!
图像 URL: https://dashscope-7c2c.oss-cn-shanghai.aliyuncs.com/xxx.png
尺寸: 1024x1024
请求 ID: xxx
```

### 2. 生成并自动下载到本地

**uv 方式（推荐）：**
```powershell
cd {skill_dir}/scripts
$env:DASHSCOPE_API_KEY="sk-你的API密钥"
uv run python generate_image.py --prompt "中国画，岳阳楼" --download --output ./output
```

**python 方式：**
```powershell
cd {skill_dir}/scripts
$env:DASHSCOPE_API_KEY="sk-你的API密钥"
python generate_image.py --prompt "中国画，岳阳楼" --download --output ./output
```

图片会保存到：`{skill_dir}/scripts/output/qwen_image_{时间戳}.png`

### 3. 指定分辨率和数量

**uv 方式（推荐）：**
```powershell
cd {skill_dir}/scripts
$env:DASHSCOPE_API_KEY="sk-你的API密钥"
uv run python generate_image.py --prompt "风景画" --size "1664*928" --num 2 --download --output ./output
```

**python 方式：**
```powershell
cd {skill_dir}/scripts
$env:DASHSCOPE_API_KEY="sk-你的API密钥"
python generate_image.py --prompt "风景画" --size "1664*928" --num 2 --download --output ./output
```

### 4. 使用自定义反向提示词

**uv 方式（推荐）：**
```powershell
cd {skill_dir}/scripts
$env:DASHSCOPE_API_KEY="sk-你的API密钥"
uv run python generate_image.py --prompt "人物肖像" --negative-prompt "模糊，低画质，手指畸形" --download
```

**python 方式：**
```powershell
cd {skill_dir}/scripts
$env:DASHSCOPE_API_KEY="sk-你的API密钥"
python generate_image.py --prompt "人物肖像" --negative-prompt "模糊，低画质，手指畸形" --download
```

### 5. 关闭智能改写

**uv 方式（推荐）：**
```powershell
cd {skill_dir}/scripts
$env:DASHSCOPE_API_KEY="sk-你的API密钥"
uv run python generate_image.py --prompt "原始提示词" --no-prompt-extend --download
```

**python 方式：**
```powershell
cd {skill_dir}/scripts
$env:DASHSCOPE_API_KEY="sk-你的API密钥"
python generate_image.py --prompt "原始提示词" --no-prompt-extend --download
```

## 在 Agent 中使用

在 CoPaw Agent 中使用此 Skill 时，可以这样调用：

### 方式一：使用 uv 运行（推荐）

```python
# 示例：在 Agent 流程中调用
import subprocess
import os

skill_dir = "E:/Zzg/CoPaw/src/copaw/agents/skills/qwen-image"
api_key = os.environ.get("DASHSCOPE_API_KEY", "sk-你的API密钥")

# 生成图片 - 使用 uv run python
cmd = f'''
cd {skill_dir}/scripts
$env:DASHSCOPE_API_KEY="{api_key}"
uv run python generate_image.py --prompt "风景画" --download --output ./output
'''
result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
print(result.stdout)
```

### 方式二：使用 python（pip/conda 安装用户）

```python
# 示例：在 Agent 流程中调用
import subprocess
import os

skill_dir = "E:/Zzg/CoPaw/src/copaw/agents/skills/qwen-image"
api_key = os.environ.get("DASHSCOPE_API_KEY", "sk-你的API密钥")

# 生成图片 - 直接使用 python
cmd = f'''
cd {skill_dir}/scripts
$env:DASHSCOPE_API_KEY="{api_key}"
python generate_image.py --prompt "风景画" --download --output ./output
'''
result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
print(result.stdout)
```

## 获取 API Key

访问 [阿里云百炼控制台](https://dashscope.console.aliyun.com/) 获取 API Key。

## 注意事项

1. **必须设置环境变量**：使用前确保 `DASHSCOPE_API_KEY` 已设置
2. **图像有效期**：生成的图像 URL 有效期仅24小时，请及时下载保存
3. **提示词长度**：不超过800个字符
4. **API 账户状态**：确保阿里云百炼账户状态正常（未欠费）
5. **输出目录**：`--download` 时图片保存在 `{skill_dir}/scripts/output/` 目录下
6. **运行方式选择**：
   - 如果使用 `irm https://copaw.agentscope.io/install.ps1 | iex` 安装，请使用 `uv run python` 命令
   - 如果使用 pip/conda 安装，请使用 `python` 命令