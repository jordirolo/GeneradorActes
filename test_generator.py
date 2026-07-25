from pathlib import Path
from tempfile import TemporaryDirectory
import zipfile

from document_generator import normalize_context, render_docx_template


def main():
    context = normalize_context({
        "nom_personal": "PERSONA",
        "cognom_personal": "PROVA",
        "segon_cognom_personal": "MÒBIL",
        "data_detencio": "25/07/2026",
        "hora_detencio": "09:30",
        "organ_reclamant": "JUTJAT DE PROVA",
        "numero_procediment_judicial": "000/2026",
        "motiu_reclamacio_judicial": "PROVA SENSE DADES REALS",
    })
    with TemporaryDirectory() as tmp:
        out = Path(tmp) / "prova.docx"
        render_docx_template(Path("plantilles/A55J.docx"), out, context)
        assert out.exists() and out.stat().st_size > 1000
        with zipfile.ZipFile(out) as z:
            xml = z.read("word/document.xml").decode("utf-8")
            assert "PERSONA" in xml
            assert "{{" not in xml
    print("OK: generador DOCX verificat")


if __name__ == "__main__":
    main()
