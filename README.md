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
- GitHub Actions for CI/CD in a later phase.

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

The Phase 1 infrastructure:

- Passes strict SAM validation.
- Builds successfully.
- Runs all four temporary Lambda handlers locally.
- Has not yet been deployed to AWS.

## Current limitations

The Lambda handlers currently return temporary test responses. They do not yet read or write DynamoDB data.

The following work will be completed in later phases:

- DynamoDB application logic.
- Request validation.
- Error handling.
- Automated tests.
- GitHub Actions CI/CD.
- CloudWatch alarms.
- Optional SNS confirmation emails.
- AWS deployment.

## Project phases

1. Infrastructure foundation
2. API development
3. CI/CD automation
4. Monitoring and security
5. Deployment and optimization
