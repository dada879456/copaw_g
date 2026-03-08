# CoPaw Skill 添加指南

本文档说明如何将一个新的 Skill 添加到 CoPaw 系统中。

---

## 一、创建 Skill 目录

在 `src/copaw/agents/skills/` 目录下创建新的 Skill 文件夹：

```
src/copaw/agents/skills/
├── your_new_skill/          # Skill 目录名（建议使用下划线或连字符）
│   ├── SKILL.md             # 必须：Skill 定义文件
│   ├── references/          # 可选：参考资料目录
│   │   └── *.md
│   └── scripts/             # 可选：可执行脚本目录
│       └── *.py
```

---

## 二、编写 SKILL.md

每个 Skill 必须包含一个 `SKILL.md` 文件，使用 YAML Front Matter 格式：

```yaml
---
name: skill_name          # Skill 名称（英文，用于代码标识）
description: |
  Skill 的中文描述，会显示在技能列表中。
  支持多行文本。
metadata:
  {
    "copaw": {
      "emoji": "🎯",      # 可选：显示图标
      "requires": {}      # 可选：依赖要求
    }
  }
---

# Skill 详细说明

这里是 Skill 的详细使用说明...
```

**注意：**
- `name` 和 `description` 是必填字段
- 文件开头必须是 `---`，结尾也必须是 `---`

---

## 三、安装 Skill（两种方式）

### 方式 A：交互式配置（推荐）

```bash
cd E:\Zzg\CoPaw
conda activate copaw
copaw skills config
```

然后在交互界面中勾选要启用的 Skill。

### 方式 B：命令行启用

```bash
cd E:\Zzg\CoPaw
conda activate copaw
python -c "from src.copaw.agents.skills_manager import SkillService; SkillService.enable_skill('your_new_skill')"
```

---

## 四、验证安装

查看所有 Skills 状态：

```bash
copaw skills list
```

确认新添加的 Skill 状态为 `✓ enabled`。

---

## 五、同步到工作目录

启用后，Skill 会被复制到 `~/.copaw/active_skills/` 目录：

```
~/.copaw/
├── active_skills/         # 激活的 Skills（运行时会加载）
│   ├── your_new_skill/
│   ├── XiaohongshuSkills/
│   └── suno-music/
└── customized_skills/     # 自定义的 Skills
```

---

## 快速总结

| 步骤 | 操作 |
|------|------|
| 1 | 在 `src/copaw/agents/skills/` 创建目录 |
| 2 | 编写 `SKILL.md`（必填 YAML Front Matter） |
| 3 | 重新安装：`pip install -e .` |
| 4 | 启用 Skill：`copaw skills config` 或 `SkillService.enable_skill()` |
| 5 | 验证：`copaw skills list` |

---

## 常见问题

**Q: SKILL.md 解析失败？**  
A: 检查 YAML Front Matter 格式，确保 `name` 和 `description` 字段存在。

**Q: 新 Skill 不显示？**  
A: 确保已执行 `pip install -e .` 重新安装包。

**Q: 如何查看内置 Skills 源码？**  
A: 参考 `src/copaw/agents/skills/` 下的现有 Skill。
