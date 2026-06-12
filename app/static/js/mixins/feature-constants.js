/**
 * feature-constants.js — Labels and config for Infra Playground features.
 *
 * Loaded before feature-templates.js and features.js.
 */

/* eslint-disable no-undef */

const FEATURE_LABELS = {
  aws_governance: '🛡️ AWS Governance',
  iac_generator:  '🏗️ Infra as Code Generator',
  k8s_ops:        '☸️ Kubernetes Ops',
  playground:     '🎮 Playground',
};

// Features that support optional diagram generation
const DIAGRAM_FEATURES = new Set(['aws_governance', 'iac_generator', 'k8s_ops', 'playground']);
