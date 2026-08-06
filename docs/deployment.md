# Wá wo event deployment and verification

## Purpose

This document explains how the application is deployed and how to verify that the live system works.

The deployment is manually started from GitHub Actions. Manual deployment prevents every source-code change from immediately changing the live AWS environment.

## Deployment flow

The `Deploy Development` workflow performs the following operations:

1. Checks out the `main` branch.
2. Installs Python development dependencies.
3. Runs the automated tests.
4. validates the SAM template;
5. builds the Lambda deployment packages;
6. requests temporary AWS credentials through GitHub OIDC;
7. deploys the `wa-wo-event-dev` stack;
8. reads the CloudFormation outputs;
9. generates the frontend API configuration;
10. uploads the frontend to S3;
11. invalidates the CloudFront cache.

## Runtime frontend configuration

The repository stores the following safe default:

```javascript
window.APP_CONFIG = {
  API_URL: "",
};
```

During deployment, GitHub Actions replaces the empty value inside its temporary runner with the deployed API Gateway URL.

The generated value is uploaded to S3 but is not committed back to Git.

## Frontend delivery

The frontend S3 bucket blocks public access. Visitors access the application through CloudFront over HTTPS.

CloudFront uses Origin Access Control to retrieve files from the private bucket.

Normal frontend files use a short cache period. `config.js` uses a no-cache policy because it contains the API URL that may change after infrastructure replacement.

After uploading the files, the workflow invalidates `/*` so CloudFront retrieves the newest version.

## Deployment status

The initial development deployment completed successfully in AWS `us-east-1`.

Live verification confirmed:

- CloudFront delivery of the responsive frontend.
- Event retrieval from DynamoDB.
- Registration creation.
- Registration lookup through the email index.
- Registration cancellation.
- CloudWatch Lambda and API alarms in the `OK` state.
- Availability of the `wa-wo-event-dev` operations dashboard.

## Starting a deployment

The workflow runs only from `main`. The following commands redeploy the existing development environment after an approved change is merged.

Start a deployment without email notifications:

```bash
gh workflow run deploy.yml --ref main
```

To subscribe an email address to monitoring notifications:

```bash
gh workflow run deploy.yml \
  --ref main \
  -f alert_email="you@example.com"
```

AWS sends a subscription-confirmation email that must be accepted before notifications are delivered.

Find the newly created deployment:

```bash
DEPLOY_RUN_ID="$(gh run list \
  --workflow deploy.yml \
  --limit 1 \
  --json databaseId \
  --jq '.[0].databaseId')"
```

Watch the deployment:

```bash
gh run watch "$DEPLOY_RUN_ID" --exit-status
```

## Expected CloudFormation outputs

The application stack provides:

- `ApiUrl`
- `FrontendUrl`
- `FrontendBucketName`
- `CloudFrontDistributionId`
- `EventsTableName`
- `RegistrationsTableName`
- `MonitoringAlertsTopicArn`
- `OperationsDashboardName`

## Live verification checklist

After deployment:

- Open the CloudFront frontend URL.
- Confirm that the page loads over HTTPS.
- Confirm that the API configuration error has disappeared.
- Confirm that events load from the API.
- Create an event registration.
- Find the registration using its email address.
- Cancel the registration.
- Confirm that the cancelled registration no longer appears.
- Check the CloudWatch operations dashboard.
- Check the Lambda log groups for structured JSON logs.
- Confirm that the S3 bucket is not publicly accessible.
- Confirm that CloudFront redirects HTTP requests to HTTPS.

## Rollback

CloudFormation automatically rolls back failed infrastructure deployments.

For a frontend or application-code problem:

1. Revert the faulty Git commit.
2. Merge the correction into `main`.
3. Run the deployment workflow again.

The frontend S3 bucket uses versioning, providing an additional recovery option for overwritten files.

## Cost controls

The development environment uses:

- DynamoDB on-demand billing.
- Short CloudWatch log retention.
- S3 lifecycle cleanup.
- Lambda concurrency limits.
- API Gateway throttling.
- CloudFront caching.

Delete the development application stack when the environment is no longer needed. Review retained S3 buckets before removing stored data.
