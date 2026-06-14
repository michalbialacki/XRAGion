# XRAGion

**Multitenant GenAI Gateway with Data Sovereignty – Cross-Account, Cross-Region RAG**

> Polish version: [README.md](./README.md)

---

## Why this project exists

While working on another project, a question came up with no ready answer:
how to use the latest and most cost-effective LLM models available in US regions
when user data is subject to EU compliance and cannot leave the EU region?

Instead of looking for an off-the-shelf solution, I decided to explore it myself. XRAGion is a PoC –
a deliberate exploration of an architectural pattern, not a lift-and-shift from production.
The goal is to verify whether such a separation is technically feasible and what specifically
needs to be solved at each stage: anonymization, encryption in transit,
cross-account retrieval, tenant isolation.

The limits of this approach are known upfront: without deployment under real traffic
we won't know the actual system behavior under load or what the first failure scenario
looks like. I treat this as an honest PoC constraint, not a gap in the design.

---

## Core principles

### 1. Data sovereignty
PII and sensitive data **never leave the EU region**. Anonymization and metadata removal
happen in Lambda before anything is processed further.
The EU region is `eu-central-1` (Frankfurt) – Bedrock Titan Embeddings available locally,
data covered by GDPR at all times.

### 2. Local processing, global inference
Only **vectors** (a mathematical representation of text) cross the EU → US boundary –
never the original document. Vectors are encrypted with KMS CMK before transmission.
The LLM sees an anonymous vector context, not user data.

### 3. Cost optimization
Embeddings generated locally (EU). Inference – where models are cheapest
and most current (US). The choice of vector store (S3 + FAISS in Lambda) eliminates fixed
infrastructure costs during the PoC phase – cost only materializes under real traffic.

### 4. Resilience and scalability through distribution
Multi-account / multi-region architecture is **DR by design**: failure of one account
or region does not take down the system. RAG distributed across multiple accounts allows
handling of high traffic through horizontal scaling – in the PoC we cover this with
implementation and unit tests; verification under production load would require a real deployment.

---

## Prerequisites – AWS infrastructure

This project requires **two separate AWS accounts** managed through **AWS Organizations**:

| Account | Role | Region | Account ID |
|---------|------|--------|------------|
| EU account | Data, anonymization, embeddings, FAISS index | `eu-central-1` | `<EU_ACCOUNT_ID>` |
| US account | RAG inference, Bedrock Claude | `us-east-1` | *(member account in Organizations)* |

**Why two accounts, not two regions in one account:**
Account-level isolation is a hard security boundary – separate blast radius, separate IAM, separate SCPs. Cross-region within a single account does not provide this boundary: compromised credentials in one region means access to both. GDPR and SOC2 auditors treat account-level and region-level isolation as fundamentally different things.

**AWS Organizations setup (one-time):**
1. Enable Organizations on the EU account (management account)
2. Create a member account: `aws organizations create-account --email you+aws-us@gmail.com --account-name xragion-us`
3. Terraform manages resources in both accounts via named profiles in `~/.aws/config`

---

## Architecture

```mermaid
flowchart LR
    subgraph EU["AWS Account EU · eu-central-1"]
        direction TB
        S3_IN["S3\nInput Data"]
        LAMBDA["Lambda\nAnonymization\nSanitization"]
        BEDROCK_EU["Bedrock\nTitan Embeddings\nFAISS index → S3"]
        S3_IN --> LAMBDA --> BEDROCK_EU
    end

    subgraph TRANSIT["Cross-account API\nKMS CMK · IAM AssumeRole"]
        ARROW[" "]
    end

    subgraph US["AWS Account US · us-east-1"]
        direction TB
        BEDROCK_US["Bedrock\nRAG + Inference\nClaude"]
    end

    BEDROCK_EU -- "encrypted payload" --> TRANSIT
    TRANSIT -- "decryption\nretrieval + prompt" --> BEDROCK_US
```

**Step-by-step flow:**

1. Document lands in S3 in EU (`eu-central-1`)
2. Lambda fetches the file, removes PII (Amazon Comprehend), sanitizes text and splits into chunks
3. Bedrock Titan Embeddings generates vectors for each chunk locally in EU
4. Vectors written to a FAISS index in S3 EU (SSE-KMS, tagged with `tenant_id`)
5. User query encrypted with KMS CMK and sent cross-account to US
6. Lambda in US decrypts the payload, fetches the FAISS index from S3 EU, performs similarity search
7. Top-k chunks (vectors, not text) as context sent to Bedrock Claude in US
8. Response returned to client; audit log written to CloudWatch

---

## Tech stack

| Layer                | Technology                                      |
|----------------------|-------------------------------------------------|
| Client               | Kotlin Multiplatform (Android), Jetpack Compose |
| API / network        | Ktor (KMP), AWS Lambda Function URL             |
| Anonymization        | AWS Lambda (Python), Amazon Comprehend          |
| Embeddings           | AWS Bedrock Titan Embeddings (`eu-central-1`)   |
| Vector store         | FAISS + S3 (serverless, zero fixed costs)       |
| LLM inference        | AWS Bedrock Claude (`us-east-1`)                |
| Encryption           | AWS KMS CMK (cross-account key grant)           |
| Infrastructure       | Terraform (remote state: S3 + DynamoDB lock)    |
| Tests                | PyTest (Python), commonTest (KMP)               |
| CI/CD                | GitHub Actions                                  |
| Observability        | CloudWatch Dashboards + Alarms + SNS            |

---

## Roadmap

| Phase | Area | Status |
|-------|------|--------|
| Phase 01 | Foundation & Terraform Base (S3, KMS CMK, remote state) | Planned |
| Phase 02 | EU Data Pipeline – anonymization, chunking, FAISS embedding | Planned |
| Phase 03 | Cross-Account Encrypted API (KMS envelope, IAM AssumeRole) | Planned |
| Phase 04 | US Region RAG Inference – retrieval, prompt, Bedrock Claude | Planned |
| Phase 05 | KMP Android Client – upload, query, response (Compose) | Planned |
| Phase 06 | CI/CD & Observability – GitHub Actions, CloudWatch, E2E | Planned |

Detailed step breakdown: [`STEPS/PhasePlan.md`](./STEPS/PhasePlan.md)

---

## Limitations and honesty

This project is a **PoC** – it explores an architectural pattern and is not ready for production deployment.

Concrete boundaries I am aware of:

- **Scalability under load** – the multi-account / multi-region architecture is designed for DR and high traffic, but verification requires an actual multi-region deployment with hundreds of concurrent users. I am not simulating this.
- **Disaster recovery** – the region failure scenario is covered at the design and unit test level. Actual RTO/RPO will only be known after the first production outage.
- **Real cost** – estimates based on AWS pricing. Actual costs under production traffic depend on request shape, index sizes, and Lambda cold starts.
- **Security review** – the project has not undergone an enterprise security review or pen-testing. KMS CMK and IAM AssumeRole are correctly configured for a PoC, but production hardening would require additional work.

---

## IAM & ABAC – tenant isolation

Multitenant isolation via IAM and ABAC (Attribute-Based Access Control) is intentionally
**omitted from this repository** – it is the subject of a separate, dedicated project:

**→ [IAMTheGateway](https://github.com/michalbialacki/IAMTheGateway)**

In places in the code and documentation where IAM roles are used,
an annotation is included pointing to IAMTheGateway.
