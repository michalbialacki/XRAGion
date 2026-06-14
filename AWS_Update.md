# AWS — Protokół Weryfikacji Możliwości Serwisów

> **Ten plik definiuje obowiązkowy protokół weryfikacji serwisów AWS.**
> Po zatwierdzeniu architektury przez użytkownika, przed fazą implementacji,
> Code odpytuje CLI dla każdego zatwierdzonego serwisu.
> Wiedza z treningu o AWS jest nieaktualna — CLI jest źródłem prawdy.
> Ostatnia aktualizacja: _[uzupełnij datę]_

---

## Zasada ogólna

1. Użytkownik zatwierdza listę serwisów AWS w fazie planowania
2. Code uruchamia komendy weryfikacyjne dla **każdego** zatwierdzonego serwisu
3. Jeśli CLI nie zwraca pełnego obrazu → fallback do dokumentacji (linki poniżej)
4. Dopiero po weryfikacji Code proponuje konkretne rozwiązania i model IDs

**Nigdy nie zakładaj możliwości serwisu na podstawie wiedzy z treningu.**

---

## Amazon Bedrock

```bash
# Dostępne aktywne modele w regionie
aws bedrock list-foundation-models \
  --query 'modelSummaries[?modelLifecycle.status==`ACTIVE`].[modelId,modelName,inputModalities,outputModalities,inferenceTypesSupported]' \
  --output table

# Możliwości guardrails (PII, content filtering, grounding)
aws bedrock list-guardrails

# Knowledge Bases (RAG)
aws bedrock list-knowledge-bases

# Cross-region inference profiles
aws bedrock list-inference-profiles

# Modele obsługujące batch inference
aws bedrock list-foundation-models \
  --query 'modelSummaries[?contains(inferenceTypesSupported, `BATCH`)].[modelId]' \
  --output table
```

Dokumentacja fallback:
- https://docs.aws.amazon.com/bedrock/latest/userguide/models-supported.html
- https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails.html
- https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base.html
- https://docs.aws.amazon.com/bedrock/latest/userguide/inference-profiles.html

Tabela wyboru modelu — zawsze proponuj warstwy, nigdy jeden domyślny:

| Przypadek użycia | Zalecany | Alternatywa | Unikaj |
|---|---|---|---|
| Wysoka jakość | `claude-opus-4-*` | `claude-sonnet-4-*` | `claude-3-*` |
| Balans koszt/jakość | `claude-sonnet-4-*` | `claude-haiku-3-5-*` | `claude-3-haiku-*` |
| Duży wolumen / tani | `claude-haiku-3-5-*` | — | `claude-3-haiku-*` |

---

## Amazon OpenSearch Serverless (AOSS)

```bash
# Dostępne typy kolekcji (SEARCH, TIMESERIES, VECTORSEARCH)
aws opensearchserverless list-collections

# Dostępne typy szyfrowania i network policies
aws opensearchserverless list-security-policies --type encryption
aws opensearchserverless list-security-policies --type network

# Limity i konfiguracje AOSS w regionie
aws opensearchserverless get-account-settings

# Dostępne typy indeksów i możliwości wektorowe
aws opensearchserverless list-vpc-endpoints
```

Dokumentacja fallback:
- https://docs.aws.amazon.com/opensearch-service/latest/developerguide/serverless-vector-search.html
- https://docs.aws.amazon.com/opensearch-service/latest/developerguide/serverless-limits.html
- https://docs.aws.amazon.com/opensearch-service/latest/developerguide/serverless-security.html

---

## Amazon S3

```bash
# Dostępne storage klasy w regionie
aws s3api list-bucket-inventory-configurations --bucket example 2>/dev/null || \
aws s3api get-bucket-location --bucket example 2>/dev/null

# Dostępne typy szyfrowania (SSE-S3, SSE-KMS, DSSE-KMS)
aws s3api get-bucket-encryption --bucket example 2>/dev/null

# Możliwości S3 Intelligent-Tiering
aws s3api list-bucket-intelligent-tiering-configurations --bucket example 2>/dev/null

# Dostępne konfiguracje event notifications (Lambda, SQS, SNS, EventBridge)
aws s3api get-bucket-notification-configuration --bucket example 2>/dev/null

# Możliwości S3 Object Lambda
aws lambda list-functions --query 'Functions[?starts_with(FunctionName, `s3-object-lambda`)]' 2>/dev/null
```

Dokumentacja fallback:
- https://docs.aws.amazon.com/AmazonS3/latest/userguide/storage-class-intro.html
- https://docs.aws.amazon.com/AmazonS3/latest/userguide/serv-side-encryption.html
- https://docs.aws.amazon.com/AmazonS3/latest/userguide/EventNotifications.html

---

## Amazon ElastiCache / Redis (Valkey)

```bash
# Dostępne wersje silnika (Redis / Valkey)
aws elasticache describe-cache-engine-versions \
  --query 'CacheEngineVersions[*].[Engine,EngineVersion,CacheEngineDescription]' \
  --output table

# Dostępne typy węzłów w regionie
aws elasticache describe-reserved-cache-nodes-offerings \
  --query 'ReservedCacheNodesOfferings[*].[CacheNodeType,Duration,OfferingType]' \
  --output table

# Możliwości Serverless (ElastiCache Serverless)
aws elasticache describe-serverless-caches

# Dostępne parametry konfiguracyjne dla Redis
aws elasticache describe-cache-parameters \
  --cache-parameter-group-name default.redis7
```

Dokumentacja fallback:
- https://docs.aws.amazon.com/AmazonElastiCache/latest/red-ug/supported-engine-versions.html
- https://docs.aws.amazon.com/AmazonElastiCache/latest/red-ug/CacheNodes.SupportedTypes.html
- https://docs.aws.amazon.com/AmazonElastiCache/latest/red-ug/serverless.html

---

## AWS IAM

```bash
# Dostępne AWS Managed Policies dla używanych serwisów
aws iam list-policies --scope AWS \
  --query 'Policies[?contains(PolicyName, `Bedrock`) || contains(PolicyName, `OpenSearch`) || contains(PolicyName, `S3`)].[PolicyName,Arn]' \
  --output table

# Dostępne typy policies (inline, managed, boundary, SCP)
aws iam list-policy-types 2>/dev/null || true

# Service-linked roles dostępne dla zatwierdzonych serwisów
aws iam list-roles \
  --query 'Roles[?starts_with(RoleName, `AWSServiceRole`)].[RoleName,Arn]' \
  --output table

# Dostępne warunki i operatory w policy language
aws iam get-policy-version \
  --policy-arn arn:aws:iam::aws:policy/AmazonBedrockFullAccess \
  --version-id v1 2>/dev/null
```

Dokumentacja fallback:
- https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_actions-resources-contextkeys.html
- https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_boundaries.html
- https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_aws-services-that-work-with-iam.html

---

## AWS STS

```bash
# Dostępne możliwości assume-role (czas trwania, warunki)
aws sts get-caller-identity

# Dostępne regiony endpoint STS
aws ec2 describe-regions \
  --query 'Regions[*].RegionName' --output table

# Możliwości session policies i scoped-down permissions
aws iam simulate-principal-policy \
  --policy-source-arn arn:aws:iam::123456789:role/example \
  --action-names sts:AssumeRole 2>/dev/null || true
```

Dokumentacja fallback:
- https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRole.html
- https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_temp_control-access_monitor.html

---

## AWS KMS

```bash
# Dostępne typy kluczy (SYMMETRIC, ASYMMETRIC, HMAC)
aws kms list-key-specs 2>/dev/null || \
aws kms describe-key --key-id alias/aws/s3 \
  --query 'KeyMetadata.[KeySpec,KeyUsage,KeyState]' --output table

# Dostępne key stores (AWS KMS, CloudHSM, External)
aws kms describe-custom-key-stores 2>/dev/null

# Dostępne algorytmy szyfrowania i podpisywania
aws kms list-retirable-grants --retiring-principal arn:aws:iam::123456789:root 2>/dev/null || true

# Możliwości multi-region keys
aws kms list-keys \
  --query 'Keys[*].KeyId' --output table 2>/dev/null
```

Dokumentacja fallback:
- https://docs.aws.amazon.com/kms/latest/developerguide/key-types.html
- https://docs.aws.amazon.com/kms/latest/developerguide/symm-asymm-choose.html
- https://docs.aws.amazon.com/kms/latest/developerguide/multi-region-keys-overview.html

---

## Amazon DynamoDB

```bash
# Dostępne klasy tabel (STANDARD, STANDARD_INFREQUENT_ACCESS)
aws dynamodb describe-limits

# Możliwości DynamoDB Streams
aws dynamodbstreams list-streams 2>/dev/null

# Dostępne typy indeksów (GSI, LSI) i ich limity
aws dynamodb describe-limits \
  --query '[TableMaxWriteCapacityUnits,TableMaxReadCapacityUnits]'

# Możliwości importu/eksportu (S3, Parquet, Ion, CSV)
aws dynamodb list-exports 2>/dev/null

# Dostępne typy kopii zapasowych (on-demand, PITR)
aws dynamodb list-backups --time-range-upper-bound $(date -u +%Y-%m-%dT%H:%M:%SZ) 2>/dev/null || true
```

Dokumentacja fallback:
- https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/HowItWorks.html
- https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/GSI.html
- https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Streams.html
- https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/S3DataImport.HowItWorks.html

---

## Przyszłe serwisy ML/Training

_Placeholder — uzupełnij gdy projekt tego wymaga._

Serwisy do dodania w przyszłości:
- **Amazon SageMaker** — trenowanie, fine-tuning, kwantyzacja modeli
- **AWS Trainium / Inferentia** — dedykowane chipy ML
- **Amazon Bedrock Model Customization** — fine-tuning modeli fundacyjnych
- **Amazon Bedrock Model Evaluation** — ocena jakości modeli

Gdy któryś z powyższych pojawi się w projekcie — dodaj sekcję według tego samego wzorca:
1. Komendy CLI weryfikujące aktualne możliwości
2. Linki do dokumentacji jako fallback
3. Tabela wyboru opcji jeśli dotyczy

