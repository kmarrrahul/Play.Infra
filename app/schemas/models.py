"""Request / response models for Infra Playground"""
from pydantic import BaseModel


class KubeCreds(BaseModel):
    """Kubernetes credentials supplied by the user from the UI.

    The user pastes the full content of their kubeconfig file.  The app
    writes it to a per-session temp file and injects KUBECONFIG=<path> into
    the Copilot CLI subprocess environment so kubectl commands run by the
    model automatically use the correct cluster — the same isolation pattern
    used for AWS credentials.
    """
    kubeconfig_content: str = ""  # raw content of ~/.kube/config (or any kubeconfig)
    context: str = ""             # optional: kubectl --context=<name>; empty = kubeconfig default


class AwsCreds(BaseModel):
    """AWS credentials supplied by the user from the UI.

    Supports three authentication methods:
      - role_arn:  User provides an IAM Role ARN to assume.
      - env_vars:  User provides access key / secret key / session token.
      - creds_file: User pastes their ~/.aws/credentials file content.

    Terraform CLI auto-inherits the AWS env vars — no separate auth needed.
    """
    auth_method: str = ""       # "role_arn" | "env_vars" | "creds_file" | ""
    role_arn: str = ""           # For method 1: arn:aws:iam::123456789012:role/...
    access_key: str = ""        # For method 2: AWS_ACCESS_KEY_ID
    secret_key: str = ""        # For method 2: AWS_SECRET_ACCESS_KEY
    session_token: str = ""     # For method 2: AWS_SESSION_TOKEN (optional)
    region: str = "us-east-1"   # AWS_REGION / AWS_DEFAULT_REGION
    creds_file_content: str = ""  # For method 3: raw content of credentials file


class RunRequest(BaseModel):
    # ── Provider selection ────────────────────────────────────────────────
    # "copilot" (default for backward compat) | "antigravity" | "cursor" | "claude_code"
    provider: str = "copilot"
    feature: str                        # "aws_governance" | "iac_generator" | "k8s_ops" | "playground"
    params: dict[str, str]              # query, prompt, target_resource, namespace, etc.
    aws: AwsCreds = AwsCreds()
    kube: KubeCreds = KubeCreds()
    model: str = "claude-sonnet-4.6"
    generate_diagram: bool = False
    # Optional per-session gh CLI token supplied from the UI.
    gh_cli_token: str = ""
    gh_cli_hostname: str = "github.com"
    # Reasoning effort: "" | "low" | "medium" | "high" | "xhigh"
    reasoning_effort: str = ""
    claude_auth_method: str = "anthropic"
    claude_bedrock_region: str = "us-east-1"
    claude_vertex_project: str = ""
    claude_vertex_region: str = "us-central1"
    claude_base_url: str = ""
    copilot_byok_type: str = ""
    copilot_byok_base_url: str = ""
    copilot_byok_wire_api: str = ""
    copilot_byok_api_key: str = ""
    enabled_skills: list[str] = []
    session_id: str | None = None
    inherit_github_env: bool = True


class FollowupRequest(BaseModel):
    # ── Provider selection ────────────────────────────────────────────────
    provider: str = "copilot"
    session_id: str
    query: str
    aws: AwsCreds = AwsCreds()
    kube: KubeCreds = KubeCreds()
    model: str = "claude-sonnet-4.6"
    gh_cli_token: str = ""
    gh_cli_hostname: str = "github.com"
    # Reasoning effort: "" | "low" | "medium" | "high" | "xhigh"
    reasoning_effort: str = ""
    claude_auth_method: str = "anthropic"
    claude_bedrock_region: str = "us-east-1"
    claude_vertex_project: str = ""
    claude_vertex_region: str = "us-central1"
    claude_base_url: str = ""
    copilot_byok_type: str = ""
    copilot_byok_base_url: str = ""
    copilot_byok_wire_api: str = ""
    copilot_byok_api_key: str = ""
    enabled_skills: list[str] = []
    inherit_github_env: bool = True
