from pathlib import Path

ROOT = Path(__file__).parents[2]


def test_terraform_dirs_exist():
    for path in ["terraform/eu", "terraform/us", "terraform/modules/kms",
                 "terraform/modules/s3", "terraform/modules/lambda"]:
        assert (ROOT / path).is_dir(), f"Missing: {path}"


def test_lambda_dirs_exist():
    for path in ["lambda/eu/anonymizer", "lambda/eu/pipeline",
                 "lambda/us/rag_inference", "lambda/tests"]:
        assert (ROOT / path).is_dir(), f"Missing: {path}"


def test_kmp_dirs_exist():
    for path in ["shared/src/commonMain", "shared/src/commonTest",
                 "shared/src/androidMain", "androidApp/src/main"]:
        assert (ROOT / path).is_dir(), f"Missing: {path}"


def test_config_files_exist():
    for path in [".env.example", "lambda/pyproject.toml", "scripts"]:
        assert (ROOT / path).exists(), f"Missing: {path}"
