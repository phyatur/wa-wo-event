# Wá wo event architecture

## 1. Problem statement

The existing event-registration process relies on forms and spreadsheets. This becomes difficult to manage as the number of events and registrations increases.

Wá wo event replaces this process with a serverless web application that does not require a permanent server.

## 2. Architecture flow

1. A visitor opens the website using the CloudFront address.
2. CloudFront retrieves HTML, CSS and JavaScript from the private S3 bucket.
3. JavaScript sends an HTTP request to API Gateway.
4. API Gateway selects the Lambda function connected to the requested route.
5. Lambda validates and processes the request.
6. Lambda reads from or writes to DynamoDB.
7. Lambda returns a response through API Gateway.
8. CloudWatch records Lambda logs and metrics.

## 3. AWS services

| Service | Responsibility | Reason selected |
|---|---|---|
| Amazon S3 | Stores frontend files | Low-cost static file storage |
| Amazon CloudFront | Delivers the website over HTTPS | Secure access to private S3 files |
| API Gateway | Provides REST endpoints | Managed connection between HTTP and Lambda |
| AWS Lambda | Runs backend Python code | No server management and automatic scaling |
| DynamoDB | Stores application data | Managed serverless NoSQL database |
| CloudWatch | Collects logs and metrics | Troubleshooting and monitoring |
| IAM | Controls AWS permissions | Supports least-privilege access |
| AWS SAM | Defines serverless resources | Simplifies CloudFormation |
| AWS Budgets | Tracks project costs | Helps prevent unexpected spending |

## 4. API design

| Method | Endpoint | Lambda function |
|---|---|---|
| POST | `/register` | `RegisterFunction` |
| GET | `/events` | `ListEventsFunction` |
| GET | `/registrations/{email}` | `GetRegistrationsFunction` |
| DELETE | `/registration/{id}` | `CancelRegistrationFunction` |

## 5. Events table

The Events table uses `eventId` as its partition key.

Planned event attributes include:

- `eventId`
- `name`
- `date`
- `location`
- `capacity`
- `availableSeats`
- `status`

The table uses DynamoDB on-demand billing.

## 6. Registrations table

The Registrations table uses `registrationId` as its partition key.

Planned registration attributes include:

- `registrationId`
- `eventId`
- `name`
- `email`
- `createdAt`
- `status`

The table has an `email-index` Global Secondary Index. This allows the application to find registrations by email without scanning the complete table.

## 7. IAM permissions

Each Lambda receives only the DynamoDB access it needs:

| Function | Events table | Registrations table |
|---|---|---|
| List events | Read | None |
| Register | Read | Write |
| Get registrations | None | Read |
| Cancel registration | None | Write |

This follows the principle of least privilege.

## 8. Frontend security

The S3 bucket blocks all direct public access.

CloudFront uses Origin Access Control to retrieve files from S3. Visitors access the website through CloudFront using HTTPS.

## 9. API security

CORS allows the frontend to communicate with the API.

The development configuration currently permits all origins. It can be restricted to the CloudFront domain before production deployment.

Input validation and sanitization will be implemented during Phase 2.

## 10. Cost controls

The architecture limits costs by using:

- Lambda functions that run only when invoked.
- DynamoDB on-demand billing.
- A 128 MB Lambda memory limit.
- A 10-second Lambda timeout.
- S3 for small static files.
- CloudFront caching.
- An AWS monthly cost budget.

## 11. Infrastructure as code

All AWS resources are declared in `template.yaml`.

AWS SAM validates and builds the template locally. During deployment, SAM uses CloudFormation to create the resources as one stack.

The planned development stack name is `wa-wo-event-dev`.

## 12. API implementation

The four required REST operations have been implemented.

### List events

`GET /events` scans the Events table and follows DynamoDB pagination until every page has been retrieved.

Events are sorted by date before being returned.

### Register for an event

`POST /register`:

- Parses the JSON request body.
- Validates the event ID, name and email.
- Normalizes the email address.
- Confirms that the event exists.
- Checks event status and available seats.
- Creates a unique registration ID.
- Stores a confirmed registration in DynamoDB.

### Find registrations

`GET /registrations/{email}`:

- Validates and normalizes the email address.
- Queries the `email-index`.
- Follows DynamoDB query pagination.
- Sorts registrations newest first.

### Cancel a registration

`DELETE /registration/{id}` conditionally deletes a registration.

A missing registration produces a `404` response instead of falsely reporting success.

## 13. Testing

The project has seventeen automated unit tests.

The tests use mocked DynamoDB tables, so they do not require deployed AWS resources or create AWS charges.

The tests cover:

- Successful API operations.
- DynamoDB pagination.
- Decimal-to-JSON conversion.
- Request validation.
- Invalid JSON.
- Missing events and registrations.
- Unavailable events.
- DynamoDB failures.
- Correct HTTP status codes.

## 14. CI/CD and deployment security

GitHub Actions provides Continuous Integration and a controlled Continuous Deployment process.

The CI workflow runs the automated tests, validates all SAM and CloudFormation templates, and builds the application. It runs for feature-branch pushes, pull requests targeting `main`, and changes to `main`.

The `main` branch is protected by a GitHub ruleset. The `Test and build` status check must succeed before changes can be merged.

GitHub Actions authenticates with AWS through OpenID Connect. No permanent AWS access key or secret access key is stored in GitHub.

The deployment process uses two IAM roles:

1. The GitHub Actions role receives temporary AWS credentials.
2. The CloudFormation execution role creates and updates application resources.

The OIDC trust policy permits authentication only from the permanent identity of the `phyatur/wa-wo-event` repository and its `main` branch.

SAM deployment packages are stored in a private, encrypted, versioned S3 artifact bucket. Old deployment artifacts are removed automatically through an S3 lifecycle rule.

The deployment workflow is manually triggered and restricted to `main`. It will be executed during Phase 5.

See [CI/CD architecture](cicd.md) for the detailed workflow.

## 15. Monitoring and security

Lambda emits structured JSON logs to four dedicated CloudWatch log groups. Log retention is limited to 14 days.

API Gateway limits traffic to 10 requests per second with a burst capacity of 20 requests. Lambda uses the shared regional concurrency pool because the development account has a concurrency quota of 10, which must remain available as unreserved concurrency.

A combined Lambda error alarm monitors all four functions, while a separate alarm monitors API Gateway 5XX responses. Both alarms publish to an SNS topic that supports an optional email subscription.

The CloudWatch operations dashboard displays Lambda invocations, Lambda errors, API request counts, and API server errors.

DynamoDB and the frontend S3 bucket use encryption at rest. The S3 bucket also uses versioning, lifecycle cleanup, public-access blocking, CloudFront Origin Access Control, and HTTPS redirection.

See [monitoring and security](monitoring-security.md) for detailed settings and the Phase 5 verification plan.

## 16. Deployment and frontend delivery

The frontend consists of static HTML, CSS, JavaScript and a runtime configuration file.

The source version of `frontend/config.js` contains an empty API URL. This prevents a developer-specific or account-specific URL from being permanently stored in the repository.

During deployment, GitHub Actions:

1. Authenticates to AWS using OIDC.
2. runs the automated tests;
3. validates and builds the SAM application;
4. deploys the `wa-wo-event-dev` CloudFormation stack;
5. reads the API, S3 and CloudFront stack outputs;
6. generates `frontend/config.js` with the deployed API URL;
7. uploads the frontend files to the private S3 bucket;
8. gives `config.js` a no-cache policy;
9. creates a CloudFront invalidation.

CloudFront is the public entry point for the frontend. The S3 bucket remains private and permits reads through CloudFront Origin Access Control.

The GitHub Actions role can manage objects only in the project frontend bucket. Its only CloudFront write permission is creating cache invalidations.

See [deployment and verification](deployment.md) for the deployment process and live testing checklist.

## 17. Current limitations

- The first live application deployment is pending.
- The API has not yet been tested against deployed DynamoDB tables.
- Registration does not atomically decrease event capacity.
- Cancellation does not restore event capacity.
- Public email lookup does not verify email ownership.
- Public cancellation does not verify registration ownership.
- Monitoring resources will not produce operational data until deployment.
- MFA for the everyday IAM user remains pending.