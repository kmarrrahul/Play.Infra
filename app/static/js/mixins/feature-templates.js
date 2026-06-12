/** feature-templates.js — Curated prompt templates for each Infra Playground feature. */
/* eslint-disable no-undef */
const PROMPT_TEMPLATES = {

  /* AWS GOVERNANCE */
  aws_governance: [
    {
      label: 'S3 — Full governance audit',
      icon: '🪣',
      service: 's3',
      text: 'Audit all S3 buckets for versioning, encryption, lifecycle rules, public access block, logging, and replication. Output a compliance table with pass/fail per bucket.',
      hint: 'Comprehensive S3 compliance check',
      diagram: true,
    },
    {
      label: 'S3 — Public access exposure',
      icon: '🔓',
      service: 's3',
      text: 'Find all S3 buckets with public access block disabled or bucket policies allowing public read/write. Show risk level and exact AWS CLI remediation commands.',
      hint: 'Critical security — find internet-exposed buckets',
    },
    {
      label: 'IAM — Full security audit',
      icon: '🔑',
      service: 'iam',
      text: 'Run a full IAM security audit: MFA coverage, stale access keys (>90 days), inactive users, overly permissive policies (Action:* or Resource:*), root account usage. Output a risk-ranked table.',
      hint: 'Comprehensive IAM security review',
      model: 'claude-sonnet-4.6',
      diagram: true,
    },
    {
      label: 'EC2 — Security group risks',
      icon: '🔒',
      service: 'ec2',
      text: 'Find all security groups with inbound rules allowing 0.0.0.0/0 on port 22, 3389, or any port. List the instances affected and provide least-privilege replacement rules.',
      hint: 'Critical: open-to-world ingress rules',
    },
    {
      label: 'EC2 — Stopped & idle instances',
      icon: '💸',
      service: 'ec2',
      text: 'Find all stopped EC2 instances and running instances with <5% avg CPU over 7 days. Include attached EBS volume costs and provide terminate/rightsize recommendations.',
      hint: 'Cost optimisation — idle resources',
    },
    {
      label: 'SQS — Queue health & DLQ check',
      icon: '📨',
      service: 'sqs',
      text: 'Audit all SQS queues: DLQ configuration, encryption, message backlog (highlight queues with >1000 messages or messages older than 1 hour), and access policies.',
      hint: 'SQS operational health + compliance',
      diagram: true,
    },
    {
      label: 'DynamoDB — Backup & billing audit',
      icon: '🗄️',
      service: 'dynamodb',
      text: 'Audit all DynamoDB tables for PITR coverage, encryption type, TTL settings, billing mode (on-demand vs provisioned), and deletion protection. Flag non-compliant tables.',
      hint: 'DynamoDB governance + disaster recovery gaps',
    },
    {
      label: 'Load Balancers — HTTPS enforcement',
      icon: '⚖️',
      service: 'elb',
      text: 'Audit all ALBs and NLBs: find listeners on HTTP without redirect-to-HTTPS, check TLS policy versions, verify access logging and deletion protection are enabled.',
      hint: 'LB security — find insecure HTTP listeners',
    },
    {
      label: 'Cross-service tag compliance',
      icon: '🏷️',
      service: 's3',
      text: 'Check EC2 instances, S3 buckets, RDS instances, and Lambda functions for required tags (Environment, Team, CostCenter). List all non-compliant resources grouped by service.',
      hint: 'Multi-service tag compliance audit',
    },
  ],
  /* INFRA AS CODE GENERATOR */
  iac_generator: [
    {
      label: 'S3 buckets → Terraform',
      icon: '📦',
      text: 'Generate Terraform code for all S3 buckets in this account, including their versioning, encryption, lifecycle rules, and public access block configurations.',
      hint: 'Reverse-engineer all S3 buckets',
    },
    {
      label: 'VPC + networking → Terraform',
      icon: '🌐',
      text: 'Generate Terraform code for the default VPC and all its components — subnets, route tables, internet gateways, NAT gateways, and security groups. Include proper resource dependencies.',
      hint: 'Full VPC stack as Terraform',
      model: 'claude-sonnet-4.6',
    },
    {
      label: 'Lambda functions → Terraform',
      icon: '⚡',
      text: 'Generate Terraform code for all Lambda functions including IAM execution roles, environment variables, event source mappings, and VPC configuration.',
      hint: 'Capture all Lambda infrastructure',
    },
    {
      label: 'IAM roles & policies → Terraform',
      icon: '🔑',
      text: 'Generate Terraform code for all IAM roles with their trust policies and attached managed/inline policies. Use data sources for AWS-managed policies.',
      hint: 'Export full IAM configuration',
    },
    {
      label: 'ECS/EKS cluster → Terraform',
      icon: '🐳',
      text: 'Generate Terraform code for all ECS clusters and services (or EKS clusters if present), including task definitions, service configurations, target groups, and IAM roles.',
      hint: 'Containerised workloads as Terraform',
      model: 'claude-sonnet-4.6',
    },
    {
      label: 'RDS instances → Terraform',
      icon: '🗃️',
      text: 'Generate Terraform code for all RDS instances and clusters, including parameter groups, subnet groups, security groups, backup configuration, and encryption settings.',
      hint: 'Database infrastructure as Terraform',
    },
    {
      label: 'Full account → Terraform modules',
      icon: '🏗️',
      text: 'Scan the entire AWS account and generate a modular Terraform structure: separate modules for networking, compute, storage, database, and IAM. Include a root main.tf that wires them together.',
      hint: 'Complete account export — takes longer',
      model: 'claude-sonnet-4.6',
      diagram: true,
    },
    {
      label: 'Specific resource by ARN',
      icon: '🎯',
      text: 'Generate Terraform code for the SQS queue named "order-processing-queue" including its dead-letter queue, IAM policies, and tags. (Replace with your resource name)',
      hint: 'Replace with your specific resource',
    },
  ],
  /* KUBERNETES OPS */
  k8s_ops: [
    {
      label: 'Debug & fix deployment (with reference)',
      icon: '🛠️',
      text: `Cluster: cc-halloween-test-use1-01
Namespace: dev, Deployment: 'infra-playground'
The app was working fine and now its restarting quite often. This happened after someone changed some configurations in the deployment.

Reference Deployment for similar App which is working fine:
Cluster: cc-halloween-test2-use1-01
Namespace: dev, Deployment: 'generic-playground'

Fix the issue (do NOT perform any build or code changes).`,
      hint: 'Compare broken vs reference deployment — diff config and fix',
      model: 'claude-sonnet-4.6',
    },
    {
      label: 'Failing pods & crashloops',
      icon: '🔴',
      text: 'Find all pods not in Running/Completed state — CrashLoopBackOff, Pending, OOMKilled, Error. For each, show last 20 log lines, restart count, and the owning workload.',
      hint: 'Critical: identify broken workloads fast',
    },
    {
      label: 'Deployment rollout status',
      icon: '🚀',
      text: 'List all deployments and their rollout status. Flag any with unavailable replicas, stuck rollouts, or image pull errors. Show the current image tag for each.',
      hint: 'Deployment health across namespaces',
    },
    {
      label: 'Security posture audit',
      icon: '🔒',
      text: 'Find all privileged containers (privileged:true, hostNetwork, hostPID, runAsRoot), wildcard RBAC roles, and namespaces with no NetworkPolicy. Output a risk-ranked summary.',
      hint: 'Combined security audit — RBAC + containers + network',
      model: 'claude-sonnet-4.6',
    },
    {
      label: 'Image tag governance',
      icon: '🏷️',
      text: 'List all unique container images in the cluster grouped by namespace. Flag any using ":latest" tag, images from unapproved registries, or images with known CVE scan failures.',
      hint: 'Image governance — find latest/unknown tags',
    },
    {
      label: 'OOMKilled analysis',
      icon: '💥',
      text: 'Find all containers OOMKilled in the last 24 hours. Show memory limit, peak usage, and suggest appropriate new limits based on actual usage patterns.',
      hint: 'Memory pressure root cause analysis',
    },
    {
      label: 'Helm releases audit',
      icon: '⛵',
      text: 'List all Helm releases across namespaces. Flag releases in FAILED or PENDING state, show chart version vs latest available, and highlight releases that haven\'t been updated in >90 days.',
      hint: 'Helm release health + outdated charts',
    },
    {
      label: 'HPA & autoscaling audit',
      icon: '📈',
      text: 'Audit HorizontalPodAutoscalers: show current vs min vs max replicas, current CPU/memory utilisation, and any HPAs near their limits. Also list deployments with >2 replicas that have NO HPA configured.',
      hint: 'Autoscaling coverage + scaling events',
    },
    {
      label: 'Certificate expiry check',
      icon: '🔐',
      text: 'Find all TLS certificates expiring within 30 days — check cert-manager Certificate resources, Ingress TLS secrets, and manually created TLS secrets. Show expiry date, issuer, and the services relying on each cert.',
      hint: 'Find certs about to expire before they break prod',
    },
    {
      label: 'Namespace resource quota analysis',
      icon: '📦',
      text: 'List all namespaces with their ResourceQuota and LimitRange settings. Show current usage vs quota for CPU, memory, and pod count. Flag namespaces using >80% of their quota and namespaces with NO quota set.',
      hint: 'Resource governance + quota pressure',
    },
    {
      label: 'Rolling update strategy audit',
      icon: '🔄',
      text: 'Find deployments with risky update strategies: Recreate strategy, maxSurge=0 with maxUnavailable=100%, or no PodDisruptionBudget. For each, show the risk and suggest a safer rolling update configuration.',
      hint: 'Prevent zero-downtime deployment failures',
    },
    {
      label: 'Diagnose a specific pod',
      icon: '🔍',
      text: 'Diagnose why pod "my-app-123" in namespace "default" is failing. Check events, describe output, logs (last 100 lines), and referenced ConfigMaps/Secrets. (Replace with your pod)',
      hint: 'Replace pod name and namespace with yours',
    },
  ],
  /* PLAYGROUND — Cross-tool workflows */
  playground: [
    {
      label: 'Debug & fix deployment (with reference)',
      icon: '🛠️',
      text: `Cluster: cc-halloween-test1-use1-01
Namespace: dev, Deployment: 'infra-playground'
The app was working fine and now its restarting quite often. This happened after someone changed some configurations in the deployment.
Github Repo for 'infra-playground' -> https://github.mycompany.com/org1/infra-playground

Reference Deployment for similar App which is working fine:
Cluster: cc-halloween-test2-use1-01
Namespace: dev, Deployment: 'generic-playground'

Github Repo for 'generic-playground' -> https://github.mycompany.com/org1/generic-playground

Fix the issue (do NOT perform any build or code changes). Inspect the Github repo's only if required to get more information.`,
      hint: 'Compare broken vs reference deployment — diff config, check repos, fix',
      model: 'claude-sonnet-4.6',
    },
    {
      label: 'Traffic Gatekeeper',
      icon: '🌐',
      text: `Map every Ingress rule in the cluster to its backend Service and tell me if any Service has zero healthy endpoints. Draw a mermaid flowchart of the broken paths.`,
      hint: 'Find Ingress → Service → endpoint health gaps',
      diagram: true,
      model: 'claude-sonnet-4.6',
    },
    {
      label: 'Storage Auditor — Orphaned PVCs',
      icon: '💾',
      text: `List all PVCs that are not currently mounted to a running Pod. Visualize their 'orphaned' status and create a GitHub issue to clean them up and save costs.`,
      hint: 'Find orphaned PVCs and file cleanup GitHub issue',
      diagram: true,
      model: 'claude-sonnet-4.6',
    },
    {
      label: 'Pod Blast Radius',
      icon: '🔭',
      text: `Find the 'grafana' pod in the 'devops' namespace. Map out its full 'Blast Radius': identify its Ingress route, the Service exposing it, the ServiceAccount it uses for identity, and any PVCs it has mounted for storage etc. Visualize this entire stack as a Mermaid diagram and commit the diagram as grafana.md to my Gists https://gist.github.mycompany.com/myuser`,
      hint: 'Full dependency map of any pod — Ingress, Service, SA, PVCs',
      diagram: true,
      model: 'claude-sonnet-4.6',
    },
    {
      label: 'EKS node health vs EC2 state',
      icon: '☸️',
      text: `Cross-check EKS node health with underlying EC2 instances.

1. kubectl get nodes -o wide — list nodes with instance IDs and status.
2. aws ec2 describe-instances — get EC2 state, type, and AZ for each node.
3. Flag mismatches: nodes NotReady in k8s but Running in EC2 (or vice versa).
4. Show the EKS node group label and suggest remediation.`,
      hint: 'kubectl + AWS — EKS node reconciliation',
      model: 'claude-sonnet-4.6',
    },
    {
      label: 'IRSA permission audit (EKS pods → IAM)',
      icon: '🔐',
      text: `Audit pod-to-IAM bindings via IRSA (IAM Roles for Service Accounts).

1. kubectl get serviceaccounts -A -o json — find all SAs with eks.amazonaws.com/role-arn annotation.
2. For each role ARN, aws iam get-role + aws iam list-attached-role-policies.
3. Flag overly permissive roles (AdministratorAccess, *FullAccess).
4. Output a table: namespace | service-account | role | risk-level.`,
      hint: 'kubectl + AWS — pod IAM permission mapping',
      model: 'claude-sonnet-4.6',
      diagram: true,
    },
    {
      label: 'Export k8s resources → Terraform',
      icon: '📐',
      text: `Reverse-engineer live Kubernetes resources into Terraform code.

1. kubectl get deployments,services,configmaps,ingress -A -o json.
2. Generate main.tf using kubernetes_deployment, kubernetes_service, kubernetes_config_map resources.
3. Group by namespace. Include the provider block wired to EKS via aws eks get-token.`,
      hint: 'kubectl + Terraform — reverse-engineer cluster',
      model: 'claude-sonnet-4.6',
      diagram: true,
    },
    {
      label: 'Detect k8s drift from Terraform state',
      icon: '🔄',
      text: `Detect drift between live cluster state and Terraform-managed resources.

1. kubectl get deployments -A -o json — capture live replica counts, images, resource limits.
2. terraform show -json — read the desired state.
3. Compare image tags, replica counts, and limits between the two.
4. Report resources in the cluster but missing from Terraform state (manually created).`,
      hint: 'kubectl + Terraform — infrastructure drift detection',
      model: 'claude-sonnet-4.6',
    },
    {
      label: 'Running images vs GitHub latest releases',
      icon: '🚢',
      text: `Are your pods running the latest versions?

1. kubectl get pods -A — list all running container images with tags.
2. For each image matching <org>/<repo>:<tag>, use gh release list --repo <org>/<repo> --limit 3.
3. Flag pods running a version older than the latest release.
4. Output kubectl set image commands to update outdated deployments.`,
      hint: 'kubectl + GitHub — image freshness audit',
      model: 'claude-sonnet-4.6',
    },
    {
      label: 'GitHub deploy → watch k8s rollout',
      icon: '🎯',
      text: `Trigger a GitHub Actions deploy and monitor the Kubernetes rollout.

1. gh workflow run deploy.yml --repo SE/my-repo --field environment=staging.
2. Poll gh run list until the workflow completes.
3. kubectl rollout status deployment/my-app -n staging.
4. kubectl get pods -n staging -l app=my-app — show final pod state.

(Replace SE/my-repo, deploy.yml, my-app, staging with your values)`,
      hint: 'GitHub Actions + kubectl — end-to-end deploy watch',
      model: 'claude-sonnet-4.6',
    },
    {
      label: 'Pod → EBS volume compliance map',
      icon: '💾',
      text: `Map running pods to their underlying EBS volumes and check compliance.

1. kubectl get pv -o json — find EBS-backed PersistentVolumes (volumeHandle).
2. aws ec2 describe-volumes — get size, IOPS, encryption, and tags for each volume.
3. Cross-reference with pods via PVC bindings.
4. Flag unencrypted volumes and volumes missing backup/cost tags.`,
      hint: 'kubectl + AWS — storage compliance mapping',
    },
    {
      label: 'Full infra health dashboard',
      icon: '📊',
      text: `Build a combined health dashboard across AWS and Kubernetes.

1. kubectl get nodes,pods — cluster node count, pod status summary (Running/Pending/Failed).
2. aws ec2 describe-instances — EC2 count by state (running/stopped).
3. aws s3api list-buckets + head-bucket — S3 bucket count and region distribution.
4. Combine into a single summary table with health indicators.`,
      hint: 'AWS + kubectl — unified infrastructure overview',
      diagram: true,
    },
    {
      label: 'Terraform plan → GitHub PR comment',
      icon: '📝',
      text: `Generate a Terraform plan summary suitable for a GitHub PR comment.

1. Scan the AWS account and identify resources that would change if Terraform were applied.
2. Format output as a GitHub-flavoured Markdown table: resource | action (create/update/destroy) | details.
3. Include a summary line: "X to add, Y to change, Z to destroy".
4. Wrap in a collapsible <details> block ready to paste into a PR.`,
      hint: 'Terraform + GitHub — PR-ready plan summary',
      model: 'claude-sonnet-4.6',
    },
  ],
};
