#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阿里云百炼千问文生图脚本"""

import argparse
import json
import os
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.parse import quote


DEFAULT_NEGATIVE_PROMPT = "低分辨率，低画质，肢体畸形，手指畸形，画面过饱和，蜡像感，人脸无细节，过度光滑，画面具有AI感。构图混乱。文字模糊，扭曲。"

# Skill 目录路径（用于确定 output 目录）
SCRIPT_DIR = Path(__file__).parent.resolve()
SKILL_DIR = SCRIPT_DIR.parent


def generate_image(
    prompt: str,
    api_key: str = None,
    negative_prompt: str = DEFAULT_NEGATIVE_PROMPT,
    size: str = "1024*1024",
    n: int = 1,
    seed: int | None = None,
    prompt_extend: bool = True,
    watermark: bool = False,
    model: str = "qwen-image-2.0-pro",
) -> dict:
    """
    调用阿里云百炼 API 生成图片

    Args:
        prompt: 正向提示词
        api_key: API Key（优先使用此参数，否则读取环境变量 DASHSCOPE_API_KEY）
        negative_prompt: 反向提示词
        size: 分辨率，如 "1024*1024"
        n: 生成数量 (1-6)
        seed: 随机种子
        prompt_extend: 是否开启智能改写
        watermark: 是否添加水印
        model: 模型名称

    Returns:
        包含 image_url 等信息的字典
    """
    # 优先使用传入的 api_key，否则读取环境变量
    if not api_key:
        api_key = os.environ.get("DASHSCOPE_API_KEY")
    if not api_key:
        raise ValueError("请设置环境变量 DASHSCOPE_API_KEY 或使用 --api-key 参数传入")

    url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation"

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    # 构建请求数据
    data = {
        "model": model,
        "input": {
            "messages": [
                {
                    "role": "user",
                    "content": [{"text": prompt}],
                }
            ]
        },
        "parameters": {
            "negative_prompt": negative_prompt,
            "prompt_extend": prompt_extend,
            "watermark": watermark,
            "size": size,
            "n": n,
        },
    }

    if seed is not None:
        data["parameters"]["seed"] = seed

    # 发送请求
    req = Request(
        url,
        data=json.dumps(data).encode("utf-8"),
        headers=headers,
        method="POST",
    )

    try:
        with urlopen(req, timeout=60) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as e:
        error_body = e.read().decode("utf-8")
        error_data = json.loads(error_body)
        code = error_data.get("code", "Unknown")
        message = error_data.get("message", "Unknown error")
        raise RuntimeError(f"API 调用失败: {code} - {message}")

    # 解析响应
    if "output" in result and "choices" in result["output"]:
        choices = result["output"]["choices"]
        if choices and "message" in choices[0]:
            content = choices[0]["message"].get("content", [])
            if content and "image" in content[0]:
                image_url = content[0]["image"]
                usage = result.get("usage", {})
                request_id = result.get("request_id", "")

                return {
                    "success": True,
                    "image_url": image_url,
                    "width": usage.get("width", 0),
                    "height": usage.get("height", 0),
                    "image_count": usage.get("image_count", n),
                    "request_id": request_id,
                }

    raise RuntimeError(f"API 返回格式异常: {result}")


def download_image(url: str, output_path: Path) -> Path:
    """下载图片到本地"""
    headers = {"User-Agent": "Mozilla/5.0"}
    req = Request(url, headers=headers)

    with urlopen(req, timeout=30) as response:
        image_data = response.read()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(image_data)

    return output_path


def main():
    parser = argparse.ArgumentParser(description="阿里云百炼千问文生图")
    parser.add_argument("--prompt", "-p", required=True, help="正向提示词")
    parser.add_argument(
        "--api-key",
        "-k",
        default=None,
        help="API Key（也可通过环境变量 DASHSCOPE_API_KEY 设置）",
    )
    parser.add_argument(
        "--negative-prompt",
        "-n",
        default=DEFAULT_NEGATIVE_PROMPT,
        help="反向提示词",
    )
    parser.add_argument(
        "--size",
        "-s",
        default="1024*1024",
        help="分辨率，如 1024*1024, 1664*928",
    )
    parser.add_argument(
        "--num",
        "-c",
        type=int,
        default=1,
        help="生成数量 (1-6)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="随机种子",
    )
    parser.add_argument(
        "--no-prompt-extend",
        action="store_true",
        help="关闭智能改写",
    )
    parser.add_argument(
        "--watermark",
        action="store_true",
        help="添加水印",
    )
    parser.add_argument(
        "--output",
        "-o",
        default=str(SKILL_DIR / "output"),
        help=f"输出目录（默认: {SKILL_DIR / 'output'}）",
    )
    parser.add_argument(
        "--download",
        "-d",
        action="store_true",
        help="自动下载图片到本地",
    )
    parser.add_argument(
        "--model",
        default="qwen-image-2.0-pro",
        help="模型名称",
    )

    args = parser.parse_args()

    # 优先使用命令行传入的 api_key
    api_key = args.api_key or os.environ.get("DASHSCOPE_API_KEY")
    if not api_key:
        raise ValueError("请设置环境变量 DASHSCOPE_API_KEY 或使用 --api-key 参数传入")

    print(f"正在生成图片...")
    print(f"提示词: {args.prompt}")
    print(f"分辨率: {args.size}")

    result = generate_image(
        prompt=args.prompt,
        api_key=api_key,
        negative_prompt=args.negative_prompt,
        size=args.size,
        n=args.num,
        seed=args.seed,
        prompt_extend=not args.no_prompt_extend,
        watermark=args.watermark,
        model=args.model,
    )

    print(f"\n✓ 生成成功!")
    print(f"图像 URL: {result['image_url']}")
    print(f"尺寸: {result['width']}x{result['height']}")
    print(f"请求 ID: {result['request_id']}")

    if args.download:
        output_dir = Path(args.output)
        # 使用时间戳命名
        timestamp = int(time.time())
        filename = f"qwen_image_{timestamp}.png"
        output_path = output_dir / filename

        print(f"\n正在下载图片到: {output_path}")
        download_image(result["image_url"], output_path)
        print(f"✓ 下载完成: {output_path}")
        print(f"\n【图片路径】: {output_path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
