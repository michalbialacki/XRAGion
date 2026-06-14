# Architecture – XRAGion

## Pytanie: Vector Store w US (Phase 05) – PoC

### Kontekst
Potrzebujemy przechowywać wektory (embeddingi dokumentów) w Region US i wykonywać retrieval (similarity search) na potrzeby RAG. Projekt jest PoC – priorytet: niski koszt, prostota, brak zarządzania dodatkową infrastrukturą.

### Opcje

---

#### Opcja A – S3 + FAISS w Lambda (rekomendowana dla PoC)

**Jak działa:** Lambda (EU) generuje embeddingi → zapisuje wektory jako plik FAISS index do S3 (EU, zaszyfrowane KMS CMK). Lambda (US) ściąga index z S3 przy każdym query → similarity search in-memory → top-k chunki jako kontekst do Bedrock.

**Koszt:**
- S3: ~$0.023/GB/miesiąc
- Lambda: pay-per-request, brak idle cost
- FAISS: open-source, zero licencji

**Zalety:**
- W pełni serverless – zero dodatkowych serwisów
- Najtańsze rozwiązanie (faktycznie $0 przy małym PoC ruchu)
- FAISS jest branżowym standardem dla similarity search
- Prosta integracja: `faiss` jako Lambda layer lub w image

**Wady:**
- Lambda memory limit (10GB max) – ogranicza rozmiar indexu w RAM
- Ładowanie indexu z S3 przy każdym cold starcie (~100ms-500ms latency)
- Brak concurrent write safety – update indexu wymaga re-buildu

**Kiedy przestaje działać:** >100k chunków lub <1s latency wymagana (produkcja).

---

#### Opcja B – pgvector na RDS PostgreSQL (t3.micro)

**Jak działa:** RDS PostgreSQL z rozszerzeniem `pgvector`. Lambda (US) łączy się do DB i wykonuje `SELECT ... ORDER BY embedding <=> $1 LIMIT k`.

**Koszt:**
- RDS t3.micro: ~$13-15/miesiąc (zawsze włączone)
- Możliwy RDS Aurora Serverless v2 – pay-per-ACU, ale min. ~$43/miesiąc

**Zalety:**
- Persistent storage, concurrent writes OK
- SQL – dobrze znane, łatwy debugging
- Dobre wyniki similarity search dla małych zbiorów

**Wady:**
- Stały koszt $13+/miesiąc nawet gdy nie używane
- Lambda VPC required → cold start latency wzrasta
- Dodatkowy Terraform moduł dla RDS

**Kiedy wybrać:** gdy PoC przechodzi do MVP i potrzeba persistent storage z concurrent writes.

---

#### Opcja C – Amazon OpenSearch Serverless (AOSS)

**Jak działa:** Managed vector search service AWS.

**Koszt:**
- Minimum 2 OCU indexing + 2 OCU search = ~$700+/miesiąc
- Brak opcji skalowania do zera

**Wady:**
- Zbyt drogi dla PoC
- Overkill dla małego projektu demonstracyjnego

**Kiedy wybrać:** produkcja enterprise, >1M dokumentów, wymagane SLA.

---

### Decyzja

**Wybrano: Opcja A – S3 + FAISS w Lambda**

Uzasadnienie: PoC wymaga minimalnego kosztu i prostoty. FAISS na Lambda jest wystarczające dla demonstracji cross-region RAG. Przejście na pgvector lub AOSS jest prostą migracją gdy projekt wyjdzie z fazy PoC.

Założenie zapisane w `STEPS/Phase05_WriteUp.md` przy ukończeniu Phase 05.

---

## Weryfikacja CLI – wyniki (2026-06-14)

### Bedrock eu-central-1 – embedding
| Model | Typ | Status | Użycie |
|---|---|---|---|
| `amazon.titan-embed-text-v2:0` | ON_DEMAND | ACTIVE | **← wybrany** |
| `amazon.titan-embed-text-v1` | ON_DEMAND | ACTIVE | starszy, gorszy |
| `cohere.embed-multilingual-v3` | ON_DEMAND | ACTIVE | alternatywa dla multi-lang |
| `cohere.embed-v4:0` | INFERENCE_PROFILE only | ACTIVE | nie używamy |

### Bedrock us-east-1 – inferencja
Wszystkie modele Claude dostępne wyłącznie jako `INFERENCE_PROFILE`. Brak `ON_DEMAND`.
Należy używać inference profile ARN, nie gołego modelId:
```
arn:aws:bedrock:us-east-1:<account_id>:inference-profile/us.anthropic.claude-sonnet-4-6
```

Dostępne inference profiles w US (Claude):
- `us.anthropic.claude-sonnet-4-6` ← **wybrany dla PoC**
- `us.anthropic.claude-opus-4-8`
- `us.anthropic.claude-haiku-4-5-20251001-v1:0`

### Obserwacja: dostępność modeli EU vs US (2026-06-14)
CLI potwierdza, że aktualnie modele Claude 4.x są dostępne w obu regionach via inference profiles. Jednak:

- **Koszt**: modele w US są tańsze – potwierdzone. Różnica cenowa jest realnym uzasadnieniem architektury.
- **Dostępność**: parytet dla Claude nie jest gwarancją reguły ogólnej. Historycznie modele Amazona (np. Nova) trafiały do EU z opóźnieniem lub nie trafiały wcale. Architektura zakłada worst-case: najnowszy/najtańszy model dostępny tylko w US.
- **Wniosek**: założenie projektu pozostaje aktualne i poprawne. Stan na dziś (Claude) jest korzystny, ale wzorzec projektuje się pod scenariusz gdzie tak nie jest.

---

## Pytanie: Region EU

**Wybrano: `eu-central-1` (Frankfurt)**

Uzasadnienie: dostępność Bedrock Titan Embeddings w eu-central-1, GDPR compliance, niskie latency dla użytkowników EU.

---

## Pytanie: IAM & ABAC (Phase 02)

IAM ABAC multitenant isolation jest osobnym, dedykowanym projektem:
→ https://github.com/michalbialacki/IAMTheGateway

W XRAGion Phase 02 zostaje pominięta z premedytacją. W WriteUp każdej fazy, gdzie IAM roles są używane, zamieszczana jest adnotacja odsyłająca do IAMTheGateway.
