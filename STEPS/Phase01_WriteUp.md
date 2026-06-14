# Phase 01 – Foundation & Terraform Base

## Step 01 – Struktura projektu

**Co zrobiono:** Utworzono pełne drzewo katalogów projektu: `terraform/eu/`, `terraform/us/`, `terraform/modules/{kms,s3,lambda}`, `lambda/eu/{anonymizer,pipeline}`, `lambda/us/rag_inference`, `lambda/tests`, `scripts/`. Skonfigurowano Python venv przez `uv` w `lambda/` z zależnościami (boto3, moto, pytest, mypy, ruff). Dodano `.env.example` z templatem zmiennych środowiskowych.

**Dlaczego:** Separacja `terraform/eu` i `terraform/us` odzwierciedla granicę kont AWS Organizations – każde konto ma własny root Terraform z osobnym backend state. Moduły w `terraform/modules/` będą reużywane między kontami.

**Kompromisy:** Jeden shared venv dla wszystkich Lambda funkcji zamiast osobnych per funkcja – wystarczające dla PoC, upraszcza zarządzanie zależnościami.

**Testy:** 4 unit testy struktury (`test_project_structure.py`) – weryfikują istnienie wszystkich wymaganych katalogów i plików konfiguracyjnych. Wynik: 4/4 zielone.
