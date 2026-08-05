# Wá wo event

Wá wo event is a serverless event registration and ticketing web application built as an AWS cloud capstone project.

The application replaces a manual form-and-spreadsheet process with a public website and REST API.

## Project objective

Users will be able to:

- View available events.
- Register for an event.
- Find their registrations using an email address.
- Cancel a registration.

## Required API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/register` | Create a registration |
| GET | `/events` | List available events |
| GET | `/registrations/{email}` | Find registrations by email |
| DELETE | `/registration/{id}` | Cancel a registration |

## AWS architecture

The project uses:

- Amazon S3 to store frontend files.
- Amazon CloudFront to securely deliver the website.
- Amazon API Gateway to expose REST endpoints.
- AWS Lambda to run backend Python code.
- Amazon DynamoDB to store events and registrations.
- Amazon CloudWatch for logs and monitoring.
- AWS IAM for permissions.
- AWS SAM and CloudFormation to define the infrastructure.
- GitHub Actions for automated testing, SAM validation, secure AWS OIDC authentication, and controlled deployments.

## Project structure

```text
wa-wo-event/
├── backend/
│   └── functions/
│       ├── register/
│       │   └── app.py
│       ├── list-events/
│       │   └── app.py
│       ├── get-registrations/
│       │   └── app.py
│       └── cancel-registration/
│           └── app.py
├── frontend/
│   ├── index.html
│   ├── styles.css
│   └── app.js
├── docs/
│   └── architecture.md
├── events/
├── tests/
├── .github/
├── template.yaml
├── README.md
└── .gitignore
```

## Phase 1 infrastructure

Phase 1 includes:

- Four Lambda function definitions.
- Four API Gateway REST routes.
- An Events DynamoDB table.
- A Registrations DynamoDB table.
- An email Global Secondary Index.
- A private S3 frontend bucket.
- A CloudFront distribution.
- CloudFront Origin Access Control.
- Least-privilege DynamoDB permissions.
- Development CORS configuration.
- CloudFormation outputs.
- An AWS monthly cost budget.

## API and Lambda mapping

| API route | Lambda function |
|---|---|
| `POST /register` | `RegisterFunction` |
| `GET /events` | `ListEventsFunction` |
| `GET /registrations/{email}` | `GetRegistrationsFunction` |
| `DELETE /registration/{id}` | `CancelRegistrationFunction` |

## Local requirements

The project currently requires:

- Python 3.11
- AWS CLI
- AWS SAM CLI
- Docker Desktop
- Git

## Local validation

Validate the infrastructure template:

```bash
sam validate --lint
```

Build the Lambda functions:

```bash
sam build
```

Test the functions locally:

```bash
sam local invoke ListEventsFunction
sam local invoke RegisterFunction
sam local invoke GetRegistrationsFunction
sam local invoke CancelRegistrationFunction
```

If SAM cannot find Docker Desktop on macOS, set the Docker socket for the current terminal session:

```bash
export DOCKER_HOST=unix:///Users/your-username/.docker/run/docker.sock
```

Replace `your-username` with the macOS username.

## Current status

Phase 1 and Phase 2 are complete.

The application now includes:

- A real `GET /events` DynamoDB scan with pagination.
- A real `POST /register` operation with input validation.
- Event existence and availability checks.
- Unique registration IDs and timestamps.
- A real email-index query for registration lookup.
- A conditional registration cancellation operation.
- Consistent JSON and CORS response headers.
- Safe client-facing error messages.
- CloudWatch-compatible application logging.
- Seventeen passing automated tests.
- Successful SAM validation and build.

The infrastructure and API have been tested locally but have not yet been deployed to AWS.

### Phase 3 — CI/CD automation

Phase 3 added:

- Continuous Integration for feature branches, pull requests, and `main`.
- Automated Python tests, SAM linting, and application builds.
- A protected `main` branch with required status checks.
- Secure GitHub-to-AWS authentication using OIDC.
- Separate GitHub Actions and CloudFormation execution roles.
- A private, encrypted deployment-artifact bucket.
- A manually controlled SAM deployment workflow restricted to `main`.

GitHub does not store permanent AWS access keys. The OIDC authentication workflow has been successfully tested.

Detailed documentation is available in [docs/cicd.md](docs/cicd.md).

### Phase 4 — Monitoring and security

Phase 4 added:

- Structured JSON logging for all Lambda functions.
- Four CloudWatch log groups with 14-day retention.
- API Gateway request throttling.
- Lambda reserved-concurrency limits.
- Combined Lambda error monitoring.
- API Gateway 5XX monitoring.
- SNS operational notifications.
- A CloudWatch operations dashboard.
- Explicit DynamoDB and S3 encryption.
- S3 versioning and lifecycle cost controls.

These resources are defined in the SAM template and will become active during Phase 5 deployment.

Detailed documentation is available in [docs/monitoring-security.md](docs/monitoring-security.md).

## Current limitations

- The frontend is not yet connected to the API.
- Event capacity is checked but not decreased during registration.
- Cancellation does not restore event capacity.
- Email lookup does not verify ownership of the email address.
- Cancellation does not verify ownership of the registration ID.
- CloudWatch alarms and dashboards are defined but will become active during Phase 5 deployment.
- The deployment workflow is configured but will not be executed until Phase 5.
- The application has not yet been deployed to AWS.

## Project phases

1. Infrastructure foundation — Complete
2. API development — Complete
3. CI/CD automation — Complete
4. Monitoring and security — Complete
5. Deployment and optimization — Not started
