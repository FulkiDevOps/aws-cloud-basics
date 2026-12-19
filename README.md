# AWS cloud basics

Two common ways to run a web application on AWS, explained simply, with a small API you can test on your computer and deploy to your own account.

**In this repository:** Python, AWS Lambda, API Gateway, DynamoDB, IAM, CloudWatch, AWS SAM, pytest, GitHub Actions

> This is a learning project, not a client system.

## The basic services

| Need | AWS service | In simple words |
|---|---|---|
| Run code | Lambda | Runs a function when something calls it |
| | EC2 | A virtual server that you manage |
| | ECS with Fargate | Runs containers without managing servers |
| Receive requests | API Gateway | The front door of an API |
| | Application Load Balancer | Shares traffic between servers or containers |
| Store data | RDS | Managed SQL databases, such as PostgreSQL |
| | DynamoDB | A NoSQL database that needs no server |
| | S3 | Files, images and backups |
| Deliver a website | CloudFront | Keeps copies of the site close to visitors |
| Control access | IAM | Decides who and what can use each service |
| See what happens | CloudWatch | Logs, metrics and alarms |

## Design 1: serverless API

This is the design in this repository. Nothing runs while nobody is using it, so it suits small or irregular traffic.

```mermaid
flowchart LR
  U[User] --> G[API Gateway]
  G --> L[Lambda: Python]
  L --> D[(DynamoDB)]
  L --> C[CloudWatch logs]
  I[IAM role] -. allows two actions on one table .-> L
```

## Design 2: web application with containers

A common design for an application such as Django with PostgreSQL. It is only explained here; the template does not create it.

```mermaid
flowchart LR
  U[User] --> F[CloudFront]
  F --> S[S3: website files]
  F --> A[Load balancer]
  subgraph VPC[Private network: VPC]
    A --> E1[Container 1: zone A]
    A --> E2[Container 2: zone B]
    E1 --> R[(RDS PostgreSQL)]
    E2 --> R
  end
```

The load balancer is in public subnets. The containers and the database are in private ones, so nobody can reach them directly from the internet. Using two zones keeps the application running if one fails; the database needs its own Multi-AZ option for that.

## Which one to choose

| Question | Serverless | Containers |
|---|---|---|
| Traffic | Low, or with peaks | Steady |
| Cost when idle | Close to zero | The load balancer, containers and database are charged all the time |
| Data | Simple lookups by key | Relations, reports and SQL |
| Long tasks | Up to 15 minutes per run | No such limit |
| Existing Django or Node app | Needs changes | Usually moves with few changes |

## Run the tests

They use a simulated DynamoDB, so you do not need an AWS account.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pytest
cfn-lint template.yaml
```

## Deploy it to your account

You need an AWS account and the [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html). Before you start, turn on MFA for the root user and create a [budget alert](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html).

```bash
sam validate
sam deploy --guided
```

SAM warns that the API has no authentication. That is expected in this demo: requests are limited and the data expires after a day. Do not send personal data. A real application needs a login, for example with Amazon Cognito.

Try it with the `ApiUrl` that appears at the end:

```bash
curl -X POST "$API_URL/tasks" -H "Content-Type: application/json" -d '{"title": "Learn AWS"}'
curl "$API_URL/tasks/THE_ID_YOU_RECEIVED"
```

Delete everything when you finish:

```bash
sam delete
```

## What the code shows
- **Infrastructure as code:** `template.yaml` describes every resource, so the environment can be created again or deleted.
- **Least privilege:** the function can only read and write single items in one table.
- **No secrets:** the function uses a temporary role, so there are no keys in the code.
- **Cost control:** request limits, data that expires and logs kept for 7 days.
- **Automated tests:** valid and invalid input, expired data and database errors, on every push.

## Learn more
- [AWS Well-Architected Framework](https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html)
- [AWS Lambda with Python](https://docs.aws.amazon.com/lambda/latest/dg/lambda-python.html)
- [AWS SAM](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/what-is-sam.html)
- [AWS Free Tier](https://aws.amazon.com/free/)

---
More about my work: [matias-pozzi.dev](https://matias-pozzi.dev)
