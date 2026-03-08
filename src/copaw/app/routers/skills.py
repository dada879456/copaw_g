# -*- coding: utf-8 -*-
import logging
from typing import Any, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
import frontmatter
from ...agents.skills_manager import (
    SkillService,
    SkillInfo,
    list_available_skills,
)
from ...agents.skills_hub import (
    search_hub_skills,
    install_skill_from_hub,
)
from ...envs import load_envs


logger = logging.getLogger(__name__)


class SkillSpec(SkillInfo):
    enabled: bool = False
    requires_env: list[str] = []
    primary_env: Optional[str] = None
    missing_env: list[str] = []


def _extract_env_requirements(skill_md: str) -> tuple[list[str], Optional[str]]:
    """Extract env requirements from SKILL.md frontmatter metadata.

    Expected (example):
      metadata:
        { "copaw": { "requires": { "env": ["DASHSCOPE_API_KEY"] },
                    "primaryEnv": "DASHSCOPE_API_KEY" } }
    """
    if not skill_md or not isinstance(skill_md, str):
        return [], None
    try:
        post = frontmatter.loads(skill_md)
    except Exception:
        return [], None

    meta = post.get("metadata") or {}
    if not isinstance(meta, dict):
        return [], None

    copaw_meta = meta.get("copaw") or meta.get("openclaw") or {}
    if not isinstance(copaw_meta, dict):
        return [], None

    requires = copaw_meta.get("requires") or {}
    if not isinstance(requires, dict):
        requires = {}

    env_req = requires.get("env") or []
    if isinstance(env_req, str):
        env_list = [env_req]
    elif isinstance(env_req, list):
        env_list = [str(x) for x in env_req if str(x).strip()]
    else:
        env_list = []

    primary = copaw_meta.get("primaryEnv")
    if primary is not None and not isinstance(primary, str):
        primary = str(primary)
    primary = (primary or None) if isinstance(primary, str) else None

    # de-dupe, preserve order
    seen: set[str] = set()
    out: list[str] = []
    for k in env_list:
        kk = k.strip()
        if not kk or kk in seen:
            continue
        seen.add(kk)
        out.append(kk)

    return out, (primary.strip() if isinstance(primary, str) else None)


class CreateSkillRequest(BaseModel):
    name: str = Field(..., description="Skill name")
    content: str = Field(..., description="Skill content (SKILL.md)")
    references: dict[str, Any] | None = Field(
        None,
        description="Optional tree structure for references/. "
        "Can be flat {filename: content} or nested "
        "{dirname: {filename: content}}",
    )
    scripts: dict[str, Any] | None = Field(
        None,
        description="Optional tree structure for scripts/. "
        "Can be flat {filename: content} or nested "
        "{dirname: {filename: content}}",
    )


class HubSkillSpec(BaseModel):
    slug: str
    name: str
    description: str = ""
    version: str = ""
    source_url: str = ""


class HubInstallRequest(BaseModel):
    bundle_url: str = Field(..., description="Skill URL")
    version: str = Field(default="", description="Optional version tag")
    enable: bool = Field(default=True, description="Enable after import")
    overwrite: bool = Field(
        default=False,
        description="Overwrite existing customized skill",
    )


router = APIRouter(prefix="/skills", tags=["skills"])


@router.get("")
async def list_skills() -> list[SkillSpec]:
    all_skills = SkillService.list_all_skills()
    persisted_envs = load_envs()

    available_skills = list_available_skills()
    skills_spec = []
    for skill in all_skills:
        requires_env, primary_env = _extract_env_requirements(skill.content)
        missing_env = [
            k
            for k in requires_env
            if not (persisted_envs.get(k) or "").strip()
        ]
        skills_spec.append(
            SkillSpec(
                name=skill.name,
                content=skill.content,
                source=skill.source,
                path=skill.path,
                references=skill.references,
                scripts=skill.scripts,
                enabled=skill.name in available_skills,
                requires_env=requires_env,
                primary_env=primary_env,
                missing_env=missing_env,
            ),
        )
    return skills_spec


@router.get("/available")
async def get_available_skills() -> list[SkillSpec]:
    available_skills = SkillService.list_available_skills()
    persisted_envs = load_envs()
    skills_spec = []
    for skill in available_skills:
        requires_env, primary_env = _extract_env_requirements(skill.content)
        missing_env = [
            k
            for k in requires_env
            if not (persisted_envs.get(k) or "").strip()
        ]
        skills_spec.append(
            SkillSpec(
                name=skill.name,
                content=skill.content,
                source=skill.source,
                path=skill.path,
                references=skill.references,
                scripts=skill.scripts,
                enabled=True,
                requires_env=requires_env,
                primary_env=primary_env,
                missing_env=missing_env,
            ),
        )
    return skills_spec


@router.get("/hub/search")
async def search_hub(
    q: str = "",
    limit: int = 20,
) -> list[HubSkillSpec]:
    results = search_hub_skills(q, limit=limit)
    return [
        HubSkillSpec(
            slug=item.slug,
            name=item.name,
            description=item.description,
            version=item.version,
            source_url=item.source_url,
        )
        for item in results
    ]


def _github_token_hint(bundle_url: str) -> str:
    """Hint to set GITHUB_TOKEN when URL is from GitHub/skills.sh."""
    if not bundle_url:
        return ""
    lower = bundle_url.lower()
    if "skills.sh" in lower or "github.com" in lower:
        return " Tip: set GITHUB_TOKEN (or GH_TOKEN) to avoid rate limits."
    return ""


@router.post("/hub/install")
async def install_from_hub(request: HubInstallRequest):
    try:
        result = install_skill_from_hub(
            bundle_url=request.bundle_url,
            version=request.version,
            enable=request.enable,
            overwrite=request.overwrite,
        )
    except ValueError as e:
        detail = str(e)
        logger.warning(
            "Skill hub install 400: bundle_url=%s detail=%s",
            (request.bundle_url or "")[:80],
            detail,
        )
        raise HTTPException(status_code=400, detail=detail) from e
    except RuntimeError as e:
        # Upstream hub is flaky/rate-limited sometimes; surface as bad gateway.
        detail = str(e) + _github_token_hint(request.bundle_url)
        logger.exception(
            "Skill hub install failed (upstream/rate limit): %s",
            e,
        )
        raise HTTPException(status_code=502, detail=detail) from e
    except Exception as e:
        detail = f"Skill hub import failed: {e}" + _github_token_hint(
            request.bundle_url,
        )
        logger.exception("Skill hub import failed: %s", e)
        raise HTTPException(status_code=502, detail=detail) from e
    return {
        "installed": True,
        "name": result.name,
        "enabled": result.enabled,
        "source_url": result.source_url,
    }


@router.post("/batch-disable")
async def batch_disable_skills(skill_name: list[str]) -> None:
    for skill in skill_name:
        SkillService.disable_skill(skill)


@router.post("/batch-enable")
async def batch_enable_skills(skill_name: list[str]) -> None:
    for skill in skill_name:
        SkillService.enable_skill(skill)


@router.post("")
async def create_skill(request: CreateSkillRequest):
    result = SkillService.create_skill(
        name=request.name,
        content=request.content,
        references=request.references,
        scripts=request.scripts,
    )
    return {"created": result}


@router.post("/{skill_name}/disable")
async def disable_skill(skill_name: str):
    result = SkillService.disable_skill(skill_name)
    return {"disabled": result}


@router.post("/{skill_name}/enable")
async def enable_skill(skill_name: str):
    result = SkillService.enable_skill(skill_name)
    return {"enabled": result}


@router.delete("/{skill_name}")
async def delete_skill(skill_name: str):
    """Delete a skill from customized_skills directory permanently.

    This only deletes skills from customized_skills directory.
    Built-in skills cannot be deleted.
    """
    result = SkillService.delete_skill(skill_name)
    return {"deleted": result}


@router.get("/{skill_name}/files/{source}/{file_path:path}")
async def load_skill_file(
    skill_name: str,
    source: str,
    file_path: str,
):
    """Load a specific file from a skill's references or scripts directory.

    Args:
        skill_name: Name of the skill
        source: Source directory ("builtin" or "customized")
        file_path: Path relative to skill directory, must start with
                   "references/" or "scripts/"

    Returns:
        File content as string, or None if not found

    Example:
        GET /skills/my_skill/files/customized/references/doc.md
        GET /skills/builtin_skill/files/builtin/scripts/utils/helper.py
    """
    content = SkillService.load_skill_file(
        skill_name=skill_name,
        file_path=file_path,
        source=source,
    )
    return {"content": content}
