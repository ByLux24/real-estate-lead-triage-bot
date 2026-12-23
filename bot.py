#!/usr/bin/env python3
"""Local lead triage bot for a Peruvian land/lot real-estate sales team."""
from __future__ import annotations
import argparse
import csv
import json
import os
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_INPUT = BASE_DIR / "sample_leads.csv"
OUTPUT_JSON = BASE_DIR / "output_leads.json"
OUTPUT_SUMMARY = BASE_DIR / "output_summary.md"
REQUIRED_COLUMNS = {"name", "channel", "budget_pen", "zone", "message"}

REVIEW_PATTERNS = {
    "reclamo": re.compile(r"\b(reclamo|queja|denuncia|estafa|incumplimiento|devoluci[oó]n)\b", re.I),
    "legal": re.compile(r"\b(legal|abogado|demanda|sunarp|partida registral|t[ií]tulo de propiedad|municipalidad|litigio)\b", re.I),
    "pago_contrato": re.compile(r"\b(pago|pagu[eé]|cuota|separaci[oó]n|reserva|contrato|minuta|arras|transferencia|dep[oó]sito|comprobante)\b", re.I),
}
URGENCY = re.compile(r"\b(urgente|hoy|ahora|esta semana|este mes|lo antes posible|inmediato|pronto)\b", re.I)
BUY_INTENT = re.compile(r"\b(comprar|separar|reservar|adquirir|invertir|interesad[oa]|visitar|conocer|cotizar)\b", re.I)
OBJECTIONS = {
    "precio/presupuesto": re.compile(r"\b(precio|caro|costoso|presupuesto|financiamiento|cuotas|inicial)\b", re.I),
    "ubicación/acceso": re.compile(r"\b(lejos|distancia|ubicaci[oó]n|acceso|carretera|transporte)\b", re.I),
    "confianza/documentación": re.compile(r"\b(confianza|seguridad|documentaci[oó]n|papeles|t[ií]tulo|legalidad)\b", re.I),
    "tiempo": re.compile(r"\b(m[aá]s adelante|despu[eé]s|todav[ií]a no|sin apuro|evaluando)\b", re.I),
}
INTERESTS = {
    "compra de terreno": re.compile(r"\b(comprar|adquirir|separar|reservar)\b", re.I),
    "inversión": re.compile(r"\b(invertir|inversi[oó]n|rentabilidad|revalorizar)\b", re.I),
    "visita al proyecto": re.compile(r"\b(visitar|conocer|ver el terreno|visita)\b", re.I),
    "información general": re.compile(r"\b(informaci[oó]n|detalles|ubicaci[oó]n|lotes|terrenos)\b", re.I),
}
AMBIGUOUS = re.compile(r"^\s*(hola+|buen[oa]s?( d[ií]as| tardes| noches)?|info|informaci[oó]n|precio\??|me interesa|interesad[oa]|quiero saber m[aá]s|quisiera detalles)\s*[!.?]*\s*$", re.I)
GENERIC_INFO = re.compile(r"\b(deseo|quiero|quisiera|solicito)\s+(m[aá]s\s+)?(informaci[oó]n|detalles)\b", re.I)


def clean(value: Any) -> str:
    return "" if value is None else str(value).strip()


def parse_budget(value: str) -> float | None:
    raw = clean(value).replace("S/", "").replace("s/", "").replace(",", "")
    match = re.search(r"\d+(?:\.\d{1,2})?", raw)
    if not match:
        return None
    try:
        amount = float(match.group())
        return amount if amount >= 0 else None
    except ValueError:
        return None


def matches(patterns: dict[str, re.Pattern], text: str) -> list[str]:
    return [label for label, pattern in patterns.items() if pattern.search(text)]


def classify(lead: dict[str, str], budget: float | None) -> tuple[str, str]:
    message = lead["message"]
    combined = " ".join([message, lead["zone"], lead["channel"], lead["name"]])
    for label, pattern in REVIEW_PATTERNS.items():
        if pattern.search(combined):
            return "REVISION_HUMANA", f"El mensaje contiene un tema sensible: {label}."
    if not message:
        return "FALTA_INFO", "No se recibió un mensaje para evaluar."
    if AMBIGUOUS.match(message) or len(message.split()) <= 2:
        return "REVISION_HUMANA", "Consulta demasiado breve o ambigua; requiere contexto."
    if GENERIC_INFO.search(message):
        return "FALTA_INFO", "Solicita información general, pero todavía no especifica qué busca."
    intent, urgent = bool(BUY_INTENT.search(message)), bool(URGENCY.search(message))
    has_context = bool(lead["zone"] or budget is not None)
    if intent and (urgent or (budget is not None and has_context)):
        return "CALIENTE", "Expresa intención concreta y una señal de urgencia o presupuesto."
    if intent or has_context or matches(INTERESTS, message):
        return "TIBIO", "Muestra interés, pero falta confirmar intención, plazo o presupuesto."
    return "FALTA_INFO", "No hay suficiente información para determinar el interés."


def make_reply(category: str, lead: dict[str, str]) -> str:
    name = lead["name"].split()[0] if lead["name"] else "Hola"
    zone = f" sobre los terrenos en {lead['zone']}" if lead["zone"] else " sobre nuestros terrenos"
    if category == "REVISION_HUMANA":
        return f"Hola {name}, gracias por escribirnos. Queremos revisar tu consulta con cuidado para darte información correcta. Un asesor del equipo la revisará y se pondrá en contacto contigo."
    if category == "FALTA_INFO":
        return f"Hola {name}, gracias por tu interés{zone}. ¿Podrías contarnos qué tipo de terreno buscas y en qué plazo te gustaría evaluarlo?"
    if category == "CALIENTE":
        return f"Hola {name}, ¡gracias por tu interés{zone}! Con gusto podemos orientarte. ¿Te parece si coordinamos una llamada o una visita para conocer mejor lo que necesitas?"
    return f"Hola {name}, gracias por escribirnos{zone}. Para enviarte información que se ajuste a lo que buscas, ¿qué área aproximada y presupuesto tienes en mente?"


def enrich(raw: dict[str, Any], index: int, dry_run: bool) -> dict[str, Any]:
    lead = {key: clean(raw.get(key, "")) for key in REQUIRED_COLUMNS}
    budget = parse_budget(lead["budget_pen"])
    category, reason = classify(lead, budget)
    return {
        "lead_id": index,
        "name": lead["name"] or "Sin nombre",
        "channel": lead["channel"] or "No indicado",
        "budget_pen": budget,
        "zone": lead["zone"] or "No indicada",
        "message": lead["message"],
        "classification": category,
        "classification_reason": reason,
        "extracted": {
            "interest": matches(INTERESTS, lead["message"]) or ["por confirmar"],
            "urgency": "alta" if URGENCY.search(lead["message"]) else ("no indicada" if not lead["message"] else "sin urgencia explícita"),
            "objection": matches(OBJECTIONS, lead["message"]) or ["no identificada"],
        },
        "reply_draft": make_reply(category, lead),
        "requires_human_review": category == "REVISION_HUMANA",
        "mode": "dry-run-mock-rules" if dry_run else "local-rules",
    }


def load_leads(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"No existe {path}. Coloca el CSV junto a bot.py o usa --input.")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise ValueError("Al CSV le faltan columnas obligatorias: " + ", ".join(sorted(missing)))
        return list(reader)


def write_outputs(results: list[dict[str, Any]], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / OUTPUT_JSON.name).write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    counts = Counter(item["classification"] for item in results)
    lines = [
        "# Resumen de leads",
        "",
        f"- Generado: {datetime.now(timezone.utc).astimezone().isoformat(timespec='seconds')}",
        f"- Total de leads: **{len(results)}**",
        "",
        "## Distribución",
        "",
        "| Clasificación | Cantidad |",
        "|---|---:|",
    ]
    for label in ("CALIENTE", "TIBIO", "FALTA_INFO", "REVISION_HUMANA"):
        lines.append(f"| {label} | {counts.get(label, 0)} |")
    lines.extend(["", "## Leads para seguimiento", ""])
    if not results:
        lines.append("No se encontraron leads.")
    for item in results:
        lines.extend([
            f"### {item['lead_id']}. {item['name']} — {item['classification']}",
            f"- Canal: {item['channel']}",
            f"- Zona: {item['zone']}",
            f"- Presupuesto (PEN): {item['budget_pen'] if item['budget_pen'] is not None else 'No indicado'}",
            f"- Motivo: {item['classification_reason']}",
            f"- Interés: {', '.join(item['extracted']['interest'])}",
            f"- Urgencia: {item['extracted']['urgency']}",
            f"- Objeción: {', '.join(item['extracted']['objection'])}",
            f"- Revisión humana: {'Sí' if item['requires_human_review'] else 'No'}",
            f"- Borrador: {item['reply_draft']}",
            "",
        ])
    (output_dir / OUTPUT_SUMMARY.name).write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Clasifica consultas de potenciales clientes inmobiliarios.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Ruta del CSV de entrada.")
    parser.add_argument("--output-dir", type=Path, default=BASE_DIR, help="Carpeta donde guardar los resultados.")
    parser.add_argument("--dry-run", action="store_true", help="Usa reglas locales y mock; no llama APIs ni consume créditos.")
    args = parser.parse_args()

    # La configuración se lee del entorno; esta demo no requiere credenciales ni APIs.
    company_name = os.getenv("COMPANY_NAME", "nuestro equipo")
    _ = company_name

    try:
        leads = load_leads(args.input)
        results = [enrich(lead, i, args.dry_run) for i, lead in enumerate(leads, 1)]
        write_outputs(results, args.output_dir)
    except (OSError, ValueError, csv.Error) as exc:
        print(f"Error: {exc}")
        return 1

    mode = "dry-run (mock + reglas)" if args.dry_run else "reglas locales"
    print(f"Procesados {len(results)} leads usando {mode}.")
    print(f"Archivos generados en: {args.output_dir.resolve()}")
    print("Importante: un asesor debe revisar los borradores antes de enviarlos.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
