# Kyverno policies on eks-platform-dev

All pods outside kube-system, kyverno and argocd must pass four policies in Deny mode.

require-non-root: every container must set securityContext.runAsNonRoot to true. Fix by adding runAsNonRoot: true and a numeric runAsUser such as 10001.

disallow-latest-tag: images must use a pinned tag. nginx:latest is rejected; use a version tag or a git SHA.

require-resources: every container needs CPU and memory requests plus a memory limit.

disallow-privileged: privileged containers are blocked.

Policies are managed in the eks-platform-gitops repo under policies/. They were rolled out in Audit mode first, then switched to Deny.