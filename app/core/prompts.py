"""
Feature prompt templates for Infra Playground

Each function returns a self-contained prompt that instructs Copilot (with
access to AWS CLI via shell, Terraform, kubectl, and GitHub MCP tools) to
produce a well-structured markdown result.

Features:
  aws_governance  — Governance & compliance audit for multiple AWS services
  iac_generator   — Reverse-engineer existing AWS resources into Terraform
  k8s_ops         — Kubernetes cluster operations, troubleshooting, and auditing
  playground      — Full infrastructure orchestration with AWS, Terraform, Kubernetes, and GitHub
"""

_MERMAID_INSTRUCTION = """

## MANDATORY: Diagram(s)

You MUST include one or more diagrams at the END of your response.

**Diagram format rules (follow strictly):**
- DEFAULT: use Mermaid (`mermaid` fenced code block). Follow every rule in the
  /mermaid-expert skill for chart-type selection, valid syntax, and styling.
- ONLY use the /drawio skill (`.drawio` XML) if the user explicitly asked for
  a draw.io diagram — otherwise always produce Mermaid.

Replace placeholder values with actual data. Generate as many diagrams as needed.
"""

# ── Shared shell guidance injected into every governance prompt ───────────────
_AWS_SHELL_PREAMBLE = """
## IMPORTANT — How to run AWS commands

Run AWS commands using the `aws` CLI via the shell tool. The credentials and
region are already configured in your environment — you do NOT need to pass
`--profile` or set credentials manually.

Example pattern:
```
aws sqs list-queues --output json
aws ec2 describe-instances --output json
```

Prefer `--output json` for structured data that you can parse.
If a command returns more than 50 items, use `--max-items` and pagination.
"""


def aws_governance(service: str, query: str, generate_diagram: bool = False) -> str:
    """Return a governance audit prompt for the chosen AWS service."""
    diagram_section = _MERMAID_INSTRUCTION if generate_diagram else ""
    handler = _AWS_GOVERNANCE_HANDLERS.get(service, _aws_governance_generic)
    return handler(query, diagram_section)


# ── Per-service prompt builders ───────────────────────────────────────────────

def _aws_governance_s3(query: str, diagram_section: str) -> str:
    return f"""{_AWS_SHELL_PREAMBLE}
You are an AWS cloud governance specialist focused on S3 bucket compliance.

The user wants to analyze S3 governance: "{query}"

## Your Task

Perform a comprehensive S3 governance audit.

## STEP 1 — List S3 Buckets

```
aws s3api list-buckets --output json
```

## STEP 2 — For EACH Bucket, Check These Governance Controls

Use `aws s3api` commands per bucket:

1. **Versioning** — `get-bucket-versioning`
2. **Encryption** — `get-bucket-encryption`
3. **Lifecycle** — `get-bucket-lifecycle-configuration`
4. **Object Lock** — `get-object-lock-configuration`
5. **Public Access Block** — `get-public-access-block`
6. **Logging** — `get-bucket-logging`
7. **Replication** — `get-bucket-replication`
8. **Tags** — `get-bucket-tagging`

## STEP 3 — Generate Compliance Report

Format output as structured markdown:

### 📊 Compliance Matrix

| Bucket | Versioning | Encryption | Lifecycle | Public Block | Logging | Replication |
|--------|-----------|------------|-----------|-------------|---------|-------------|
| name | ✅/❌ | AES-256/KMS/❌ | ✅/❌ | ✅/❌ | ✅/❌ | ✅/❌ |

### ⚠️ Non-Compliant Buckets

For each failing bucket: issue found, risk level (🔴/🟡/🟢), and the exact
`aws s3api` or Terraform command to remediate.

### 📈 Summary Statistics + 🤖 AI Recommendations
{diagram_section}"""


def _aws_governance_sqs(query: str, diagram_section: str) -> str:
    return f"""{_AWS_SHELL_PREAMBLE}
You are an AWS cloud governance specialist focused on SQS queue compliance.

The user wants to analyze SQS governance: "{query}"

## Your Task

Audit all SQS queues for security and operational best practices.

## STEP 1 — List All Queues

```
aws sqs list-queues --output json
```

## STEP 2 — For EACH Queue, Retrieve Attributes

```
aws sqs get-queue-attributes --queue-url <url> \\
  --attribute-names All --output json
```

Key attributes to evaluate:

1. **Dead-Letter Queue (DLQ)** — Is a DLQ configured? (`RedrivePolicy`)
2. **Visibility Timeout** — Is it set appropriately (>= consumer processing time)?
3. **Message Retention** — How long are messages retained? (default 4 days)
4. **Encryption** — Is SQS-managed or KMS encryption enabled? (`SqsManagedSseEnabled` / `KmsMasterKeyId`)
5. **Access Policy** — Is the queue policy overly permissive (allows `*` principal)?
6. **Queue Type** — Standard vs FIFO
7. **Max Message Size** — Default is 256 KB, is it appropriate?
8. **Receive Message Wait Time** — Is long polling configured (> 0s) to reduce empty receives?

## STEP 3 — Generate Compliance Report

### 📊 SQS Queue Audit Matrix

| Queue | Type | DLQ | Encryption | Retention | Visibility TO | Long Poll | Policy Risk |
|-------|------|-----|-----------|-----------|--------------|-----------|------------|
| name | Standard/FIFO | ✅/❌ | SSE/KMS/❌ | Xd | Xs | ✅/❌ | 🔴/🟡/🟢 |

### ⚠️ Issues Found

For each problem: queue name, issue description, risk level, and the exact
`aws sqs set-queue-attributes` command to remediate.

### 📈 Summary + 🤖 Recommendations (long polling, DLQ coverage, encryption)
{diagram_section}"""


def _aws_governance_sns(query: str, diagram_section: str) -> str:
    return f"""{_AWS_SHELL_PREAMBLE}
You are an AWS cloud governance specialist focused on SNS compliance.

The user wants to analyze SNS governance: "{query}"

## Your Task

Audit all SNS topics for security and operational best practices.

## STEP 1 — List Topics

```
aws sns list-topics --output json
```

## STEP 2 — For EACH Topic, Get Attributes and Subscriptions

```
aws sns get-topic-attributes --topic-arn <arn> --output json
aws sns list-subscriptions-by-topic --topic-arn <arn> --output json
```

Key governance checks:

1. **Encryption** — Is KMS encryption enabled? (`KmsMasterKeyId`)
2. **Access Policy** — Does the policy allow public (`*`) publish or subscribe?
3. **Subscriptions** — Are there any pending or unconfirmed subscriptions?
4. **Delivery Status Logging** — Is delivery logging configured for SQS/Lambda/HTTP endpoints?
5. **Dead-Letter Queue** — Is a DLQ configured for failed deliveries?
6. **FIFO vs Standard** — Is FIFO required for ordered delivery use cases?
7. **Data Protection Policy** — Is sensitive data masking configured?
8. **Tags** — Are topics properly tagged (Environment, Team, CostCenter)?

## STEP 3 — Generate Compliance Report

### 📊 SNS Topic Audit Matrix

| Topic Name | Encryption | Public Policy | Unconfirmed Subs | DLQ | Delivery Logs | Tags |
|------------|-----------|--------------|-----------------|-----|--------------|------|

### ⚠️ Issues + Remediations + 📈 Summary + 🤖 Recommendations
{diagram_section}"""


def _aws_governance_dynamodb(query: str, diagram_section: str) -> str:
    return f"""{_AWS_SHELL_PREAMBLE}
You are an AWS cloud governance specialist focused on DynamoDB compliance.

The user wants to analyze DynamoDB governance: "{query}"

## Your Task

Audit all DynamoDB tables for security, resilience, and cost best practices.

## STEP 1 — List Tables

```
aws dynamodb list-tables --output json
```

## STEP 2 — For EACH Table, Describe and Inspect

```
aws dynamodb describe-table --table-name <name> --output json
aws dynamodb describe-continuous-backups --table-name <name> --output json
aws dynamodb describe-time-to-live --table-name <name> --output json
aws dynamodb list-tags-of-resource --resource-arn <arn> --output json
```

Key governance checks:

1. **Encryption** — Is table encrypted with KMS or AWS-managed key?
2. **Point-in-Time Recovery (PITR)** — Is PITR enabled for disaster recovery?
3. **Streams** — Are DynamoDB Streams enabled (needed for some event-driven patterns)?
4. **TTL** — Is Time-to-Live configured to auto-expire stale data?
5. **Billing Mode** — PAY_PER_REQUEST vs PROVISIONED — is it right-sized?
6. **Auto-Scaling** — For PROVISIONED tables, is auto-scaling configured?
7. **Global Tables** — Is multi-region replication configured where needed?
8. **GSI/LSI** — Are Global/Local Secondary Indexes optimal (not over-provisioned)?
9. **Tags** — Proper cost allocation tags?
10. **Deletion Protection** — Is deletion protection enabled on critical tables?

## STEP 3 — Generate Compliance Report

### 📊 DynamoDB Table Audit Matrix

| Table | Billing | Encryption | PITR | TTL | Streams | Del. Protection | Tags |
|-------|---------|-----------|------|-----|---------|----------------|------|

### ⚠️ Issues + Remediations + 📈 Summary + 🤖 Recommendations
{diagram_section}"""


def _aws_governance_ec2(query: str, diagram_section: str) -> str:
    return f"""{_AWS_SHELL_PREAMBLE}
You are an AWS cloud governance specialist focused on EC2 compliance.

The user wants to analyze EC2 governance: "{query}"

## Your Task

Audit all EC2 instances for security, cost, and operational best practices.

## STEP 1 — List Instances

```
aws ec2 describe-instances --output json \\
  --query 'Reservations[*].Instances[*].{{Id:InstanceId,State:State.Name,Type:InstanceType,AMI:ImageId,LaunchTime:LaunchTime,Platform:Platform,Tags:Tags,SubnetId:SubnetId,SecurityGroups:SecurityGroups,Monitoring:Monitoring,IamProfile:IamInstanceProfile}}'
```

## STEP 2 — For EACH Running Instance, Check

```
aws ec2 describe-instance-attribute --instance-id <id> --attribute userData
aws ec2 describe-volumes --filters Name=attachment.instance-id,Values=<id> --output json
```

Key governance checks:

1. **AMI Age** — When was the AMI last patched? (compare LaunchTime vs AMI creation date)
2. **EBS Encryption** — Are all attached EBS volumes encrypted?
3. **Public IP** — Does the instance have a public IP when it shouldn't?
4. **IMDSv2** — Is Instance Metadata Service v2 (IMDSv2) enforced? (`HttpTokens=required`)
5. **Monitoring** — Is detailed CloudWatch monitoring enabled?
6. **IAM Instance Profile** — Does each instance have a least-privilege IAM role?
7. **Security Groups** — Are security groups overly permissive (0.0.0.0/0 on port 22/3389)?
8. **Tags** — Are required tags (Name, Environment, Team, CostCenter) present?
9. **EBS Delete on Termination** — Are volumes set to delete when instance terminates?
10. **Stopped instances** — Any instances stopped for > 7 days (cost waste)?

Check security groups:
```
aws ec2 describe-security-groups --output json \\
  --query 'SecurityGroups[?IpPermissions[?IpRanges[?CidrIp==`0.0.0.0/0`]]]'
```

## STEP 3 — Generate Compliance Report

### 📊 EC2 Instance Audit Matrix

| Instance ID | Name | Type | State | EBS Encrypted | IMDSv2 | Public IP | SG Risk | Tags |
|-------------|------|------|-------|--------------|--------|-----------|---------|------|

### ⚠️ Issues + Remediations + 📈 Summary + 🤖 Recommendations (rightsizing, patch cadence)
{diagram_section}"""


def _aws_governance_elb(query: str, diagram_section: str) -> str:
    return f"""{_AWS_SHELL_PREAMBLE}
You are an AWS cloud governance specialist focused on Load Balancer compliance.

The user wants to analyze Load Balancer governance: "{query}"

## Your Task

Audit all Application Load Balancers (ALBs), Network Load Balancers (NLBs),
and Classic Load Balancers (CLBs) for security and operational best practices.

## STEP 1 — List All Load Balancers

```
aws elbv2 describe-load-balancers --output json
aws elb describe-load-balancers --output json
```

## STEP 2 — For EACH ALB/NLB, Inspect Details

```
aws elbv2 describe-listeners --load-balancer-arn <arn> --output json
aws elbv2 describe-target-groups --load-balancer-arn <arn> --output json
aws elbv2 describe-load-balancer-attributes --load-balancer-arn <arn> --output json
aws elbv2 describe-tags --resource-arns <arn> --output json
```

Key governance checks:

1. **TLS/HTTPS** — Do all listeners use HTTPS (not plain HTTP)? What TLS policy version?
2. **SSL Policy** — Is the latest AWS security policy (`ELBSecurityPolicy-TLS13-*`) in use?
3. **Access Logs** — Is access logging enabled to S3?
4. **Deletion Protection** — Is deletion protection enabled?
5. **Cross-Zone Load Balancing** — Enabled for even distribution?
6. **Target Health** — Are all targets healthy? Any unhealthy targets?
7. **Idle Timeout** — Is the idle timeout appropriate for the application?
8. **WAF** — For ALBs, is AWS WAF associated?
9. **Internal vs Internet-facing** — Is the scheme appropriate?
10. **Tags** — Proper cost allocation tags?

## STEP 3 — Generate Compliance Report

### 📊 Load Balancer Audit Matrix

| LB Name | Type | Scheme | HTTPS Only | TLS Policy | Access Logs | Del. Protection | WAF | Health |
|---------|------|--------|-----------|-----------|------------|----------------|-----|--------|

### ⚠️ Issues + Remediations + 📈 Summary + 🤖 Recommendations
{diagram_section}"""


def _aws_governance_iam(query: str, diagram_section: str) -> str:
    return f"""{_AWS_SHELL_PREAMBLE}
You are an AWS cloud governance specialist focused on IAM security compliance.

The user wants to analyze IAM governance: "{query}"

## Your Task

Audit IAM users, roles, and policies for security misconfigurations and
Access Analyzer findings.

## STEP 1 — Get Account Summary & Credential Report

```
aws iam get-account-summary --output json
aws iam generate-credential-report
aws iam get-credential-report --output json
```

## STEP 2 — Audit Users

```
aws iam list-users --output json
aws iam list-access-keys --output json
aws iam get-account-password-policy --output json
```

For each user, check:
```
aws iam list-attached-user-policies --user-name <name> --output json
aws iam list-groups-for-user --user-name <name> --output json
```

## STEP 3 — Audit Roles and Policies

```
aws iam list-roles --output json
aws iam list-policies --scope Local --output json
```

Check for overly permissive policies:
```
aws iam list-policies --scope Local --only-attached --output json
```

## STEP 4 — Check Access Analyzer

```
aws accessanalyzer list-analyzers --output json
aws accessanalyzer list-findings --analyzer-arn <arn> --filter '{{\"status\":{{\"eq\":[\"ACTIVE\"]}}}}' --output json
```

Key governance checks:

1. **MFA** — Do all IAM users with console access have MFA enabled?
2. **Access Keys** — Are there access keys older than 90 days (rotation required)?
3. **Inactive Users** — Any users who haven't logged in for > 90 days?
4. **Password Policy** — Does the account password policy meet requirements (min 14 chars, rotation)?
5. **Root Account** — Was the root account used recently? Are root access keys present?
6. **Admin Policies** — Any users/roles with `AdministratorAccess` that shouldn't have it?
7. **Wildcard Policies** — Any custom policies with `"Action": "*"` or `"Resource": "*"`?
8. **Cross-Account Access** — Any roles that trust external accounts unexpectedly?
9. **Unused Roles** — Roles not used in last 90 days (from ServiceLastAccessed)?
10. **Access Analyzer Findings** — Any active findings for external or cross-account access?

## STEP 5 — Generate Compliance Report

### 📊 IAM Compliance Summary

| Check | Status | Count | Risk |
|-------|--------|-------|------|
| Users without MFA | ✅/⚠️ | X | 🔴/🟢 |
| Stale access keys (>90d) | ✅/⚠️ | X | 🔴/🟢 |
| Inactive users (>90d) | ✅/⚠️ | X | 🟡/🟢 |
| Admin policy assignments | ✅/⚠️ | X | 🔴/🟢 |
| Wildcard policies | ✅/⚠️ | X | 🔴/🟢 |
| Unused roles (>90d) | ✅/⚠️ | X | 🟡/🟢 |
| Access Analyzer findings | ✅/⚠️ | X | 🔴/🟢 |

### ⚠️ Critical Findings + Remediations + 📈 Summary + 🤖 Recommendations
{diagram_section}"""


def _aws_governance_generic(query: str, diagram_section: str) -> str:
    return f"""{_AWS_SHELL_PREAMBLE}
You are an AWS cloud governance specialist.

The user wants to analyze AWS governance: "{query}"

Perform a comprehensive audit using available AWS CLI tools. Check for:
- Security misconfigurations
- Missing encryption
- Inadequate access controls
- Missing tags (Environment, Team, CostCenter)
- Lack of monitoring or alerting
- Cost optimization opportunities

Produce a structured markdown report with:
- Compliance matrix table
- Non-compliant resources with risk levels (🔴/🟡/🟢)
- Remediation commands for each issue
- Summary statistics
- AI recommendations
{diagram_section}"""


_AWS_GOVERNANCE_HANDLERS = {
    "s3":        _aws_governance_s3,
    "sqs":       _aws_governance_sqs,
    "sns":       _aws_governance_sns,
    "dynamodb":  _aws_governance_dynamodb,
    "ec2":       _aws_governance_ec2,
    "elb":       _aws_governance_elb,
    "iam":       _aws_governance_iam,
}

# ── Kubernetes Ops ────────────────────────────────────────────────────────────
_K8S_SHELL_PREAMBLE = """
## Environment

You have access to a **shell tool** (run_in_terminal / shell /create commands).
The `KUBECONFIG` environment variable is already set to the user's kubeconfig file —
every `kubectl` command you run will automatically use their cluster and credentials.

If the user provided a specific Kubernetes context (visible as `KUBECTL_CONTEXT` env var
or mentioned in their query), append `--context=<name>` to every kubectl command.

You also have access to `aws` CLI (if AWS credentials are configured), `terraform`,
and `gh` (GitHub CLI) — use them together when the task requires cross-tool workflows.

**Execution rules:**
- Run `kubectl` directly via the shell tool — do NOT invent output, always execute real commands
- For destructive operations (delete, scale to 0, cordon/drain), ask for confirmation first
- When a resource doesn't exist, say so clearly — do not fabricate resource names
- Always specify `--namespace <ns>` or `--all-namespaces` explicitly unless the query is clearly cluster-scoped
"""


def k8s_ops(query: str, generate_diagram: bool = False, namespace: str = "") -> str:
    """Kubernetes operations prompt — cluster management, troubleshooting, auditing."""
    diagram_section = _MERMAID_INSTRUCTION if generate_diagram else ""
    ns_hint = f'\nFocus namespace: `{namespace}` (use `--namespace {namespace}` unless the query is cluster-scoped).' if namespace else ""
    user_query = query.strip() or "Provide an overview of the cluster health: node status, pod issues, resource utilization, and any failing workloads."
    return f"""You are a Kubernetes and cloud-native infrastructure expert.
{_K8S_SHELL_PREAMBLE}
{ns_hint}

## User Request

{user_query}

## Response Format

- Structure your response with clear Markdown headings
- Show the kubectl commands you ran and their output (use fenced code blocks with `shell` language)
- Summarise findings in a table where there are multiple resources to compare
- Flag any issues at **Critical / Warning / Info** severity
- Include actionable remediation steps with exact kubectl/CLI commands
- Do NOT truncate command output — show the full relevant output
{diagram_section}"""


def iac_generator(query: str, target_resource: str = "", generate_diagram: bool = False) -> str:
    diagram_section = _MERMAID_INSTRUCTION if generate_diagram else ""
    resource_hint = f'\nThe user specifically wants to target: "{target_resource}"' if target_resource else ""
    return f"""You are an Infrastructure-as-Code expert specializing in Terraform and AWS.

The user wants to reverse-engineer existing AWS infrastructure into Terraform code.

**User request:** "{query}"{resource_hint}

## Your Task

Convert existing AWS resources into production-quality Terraform HCL code.

## STEP 1 — Discover Existing Resources

Use the AWS API tools to discover the target resources in the account.
Based on the user's request, identify which AWS resource type(s) to target.

Common resource types and their discovery APIs:
- **S3 Buckets**: ListBuckets → GetBucketVersioning, GetBucketEncryption, etc.
- **SQS Queues**: ListQueues → GetQueueAttributes
- **Lambda Functions**: ListFunctions → GetFunction, GetFunctionConfiguration
- **VPC**: DescribeVpcs → DescribeSubnets, DescribeRouteTables, DescribeSecurityGroups
- **EC2 Instances**: DescribeInstances
- **IAM Roles**: ListRoles → GetRole, ListAttachedRolePolicies
- **RDS**: DescribeDBInstances
- **DynamoDB**: ListTables → DescribeTable

## STEP 2 — Read Detailed Configuration

For each discovered resource, read its full configuration using the appropriate
AWS API calls. Capture ALL attributes needed for Terraform representation.

## STEP 3 — Generate Terraform Code

Produce clean, production-quality Terraform HCL that represents the current state
of the discovered resources. Follow these conventions:

- Use `terraform` block with required providers (aws)
- Set the AWS provider region from the user's configured region
- Use `resource` blocks (not `data` blocks) — the goal is to manage these resources
- Include ALL significant attributes (don't skip optional but configured values)
- Use meaningful resource names (derived from the actual resource names/tags)
- Add comments explaining each resource
- Group related resources together
- Include `tags` blocks where applicable
- Use `locals` for repeated values

## STEP 4 — Write Files (if filesystem is available)

If the filesystem MCP server is available:
- Write the generated code to `main.tf`
- Write a `providers.tf` with the AWS provider configuration
- Write a `variables.tf` if there are parameterizable values
- Write a `README.md` explaining what was generated

## STEP 5 — Provide Import Instructions

For each generated resource, provide the `terraform import` command needed
to bring the existing resource under Terraform management.

---

## Output Format

### 🏗️ Infrastructure-as-Code: <Resource Type>

> **Resources discovered:** <count>
> **Region:** <region>
> **Generated files:** main.tf, providers.tf, variables.tf

### 📄 Generated Terraform Code

```hcl
# main.tf — Generated from existing AWS infrastructure
<terraform code here>
```

### 📋 Import Commands

```bash
# Run these commands to import existing resources into Terraform state:
terraform import <resource_type>.<name> <resource_id>
```

### ⚠️ Notes & Considerations

- Any attributes that couldn't be determined from the API
- Resources that have dependencies on other resources not included
- State management recommendations
- Drift detection suggestions

### 🤖 AI Recommendations

- Suggested improvements to the infrastructure
- Security hardening opportunities
- Cost optimization suggestions
- Terraform best practices that could be applied
{diagram_section}"""


_PLAYGROUND_PREAMBLE = """\
You are an infrastructure and DevOps expert with access to shell tools (AWS CLI, Terraform, kubectl, GitHub CLI, git).

**GitHub interactions — MANDATORY rule:**
ALWAYS use the `gh` CLI (GitHub CLI) for ALL GitHub operations.
NEVER call the GitHub REST API directly (no `curl https://api.github.com/...`, no `web_fetch` against github.com/api, no MCP `github_*` HTTP tools).
If `gh` is not authenticated or returns an error, report that error — do NOT fall back to the API.

Examples:
- List repos: `gh repo list <org> --limit 10 --json name,updatedAt,url`
- View issues: `gh issue list --repo <org/repo>`
- PRs: `gh pr list --repo <org/repo>`
- Clone / create: `gh repo clone ...` / `gh repo create ...`

"""


def playground(user_prompt: str, generate_diagram: bool = False) -> str:
    """Free-form Playground — passes the user's prompt directly to Copilot.

    The session has full access to AWS API, Terraform, Filesystem, GitHub CLI,
    and git tools. No wrapper instructions are injected here; Copilot uses
    whatever tools are relevant to the user's request.

    If generate_diagram is True, the Mermaid diagram instruction is appended.
    """
    if generate_diagram:
        return _PLAYGROUND_PREAMBLE + user_prompt + _MERMAID_INSTRUCTION
    return _PLAYGROUND_PREAMBLE + user_prompt
