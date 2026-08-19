import json
import re
from datetime import datetime
from typing import Any

import requests
from bs4 import BeautifulSoup

from .models import ScrapeStrategy, Source


KEYWORDS = {
    "critico": ["apagón", "racionamiento", "emergencia", "blackout", "crisis"],
    "alto": ["alerta", "riesgo", "sanción", "tormenta", "inundación", "volatilidad"],
    "medio": ["seguimiento", "incremento", "variación", "actualización"],
}


class ScrapeError(RuntimeError):
    pass


def infer_risk(text: str) -> str:
    normalized = text.lower()
    for level, words in KEYWORDS.items():
        if any(word in normalized for word in words):
            return level
    return "bajo"


def compact_text(value: str, limit: int = 700) -> str:
    cleaned = re.sub(r"\s+", " ", value).strip()
    return cleaned[:limit]


def humanize_key(value: str) -> str:
    return value.replace("_", " ")


def summarize_json_value(value: Any) -> str:
    if isinstance(value, dict):
        parts = []
        for key, item in value.items():
            if isinstance(item, (dict, list)):
                item = json.dumps(item, ensure_ascii=False)
            parts.append(f"{humanize_key(str(key))}: {item}")
        return compact_text("; ".join(parts), 700)
    if isinstance(value, list):
        preview = value[:5]
        return compact_text("; ".join(str(item) for item in preview), 700)
    return compact_text(str(value), 700)


def get_json_path(data: Any, path: str) -> Any:
    current = data
    for part in path.split("."):
        if not part:
            continue
        if isinstance(current, list):
            current = current[int(part)]
        else:
            current = current[part]
    return current


def scrape_source(source: Source) -> dict[str, Any]:
    try:
        response = requests.get(
            source.url,
            timeout=15,
            headers={"User-Agent": "EnergyIntelMVP/1.0 (+public-dashboard)"},
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        raise ScrapeError(f"No se pudo consultar la fuente: {exc}") from exc

    if source.strategy == ScrapeStrategy.json:
        return scrape_json_source(source, response)
    return scrape_html_source(source, response.text)


def scrape_json_source(source: Source, response: requests.Response) -> dict[str, Any]:
    try:
        data = response.json()
        selected = get_json_path(data, source.selector)
    except Exception as exc:
        raise ScrapeError(f"No se pudo extraer JSON con la ruta '{source.selector}': {exc}") from exc

    summary = summarize_json_value(selected)

    return {
        "title": f"{source.name}: dato actualizado",
        "summary": summary,
        "value": str(selected)[:120] if not isinstance(selected, (dict, list)) else None,
        "risk_level": infer_risk(summary),
        "payload": {
            "strategy": "json",
            "selector": source.selector,
            "raw_type": type(selected).__name__,
            "scraped_at": datetime.utcnow().isoformat(),
        },
    }


def scrape_html_source(source: Source, html: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    nodes = soup.select(source.selector)
    if not nodes:
        raise ScrapeError(f"No se encontraron nodos con el selector CSS '{source.selector}'")

    texts = [compact_text(node.get_text(" ", strip=True), 280) for node in nodes[:5]]
    summary = compact_text(" | ".join(text for text in texts if text), 700)
    title = texts[0][:120] if texts and texts[0] else f"{source.name}: extracción HTML"

    return {
        "title": title,
        "summary": summary or "Extracción sin texto visible.",
        "value": None,
        "risk_level": infer_risk(summary),
        "payload": {
            "strategy": "html",
            "selector": source.selector,
            "matches": len(nodes),
            "scraped_at": datetime.utcnow().isoformat(),
        },
    }
