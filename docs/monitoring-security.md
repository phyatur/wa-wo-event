# Monitoring and security

## Plain-language overview

Phase 4 adds safeguards that help detect failures, protect stored data, limit unexpected traffic, and control operational costs.

These resources are defined as infrastructure as code in `template.yaml`. They will become active when the application is deployed during Phase 5.

## Lambda logging

All four Lambda functions use structured JSON logging.

Application and Lambda runtime logs use the `INFO` level. JSON formatting makes individual log fields easier to search and filter in CloudWatch Logs.

Each Lambda function has a dedicated CloudWatch log group:

- List events
- Register for an event
- Find registrations
- Cancel a registration

Logs are retained for 14 days. Older logs are automatically removed to prevent indefinite storage.

## API traffic protection

API Gateway applies the following stage-level throttling limits:

- Steady request rate: 10 requests per second
- Short burst limit: 20 requests

Requests above these limits receive a `429 Too Many Requests` response.

Throttling protects Lambda, DynamoDB, and the AWS budget from sudden or excessive traffic. It is a cost and availability safeguard, not a replacement for user authentication.

## Lambda concurrency protection

Reserved Lambda concurrency is intentionally not configured. The development account has a regional concurrency quota of 10, which must remain available as unreserved concurrency. API Gateway throttling remains the primary protection against excessive request traffic.

This means AWS can run no more than five simultaneous copies of each function. The limit reduces the potential impact of runaway traffic or accidental request loops.

## CloudWatch alarms

A combined Lambda error alarm monitors all four Lambda functions.

The alarm evaluates the total number of Lambda errors over five minutes. One or more errors causes the alarm to enter the `ALARM` state.

A separate API Gateway alarm monitors `5XXError`. A 5XX response indicates a server-side problem involving API Gateway, Lambda, or their integration.

Missing metrics are treated as healthy because a serverless application may legitimately receive no traffic.

## Notifications

Both alarms publish to the `wa-wo-event-alerts-dev` SNS topic.

An optional email address can be supplied through the `AlertEmail` CloudFormation parameter. AWS sends a confirmation request before notifications are delivered to that email address.

No notification email is stored directly in the SAM template.

## Operations dashboard

The `wa-wo-event-dev` CloudWatch dashboard displays:

- Lambda invocations
- Lambda errors
- API Gateway request counts
- API Gateway 5XX errors

The dashboard gives an operator one place to observe the backend’s health.

## Data protection

Both DynamoDB tables explicitly enable server-side encryption.

The frontend S3 bucket uses:

- S3-managed AES-256 encryption
- Versioning for accidental overwrite or deletion recovery
- Removal of noncurrent versions after 30 days
- Removal of incomplete multipart uploads after seven days
- Complete public-access blocking

CloudFront accesses the private frontend bucket through Origin Access Control. Viewers are redirected from HTTP to HTTPS.

## Deployment security

GitHub Actions uses temporary AWS credentials through OIDC. Permanent AWS access keys are not stored in GitHub.

The GitHub Actions role and CloudFormation execution role have separate responsibilities. See [CI/CD architecture](cicd.md) for details.

## Current security limitations

The registration lookup and cancellation endpoints do not yet verify registration ownership.

CORS temporarily allows all origins because the final CloudFront domain does not exist yet. It will be restricted after deployment.

API throttling reduces abuse but does not authenticate users.

## Phase 5 verification

After deployment, Phase 5 will verify:

1. CloudWatch log groups and retention.
2. Lambda and API metrics.
3. Alarm states.
4. SNS email confirmation.
5. Dashboard widgets.
6. API throttling behavior.
7. S3 encryption, versioning, and public-access settings.