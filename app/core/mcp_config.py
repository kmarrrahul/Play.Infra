"""
Infrastructure MCP server configuration.

Configures MCP servers for Terraform CLI and Filesystem access.
AWS interactions are performed via plain AWS CLI commands (shell tool) rather
than MCP, because the awslabs.aws-api-mcp-server:
  - Provides only a single `call_aws` wrapper tool (not fine-grained services)
  - Is explicitly NOT designed for multi-tenant / concurrent-user environments
  - Adds subprocess startup latency on every session

Credentials are injected per-session from the user's UI input, supporting
three authentication methods:
  1. Role ARN — user provides an IAM role ARN, app assumes it via STS
  2. Environment Variables — user provides access key / secret key directly
  3. Credentials File — user pastes file content, written to a temp path

Concurrent multi-user access is maintained because each Copilot session spawns
its own CopilotClient subprocess with isolated environment variables. AWS CLI
commands run by the model via the shell tool automatically inherit those per-user
credentials.

Terraform CLI auto-inherits AWS env vars — no separate auth needed.
"""
import hashlib
import logging
import os
import shutil
import stat
import tempfile

logger = logging.getLogger(__name__)

# ── Temp directory for per-session credentials files ──────────────────────────
_CREDS_BASE_DIR = os.path.join(tempfile.gettempdir(), "infra-agent-creds")


def _ensure_creds_dir(session_key: str) -> str:
    """Create a unique temp directory for a session's credentials file.

    Returns the full path to the directory (e.g. /tmp/infra-agent-creds/<key>/).
    Directory is created with 0o700 permissions.
    """
    creds_dir = os.path.join(_CREDS_BASE_DIR, session_key)
    os.makedirs(creds_dir, mode=0o700, exist_ok=True)
    return creds_dir


def cleanup_creds_dir(session_key: str) -> None:
    """Remove the temp credentials directory for a session."""
    creds_dir = os.path.join(_CREDS_BASE_DIR, session_key)
    if os.path.isdir(creds_dir):
        shutil.rmtree(creds_dir, ignore_errors=True)
        logger.debug("Cleaned up credentials dir for session key %s", session_key)


def _write_creds_file(session_key: str, content: str) -> str:
    """Write credentials file content to a temp path, return the file path."""
    creds_dir = _ensure_creds_dir(session_key)
    creds_path = os.path.join(creds_dir, "credentials")
    with open(creds_path, "w", encoding="utf-8") as f:
        f.write(content)
    os.chmod(creds_path, stat.S_IRUSR | stat.S_IWUSR)  # 0o600
    logger.debug("Wrote credentials file for session key %s", session_key)
    return creds_path


def _write_kubeconfig_file(session_key: str, content: str) -> str:
    """Write kubeconfig content to a per-session temp path, return the file path.

    The file is given 0o600 permissions so only the running user can read it.
    """
    creds_dir = _ensure_creds_dir(session_key)
    kube_path = os.path.join(creds_dir, "kubeconfig")
    with open(kube_path, "w", encoding="utf-8") as f:
        f.write(content)
    os.chmod(kube_path, stat.S_IRUSR | stat.S_IWUSR)  # 0o600
    logger.debug("Wrote kubeconfig for session key %s", session_key)
    return kube_path



def build_kube_env(
    kubeconfig_content: str = "",
    context: str = "",
    session_key: str = "",
) -> dict[str, str]:
    """Build KUBECONFIG environment variable from user-supplied kubeconfig content.

    If content is non-empty, writes it to a unique per-session temp file and
    returns {"KUBECONFIG": path}.  Optionally adds KUBECTL_CONTEXT if provided.
    If content is empty, returns {} so the Copilot CLI process inherits whatever
    kubeconfig the server itself has (e.g. an in-cluster service account).
    """
    env: dict[str, str] = {}
    if kubeconfig_content and session_key:
        kube_path = _write_kubeconfig_file(session_key, kubeconfig_content)
        env["KUBECONFIG"] = kube_path
    if context:
        env["KUBECTL_CONTEXT"] = context
    return env


def _build_aws_env(
    auth_method: str = "",
    access_key: str = "",
    secret_key: str = "",
    session_token: str = "",
    region: str = "us-east-1",
    role_arn: str = "",
    creds_file_content: str = "",
    session_key: str = "",
) -> dict[str, str]:
    """Build AWS-specific environment variables for MCP subprocess injection.

    Returns a dict of env vars to merge into the subprocess environment.
    """
    env: dict[str, str] = {}

    # Always set region
    if region:
        env["AWS_REGION"] = region
        env["AWS_DEFAULT_REGION"] = region

    if auth_method == "role_arn" and role_arn:
        # Method 1: Assume Role — set the role ARN.
        # The MCP subprocess (or a wrapper) must call sts:AssumeRole.
        # If the app itself has base credentials (e.g. from EKS IRSA), the
        # subprocess inherits them and uses them to assume the target role.
        env["AWS_ROLE_ARN"] = role_arn
        # Also pass any base credentials from the app's own env (IRSA, instance profile)
        for key in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"):
            val = os.environ.get(key, "")
            if val:
                env[key] = val

    elif auth_method == "env_vars" and access_key and secret_key:
        # Method 2: Direct credentials via environment variables
        env["AWS_ACCESS_KEY_ID"] = access_key
        env["AWS_SECRET_ACCESS_KEY"] = secret_key
        if session_token:
            env["AWS_SESSION_TOKEN"] = session_token

    elif auth_method == "creds_file" and creds_file_content and session_key:
        # Method 3: Credentials file — write to a unique per-session temp path
        creds_path = _write_creds_file(session_key, creds_file_content)
        env["AWS_SHARED_CREDENTIALS_FILE"] = creds_path

    else:
        # No auth method specified — fall back to app's own env credentials
        for key in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY",
                     "AWS_SESSION_TOKEN", "AWS_SHARED_CREDENTIALS_FILE"):
            val = os.environ.get(key, "")
            if val:
                env[key] = val

    return env


def build_aws_env(
    auth_method: str = "",
    access_key: str = "",
    secret_key: str = "",
    session_token: str = "",
    region: str = "us-east-1",
    role_arn: str = "",
    creds_file_content: str = "",
    session_key: str = "",
) -> dict[str, str]:
    """Public alias for _build_aws_env — used by copilot_service to inject
    credentials into the Copilot CLI subprocess environment."""
    return _build_aws_env(
        auth_method=auth_method,
        access_key=access_key,
        secret_key=secret_key,
        session_token=session_token,
        region=region,
        role_arn=role_arn,
        creds_file_content=creds_file_content,
        session_key=session_key,
    )


def get_infra_mcp_config(
    auth_method: str = "",
    access_key: str = "",
    secret_key: str = "",
    session_token: str = "",
    region: str = "us-east-1",
    role_arn: str = "",
    creds_file_content: str = "",
    session_key: str = "",
    enable_filesystem: bool = False,
    fs_allowed_dirs: list[str] | None = None,
) -> dict:
    """
    Return the combined MCP server config dict for all Infra Agent tools.

    Configures:
      - @hashicorp/terraform-mcp-server (npx) — Terraform operations
      - @modelcontextprotocol/server-filesystem (npx) — file system access

    AWS CLI interactions are handled directly via the model's shell tool;
    credentials are injected into the Copilot CLI subprocess environment so
    every `aws` command the model runs inherits the per-user credentials.
    """
    aws_env = _build_aws_env(
        auth_method=auth_method,
        access_key=access_key,
        secret_key=secret_key,
        session_token=session_token,
        region=region,
        role_arn=role_arn,
        creds_file_content=creds_file_content,
        session_key=session_key,
    )

    has_aws_creds = bool(
        aws_env.get("AWS_ACCESS_KEY_ID")
        or aws_env.get("AWS_ROLE_ARN")
        or aws_env.get("AWS_SHARED_CREDENTIALS_FILE")
    )

    config: dict = {}

    # ── Terraform MCP Server ──────────────────────────────────────────────
    # Terraform inherits the user's AWS env vars for authentication.
    # Only configured when AWS credentials are present (Terraform needs them).
    if has_aws_creds:
        config["terraform"] = {
            "type": "local",
            "command": "npx",
            "args": [
                "-y",
                "@hashicorp/terraform-mcp-server",
            ],
            "tools": ["*"],
            "env": {**aws_env},
        }
    else:
        logger.warning(
            "Infra MCP: no AWS credentials provided — "
            "Terraform tools will not be available."
        )

    # ── Filesystem MCP Server ─────────────────────────────────────────────
    if enable_filesystem:
        allowed = fs_allowed_dirs or ["/tmp/infra-agent-workspace"]
        # Ensure dirs exist
        for d in allowed:
            os.makedirs(d, exist_ok=True)

        config["filesystem"] = {
            "type": "local",
            "command": "npx",
            "args": [
                "-y",
                "@modelcontextprotocol/server-filesystem",
                *allowed,
            ],
            "tools": ["*"],
            "env": {},
        }

    if not config:
        logger.info("No MCP servers configured (no credentials provided).")
    else:
        logger.info(
            "Infra MCP: configured %d servers — %s (auth=%s, region=%s). "
            "AWS CLI and kubectl run directly via shell tool with per-user credentials.",
            len(config),
            ", ".join(config.keys()),
            auth_method or "inherited",
            region,
        )

    return config
