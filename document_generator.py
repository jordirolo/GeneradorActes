from __future__ import annotations

import os
import re
import shutil
import tempfile
import zipfile
from datetime import datetime
from html import escape
from pathlib import Path
from typing import Mapping
import xml.etree.ElementTree as ET


_TEMPLATE_RE = re.compile(r"\{\{\s*([^{}]+?)\s*\}\}")


class DocumentGenerationError(RuntimeError):
    pass


def safe_filename(value: str, fallback: str = "acta") -> str:
    value = value.strip()
    value = re.sub(r"[^\w.-]+", "_", value, flags=re.UNICODE)
    value = value.strip("._-")
    return value or fallback


def _render_word_xml(xml_path: Path, context: Mapping[str, object]) -> bool:
    namespaces = {
        "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    }
    ET.register_namespace("w", namespaces["w"])
    try:
        tree = ET.parse(xml_path)
    except ET.ParseError:
        return False

    root = tree.getroot()
    changed = False
    # Placeholders can be split over several Word runs. Work paragraph by
    # paragraph, join the visible text, render it, and redistribute it over
    # the existing text nodes so document formatting is retained as far as
    # possible.
    for paragraph in root.findall(".//w:p", namespaces):
        nodes = paragraph.findall(".//w:t", namespaces)
        if not nodes:
            continue
        pieces = [node.text or "" for node in nodes]
        joined = "".join(pieces)
        if "{{" not in joined:
            continue

        def replace(match: re.Match[str]) -> str:
            key = match.group(1).strip()
            value = context.get(key, "")
            return "" if value is None else str(value)

        rendered = _TEMPLATE_RE.sub(replace, joined)
        if rendered == joined:
            continue
        changed = True
        cursor = 0
        for index, node in enumerate(nodes):
            if index == len(nodes) - 1:
                node.text = rendered[cursor:]
            else:
                width = len(pieces[index])
                node.text = rendered[cursor:cursor + width]
                cursor += width

    if changed:
        tree.write(xml_path, encoding="utf-8", xml_declaration=True)
    return changed


def render_docx_template(template_path: str | os.PathLike[str], output_path: str | os.PathLike[str], context: Mapping[str, object]) -> Path:
    """Render {{ variable }} fields in a DOCX using only the Python stdlib."""
    template_path = Path(template_path)
    output_path = Path(output_path)
    if not template_path.exists():
        raise DocumentGenerationError(f"No existe la plantilla: {template_path.name}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    temp_dir = Path(tempfile.mkdtemp(prefix="actes_"))
    try:
        with zipfile.ZipFile(template_path, "r") as zin:
            zin.extractall(temp_dir)

        replaced_any = False
        for xml_path in temp_dir.rglob("*.xml"):
            replaced_any = _render_word_xml(xml_path, context) or replaced_any

        if not replaced_any:
            raise DocumentGenerationError(f"La plantilla {template_path.name} no contiene campos compatibles.")

        with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            for file_path in temp_dir.rglob("*"):
                if file_path.is_file():
                    zout.write(file_path, file_path.relative_to(temp_dir).as_posix())
        return output_path
    except (OSError, zipfile.BadZipFile) as exc:
        raise DocumentGenerationError(str(exc)) from exc
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def build_output_name(template_name: str, context: Mapping[str, object]) -> str:
    surname = safe_filename(str(context.get("cognom_personal", "")), "acta")
    name = safe_filename(str(context.get("nom_personal", "")), "")
    person = "_".join(part for part in (surname, name) if part)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{Path(template_name).stem}_{person}_{stamp}.docx"


def normalize_context(data: Mapping[str, object]) -> dict[str, object]:
    """Add aliases needed by the older A55 template."""
    context = {str(k): ("" if v is None else v) for k, v in data.items()}
    aliases = {
        "nacionalitat": "nacionalitat_personal",
        "lloc_naixement": "municipi_naixement",
        "comarca": "comarca_naixement",
        "pais": "pais_naixement",
        "tipus_document_identitat": "tipus_document",
        "lloc_detencio": "adreca_detencio",
    }
    for target, source in aliases.items():
        context.setdefault(target, context.get(source, ""))
    return context
