# CI/CD Architecture

## Plain-language overview

The Wá wo event project uses GitHub Actions to automatically test changes and prepare controlled AWS deployments.

Continuous Integration checks whether the application is safe to merge. Continuous Deployment provides a repeatable process for deploying the application to AWS.

## Continuous Integration

The `ci.yml` workflow runs when:

- Code is pushed to `main`.
- Code is pushed to a `feature/**` branch.
- A pull request targets `main`.
- The workflow is started manually.

The workflow:

1. Creates a temporary Ubuntu runner.
2. Installs Python 3.11.
3. Installs the development dependencies.
4. Runs the automated Python tests.
5. Installs AWS SAM CLI.
6. validates the application SAM template.
7. Validates the OIDC and deployment-access templates.
8. Builds the SAM application.

The `main` branch is protected by a GitHub ruleset. The `Test and build` status check must pass before a pull request can be merged.

## Continuous Deployment

The `deploy.yml` workflow is manually triggered and restricted to the `main` branch.

Before deployment, it repeats the tests, template validation, and SAM build. It then requests temporary AWS credentials and deploys the application through AWS CloudFormation.

The application stack name is:

`wa-wo-event-dev`

The deployment workflow is prepared during Phase 3. The application deployment will be executed and verified during Phase 5.

## Secure AWS authentication

GitHub Actions uses OpenID Connect instead of permanent AWS access keys.

The authentication sequence is:

1. GitHub creates a short-lived OIDC identity token.
2. AWS verifies that the token belongs to the correct repository and the `main` branch.
3. AWS allows GitHub to assume the deployment role temporarily.
4. The credentials expire automatically after the workflow.

The trust policy uses the permanent GitHub owner and repository IDs, protecting it from repository or account renaming.

## Deployment roles

Two separate IAM roles are used:

- `wa-wo-event-github-actions-us-east-1`: assumed temporarily by GitHub Actions.
- `wa-wo-event-cloudformation-execution-us-east-1`: assumed by CloudFormation while creating application resources.

The GitHub role can upload deployment artifacts and manage only Wá wo event CloudFormation stacks. It can pass only the designated CloudFormation execution role.

## Deployment artifact storage

Packaged Lambda code is stored temporarily in the private S3 bucket:

`wa-wo-event-artifacts-158207783264-us-east-1`

Public access is blocked, encryption and versioning are enabled, and old artifacts are automatically deleted.

## Repository variables

GitHub stores non-secret configuration values for:

- AWS account ID
- AWS region
- GitHub Actions role ARN
- CloudFormation execution role ARN
- SAM artifact bucket

No AWS access key or secret access key is stored in GitHub.