# XRAGion

**Multitenant GenAI Gateway z suwerennością danych – cross-account, cross-region RAG**

> Wersja angielska: [README\_EN.md](./README_EN.md)

---

## Skąd ten projekt

Przy innym projekcie pojawiło się pytanie, na które nie było gotowej odpowiedzi:
jak korzystać z najnowszych i najtańszych modeli LLM dostępnych w regionach US,
gdy dane użytkowników objęte są EU compliance i nie mogą opuścić regionu EU?

Zamiast szukać gotowca, postanowiłem to zbadać. XRAGion to PoC – świadoma eksploracja
wzorca architektonicznego, nie implementacja wyciągnięta z produkcji.
Celem jest sprawdzenie, czy taka separacja jest wykonalna technicznie i co konkretnie
wymaga rozwiązania na każdym etapie: anonimizacja, szyfrowanie w tranzycie,
cross-account retrieval, izolacja tenantów.

Granica tego podejścia jest znana z góry: bez wdrożenia na prawdziwym ruchu
nie poznamy rzeczywistego zachowania systemu pod obciążeniem ani pierwszego
scenariusza awarii. Traktuję to jako uczciwe ograniczenie PoC, nie lukę w projekcie.

---

## Główne założenia

### 1. Suwerenność danych
PII i dane wrażliwe **nigdy nie opuszczają regionu EU**. Anonimizacja i usunięcie
metadanych następuje w Lambda zanim cokolwiek zostanie przetworzone dalej.
Region EU to `eu-central-1` (Frankfurt) – Bedrock Titan Embeddings dostępny lokalnie,
dane objęte GDPR przez cały czas.

### 2. Lokalne przetwarzanie, globalna inferencja
Przez granicę EU → US przechodzą **wyłącznie wektory** (reprezentacja matematyczna
tekstu), nigdy oryginalny dokument. Wektory są szyfrowane KMS CMK przed wysłaniem.
LLM widzi anonimowy kontekst wektorowy, nie dane użytkownika.

### 3. Optymalizacja kosztów
Embedding wykonywany lokalnie (EU). Inferencja – tam gdzie modele są najtańsze
i najnowsze (US). Wybór vector store'u (S3 + FAISS w Lambda) eliminuje stałe koszty
infrastruktury w fazie PoC – koszt pojawia się tylko przy rzeczywistym ruchu.

### 4. Odporność i skalowalność przez rozproszenie
Architektura multi-account / multi-region jest **DR by design**: awaria jednego konta
lub regionu nie wyłącza systemu. RAG rozproszone na wiele kont pozwala obsłużyć masowy
ruch przez poziome skalowanie – w PoC pokrywamy to implementacją i testami jednostkowymi;
weryfikacja przy produkcyjnym obciążeniu wymagałaby rzeczywistego wdrożenia.

---

## Wymagania wstępne – infrastruktura AWS

Projekt wymaga **dwóch osobnych kont AWS** zarządzanych przez **AWS Organizations**:

| Konto | Rola | Region | Account ID |
|-------|------|--------|------------|
| EU account | Dane, anonimizacja, embeddingi, FAISS index | `eu-central-1` | `<EU_ACCOUNT_ID>` |
| US account | Inferencja RAG, Bedrock Claude | `us-east-1` | *(member account w Organizations)* |

**Dlaczego dwa konta, nie dwa regiony w jednym koncie:**
Izolacja na poziomie konta to twarda granica bezpieczeństwa – osobny blast radius, osobne IAM, osobne SCPs. Cross-region w jednym koncie tej granicy nie daje: kompromitacja credentials jednego regionu oznacza dostęp do obu. Audytorzy GDPR i SOC2 traktują izolację na poziomie konta i regionu jako fundamentalnie różne.

**Setup AWS Organizations (jednorazowy):**
1. Aktywuj Organizations na koncie EU (management account)
2. Utwórz member account: `aws organizations create-account --email twoj+aws-us@gmail.com --account-name xragion-us`
3. Terraform przejmuje zarządzanie zasobami w obu kontach przez named profiles w `~/.aws/config`

---

## Architektura

```mermaid
flowchart LR
    subgraph EU["Konto AWS EU · eu-central-1"]
        direction TB
        S3_IN["S3\nDane wejściowe"]
        LAMBDA["Lambda\nAnonimizacja\nSanityzacja"]
        BEDROCK_EU["Bedrock\nTitan Embeddings\nFAISS index → S3"]
        S3_IN --> LAMBDA --> BEDROCK_EU
    end

    subgraph TRANSIT["Cross-account API\nKMS CMK · IAM AssumeRole"]
        ARROW[" "]
    end

    subgraph US["Konto AWS US · us-east-1"]
        direction TB
        BEDROCK_US["Bedrock\nRAG + Inferencja\nClaude"]
    end

    BEDROCK_EU -- "zaszyfrowany payload" --> TRANSIT
    TRANSIT -- "deszyfrowanie\nretrieval + prompt" --> BEDROCK_US
```

**Flow krok po kroku:**

1. Dokument trafia do S3 w EU (`eu-central-1`)
2. Lambda pobiera plik, usuwa PII (Amazon Comprehend), sanityzuje tekst i dzieli na chunki
3. Bedrock Titan Embeddings generuje wektory dla każdego chunka lokalnie w EU
4. Wektory zapisywane do FAISS index w S3 EU (SSE-KMS, tag `tenant_id`)
5. Zapytanie użytkownika szyfrowane KMS CMK i przesyłane cross-account do US
6. Lambda w US deszyfruje payload, ściąga FAISS index z S3 EU, wykonuje similarity search
7. Top-k chunki (wektory, nie tekst) jako kontekst trafiają do Bedrock Claude w US
8. Odpowiedź wraca do klienta; audit log zapisywany do CloudWatch

---

## Tech stack

| Warstwa              | Technologia                                     |
|----------------------|-------------------------------------------------|
| Klient               | Kotlin Multiplatform (Android), Jetpack Compose |
| API / sieć           | Ktor (KMP), AWS Lambda Function URL             |
| Anonimizacja         | AWS Lambda (Python), Amazon Comprehend          |
| Embeddingi           | AWS Bedrock Titan Embeddings (`eu-central-1`)   |
| Vector store         | FAISS + S3 (serverless, zero stałych kosztów)   |
| Inferencja LLM       | AWS Bedrock Claude (`us-east-1`)                |
| Szyfrowanie          | AWS KMS CMK (cross-account key grant)           |
| Infrastruktura       | Terraform (remote state: S3 + DynamoDB lock)    |
| Testy                | PyTest (Python), commonTest (KMP)               |
| CI/CD                | GitHub Actions                                  |
| Observability        | CloudWatch Dashboards + Alarms + SNS            |

---

## Roadmapa

| Faza | Obszar | Status |
|------|--------|--------|
| Phase 01 | Foundation & Terraform Base (S3, KMS CMK, remote state) | Planowane |
| Phase 02 | EU Data Pipeline – anonimizacja, chunking, FAISS embedding | Planowane |
| Phase 03 | Cross-Account Encrypted API (KMS envelope, IAM AssumeRole) | Planowane |
| Phase 04 | US Region RAG Inference – retrieval, prompt, Bedrock Claude | Planowane |
| Phase 05 | KMP Android Client – upload, query, odpowiedź (Compose) | Planowane |
| Phase 06 | CI/CD & Observability – GitHub Actions, CloudWatch, E2E | Planowane |

Szczegółowy podział na kroki: [`STEPS/PhasePlan.md`](./STEPS/PhasePlan.md)

---

## Ograniczenia i szczerość

Ten projekt jest **PoC** – eksploruje wzorzec architektoniczny, nie jest gotowy do wdrożenia produkcyjnego.

Konkretne granice, których jestem świadomy:

- **Skalowalność pod obciążeniem** – architektura multi-account / multi-region jest zaprojektowana pod DR i masowy ruch, ale weryfikacja wymaga rzeczywistego wdrożenia wieloregionalnego z setkami concurrentnych użytkowników. Tego nie symuluję.
- **Disaster recovery** – scenariusz awarii regionu pokryty jest w projekcie na poziomie designu i testów jednostkowych. Rzeczywisty RTO/RPO pozna się dopiero przy pierwszej awarii produkcyjnej.
- **Koszt rzeczywisty** – szacunki oparte o cenniki AWS. Faktyczne koszty przy produkcyjnym ruchu zależą od kształtu requestów, rozmiaru indeksów i cold startów Lambda.
- **Security review** – projekt nie przechodził enterprise security review ani pen-testów. KMS CMK i IAM AssumeRole są poprawnie skonfigurowane dla PoC, ale hardening produkcyjny wymagałby dodatkowej pracy.

---

## IAM & ABAC – izolacja tenantów

Multitenant izolacja przez IAM i ABAC (Attribute-Based Access Control) jest celowo
**pominięta w tym repozytorium** – jest tematem osobnego, dedykowanego projektu:

**→ [IAMTheGateway](https://github.com/michalbialacki/IAMTheGateway)**

W miejscach w kodzie i dokumentacji gdzie IAM roles są wykorzystywane,
zamieszczana jest adnotacja odsyłająca do IAMTheGateway.
