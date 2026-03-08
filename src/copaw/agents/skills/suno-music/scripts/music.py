#!/usr/bin/env python3
"""
Suno Music Generator - Generate music via Suno AI, separate vocals, and convert voice with RVC.
"""

import argparse
import json
import os
import sys
import time
from typing import Any, Optional
import urllib.request
import urllib.error


# Default configuration
DEFAULT_SUNO_API_URL = "https://api.sunoapi.org"
DEFAULT_RVC_SERVER_URL = "http://120.24.21.154:8061"

# RVC model configurations
RVC_MODELS = {
    "zhulin_cs": {
        "model_path": "/home/RVC/assets/weights/zhulin_cs_e50_s2450.pth",
        "index_path": "/home/RVC/logs/zhulin_cs/trained_IVF1212_Flat_nprobe_1_zhulin_cs_v2.index",
    }
}


def get_env(key: str, default: Optional[str] = None) -> Optional[str]:
    """Get environment variable."""
    return os.environ.get(key, default)


def get_suno_api_key() -> str:
    """Get Suno API key from environment or config."""
    api_key = get_env("SUNO_API_KEY")
    if not api_key:
        # Try to read from config
        config_path = os.path.expanduser("~/.openclaw/openclaw.json")
        if os.path.exists(config_path):
            try:
                with open(config_path, "r") as f:
                    config = json.load(f)
                    api_key = config.get("skills", {}).get("suno-music", {}).get("apiKey")
            except Exception:
                pass
    if not api_key:
        print("Error: SUNO_API_KEY not set. Set via env var or config.", file=sys.stderr)
        sys.exit(1)
    return api_key


def api_request(url: str, method: str = "GET", data: Optional[dict] = None, 
                headers: Optional[dict] = None, retries: int = 3) -> dict:
    """Make API request with retries."""
    req_headers = headers or {}
    if "Authorization" not in req_headers:
        req_headers["Authorization"] = f"Bearer {get_suno_api_key()}"
    
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, method=method, headers=req_headers)
            if data:
                req.data = json.dumps(data).encode("utf-8")
                req.headers["Content-Type"] = "application/json"
            
            with urllib.request.urlopen(req, timeout=30) as response:
                result = json.loads(response.read().decode("utf-8"))
                if result.get("code") == 200:
                    return result
                else:
                    print(f"API error: {result}", file=sys.stderr)
                    return result
        except urllib.error.URLError as e:
            if attempt < retries - 1:
                time.sleep(1)
            else:
                print(f"Request failed: {e}", file=sys.stderr)
                raise
    return {"code": -1, "msg": "max retries exceeded"}


def cmd_generate(args: argparse.Namespace) -> None:
    """Generate music via Suno API."""
    api_url = get_env("SUNO_API_URL", DEFAULT_SUNO_API_URL)
    
    # Build request payload
    payload = {
        "customMode": True,
        "instrumental": False,
        "model": args.model,
        "title": args.title,
        "prompt": args.prompt,
        "style": args.style or "",
        "negativeTags": args.negative_tags or "",
        "vocalGender": args.vocal_gender,
        "styleWeight": args.style_weight,
        "weirdnessConstraint": args.weirdness,
        "audioWeight": args.audio_weight,
    }
    
    if args.callback_url:
        payload["callBackUrl"] = args.callback_url
    
    url = f"{api_url}/api/v1/generate"
    result = api_request(url, method="POST", data=payload)
    
    if result.get("code") == 200:
        task_id = result.get("data", {}).get("taskId")
        print(json.dumps({"status": "submitted", "taskId": task_id}))
        print(f"\nTask submitted. Use --task-id {task_id} to check status.")
    else:
        print(json.dumps(result))
        sys.exit(1)


def cmd_status(args: argparse.Namespace) -> None:
    """Check generation status."""
    api_url = get_env("SUNO_API_URL", DEFAULT_SUNO_API_URL)
    
    url = f"{api_url}/api/v1/generate/record-info?taskId={args.task_id}"
    result = api_request(url)
    
    if result.get("code") == 200:
        data = result.get("data", {})
        status = data.get("status")
        
        if status == "SUCCESS":
            suno_data = data.get("response", {}).get("sunoData", [])
            if suno_data:
                song = suno_data[0]
                output = {
                    "status": status,
                    "title": song.get("title"),
                    "audioUrl": song.get("audioUrl"),
                    "imageUrl": song.get("imageUrl"),
                    "duration": song.get("duration"),
                    "audioId": song.get("id"),
                }
                print(json.dumps(output, ensure_ascii=False, indent=2))
                print(f"\nMEDIA: {song.get('audioUrl')}")
            else:
                print(json.dumps({"status": status, "message": "No songs generated"}))
        else:
            print(json.dumps({"status": status, "message": "Generation in progress..."}))
    else:
        print(json.dumps(result))
        sys.exit(1)


def cmd_separate(args: argparse.Namespace) -> None:
    """Separate vocals from instrumental."""
    api_url = get_env("SUNO_API_URL", DEFAULT_SUNO_API_URL)
    
    payload = {
        "taskId": args.task_id or "",
        "audioId": args.audio_id,
        "type": "separate_vocal",
    }
    
    if args.callback_url:
        payload["callBackUrl"] = args.callback_url
    
    url = f"{api_url}/api/v1/vocal-removal/generate"
    result = api_request(url, method="POST", data=payload)
    
    if result.get("code") == 200:
        task_id = result.get("data", {}).get("taskId")
        print(json.dumps({"status": "submitted", "taskId": task_id}))
        print(f"\nTask submitted. Use --task-id {task_id} to check separation status.")
    else:
        print(json.dumps(result))
        sys.exit(1)


def cmd_separate_status(args: argparse.Namespace) -> None:
    """Check separation status."""
    api_url = get_env("SUNO_API_URL", DEFAULT_SUNO_API_URL)
    
    url = f"{api_url}/api/v1/vocal-removal/record-info?taskId={args.task_id}"
    result = api_request(url)
    
    if result.get("code") == 200:
        data = result.get("data", {})
        status = data.get("successFlag")
        
        if status == "SUCCESS":
            response = data.get("response", {})
            output = {
                "status": status,
                "vocalsUrl": response.get("vocalUrl"),
                "instrumentalUrl": response.get("instrumentalUrl"),
            }
            print(json.dumps(output, ensure_ascii=False, indent=2))
            print(f"\nMEDIA: {response.get('vocalUrl')}")
        else:
            print(json.dumps({"status": status, "message": "Separation in progress..."}))
    else:
        print(json.dumps(result))
        sys.exit(1)


def cmd_rvc(args: argparse.Namespace) -> None:
    """Convert voice using RVC."""
    server_url = get_env("RVC_SERVER_URL", DEFAULT_RVC_SERVER_URL)
    
    # Get model configuration
    model_config = RVC_MODELS.get(args.model, {})
    model_path = get_env("RVC_MODEL_PATH", model_config.get("model_path"))
    index_path = get_env("RVC_INDEX_PATH", model_config.get("index_path"))
    
    if not model_path or not index_path:
        print("Error: RVC model/index path not configured", file=sys.stderr)
        sys.exit(1)
    
    payload = {
        "input_url": args.vocals_url,
        "model_name": model_path,
        "f0method": "rmvpe",
        "pitch": args.pitch,
        "index_rate": args.index_rate,
        "index_path": index_path,
        "mix_audio_url": args.instrumental_url,
    }
    
    # Add OSS config if available
    oss_bucket = get_env("OSS_BUCKET")
    oss_endpoint = get_env("OSS_ENDPOINT")
    oss_region = get_env("OSS_REGION")
    
    if oss_bucket and oss_endpoint and oss_region:
        payload["oss_bucket"] = oss_bucket
        payload["oss_endpoint"] = oss_endpoint
        payload["oss_region"] = oss_region
    
    url = f"{server_url}/convert/url"
    result = api_request(url, method="POST", data=payload, retries=5)
    
    if "output_url" in result:
        output = {
            "status": "success",
            "outputUrl": result.get("output_url"),
            "isMixed": result.get("is_mixed", False),
        }
        print(json.dumps(output, ensure_ascii=False, indent=2))
        print(f"\nMEDIA: {result.get('output_url')}")
    else:
        print(json.dumps(result))
        sys.exit(1)


def cmd_pipeline(args: argparse.Namespace) -> None:
    """Run full pipeline: generate -> separate -> rvc."""
    api_url = get_env("SUNO_API_URL", DEFAULT_SUNO_API_URL)
    
    print("=" * 50)
    print("Step 1: Generating music...")
    print("=" * 50)
    
    # Generate music
    payload = {
        "customMode": True,
        "instrumental": False,
        "model": args.model,
        "title": args.title,
        "prompt": args.prompt,
        "style": args.style or "",
        "negativeTags": args.negative_tags or "",
        "vocalGender": args.vocal_gender,
        "styleWeight": args.style_weight,
        "weirdnessConstraint": args.weirdness,
        "audioWeight": args.audio_weight,
    }
    
    url = f"{api_url}/api/v1/generate"
    result = api_request(url, method="POST", data=payload)
    
    if result.get("code") != 200:
        print(f"Generation failed: {result}")
        sys.exit(1)
    
    task_id = result.get("data", {}).get("taskId")
    print(f"Task ID: {task_id}")
    
    # Poll for completion
    print("\nPolling for generation completion...")
    while True:
        time.sleep(5)
        status_url = f"{api_url}/api/v1/generate/record-info?taskId={task_id}"
        status_result = api_request(status_url)
        
        if status_result.get("code") != 200:
            continue
            
        data = status_result.get("data", {})
        status = data.get("status")
        
        if status == "SUCCESS":
            suno_data = data.get("response", {}).get("sunoData", [])
            if suno_data:
                song = suno_data[0]
                audio_id = song.get("id")
                audio_url = song.get("audioUrl")
                print(f"Generated: {audio_url}")
                break
        elif status == "FAILED":
            print("Generation failed")
            sys.exit(1)
    
    print("\n" + "=" * 50)
    print("Step 2: Separating vocals...")
    print("=" * 50)
    
    # Separate vocals
    sep_payload = {
        "taskId": task_id,
        "audioId": audio_id,
        "type": "separate_vocal",
    }
    
    sep_url = f"{api_url}/api/v1/vocal-removal/generate"
    sep_result = api_request(sep_url, method="POST", data=sep_payload)
    
    if sep_result.get("code") != 200:
        print(f"Separation failed: {sep_result}")
        sys.exit(1)
    
    sep_task_id = sep_result.get("data", {}).get("taskId")
    print(f"Separation Task ID: {sep_task_id}")
    
    # Poll for separation completion
    print("\nPolling for separation completion...")
    while True:
        time.sleep(3)
        sep_status_url = f"{api_url}/api/v1/vocal-removal/record-info?taskId={sep_task_id}"
        sep_status_result = api_request(sep_status_url)
        
        if sep_status_result.get("code") != 200:
            continue
            
        sep_data = sep_status_result.get("data", {})
        sep_status = sep_data.get("successFlag")
        
        if sep_status == "SUCCESS":
            response = sep_data.get("response", {})
            vocals_url = response.get("vocalUrl")
            instrumental_url = response.get("instrumentalUrl")
            print(f"Vocals: {vocals_url}")
            print(f"Instrumental: {instrumental_url}")
            break
        elif sep_status == "FAILED":
            print("Separation failed")
            sys.exit(1)
    
    print("\n" + "=" * 50)
    print("Step 3: Converting voice with RVC...")
    print("=" * 50)
    
    # RVC conversion
    rvc_args = argparse.Namespace(
        vocals_url=vocals_url,
        instrumental_url=instrumental_url,
        model=args.rvc_model or "zhulin_cs",
        pitch=0,
        index_rate=0.7,
    )
    cmd_rvc(rvc_args)
    
    print("\n" + "=" * 50)
    print("Pipeline complete!")
    print("=" * 50)


def main():
    parser = argparse.ArgumentParser(
        description="Suno Music Generator - Generate, separate, and convert music"
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Generate command
    gen_parser = subparsers.add_parser("generate", help="Generate music via Suno")
    gen_parser.add_argument("--title", required=True, help="Song title")
    gen_parser.add_argument("--prompt", required=True, help="Lyrics with structure tags")
    gen_parser.add_argument("--style", help="Music style (comma-separated)")
    gen_parser.add_argument("--negative-tags", dest="negative_tags", help="Tags to exclude")
    gen_parser.add_argument("--vocal-gender", dest="vocal_gender", default="f", 
                           choices=["f", "m"], help="Vocal gender (f=女声, m=男声)")
    gen_parser.add_argument("--model", default="V5", choices=["V4", "V5"], help="Suno model")
    gen_parser.add_argument("--style-weight", dest="style_weight", type=float, default=0.92,
                           help="Style weight (0-1)")
    gen_parser.add_argument("--weirdness", type=float, default=0.6,
                           help="Weirdness/creativity (0-1)")
    gen_parser.add_argument("--audio-weight", dest="audio_weight", type=float, default=0.85,
                           help="Audio weight (0-1)")
    gen_parser.add_argument("--callback-url", dest="callback_url", help="Callback URL")
    
    # Status command
    status_parser = subparsers.add_parser("status", help="Check generation status")
    status_parser.add_argument("--task-id", required=True, help="Task ID from generation")
    
    # Separate command
    sep_parser = subparsers.add_parser("separate", help="Separate vocals from instrumental")
    sep_parser.add_argument("--audio-id", required=True, help="Suno audio ID")
    sep_parser.add_argument("--task-id", dest="task_id", help="Generation task ID")
    sep_parser.add_argument("--callback-url", dest="callback_url", help="Callback URL")
    
    # Separate status command
    sep_status_parser = subparsers.add_parser("separate-status", help="Check separation status")
    sep_status_parser.add_argument("--task-id", required=True, help="Separation task ID")
    
    # RVC command
    rvc_parser = subparsers.add_parser("rvc", help="Convert voice with RVC")
    rvc_parser.add_argument("--vocals-url", required=True, help="URL of isolated vocals")
    rvc_parser.add_argument("--instrumental-url", required=True, help="URL of instrumental")
    rvc_parser.add_argument("--model", default="zhulin_cs", help="RVC model name")
    rvc_parser.add_argument("--pitch", type=int, default=0, help="Pitch shift (-12 to 12)")
    rvc_parser.add_argument("--index-rate", dest="index_rate", type=float, default=0.7,
                           help="Index rate (0-1)")
    
    # Pipeline command
    pipeline_parser = subparsers.add_parser("pipeline", help="Full pipeline (generate + separate + rvc)")
    pipeline_parser.add_argument("--title", required=True, help="Song title")
    pipeline_parser.add_argument("--prompt", required=True, help="Lyrics with structure tags")
    pipeline_parser.add_argument("--style", help="Music style")
    pipeline_parser.add_argument("--negative-tags", dest="negative_tags", help="Tags to exclude")
    pipeline_parser.add_argument("--vocal-gender", dest="vocal_gender", default="f",
                                choices=["f", "m"], help="Vocal gender")
    pipeline_parser.add_argument("--model", default="V5", choices=["V4", "V5"], help="Suno model")
    pipeline_parser.add_argument("--style-weight", dest="style_weight", type=float, default=0.92)
    pipeline_parser.add_argument("--weirdness", type=float, default=0.6)
    pipeline_parser.add_argument("--audio-weight", dest="audio_weight", type=float, default=0.85)
    pipeline_parser.add_argument("--rvc-model", dest="rvc_model", default="zhulin_cs",
                                help="RVC model name")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    if args.command == "generate":
        cmd_generate(args)
    elif args.command == "status":
        cmd_status(args)
    elif args.command == "separate":
        cmd_separate(args)
    elif args.command == "separate-status":
        cmd_separate_status(args)
    elif args.command == "rvc":
        cmd_rvc(args)
    elif args.command == "pipeline":
        cmd_pipeline(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
