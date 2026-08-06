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

Phases 1 through 4 are complete. Phase 5 deployment and optimization is in progress.

The application includes:

- Four serverless REST API operations.
- DynamoDB pagination, queries and conditional writes.
- Input validation and safe client-facing errors.
- Structured CloudWatch-compatible logging.
- Seventeen passing automated tests.
- Successful SAM linting and builds.
- Secure GitHub Actions authentication through AWS OIDC.
- Automated Continuous Integration.
- Monitoring, encryption, throttling and cost controls.
- A responsive frontend with an animated event-discovery hero.
- Browser integration for listing, creating, finding and cancelling registrations.
- Automated frontend configuration and S3 upload.
- Automatic CloudFront cache invalidation after deployment.

The application has been tested locally. The first full AWS deployment and live end-to-end verification are the remaining Phase 5 activities.

### Phase 3 — CI/CD automation

Phase 3 added:

- Continuous Integration for feature branches, pull requests and `main`.
- Automated Python tests, SAM linting and application builds.
- A protected `main` branch with required status checks.
- Secure GitHub-to-AWS authentication using OIDC.
- Separate GitHub Actions and CloudFormation execution roles.
- A private, encrypted deployment-artifact bucket.
- A manually controlled deployment workflow restricted to `main`.

GitHub does not store permanent AWS access keys. The OIDC authentication workflow has been successfully tested.

Detailed documentation is available in [docs/cicd.md](docs/cicd.md).

### Phase 4 — Monitoring and security

Phase 4 added:

- Structured JSON Lambda logging.
- Four CloudWatch log groups with 14-day retention.
- API Gateway request throttling.
- Lambda reserved-concurrency limits.
- Lambda and API Gateway alarms.
- SNS operational notifications.
- A CloudWatch operations dashboard.
- DynamoDB and S3 encryption.
- S3 versioning and lifecycle cost controls.

Detailed documentation is available in [docs/monitoring-security.md](docs/monitoring-security.md).

### Phase 5 — Deployment and optimization

Phase 5 implementation currently includes:

- A responsive event-discovery frontend.
- An AppLlama-inspired animated hero built with CSS.
- Safe browser-side rendering using DOM elements and `textContent`.
- Integration with all four REST API operations.
- Runtime API configuration through `frontend/config.js`.
- Automatic frontend upload to the private S3 origin bucket.
- Separate no-cache handling for the runtime configuration.
- Automatic CloudFront cache invalidation.
- Least-privilege frontend publishing permissions for GitHub Actions.

The first live deployment and production verification are next.

Detailed deployment instructions are available in [docs/deployment.md](docs/deployment.md).

## Current limitations

- The application has not yet completed its first live deployment.
- Deployed API operations have not yet been tested against the live DynamoDB tables.
- Event capacity is checked but not atomically decreased during registration.
- Cancellation does not restore event capacity.
- Email lookup does not verify ownership of the email address.
- Cancellation does not verify ownership of the registration ID.
- Monitoring resources will not produce operational data until deployment.
- MFA for the everyday IAM user remains pending.

## Project phases

1. Infrastructure foundation — Complete
2. API development — Complete
3. CI/CD automation — Complete
4. Monitoring and security — Complete
5. Deployment and optimization — In progress