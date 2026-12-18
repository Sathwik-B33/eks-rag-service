# Secrets on eks-platform-dev

Secrets are stored in AWS Secrets Manager under the eks-platform-dev/ prefix, never in Git.

External Secrets Operator syncs them into Kubernetes Secrets using EKS Pod Identity. The IAM role can only read eks-platform-dev/* secrets.

To add a secret: create it in Secrets Manager, then add an ExternalSecret that references the ClusterSecretStore aws-secrets-manager. Sync happens every hour or on demand with the force-sync annotation.