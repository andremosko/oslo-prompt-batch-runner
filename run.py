#!/usr/bin/env python3
"""
OSLO Batch Prompt Runner — simplificado
Lê input.csv, executa o prompt para cada linha e gera output.csv + summary.md.
Uso: python run.py
"""

from __future__ import annotations

import csv
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from openai import OpenAI

SCRIPT_DIR = Path(__file__).resolve().parent
INPUT_CSV = SCRIPT_DIR / "input.csv"
OUTPUT_CSV = SCRIPT_DIR / "output.csv"
SUMMARY_MD = SCRIPT_DIR / "summary.md"
PROMPT_FILE = SCRIPT_DIR / "prompt.md"
CONFIG_JSON = SCRIPT_DIR / "config.json"
ENV_FILE = SCRIPT_DIR / ".env"

# Preços por 1M tokens (input, output) — aproximado
PRICING = {
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4o": (2.50, 10.00),
    "gpt-4-turbo": (10.00, 30.00),
    "gpt-3.5-turbo": (0.50, 1.50),
}


def _price_per_request(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    inp, out = PRICING.get(model, (1.0, 3.0))  # fallback genérico
    return (prompt_tokens * inp + completion_tokens * out) / 1_000_000


def _read_env_config() -> dict[str, Any]:
    load_dotenv(ENV_FILE)
    return {
        "api_key": os.getenv("OPENAI_API_KEY", "").strip(),
        "model": os.getenv("MODEL", "gpt-4o-mini").strip(),
        "temperature": float(os.getenv("TEMPERATURE", "0.2")),
        "max_tokens": int(os.getenv("MAX_TOKENS", "4096")),
    }


def _read_app_config() -> dict[str, Any]:
    if not CONFIG_JSON.is_file():
        return {}
    try:
        return json.loads(CONFIG_JSON.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _save_env(api_key: str, model: str) -> None:
    text = (
        f"OPENAI_API_KEY={api_key}\nMODEL={model}\nTEMPERATURE=0.2\nMAX_TOKENS=4096\n"
    )
    ENV_FILE.write_text(text, encoding="utf-8")
    print("Configuração salva em .env")


def _save_app_config(prompt_file: str, output_fields: list[str]) -> None:
    CONFIG_JSON.write_text(
        json.dumps(
            {"prompt_file": prompt_file, "output_fields": output_fields}, indent=2
        ),
        encoding="utf-8",
    )
    print("Configuração salva em config.json")


def _prompt(msg: str, default: str = "") -> str:
    if default:
        r = input(f"{msg} [{default}]: ").strip() or default
    else:
        r = input(f"{msg}: ").strip()
    return r


def _prompt_yes(msg: str, default: bool = False) -> bool:
    d = "s" if default else "n"
    r = input(f"{msg} (s/N): ").strip().lower() or d
    return r in ("s", "sim", "y", "yes")


def guided_setup() -> tuple[dict[str, Any], dict[str, Any]]:
    """Pergunta ao usuário e salva .env + config.json."""
    print("\n--- Configuração guiada ---\n")
    print("Chave da API OpenAI: obtenha em https://platform.openai.com/api-keys")
    api_key = _prompt("Cole sua OPENAI_API_KEY")
    if not api_key:
        print("ERRO: API Key é obrigatória.")
        sys.exit(1)
    model = _prompt("Modelo (ex: gpt-4o-mini)", "gpt-4o-mini")
    _save_env(api_key, model)

    prompt_file = _prompt("Nome do arquivo do prompt", "prompt.md")
    if not (SCRIPT_DIR / prompt_file).is_file():
        (SCRIPT_DIR / prompt_file).write_text(
            "Analise os dados da linha abaixo e responda em JSON com os campos pedidos.\n",
            encoding="utf-8",
        )
        print(
            f"Criado arquivo {prompt_file} com um prompt de exemplo. Edite-o e rode de novo."
        )
    print(
        "Quais colunas o modelo deve devolver? (ex: resumo, sentimento, pontos_principais)"
    )
    of = _prompt("Campos de saída (separados por vírgula)")
    output_fields = [x.strip() for x in of.split(",") if x.strip()]
    if not output_fields:
        output_fields = ["resposta"]
    _save_app_config(prompt_file, output_fields)
    env = _read_env_config()
    app = _read_app_config()
    return env, app


def build_messages(
    prompt_txt: str, row: dict[str, str], output_fields: list[str]
) -> list[dict[str, str]]:
    row_text = "\n".join(f"{k}: {v}" for k, v in row.items())
    instrucao = (
        "Responda SOMENTE com um JSON válido contendo exatamente as chaves: "
        + ", ".join(output_fields)
        + ". Sem texto antes ou depois."
    )
    body = f"""{prompt_txt}

[Dados da linha]
{row_text}

[Formato]
{instrucao}
"""
    return [{"role": "user", "content": body}]


def parse_json_response(raw: str, output_fields: list[str]) -> dict[str, str]:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```\s*$", "", raw)
    try:
        data = json.loads(raw)
        if not isinstance(data, dict):
            data = {}
    except json.JSONDecodeError:
        data = {}
    return {
        f: str(data.get(f, "")) if data.get(f) is not None else ""
        for f in output_fields
    }


def call_llm(
    client: OpenAI, messages: list[dict[str, str]], config: dict[str, Any]
) -> tuple[str, int, int]:
    for attempt in range(1, 4):
        try:
            r = client.chat.completions.create(
                model=config["model"],
                messages=messages,
                temperature=config["temperature"],
                max_tokens=config["max_tokens"],
            )
            if not r.choices:
                raise RuntimeError("Resposta vazia")
            content = (r.choices[0].message.content or "").strip()
            usage = r.usage
            pt = usage.prompt_tokens if usage else 0
            ct = usage.completion_tokens if usage else 0
            return content, pt, ct
        except Exception as e:
            msg = str(e).lower()
            if "429" in msg or "rate" in msg or "timeout" in msg:
                if attempt < 3:
                    time.sleep(2.0 * attempt)
                    continue
            raise
    raise RuntimeError("Falha na chamada")


def run_estimate(
    config_env: dict[str, Any],
    config_app: dict[str, Any],
    rows: list[dict[str, Any]],
    sample_size: int = 3,
) -> None:
    """Roda uma amostra e mostra estimativa de custo e tempo."""
    prompt_path = SCRIPT_DIR / config_app.get("prompt_file", "prompt.md")
    prompt_txt = prompt_path.read_text(encoding="utf-8", errors="replace").strip()
    output_fields = config_app.get("output_fields", ["resposta"])
    client = OpenAI(api_key=config_env["api_key"])
    sample = rows[:sample_size]
    total_in, total_out = 0, 0
    total_cost = 0.0
    print(f"\nExecutando amostra de {len(sample)} linha(s)...\n")
    for i, row in enumerate(sample):
        msgs = build_messages(prompt_txt, row, output_fields)
        content, pt, ct = call_llm(client, msgs, config_env)
        total_in += pt
        total_out += ct
        cost = _price_per_request(config_env["model"], pt, ct)
        total_cost += cost
        print(f"  Linha {i + 1}: {pt} in, {ct} out, ~${cost:.4f}")
    n = len(rows)
    if n == 0:
        return
    avg_in = total_in / len(sample)
    avg_out = total_out / len(sample)
    est_tokens_in = avg_in * n
    est_tokens_out = avg_out * n
    est_cost = _price_per_request(
        config_env["model"], int(est_tokens_in), int(est_tokens_out)
    )
    # tempo: ~2–5 s por linha
    est_sec = n * 3
    print(f"\n--- Estimativa para {n} linhas ---")
    print(
        f"Tokens (aprox.): {int(est_tokens_in):,} entrada, {int(est_tokens_out):,} saída"
    )
    print(f"Custo estimado: ~${est_cost:.2f}")
    print(f"Tempo estimado: ~{est_sec // 60} min")
    print()


def main() -> None:
    print("OSLO Batch Prompt Runner")
    print("------------------------")

    # 1) Já configurou?
    ja_configurou = _prompt_yes(
        "Você já fez as configurações? (editou prompt, .env, etc.)", default=False
    )
    if not ja_configurou:
        config_env, config_app = guided_setup()
        print(
            "\nConfigure o prompt no arquivo indicado e execute de novo quando quiser rodar."
        )
        return
    config_env = _read_env_config()
    if not config_env["api_key"]:
        print(
            "ERRO: OPENAI_API_KEY não encontrada no .env. Rode de novo e escolha 'não' para configurar."
        )
        sys.exit(1)
    config_app = _read_app_config()
    if not config_app:
        print(
            "ERRO: config.json não encontrado. Rode de novo e escolha 'não' para configurar."
        )
        sys.exit(1)

    if not INPUT_CSV.is_file():
        print(
            f"ERRO: Arquivo {INPUT_CSV.name} não encontrado. Crie o arquivo com as colunas de entrada."
        )
        sys.exit(1)

    prompt_path = SCRIPT_DIR / config_app.get("prompt_file", "prompt.md")
    if not prompt_path.is_file():
        print(f"ERRO: Arquivo de prompt não encontrado: {prompt_path.name}")
        sys.exit(1)
    prompt_txt = prompt_path.read_text(encoding="utf-8", errors="replace").strip()
    output_fields = config_app.get("output_fields", ["resposta"])

    with open(INPUT_CSV, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        input_columns = reader.fieldnames or []
        rows = list(reader)

    if not rows:
        print("Nenhuma linha no input.csv.")
        return

    out_columns = (
        list(input_columns)
        + list(output_fields)
        + ["tokens_entrada", "tokens_saida", "custo_estimado"]
    )
    resume_from = 0
    if OUTPUT_CSV.is_file():
        with open(OUTPUT_CSV, newline="", encoding="utf-8") as f:
            existing_lines = sum(1 for _ in f) - 1  # menos o cabeçalho
        if existing_lines > 0:
            if _prompt_yes(
                f"O arquivo {OUTPUT_CSV.name} já existe com {existing_lines} linha(s). Deseja retomar de onde parou?",
                default=True,
            ):
                resume_from = min(existing_lines, len(rows))
                print(f"Retomando: pulando as primeiras {resume_from} linha(s).")
            else:
                print("Iniciando do zero (output será sobrescrito).")

    # 2) Quer estimativa?
    if _prompt_yes(
        "Quer fazer uma estimativa de custo e tempo com uma amostra dos dados?",
        default=True,
    ):
        run_estimate(config_env, config_app, rows)

    to_process = len(rows) - resume_from
    if to_process <= 0:
        print("Nada a processar (output já está em dia).")
        return
    if not _prompt_yes(
        f"Continuar e processar as {to_process} linha(s) restante(s)?", default=True
    ):
        print("Cancelado.")
        return

    print(
        "Cada linha será salva no output assim que for processada (você pode interromper e retomar depois).\n"
    )
    client = OpenAI(api_key=config_env["api_key"])
    total_tokens_in = 0
    total_tokens_out = 0
    total_cost = 0.0
    errors = 0
    start_time = time.time()
    mode = "a" if resume_from > 0 else "w"
    write_header = resume_from == 0
    total_rows = len(rows)

    print(f"Iniciando processamento de {to_process} linha(s)...\n")
    with open(OUTPUT_CSV, mode, newline="", encoding="utf-8") as out_f:
        writer = csv.DictWriter(out_f, fieldnames=out_columns, extrasaction="ignore")
        if write_header:
            writer.writeheader()
        for idx, i in enumerate(range(resume_from, len(rows))):
            row = rows[i]
            n = i + 1
            step = idx + 1
            print(
                f"  [{step}/{to_process}] Processando linha {n}/{total_rows}...",
                end=" ",
                flush=True,
            )
            row_start = time.time()
            try:
                msgs = build_messages(prompt_txt, row, output_fields)
                content, pt, ct = call_llm(client, msgs, config_env)
                parsed = parse_json_response(content, output_fields)
                cost = _price_per_request(config_env["model"], pt, ct)
                total_tokens_in += pt
                total_tokens_out += ct
                total_cost += cost
                out_row = {
                    **row,
                    **parsed,
                    "tokens_entrada": pt,
                    "tokens_saida": ct,
                    "custo_estimado": f"{cost:.6f}",
                }
                writer.writerow(out_row)
                out_f.flush()
                row_elapsed = time.time() - row_start
                print(f"OK ({pt}+{ct} tokens, {row_elapsed:.1f}s) — salvo")
            except Exception as e:
                errors += 1
                out_row = {
                    **row,
                    **{f: "" for f in output_fields},
                    "tokens_entrada": "",
                    "tokens_saida": "",
                    "custo_estimado": "",
                }
                writer.writerow(out_row)
                out_f.flush()
                print(f"ERRO — {e}")
    elapsed = time.time() - start_time
    print(
        f"\n  → Processadas {to_process} linhas em {elapsed:.1f}s ({total_tokens_in:,} tokens entrada, {total_tokens_out:,} saída)."
    )

    # Resumo: totais do arquivo output (para refletir retomadas)
    with open(OUTPUT_CSV, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        out_rows = list(reader)
    total_in_file = sum(int(r.get("tokens_entrada") or 0) for r in out_rows)
    total_out_file = sum(int(r.get("tokens_saida") or 0) for r in out_rows)
    total_cost_file = sum(float(r.get("custo_estimado") or 0) for r in out_rows)
    errors_file = sum(
        1 for r in out_rows if not (r.get("tokens_entrada") or r.get("tokens_saida"))
    )

    summary_lines = [
        "# Resumo da execução",
        "",
        f"- **Linhas no output:** {len(out_rows)}",
        f"- **Linhas com erro no output:** {errors_file}",
        f"- **Tokens de entrada (total):** {total_in_file:,}",
        f"- **Tokens de saída (total):** {total_out_file:,}",
        f"- **Custo estimado total:** ${total_cost_file:.4f}",
        f"- **Tempo desta execução:** {elapsed:.1f}s",
        f"- **Arquivo de saída:** {OUTPUT_CSV.name}",
        "",
    ]
    SUMMARY_MD.write_text("\n".join(summary_lines), encoding="utf-8")
    print(
        f"\nConcluído. Saída: {OUTPUT_CSV.name} (cada linha foi salva ao processar) | Resumo: {SUMMARY_MD.name}"
    )


if __name__ == "__main__":
    main()
