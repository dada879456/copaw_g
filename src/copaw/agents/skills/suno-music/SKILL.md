---
name: suno-music
description: Generate music via Suno AI, extract vocals/instrumental, and convert voice using RVC.
homepage: https://suno.ai
metadata:
  {
    "openclaw":
      {
        "emoji": "🎵",
        "requires": { "bins": ["python3"], "env": ["SUNO_API_KEY"] },
        "primaryEnv": "SUNO_API_KEY",
        "install":
          [
            {
              "id": "python-brew",
              "kind": "brew",
              "formula": "python",
              "bins": ["python3"],
              "label": "Install Python (brew)",
            },
          ],
      },
  }
---

# Suno Music Generator

Generate music using Suno AI, optionally separate vocals/instrumental, and convert voice using RVC.

## Quick Start

```bash
# Generate music with lyrics
python3 {baseDir}/scripts/music.py generate \
  --title "我的歌曲" \
  --prompt "[Verse 1]\n歌词内容\n\n[Chorus]\n副歌内容" \
  --style "热血, 励志, 激昂"

# Check generation status
python3 {baseDir}/scripts/music.py status --task-id <task-id>

# Separate vocals from instrumental
python3 {baseDir}/scripts/music.py separate --audio-id <audio-id>

# Convert voice with RVC
python3 {baseDir}/scripts/music.py rvc \
  --vocals-url <vocals-url> \
  --instrumental-url <instrumental-url> \
  --model zhulin_cs

# Full pipeline (generate + separate + rvc)
python3 {baseDir}/scripts/music.py pipeline \
  --title "竹峰之上" \
  --prompt "$(cat lyrics.txt)" \
  --style "全女声合唱, 热血励志" \
  --rvc-model zhulin_cs
```

## Commands

### Generate Music

```bash
python3 {baseDir}/scripts/music.py generate \
  --title "歌曲标题" \
  --prompt "歌词内容 (支持 [Verse], [Chorus], [Intro], [Outro] 等标签)" \
  --style "风格描述" \
  --vocal-gender f \  # f=女声, m=男声
  --model V5
```

**Parameters:**

| Flag | Description | Default |
|------|-------------|---------|
| `--title` | Song title | Required |
| `--prompt` | Lyrics with structure tags | Required |
| `--style` | Music style (comma-separated) | "" |
| `--vocal-gender` | Vocal gender: `f` or `m` | `f` |
| `--model` | Suno model: `V5` or `V4` | `V5` |
| `--negative-tags` | Tags to exclude | "" |
| `--style-weight` | Style strength (0-1) | 0.92 |
| `--weirdness` | Creativity level (0-1) | 0.6 |
| `--audio-weight` | Vocal/instrumental mix (0-1) | 0.85 |

**Style Examples:**

- `全女声合唱, 热血励志, 动画主题曲风, 少年燃梦, 鼓点强烈, 激昂, 积极向上`
- `抒情, 慢节奏, 温柔, 钢琴, 感人`
- `电子, 赛博朋克, 未来感, 强节奏`
- `摇滚, 吉他, 激烈, 叛逆`

**Output:**

Returns JSON with `taskId`. Use `--task-id` to check status.

---

### Check Generation Status

```bash
python3 {baseDir}/scripts/music.py status --task-id <task-id>
```

**Output:**

Returns song details including:
- `audioUrl` - Download URL
- `duration` - Song length in seconds
- `imageUrl` - Cover image

---

### Separate Vocals/Instrumental

```bash
python3 {baseDir}/scripts/music.py separate \
  --audio-id <suno-audio-id> \
  --task-id <generation-task-id>
```

**Output:**

Returns:
- `vocalsUrl` - Isolated vocals MP3
- `instrumentalUrl` - Instrumental MP3

---

### RVC Voice Conversion

```bash
python3 {baseDir}/scripts/music.py rvc \
  --vocals-url <vocals-url> \
  --instrumental-url <instrumental-url> \
  --model <model-name>
```

**Available Models:**

- `zhulin_cs` - 竹笋音色 (default)
- Custom models: set `RVC_MODEL_PATH` and `RVC_INDEX_PATH` env vars

**Parameters:**

| Flag | Description | Default |
|------|-------------|---------|
| `--vocals-url` | URL of isolated vocals | Required |
| `--instrumental-url` | URL of instrumental track | Required |
| `--model` | RVC model name | `zhulin_cs` |
| `--pitch` | Pitch shift (-12 to 12) | 0 |
| `--index-rate` | Index similarity (0-1) | 0.7 |

**Output:**

Returns `outputUrl` - Final mixed audio (WAV/MP3)

---

### Full Pipeline

Generate, separate, and convert in one command:

```bash
python3 {baseDir}/scripts/music.py pipeline \
  --title "竹峰之上" \
  --prompt "$(cat lyrics.txt)" \
  --style "全女声合唱, 热血励志" \
  --rvc-model zhulin_cs
```

This runs:
1. Generate music → 2. Separate vocals → 3. RVC convert → 4. Mix output

---

## Environment Variables

| Variable | Description |
|----------|-------------|
| `SUNO_API_KEY` | Suno API token (required) |
| `RVC_MODEL_PATH` | Path to RVC model file (.pth) |
| `RVC_INDEX_PATH` | Path to RVC index file (.index) |
| `RVC_SERVER_URL` | RVC inference server URL (default: `http://120.24.21.154:8061`) |
| `SUNO_API_URL` | Suno API URL (default: `https://api.sunoapi.org`) |
| `OSS_BUCKET` | Alibaba Cloud OSS bucket for RVC output |
| `OSS_ENDPOINT` | OSS endpoint (e.g., `oss-cn-beijing.aliyuncs.com`) |
| `OSS_REGION` | OSS region (e.g., `cn-beijing`) |

## Configuration

Set API key via config:

```bash
# Via environment variable
export SUNO_API_KEY="your-api-key"

# Or in ~/.openclaw/openclaw.json
# {
#   "skills": {
#     "suno-music": {
#       "apiKey": "your-api-key"
#     }
#   }
# }
```

## Output Format

The script prints `MEDIA:` line for OpenClaw to auto-attach on supported chat providers:

```
MEDIA: https://example.com/output.wav
```

---

## Examples

### Generate a motivational song

```bash
python3 {baseDir}/scripts/music.py generate \
  --title "追梦少年" \
  --prompt "[Intro]\n星光照亮前行的路\n\n[Verse 1]\n一步一步向前走\n不怕风雨不回头\n\n[Chorus]\n梦想在心中燃烧\n勇气伴我向前跑\n\n[Outro]\n终点就在前方" \
  --style "热血, 励志, 少年, 鼓点强烈" \
  --vocal-gender f
```

### Use custom negative tags

```bash
python3 {baseDir}/scripts/music.py generate \
  --title "阳光少女" \
  --prompt "..." \
  --style "可爱, 活泼" \
  --negative-tags "男声, 低沉, 悲伤, 说唱, 电音"
```

### Convert with custom RVC model

```bash
export RVC_MODEL_PATH="/path/to/your/model.pth"
export RVC_INDEX_PATH="/path/to/your/index.index"

python3 {baseDir}/scripts/music.py rvc \
  --vocals-url "https://example.com/vocals.mp3" \
  --instrumental-url "https://example.com/instrumental.mp3" \
  --model custom
```
