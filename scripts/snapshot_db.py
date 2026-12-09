"""
Gera snapshot do banco em XLSX e JSON (PT e EN) e faz upload no MinIO.
"""

from __future__ import annotations

import io
import json
import os
from datetime import UTC, datetime
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd
from minio import Minio

from app import create_app
from app.services.species_export_service import SpeciesExportService


app = create_app()

REPORT_BUCKET = os.getenv("MINIO_DB_BUCKET", "lumm-db")
FILE_PREFIX = "lumm"


def _log(message: str, level: str = "INFO") -> None:
    print(f"[{level}] {message}")


def _get_minio_client() -> Minio:
    endpoint = app.config.get("MINIO_ENDPOINT", "")
    access_key = app.config.get("MINIO_ACCESS_KEY", "")
    secret_key = app.config.get("MINIO_SECRET_KEY", "")
    secure = app.config.get("MINIO_SECURE", False)

    if not endpoint:
        raise RuntimeError("MINIO_ENDPOINT não configurado")

    for scheme in ("http://", "https://"):
        if endpoint.startswith(scheme):
            endpoint = endpoint[len(scheme):]
            break

    _log(f"MinIO endpoint: {repr(endpoint)}")
    _log(f"MinIO access_key: {repr(access_key)}")

    return Minio(endpoint, access_key=access_key, secret_key=secret_key, secure=secure)


def _fmt(v):
    """Formata listas e dicts para exibição tabular."""
    if isinstance(v, list):
        return ", ".join(str(i) for i in v) if v else None
    if isinstance(v, dict):
        return ", ".join(f"{k}: {_fmt(val)}" for k, val in v.items())
    return v


def _fix_int_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Converte colunas float64 que são inteiros (ex: meses) para Int64 nullable."""
    for col in df.select_dtypes(include="float64").columns:
        if df[col].dropna().apply(lambda x: x % 1 == 0).all():
            df[col] = df[col].astype("Int64")
    return df


def collect_data() -> tuple[list[dict], list[dict]]:
    """Executa uma única query e retorna os dados em PT e EN."""
    # Snapshot keeps hidden species for now (visibility filter: LUMM-83).
    species_list = SpeciesExportService.query_species(only_visible=False)
    data_pt = [SpeciesExportService.build_row_pt(s) for s in species_list]
    data_en = [SpeciesExportService.build_row_en(s) for s in species_list]
    return data_pt, data_en


def build_files(data: list[dict], lang: str, version: int, generated_at: datetime) -> tuple[bytes, bytes]:
    """Gera os bytes do XLSX e JSON para um idioma."""
    if not data:
        raise ValueError("Nenhum dado para gerar os arquivos")

    taxonomy_key = "Taxonomia" if lang == "pt" else "Taxonomy"
    characteristics_key = "Características" if lang == "pt" else "Characteristics"

    df_species = _fix_int_columns(pd.DataFrame([
        {k: v for k, v in row.items() if k not in (taxonomy_key, characteristics_key)}
        for row in data
    ]))

    df_taxonomy = _fix_int_columns(pd.DataFrame([
        {"LUMM_ID": row["LUMM_ID"], **row[taxonomy_key]}
        for row in data
    ]))

    df_characteristics = _fix_int_columns(pd.DataFrame([
        {"LUMM_ID": row["LUMM_ID"], **{k: _fmt(v) for k, v in row[characteristics_key].items()}}
        for row in data
    ]))

    # XLSX — 3 sheets
    xlsx_buffer = io.BytesIO()
    with pd.ExcelWriter(xlsx_buffer, engine="openpyxl") as writer:
        sheet_names = ("Espécies", "Taxonomia", "Características") if lang == "pt" else ("Species", "Taxonomy", "Characteristics")
        df_species.to_excel(writer, index=False, sheet_name=sheet_names[0])
        df_taxonomy.to_excel(writer, index=False, sheet_name=sheet_names[1])
        df_characteristics.to_excel(writer, index=False, sheet_name=sheet_names[2])
    xlsx_bytes = xlsx_buffer.getvalue()

    # JSON — estrutura aninhada completa
    payload = {
        "version": version,
        "lang": lang,
        "generated_at": generated_at.isoformat(),
        "total_records": len(data),
        "data": data,
    }
    json_bytes = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")

    return xlsx_bytes, json_bytes


def upload(client: Minio, bucket: str, key: str, body: bytes, content_type: str) -> None:
    client.put_object(bucket, key, io.BytesIO(body), len(body), content_type=content_type)
    _log(f"Upload concluído: s3://{bucket}/{key}", "OK")


def upload_lang(client, data: list[dict], lang: str, version: int, now: datetime) -> None:
    base = f"v{version}/{lang}/{FILE_PREFIX}"
    _log(f"Gerando arquivos [{lang.upper()}]...")
    xlsx_bytes, json_bytes = build_files(data, lang, version, now)
    upload(client, REPORT_BUCKET, f"{base}.xlsx", xlsx_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    upload(client, REPORT_BUCKET, f"{base}.json", json_bytes, "application/json")
    _log(f"Snapshot {base} concluído", "OK")


def main() -> None:
    _log("=== lumm snapshot: início ===")

    now = datetime.now(UTC)
    version = int(os.getenv("LUMM_DB_VERSION", "1"))

    with app.app_context():
        _log("Coletando dados...")
        data_pt, data_en = collect_data()
        _log(f"Registros coletados: {len(data_pt)}", "OK")

    _log("Conectando ao MinIO...")
    client = _get_minio_client()
    _log(f"Versão: v{version}", "OK")

    upload_lang(client, data_pt, "pt", version, now)
    upload_lang(client, data_en, "en", version, now)

    _log("=== lumm_db snapshot: fim ===")


if __name__ == "__main__":
    main()
