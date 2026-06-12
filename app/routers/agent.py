import os
import json
import uuid
import pathlib
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from sse_starlette.sse import EventSourceResponse

from ..schemas.models import RunRequest, FollowupRequest
from .. import skills
from ..dependencies import _get_json_body, _extract_token, _SUPPORTED_PROVIDERS, _PROMPT_BUILDERS, logger
from ..dependencies import copilot_service, antigravity_service, cursor_service, claude_service

router = APIRouter()

async def fetch_openai_models(base_url: str, api_key: str) -> list:
    import httpx
    url = base_url.rstrip("/") + "/models"
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, headers={"Authorization": f"Bearer {api_key}"}, timeout=5.0)
            resp.raise_for_status()
            data = resp.json()
            models = data.get("data", [])
            return [{"id": m.get("id"), "name": m.get("id"), "supportsReasoning": False} for m in models if m.get("id")]
    except Exception as e:
        logger.error("Error fetching models from %s: %s", url, e)
        return []

@router.post("/api/models")
async def get_models(request: Request):
    """Return available models for the specified provider."""
    raw_body = await _get_json_body(request)
    provider = raw_body.get("provider", "copilot")
    auth_method = raw_body.get("auth_method", "anthropic")
    base_url = raw_body.get("base_url", "")
    region = raw_body.get("region", "us-east-1")
    
    token = raw_body.get("__auth_token") if "__auth_token" in raw_body else _extract_token(request)
    
    if not token:
        return JSONResponse({"error": "Missing Authorization header"}, status_code=401)

    if provider == "antigravity":
        if not antigravity_service:
            return JSONResponse({"error": "Antigravity SDK is not installed."}, status_code=501)
        models = await antigravity_service.list_models(token)
    elif provider == "cursor":
        if not cursor_service:
            return JSONResponse({"error": "Cursor SDK is not installed."}, status_code=501)
        models = await cursor_service.list_models(token)
    elif provider == "claude":
        if not claude_service:
            return JSONResponse({"error": "Claude Agent SDK is not installed."}, status_code=501)
        models = await claude_service.list_models(token, auth_method, region, base_url)
    else:
        if auth_method in ("openai", "azure", "anthropic") and base_url:
            models = await fetch_openai_models(base_url, token)
        else:
            if not copilot_service:
                return JSONResponse({"error": "GitHub Copilot SDK is not installed."}, status_code=501)
            models = await copilot_service.list_models(token)
    return JSONResponse({"models": models})

@router.post("/api/run")
async def run_feature(request: Request):
    raw_body = await _get_json_body(request)
    body = RunRequest(**raw_body)
    token = raw_body.get("__auth_token") if "__auth_token" in raw_body else _extract_token(request)
    
    if not token:
        return JSONResponse({"error": "Missing Authorization header"}, status_code=401)

    if not body.session_id:
        body.session_id = str(uuid.uuid4())

    provider = body.provider or "copilot"
    if provider not in _SUPPORTED_PROVIDERS:
        return JSONResponse({"error": f"Unknown provider: {provider}"}, status_code=400)

    auth_method = "OAuth" if token.startswith(("gho_", "ghu_")) else "PAT/API-Key"
    logger.info("run_feature: provider=%s feature=%s model=%s reasoning_effort=%s auth=%s",
                provider, body.feature, body.model, body.reasoning_effort or "(none)", auth_method)

    if body.aws:
        _method = body.aws.auth_method or "unknown"
        _key_hint = (body.aws.access_key or "")[:8] + "****" if body.aws.access_key else "(none)"
        _region = body.aws.region or "us-east-1"
        logger.info(
            "run_feature: AWS creds source=UI method=%s access_key_hint=%s region=%s session_token=%s",
            _method, _key_hint, _region, "present" if body.aws.session_token else "absent",
        )
    else:
        _env_key = os.environ.get("AWS_ACCESS_KEY_ID", "")
        if _env_key:
            logger.info(
                "run_feature: AWS creds source=ENV_VAR access_key_hint=%s region=%s",
                _env_key[:8] + "****",
                os.environ.get("AWS_DEFAULT_REGION") or os.environ.get("AWS_REGION") or "(none)",
            )
        else:
            logger.info("run_feature: AWS creds source=NONE")

    if body.kube and body.kube.kubeconfig_content:
        logger.info("run_feature: kube creds source=UI context=%s", body.kube.context or "(kubeconfig default)")
    elif os.environ.get("KUBECONFIG") or os.path.isfile(os.path.expanduser("~/.kube/config")):
        logger.info("run_feature: kube creds source=SERVER_KUBECONFIG")
    else:
        logger.info("run_feature: kube creds source=NONE")

    builder = _PROMPT_BUILDERS.get(body.feature)
    if not builder:
        return JSONResponse({"error": f"Unknown feature: {body.feature}"}, status_code=400)

    prompt = builder(body.params, body.generate_diagram)
    gh_cli_token = body.gh_cli_token.strip()
    if not gh_cli_token:
        gh_cli_token = os.environ.get("GH_TOKEN_CLI", "").strip()

    active_skills_dir = None
    if body.enabled_skills:
        workspace_id = copilot_service._token_key(token) if copilot_service else "default"
        run_session_id = uuid.uuid4().hex
        active_skills_dir = skills.compile_active_skills(body.enabled_skills, workspace_id, run_session_id)

    if provider == "antigravity":
        async def _ag_generator():
            try:
                async for event in antigravity_service.run_feature(
                    api_key=token, prompt=prompt, aws=body.aws, kube=body.kube, model=body.model,
                    feature_id=body.feature, reasoning_effort=body.reasoning_effort,
                    system_instructions="", gh_cli_token=gh_cli_token, gh_cli_hostname=body.gh_cli_hostname,
                    active_skills_dir=active_skills_dir, inherit_github_env=body.inherit_github_env,
                ):
                    yield json.dumps(event)
            except Exception as exc:
                logger.exception("run_feature error (antigravity)")
                yield json.dumps({"type": "error", "message": str(exc)})
        return EventSourceResponse(_ag_generator())

    elif provider == "cursor":
        async def _cursor_generator():
            try:
                async for event in cursor_service.run_feature(
                    api_key=token, prompt=prompt, aws=body.aws, kube=body.kube, model=body.model,
                    feature_id=body.feature, reasoning_effort=body.reasoning_effort,
                    system_instructions="", gh_cli_token=gh_cli_token, gh_cli_hostname=body.gh_cli_hostname,
                    active_skills_dir=active_skills_dir, inherit_github_env=body.inherit_github_env,
                ):
                    yield json.dumps(event)
            except Exception as exc:
                logger.exception("run_feature error (cursor)")
                yield json.dumps({"type": "error", "message": str(exc)})
        return EventSourceResponse(_cursor_generator())

    elif provider == "claude":
        async def _claude_generator():
            try:
                async for event in claude_service.run_feature(
                    api_key=token, prompt=prompt, session_id=body.session_id, aws=body.aws, kube=body.kube, model=body.model,
                    feature_id=body.feature, reasoning_effort=body.reasoning_effort, system_instructions="",
                    auth_method=body.claude_auth_method, bedrock_region=body.claude_bedrock_region,
                    vertex_project=body.claude_vertex_project, vertex_region=body.claude_vertex_region,
                    base_url=body.claude_base_url, gh_cli_token=gh_cli_token, gh_cli_hostname=body.gh_cli_hostname,
                    active_skills_dir=active_skills_dir, inherit_github_env=body.inherit_github_env,
                ):
                    yield json.dumps(event)
            except Exception as exc:
                logger.exception("run_feature error (claude)")
                yield json.dumps({"type": "error", "message": str(exc)})
        return EventSourceResponse(_claude_generator())

    else:
        async def _copilot_generator():
            byok_dict = {}
            if body.copilot_byok_type:
                byok_dict = {
                    "type": body.copilot_byok_type, "base_url": body.copilot_byok_base_url,
                    "wire_api": body.copilot_byok_wire_api, "api_key": body.copilot_byok_api_key,
                }
            try:
                async for event in copilot_service.run_feature(
                    token, prompt, body.aws, body.kube, body.model, feature_id=body.feature, gh_cli_token=gh_cli_token,
                    gh_cli_hostname=body.gh_cli_hostname, byok=byok_dict, active_skills_dir=active_skills_dir,
                    inherit_github_env=body.inherit_github_env,
                ):
                    yield json.dumps(event)
            except Exception as exc:
                logger.exception("run_feature error (copilot)")
                yield json.dumps({"type": "error", "message": str(exc)})
        return EventSourceResponse(_copilot_generator())

@router.post("/api/followup")
async def followup(request: Request):
    raw_body = await _get_json_body(request)
    body = FollowupRequest(**raw_body)
    token = raw_body.get("__auth_token") if "__auth_token" in raw_body else _extract_token(request)
    
    if not token:
        return JSONResponse({"error": "Missing Authorization header"}, status_code=401)

    if not body.session_id or not body.query.strip():
        return JSONResponse({"error": "session_id and query are required"}, status_code=400)

    provider = body.provider or "copilot"
    logger.info("followup: provider=%s session_id=%s", provider, body.session_id)

    gh_cli_token = body.gh_cli_token.strip()
    if not gh_cli_token:
        gh_cli_token = os.environ.get("GH_TOKEN_CLI", "").strip()

    active_skills_dir = None
    if body.enabled_skills:
        workspace_id = copilot_service._token_key(token) if copilot_service else "default"
        active_skills_dir = skills.compile_active_skills(body.enabled_skills, workspace_id, body.session_id)

    if provider == "antigravity":
        async def _ag_followup():
            try:
                async for event in antigravity_service.run_followup(
                    api_key=token, session_id=body.session_id, query=body.query, aws=body.aws, kube=body.kube,
                    model=body.model, reasoning_effort=body.reasoning_effort, gh_cli_token=gh_cli_token,
                    gh_cli_hostname=body.gh_cli_hostname, active_skills_dir=active_skills_dir,
                ):
                    yield json.dumps(event)
            except Exception as exc:
                logger.exception("followup error (antigravity)")
                yield json.dumps({"type": "error", "message": str(exc)})
        return EventSourceResponse(_ag_followup())

    elif provider == "cursor":
        async def _cursor_followup():
            try:
                async for event in cursor_service.run_followup(
                    api_key=token, session_id=body.session_id, query=body.query, aws=body.aws, kube=body.kube,
                    model=body.model, reasoning_effort=body.reasoning_effort, gh_cli_token=gh_cli_token,
                    gh_cli_hostname=body.gh_cli_hostname, active_skills_dir=active_skills_dir,
                    inherit_github_env=body.inherit_github_env,
                ):
                    yield json.dumps(event)
            except Exception as exc:
                logger.exception("followup error (cursor)")
                yield json.dumps({"type": "error", "message": str(exc)})
        return EventSourceResponse(_cursor_followup())

    elif provider == "claude":
        async def _claude_followup():
            try:
                async for event in claude_service.run_followup(
                    api_key=token, session_id=body.session_id, query=body.query, aws=body.aws, kube=body.kube,
                    model=body.model, reasoning_effort=body.reasoning_effort, auth_method=body.claude_auth_method,
                    bedrock_region=body.claude_bedrock_region, vertex_project=body.claude_vertex_project,
                    vertex_region=body.claude_vertex_region, base_url=body.claude_base_url,
                    gh_cli_token=gh_cli_token, gh_cli_hostname=body.gh_cli_hostname, active_skills_dir=active_skills_dir,
                    inherit_github_env=body.inherit_github_env,
                ):
                    yield json.dumps(event)
            except Exception as exc:
                logger.exception("followup error (claude)")
                yield json.dumps({"type": "error", "message": str(exc)})
        return EventSourceResponse(_claude_followup())

    else:
        async def _copilot_followup():
            byok_dict = {}
            if body.copilot_byok_type:
                byok_dict = {
                    "type": body.copilot_byok_type, "base_url": body.copilot_byok_base_url,
                    "wire_api": body.copilot_byok_wire_api, "api_key": body.copilot_byok_api_key,
                }
            try:
                async for event in copilot_service.run_followup(
                    token, body.session_id, body.query, body.aws, body.kube, body.model,
                    reasoning_effort=body.reasoning_effort, byok=byok_dict, gh_cli_token=body.gh_cli_token,
                    gh_cli_hostname=body.gh_cli_hostname, active_skills_dir=active_skills_dir,
                    inherit_github_env=body.inherit_github_env,
                ):
                    yield json.dumps(event)
            except Exception as exc:
                logger.exception("followup error (copilot)")
                yield json.dumps({"type": "error", "message": str(exc)})
        return EventSourceResponse(_copilot_followup())
