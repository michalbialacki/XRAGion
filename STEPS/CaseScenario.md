# Scenariusz testowy – LexCore Partners

**LexCore Partners** to europejska firma doradcza (HQ w Niemczech) obsługująca klientów korporacyjnych z UE. Firma zatrudnia analityków również w biurze w Nowym Jorku.

---

## Sytuacja

Analitycy w EU przetwarzają **umowy klientów i raporty due diligence** – dokumenty zawierające dane osobowe, numery NIP, dane finansowe, informacje objęte NDA. Dokumenty objęte GDPR, nie mogą opuścić EU.

Jednocześnie analitycy chcą używać najnowszych modeli Claude do **generowania streszczeń, analizy ryzyk i odpowiedzi na pytania** dotyczących tych dokumentów. Claude dostępny w US jest tańszy i nowszy niż to co dostępne przez Bedrock w EU.

Firma ma **dwóch klientów (tenantów)**:
- `tenant_id: lex-de` – klient z Niemiec (umowy po niemiecku i angielsku)
- `tenant_id: lex-pl` – klient z Polski (umowy po polsku)

---

## Flow scenariusza

1. Analityk w Berlinie uploaduje PDF z umową klienta `lex-de` do aplikacji Android
2. Dokument ląduje w S3 EU – Lambda anonimizuje: usuwa imiona, NIP-y, daty urodzenia, zamienia je na tokeny (`[PERSON_1]`, `[TAX_ID_1]`)
3. Zanonimizowany tekst dzielony na chunki → Bedrock Titan Embeddings generuje wektory **w EU**
4. Wektory zapisane w FAISS index w S3 z tagiem `tenant_id: lex-de`
5. Analityk w NY pyta: *„Jakie są główne ryzyka w umowach z klientem lex-de?"*
6. Zapytanie szyfrowane KMS CMK, leci cross-account do US
7. Lambda US ściąga FAISS index `lex-de` z S3 EU, robi similarity search
8. Do Claude trafia kontekst: `[PERSON_1] podpisał umowę z [COMPANY_2] na kwotę [AMOUNT_1]...`
9. Claude odpowiada po angielsku z analizą ryzyk – **bez wiedzy o tym, kto to jest**

---

## Co to testuje

| Komponent | Co weryfikujemy |
|-----------|----------------|
| Anonimizacja | PII usunięte przed wyjściem z Lambda |
| Tenant isolation | FAISS index `lex-de` niedostępny dla zapytań `lex-pl` |
| Cross-region | Wektory w EU, inferencja w US – tylko zaszyfrowany payload przechodzi granicę |
| KMS CMK | Payload odszyfrowany tylko przez uprawnioną Lambda w US |
| Android client | Upload PDF + wysłanie query + wyświetlenie odpowiedzi |
| Koszt | Zero kosztów stałych – Lambda płaci tylko za egzekucję |

---

## Dane testowe

- `sample_contract_de.txt` – fikcyjna umowa z wbudowanymi danymi PII (imię, NIP, IBAN)
- `sample_contract_pl.txt` – j.w. po polsku
- Test: po anonimizacji żaden z tokenów `PERSON`, `TAX_ID`, `IBAN` nie może wystąpić w payloadzie lecącym do US
- Test: query `lex-pl` nie może zwrócić chunków z indexu `lex-de`
