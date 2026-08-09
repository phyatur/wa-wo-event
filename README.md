# Wá wo event

Wá wo event is a serverless event registration web application built as an AWS cloud computing capstone project.

The project replaces a manual Microsoft Forms and spreadsheet workflow with a public website and REST API. Visitors can discover events, register, retrieve their registrations by email, and cancel a registration.

The current release is a working development environment deployed in AWS `us-east-1`.

## Live project

| Resource | Link |
| --- | --- |
| Live frontend | [https://duyj71sqmf2y9.cloudfront.net](https://duyj71sqmf2y9.cloudfront.net) |
| API base URL | [https://r1bparu9oc.execute-api.us-east-1.amazonaws.com/dev](https://r1bparu9oc.execute-api.us-east-1.amazonaws.com/dev) |
| GitHub repository | [https://github.com/phyatur/wa-wo-event](https://github.com/phyatur/wa-wo-event) |
| Version 1.0.0 release | [https://github.com/phyatur/wa-wo-event/releases/tag/v1.0.0](https://github.com/phyatur/wa-wo-event/releases/tag/v1.0.0) |
| Continuous Integration | [GitHub Actions](https://github.com/phyatur/wa-wo-event/actions/workflows/ci.yml) |

> The deployed URLs belong to a development environment and may be removed when the capstone demonstration period ends to avoid unnecessary AWS charges.

## Table of contents

- [Problem and objective](#problem-and-objective)
- [What the application can do](#what-the-application-can-do)
- [Architecture at a glance](#architecture-at-a-glance)
- [How a request moves through the system](#how-a-request-moves-through-the-system)
- [AWS services and design decisions](#aws-services-and-design-decisions)
- [API reference](#api-reference)
- [DynamoDB data design](#dynamodb-data-design)
- [Project structure](#project-structure)
- [Local development](#local-development)
- [Testing and validation](#testing-and-validation)
- [Infrastructure as Code](#infrastructure-as-code)
- [Git and GitHub workflow](#git-and-github-workflow)
- [Continuous Integration](#continuous-integration)
- [Secure AWS authentication with OIDC](#secure-aws-authentication-with-oidc)
- [Manual deployment workflow](#manual-deployment-workflow)
- [Frontend delivery through S3 and CloudFront](#frontend-delivery-through-s3-and-cloudfront)
- [Monitoring and operational alerts](#monitoring-and-operational-alerts)
- [Security controls](#security-controls)
- [Cost controls](#cost-controls)
- [Loading demonstration events](#loading-demonstration-events)
- [Troubleshooting lessons](#troubleshooting-lessons)
- [Current limitations](#current-limitations)
- [Future improvements](#future-improvements)
- [Project phases](#project-phases)
- [Presentation summary](#presentation-summary)
- [Detailed documentation](#detailed-documentation)

## Problem and objective

A form-and-spreadsheet registration process can work for a small event, but it requires manual work as the number of events and participants grows. Someone must check event availability, search spreadsheet rows, remove cancellations, and keep the public information current.

Wá wo event automates that workflow. The project demonstrates how managed AWS services can provide a scalable web application without maintaining a traditional always-running server.

The project objective was to design, build, test, secure, monitor, and deploy a serverless application that supports four core operations:

1. List available events.
2. Register a participant for an event.
3. Find registrations using an email address.
4. Cancel a registration using its ID.

The minimum viable product focuses on the registration lifecycle. Paid tickets, QR codes, authentication, and administrative event management are possible future additions.

## What the application can do

### Visitor features

- Browse events loaded from DynamoDB.
- View event dates, locations, descriptions, status, and available seats.
- Register by selecting an event and providing a name and email address.
- Look up registrations using the same email address.
- Cancel a registration.
- Receive clear success, validation, not-found, conflict, and server-error messages.

### Engineering features

- Four independent Python 3.11 Lambda functions.
- A regional API Gateway REST API.
- Two DynamoDB tables and an email Global Secondary Index.
- Input validation and safe client-facing error responses.
- DynamoDB pagination, queries, conditional writes, and conditional deletes.
- Structured JSON logging for CloudWatch.
- Seventeen automated unit tests.
- Infrastructure defined with AWS SAM and CloudFormation.
- Protected GitHub `main` branch and pull-request workflow.
- Automated Continuous Integration.
- Temporary GitHub-to-AWS credentials through OIDC.
- Manually controlled backend and frontend deployment.
- Private S3 frontend origin delivered through CloudFront over HTTPS.
- CloudWatch alarms, dashboard, log retention, and optional SNS email alerts.
- Encryption, throttling, lifecycle policies, and cost controls.

## Architecture at a glance

The application has two main paths.

The frontend path delivers the website:

```text
Browser -> CloudFront -> private S3 bucket
```

The application path processes user actions:

```text
Browser -> API Gateway -> Lambda -> DynamoDB
```

CloudWatch receives logs and metrics from the runtime services. CloudWatch alarms can notify an SNS topic when operational problems are detected.

```mermaid
flowchart TD
    User[User browser]
    CloudFront[Amazon CloudFront]
    S3[Private S3 frontend bucket]
    API[Amazon API Gateway]
    Lambda[AWS Lambda functions]
    DynamoDB[Amazon DynamoDB]
    CloudWatch[Amazon CloudWatch]
    SNS[Amazon SNS]

    User --> CloudFront
    CloudFront --> S3
    User --> API
    API --> Lambda
    Lambda --> DynamoDB
    API --> CloudWatch
    Lambda --> CloudWatch
    CloudWatch --> SNS
```

The application is **serverless**, but servers still exist inside AWS. Serverless means AWS manages the underlying servers, operating system, scaling, and much of the availability work. The project supplies functions and configuration instead of administering virtual machines.

## How a request moves through the system

### Opening the website

1. A visitor opens the CloudFront URL.
2. CloudFront returns cached frontend files when possible.
3. When a file is not cached, CloudFront retrieves it from the private S3 bucket through Origin Access Control.
4. The browser loads `index.html`, `styles.css`, `config.js`, and `app.js`.
5. `config.js` provides the deployed API base URL.

### Listing events

1. Browser JavaScript sends `GET /events` to API Gateway.
2. API Gateway invokes `ListEventsFunction`.
3. The function scans every DynamoDB result page.
4. It sorts the events by date and returns JSON.
5. The frontend safely creates event cards using DOM elements and `textContent`.

### Creating a registration

1. The visitor selects an event and submits a name and email address.
2. JavaScript sends a JSON body to `POST /register`.
3. `RegisterFunction` validates the request.
4. The function checks that the selected event exists and is available.
5. It creates a UUID registration ID and UTC timestamp.
6. It conditionally writes the registration to DynamoDB.
7. The API returns the created registration to the frontend.

### Finding registrations

1. The visitor submits an email address.
2. JavaScript URL-encodes the address and sends `GET /registrations/{email}`.
3. `GetRegistrationsFunction` queries the `email-index` Global Secondary Index.
4. It reads all query pages, sorts the results, and returns them as JSON.

### Cancelling a registration

1. The visitor selects the cancellation action.
2. JavaScript sends `DELETE /registration/{id}`.
3. `CancelRegistrationFunction` validates the path parameter.
4. It performs a conditional DynamoDB `DeleteItem` operation.
5. A missing record produces `404 Not Found`; a successful deletion produces `200 OK`.

## AWS services and design decisions

| Service or tool | Responsibility in this project | Why it was selected |
| --- | --- | --- |
| Amazon S3 | Stores static frontend files | Durable, inexpensive object storage that integrates with CloudFront |
| Amazon CloudFront | Public HTTPS entry point for the frontend | Caching, global delivery, HTTPS, and private S3 origin support |
| Amazon API Gateway | Exposes the four REST routes | Managed HTTPS routing and native Lambda integration |
| AWS Lambda | Runs Python business logic | Event-driven execution without managing servers |
| Amazon DynamoDB | Stores events and registrations | Managed serverless NoSQL database with predictable key-based access |
| Amazon CloudWatch | Stores logs, metrics, alarms, and dashboard widgets | Central AWS observability service |
| Amazon SNS | Receives operational alarm notifications | Simple integration with CloudWatch alarms and optional email subscriptions |
| AWS IAM | Controls service and deployment permissions | Supports roles, temporary credentials, and least privilege |
| AWS SAM | Provides simplified serverless resource definitions | Makes Lambda and API resources easier to define and build |
| AWS CloudFormation | Creates and updates AWS resources as a stack | Repeatable, reviewable Infrastructure as Code |
| AWS Budgets | Tracks project spending | Provides cost visibility for the development environment |
| GitHub Actions | Tests and deploys the project | Keeps validation and deployment steps reproducible |
| GitHub OIDC | Authenticates GitHub Actions to AWS | Avoids storing permanent AWS access keys in GitHub |
| Docker Desktop | Emulates the Lambda runtime locally | Helps SAM run functions in a Lambda-like container |

## API reference

### Base URL

```text
https://r1bparu9oc.execute-api.us-east-1.amazonaws.com/dev
```

| Method | Route | Lambda function | Successful response |
| --- | --- | --- | --- |
| `GET` | `/events` | `ListEventsFunction` | `200 OK` |
| `POST` | `/register` | `RegisterFunction` | `201 Created` |
| `GET` | `/registrations/{email}` | `GetRegistrationsFunction` | `200 OK` |
| `DELETE` | `/registration/{id}` | `CancelRegistrationFunction` | `200 OK` |

### List events

```bash
curl "https://r1bparu9oc.execute-api.us-east-1.amazonaws.com/dev/events"
```

Simplified response:

```json
{
  "events": [
    {
      "eventId": "evt-accra-creative-night",
      "title": "Accra Creative Night",
      "location": "Nubuke Foundation, Accra",
      "status": "AVAILABLE",
      "availableSeats": 80
    }
  ],
  "count": 1
}
```

### Create a registration

```bash
curl -X POST \
  "https://r1bparu9oc.execute-api.us-east-1.amazonaws.com/dev/register" \
  -H "Content-Type: application/json" \
  -d '{
    "eventId": "evt-accra-creative-night",
    "name": "Example Participant",
    "email": "participant@example.com"
  }'
```

The function rejects malformed JSON, missing fields, invalid names or emails, unknown events, and unavailable events with an appropriate `4xx` response.

### Find registrations by email

```bash
curl "https://r1bparu9oc.execute-api.us-east-1.amazonaws.com/dev/registrations/participant%40example.com"
```

Email addresses must be URL-encoded when they are inserted into a URL path.

### Cancel a registration

```bash
curl -X DELETE \
  "https://r1bparu9oc.execute-api.us-east-1.amazonaws.com/dev/registration/REGISTRATION_ID"
```

Replace `REGISTRATION_ID` with the UUID returned by the registration endpoint.

### Response format and status codes

Every Lambda function returns an API Gateway-compatible response containing:

```json
{
  "statusCode": 200,
  "headers": {
    "Content-Type": "application/json"
  },
  "body": "{...JSON text...}"
}
```

Common HTTP status codes include:

| Status | Meaning in this application |
| --- | --- |
| `200 OK` | A read or cancellation succeeded |
| `201 Created` | A registration was created |
| `400 Bad Request` | Input or request formatting was invalid |
| `404 Not Found` | An event or registration did not exist |
| `409 Conflict` | The event was unavailable or a conditional operation conflicted |
| `500 Internal Server Error` | An unexpected server-side or DynamoDB operation failed |

Internal exception details are written to CloudWatch but are not exposed to visitors.

## DynamoDB data design

DynamoDB is a NoSQL database. Unlike a relational database, it does not require every item to contain identical columns. The key design is based on how the application reads and writes data.

### Events table

Table name:

```text
wa-wo-event-events-dev
```

Partition key:

```text
eventId
```

Example event:

```json
{
  "eventId": "evt-accra-creative-night",
  "title": "Accra Creative Night",
  "description": "An evening of visual art, live music and creative conversations.",
  "date": "2026-08-22T18:00:00Z",
  "location": "Nubuke Foundation, Accra",
  "status": "AVAILABLE",
  "availableSeats": 80
}
```

`eventId` uniquely identifies each event.

### Registrations table

Table name:

```text
wa-wo-event-registrations-dev
```

Partition key:

```text
registrationId
```

Example registration:

```json
{
  "registrationId": "generated-uuid",
  "eventId": "evt-accra-creative-night",
  "name": "Example Participant",
  "email": "participant@example.com",
  "status": "CONFIRMED",
  "createdAt": "2026-08-06T12:00:00Z"
}
```

### Email Global Secondary Index

The Registrations table is primarily keyed by `registrationId`, but the application must also find registrations by email.

The `email-index` Global Secondary Index provides this second access pattern:

```text
email -> all registrations belonging to that email address
```

Without the index, the application would need to scan the entire Registrations table. Querying the index is more direct and efficient.

### Billing mode

Both tables use DynamoDB `PAY_PER_REQUEST` billing. AWS charges according to the requests made instead of requiring preconfigured read and write capacity. This is appropriate for a small development project with unpredictable usage.

## Project structure

```text
wa-wo-event/
├── .github/
│   └── workflows/
│       ├── aws-auth-check.yml
│       ├── ci.yml
│       └── deploy.yml
├── backend/
│   └── functions/
│       ├── cancel-registration/
│       │   └── app.py
│       ├── get-registrations/
│       │   └── app.py
│       ├── list-events/
│       │   └── app.py
│       └── register/
│           └── app.py
├── docs/
│   ├── architecture.md
│   ├── cicd.md
│   ├── deployment.md
│   └── monitoring-security.md
├── events/
│   └── seed-events.json
├── frontend/
│   ├── app.js
│   ├── config.js
│   ├── index.html
│   └── styles.css
├── infrastructure/
│   ├── deployment-access.yaml
│   └── github-oidc.yaml
├── tests/
│   ├── test_cancel_registration.py
│   ├── test_get_registrations.py
│   ├── test_list_events.py
│   └── test_register.py
├── .gitignore
├── README.md
├── requirements-dev.txt
└── template.yaml
```

### Important files

| Path | Purpose |
| --- | --- |
| `template.yaml` | Defines the application stack |
| `infrastructure/github-oidc.yaml` | Defines secure GitHub OIDC authentication |
| `infrastructure/deployment-access.yaml` | Defines the artifact bucket and deployment roles or policies |
| `requirements-dev.txt` | Lists local and CI test dependencies |
| `events/seed-events.json` | Contains four reproducible demonstration events |
| `frontend/config.js` | Contains a safe empty API URL in source control and receives the live URL during deployment |

Generated directories such as `.aws-sam/`, `.venv/`, `.pytest_cache/`, and `__pycache__/` are local build or runtime artifacts and are excluded from Git.

## Local development

### Requirements

- Git
- Python 3.11
- AWS CLI
- AWS SAM CLI
- Docker Desktop
- An AWS account and configured development identity for AWS-connected operations

### Clone the repository

```bash
git clone https://github.com/phyatur/wa-wo-event.git
cd wa-wo-event
```

### Create a Python virtual environment

macOS or Linux:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

Confirm that the virtual-environment Python is active:

```bash
which python
python --version
```

Install development dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

Use `python -m pytest` instead of a different global `pytest` command. This ensures the tests use the Python environment where `boto3` and the project dependencies were installed.

### Verify AWS CLI authentication

```bash
aws sts get-caller-identity
```

This is a read-only identity check. Do not commit AWS access keys or secret access keys to the repository.

### Verify Docker

Start Docker Desktop, then run:

```bash
docker info
docker context ls
```

If SAM cannot find Docker Desktop on macOS, set the Docker socket for the current terminal session:

```bash
export DOCKER_HOST="unix:///Users/your-username/.docker/run/docker.sock"
```

Replace `your-username` with the macOS account name. This environment variable applies only to the current terminal unless it is added to a shell configuration file.

## Testing and validation

### Run the automated tests

```bash
python -m pytest -q
```

Expected result:

```text
17 passed
```

The tests mock DynamoDB operations so they can run quickly without modifying the live AWS tables. They verify successful operations, validation failures, pagination, conditional failures, and safe responses to DynamoDB exceptions.

Mocks test the Python logic, but they do not test the deployed IAM policies. The missing cancellation `DeleteItem` permission was therefore discovered during live verification rather than unit testing.

### Validate the SAM template

```bash
sam validate --lint
```

Basic validation checks the SAM structure. The `--lint` option applies additional CloudFormation and SAM rules.

### Build the application

```bash
sam build
```

Build output is written to:

```text
.aws-sam/build/
```

The Lambda functions use the Python libraries that AWS already supplies in the Lambda Python runtime, so function-level `requirements.txt` files are not currently required.

### Invoke a Lambda function with Docker

After building, SAM can run a function inside a Lambda-like Docker container:

```bash
sam local invoke ListEventsFunction
```

The real functions use DynamoDB. Local invocation therefore needs suitable table configuration and AWS access, or a local DynamoDB-compatible test setup. The automated unit tests are the safest default for testing business logic without touching deployed data.

### Recommended pre-commit checks

```bash
python -m pytest -q
sam validate --lint
sam build
git diff --check
```

`git diff --check` identifies whitespace errors that can make reviews noisy or break strict checks.

## Infrastructure as Code

The AWS application is defined in `template.yaml` rather than being created manually in the AWS Console.

This is **Infrastructure as Code**. It makes the environment:

- Repeatable.
- Version-controlled.
- Reviewable through pull requests.
- Easier to update consistently.
- Easier to remove when no longer needed.

The template begins with:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
```

The `Transform` line tells CloudFormation to process AWS SAM resources. SAM provides shorter serverless definitions; CloudFormation performs the actual stack creation and updates.

```text
SAM template -> CloudFormation change set -> AWS resources
```

Important stack outputs include:

- API URL.
- CloudFront frontend URL.
- Frontend bucket name.
- CloudFront distribution ID.
- Events table name.
- Registrations table name.
- Monitoring SNS topic ARN.
- CloudWatch dashboard name.

## Git and GitHub workflow

Git tracks changes locally. GitHub stores the repository online and provides collaboration and automation features.

The project uses this workflow:

```text
main -> feature or fix branch -> commit -> push -> pull request -> CI -> merge into main
```

Example branch names include:

```text
feature/phase-2-api-development
feature/phase-3-cicd
feature/phase-4-monitoring-security
feature/phase-5-deployment-optimization
fix/cancel-delete-permission
docs/phase-5-completion
```

The protected `main` branch requires a successful status check before a pull request is merged. Deleted feature branches do not remove their history: the pull requests, commits, reviews, and CI results remain visible in GitHub.

Version `v1.0.0` marks the completed capstone release.

## Continuous Integration

`.github/workflows/ci.yml` is the Continuous Integration workflow.

It runs for configured branch pushes and pull requests and performs these checks on a temporary GitHub-hosted runner:

1. Checks out the repository.
2. Installs Python 3.11.
3. Installs `requirements-dev.txt`.
4. Runs the automated tests.
5. Installs AWS SAM CLI.
6. Runs SAM lint validation.
7. Builds the SAM application.

Continuous Integration answers:

> Does this version pass the automated quality checks?

It does not automatically update the live website. The deployment workflow is intentionally separate and manually triggered.

## Secure AWS authentication with OIDC

The project does not store permanent AWS access keys in GitHub.

Instead, GitHub Actions uses OpenID Connect, or OIDC:

1. GitHub creates a signed identity token for the workflow.
2. AWS checks the token against the configured GitHub OIDC provider.
3. The IAM trust policy verifies the repository identity and `main` branch.
4. AWS provides short-lived role credentials.
5. The credentials expire after the workflow session.

Two roles separate responsibilities:

| Role | Responsibility |
| --- | --- |
| GitHub Actions role | Authenticates the workflow and starts permitted deployment operations |
| CloudFormation execution role | Creates and updates the application resources |

This reduces the impact of a compromised workflow compared with storing a long-lived administrator access key.

The trust and deployment resources are defined in:

```text
infrastructure/github-oidc.yaml
infrastructure/deployment-access.yaml
```

## Manual deployment workflow

`.github/workflows/deploy.yml` uses `workflow_dispatch`, so it must be started manually from the `main` branch.

This separation is intentional:

```text
Merge -> verify CI -> manually deploy -> verify the live application
```

Start a deployment from the terminal:

```bash
gh workflow run deploy.yml --ref main
```

Find the new run:

```bash
gh run list --workflow deploy.yml --branch main --limit 1
```

Monitor it by replacing `RUN_ID` with the number shown by the previous command:

```bash
gh run watch RUN_ID --exit-status
```

The workflow performs these operations:

1. Checks out the latest `main` branch.
2. Installs Python dependencies.
3. Runs all automated tests.
4. Validates and builds the SAM application.
5. Requests temporary AWS credentials through OIDC.
6. Verifies the AWS identity.
7. Deploys the `wa-wo-event-dev` stack through SAM and CloudFormation.
8. Reads the stack outputs.
9. Generates `frontend/config.js` with the deployed API URL.
10. Uploads the frontend to the private S3 bucket.
11. Invalidates `/*` in CloudFront.
12. Prints the frontend and API URLs.

The optional `alert_email` input creates or updates an SNS email subscription. The recipient must accept the AWS confirmation email before notifications are delivered.

## Frontend delivery through S3 and CloudFront

The frontend is made of static HTML, CSS, and JavaScript. S3 stores those files, while CloudFront is the public HTTPS entry point.

The S3 bucket blocks direct public access. CloudFront Origin Access Control allows only the project distribution to retrieve the objects.

The source-controlled `frontend/config.js` contains a safe empty value:

```javascript
window.APP_CONFIG = {
  API_URL: "",
};
```

The deployment workflow generates the live value after CloudFormation returns the current API URL. This keeps an environment-specific endpoint out of the normal source version while allowing the same frontend code to work in another account or region.

Normal frontend files use a short cache period. `config.js` receives a no-cache policy because it contains runtime configuration that could change after infrastructure replacement.

CloudFront can continue serving a cached website even after GitHub changes. A GitHub merge runs CI, but it does not deploy. The manual deployment uploads the files to S3 and creates a CloudFront invalidation so the latest version becomes visible.

## Monitoring and operational alerts

### Structured logs

Each Lambda function emits structured JSON logs. Structured logs are easier to search and process than unrelated plain-text messages.

Four dedicated CloudWatch log groups use 14-day retention. Retention prevents development logs from accumulating indefinitely.

### Alarms

The stack defines alarms for:

- Combined Lambda function errors.
- API Gateway 5XX server errors.

The alarms publish to the monitoring SNS topic.

### Dashboard

The `wa-wo-event-dev` CloudWatch dashboard displays operational metrics including:

- Lambda invocations.
- Lambda errors.
- API request counts.
- API server errors.

An `OK` alarm state means the configured failure condition is not currently active. `INSUFFICIENT_DATA` means CloudWatch does not yet have enough recent data to evaluate an alarm.

## Security controls

The project applies multiple layers of security:

- Root-account MFA was enabled during account preparation.
- GitHub uses temporary OIDC credentials instead of permanent AWS keys.
- Deployment and runtime responsibilities are separated across different IAM roles.
- Each Lambda function receives only the DynamoDB operations it needs.
- The cancellation function has an explicit `dynamodb:DeleteItem` permission.
- DynamoDB tables use encryption at rest.
- The S3 frontend and artifact buckets use encryption at rest.
- The frontend S3 bucket blocks public access.
- CloudFront uses Origin Access Control and redirects visitors to HTTPS.
- API Gateway applies request throttling.
- Backend functions validate request data.
- Browser content is rendered with DOM APIs and `textContent` instead of inserting untrusted HTML.
- Internal exception details are logged but not returned to users.

The public API does not yet authenticate visitors. Email lookup and cancellation ownership checks are documented limitations.

## Cost controls

The development architecture uses several cost-conscious settings:

- AWS Budget visibility.
- DynamoDB on-demand billing.
- Event-driven Lambda execution.
- API Gateway throttling.
- CloudFront caching.
- Fourteen-day CloudWatch log retention.
- S3 lifecycle cleanup for deployment artifacts.
- S3 lifecycle transitions or cleanup for noncurrent frontend versions.
- A private, encrypted, versioned deployment-artifact bucket.

CloudFormation makes application-stack cleanup repeatable, but retained buckets must be reviewed separately before the project is removed.

## Loading demonstration events

`events/seed-events.json` contains four reproducible demonstration events.

Load them into the deployed Events table with AWS CLI:

```bash
aws dynamodb batch-write-item \
  --request-items file://events/seed-events.json \
  --region us-east-1
```

A successful response contains:

```json
{
  "UnprocessedItems": {}
}
```

Always inspect `UnprocessedItems`. A batch request can partially succeed, and any unprocessed items should be retried.

Verify the API afterwards:

```bash
curl "https://r1bparu9oc.execute-api.us-east-1.amazonaws.com/dev/events"
```

## Troubleshooting lessons

The project included real local-development, CI/CD, AWS quota, IAM, and caching problems. These failures became useful demonstrations of systematic troubleshooting.

| Symptom | Root cause | Resolution and lesson |
| --- | --- | --- |
| `sam validate` rejected the first template | The `Resources` section did not yet contain a usable resource | Add valid SAM resources and validate after every meaningful change |
| Git could not add `.github/` | `.github` accidentally contained a nested `.git` repository | Keep one repository-level `.git` directory; `.github` is configuration, not another repository |
| Tests could not import `boto3` | The global Anaconda `pytest` command was used instead of the project virtual environment | Run `.venv/bin/python -m pytest` or activate the virtual environment first |
| SAM could not find a container runtime | SAM and Docker Desktop were using different socket or context expectations | Confirm `docker info`, inspect Docker contexts, and set `DOCKER_HOST` when required |
| GitHub could not push over HTTPS | Password authentication is not supported for Git operations | Authenticate with GitHub CLI and its secure credential storage |
| `sam deploy` rejected `AlertEmail=` | An optional empty input was passed as an invalid parameter override | Add the parameter only when the workflow input is non-empty |
| SAM reported an invalid option ending in `i` | A one-character workflow command typo | Read the complete failed-step log and validate shell commands carefully |
| CloudFormation rolled back Lambda creation | Reserved concurrency would reduce the account's unreserved concurrency below AWS's required minimum | Use the shared concurrency pool for the small development account |
| Cancellation returned `Could not cancel registration` | `DynamoDBWritePolicy` does not include `dynamodb:DeleteItem` | Add an explicit least-privilege delete permission and redeploy |
| GitHub contained new frontend code but CloudFront looked unchanged | CI passed, but the manually triggered deployment had not run | Run `deploy.yml`, upload the latest files to S3, invalidate CloudFront, and refresh the browser cache |

The general debugging method was:

```text
Observe the symptom -> inspect the relevant logs -> identify the root cause -> make the smallest safe correction -> test -> redeploy -> verify live
```

## Current limitations

- Registration checks `availableSeats`, but does not atomically decrease it.
- Cancellation does not restore event capacity.
- Email lookup does not verify ownership of the email address.
- Cancellation does not verify ownership of the registration ID.
- The public API does not use an authorizer or user authentication.
- The MVP does not issue QR codes, paid tickets, or confirmation documents.
- Event creation and editing require seed data or direct administrative access; there is no administrator interface.
- Unit tests mock DynamoDB and therefore cannot detect deployed IAM-policy mistakes.
- The development CloudFormation execution role uses AWS `PowerUserAccess`; a production version should replace it with a narrower custom policy.
- MFA for the everyday IAM user was deferred and should be enabled.

These limitations are stated openly because understanding the boundaries of a system is part of responsible architecture.

## Future improvements

- Add Amazon Cognito authentication and verified user ownership.
- Add an administrator interface for event management.
- Use a DynamoDB transaction to atomically create a registration and decrease capacity.
- Restore capacity transactionally when a registration is cancelled.
- Prevent duplicate registrations for the same email and event.
- Generate QR-code tickets and confirmation messages.
- Add Amazon SES email confirmations when appropriate.
- Add AWS WAF rules for additional public API protection.
- Add end-to-end tests against an isolated deployed environment.
- Replace the development CloudFormation `PowerUserAccess` policy with a least-privilege production policy.
- Create separate development, staging, and production stacks.
- Add a custom domain and ACM certificate.
- Add accessibility and browser-compatibility audits.

## Project phases

### Phase 1: Infrastructure foundation

- Prepared the AWS account and local tools.
- Created the repository structure.
- Defined the API, Lambda, DynamoDB, S3, and CloudFront foundation.
- Validated, built, and invoked the initial Lambda function locally.
- Created the first Git checkpoint.

### Phase 2: API development

- Implemented all four DynamoDB-backed endpoints.
- Added validation, pagination, conditional operations, logging, and CORS responses.
- Added seventeen automated tests.

### Phase 3: CI/CD automation

- Added automated tests, SAM linting, and builds in GitHub Actions.
- Protected `main` with required checks.
- Added secure GitHub OIDC authentication.
- Added the deployment artifact bucket and controlled deployment workflow.

### Phase 4: Monitoring and security

- Added structured logs, retention, alarms, SNS, and dashboard resources.
- Added throttling, encryption, lifecycle controls, and least-privilege permissions.

### Phase 5: Deployment and optimization

- Built and connected the responsive frontend.
- Deployed the full AWS stack.
- Automated runtime configuration, S3 synchronization, and CloudFront invalidation.
- Seeded four events and verified all four operations end to end.
- Documented and corrected live quota, workflow, permission, and caching issues.

All five capstone phases are complete.

## Demonstration Sequence

For a live demonstration, use this sequence:

1. Open the CloudFront frontend.
2. Show events loaded from DynamoDB.
3. Create a registration.
4. Find it using the email address.
5. Cancel it.
6. Search again to confirm deletion.
7. Show the successful deployment workflow and CloudWatch dashboard.

## Detailed documentation

- [Architecture](docs/architecture.md)
- [CI/CD and OIDC](docs/cicd.md)
- [Deployment and verification](docs/deployment.md)
- [Monitoring and security](docs/monitoring-security.md)

## Official references

- [AWS Lambda documentation](https://docs.aws.amazon.com/lambda/)
- [Amazon API Gateway documentation](https://docs.aws.amazon.com/apigateway/)
- [Amazon DynamoDB documentation](https://docs.aws.amazon.com/dynamodb/)
- [AWS SAM documentation](https://docs.aws.amazon.com/serverless-application-model/)
- [AWS CloudFormation documentation](https://docs.aws.amazon.com/cloudformation/)
- [Amazon CloudFront documentation](https://docs.aws.amazon.com/cloudfront/)
- [GitHub Actions documentation](https://docs.github.com/actions)
