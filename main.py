from __future__ import annotations

import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Iterable

from kivy.app import App
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.properties import BooleanProperty, DictProperty, ListProperty, StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.checkbox import CheckBox
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput

from document_generator import DocumentGenerationError, build_output_name, normalize_context, render_docx_template

APP_TITLE = "Generador d'Actes Policials"

FIELDS = [
    ("Dades personals", None),
    ("Nom", "nom_personal"),
    ("Primer cognom", "cognom_personal"),
    ("Segon cognom", "segon_cognom_personal"),
    ("Nacionalitat", "nacionalitat_personal"),
    ("Nom del pare", "nom_pare"),
    ("Nom de la mare", "nom_mare"),
    ("Data de naixement (dd/mm/aaaa)", "data_naixement"),
    ("Municipi de naixement", "municipi_naixement"),
    ("Comarca / província de naixement", "comarca_naixement"),
    ("País de naixement", "pais_naixement"),
    ("Tipus de document", "tipus_document"),
    ("País del document", "pais_document_personal"),
    ("Número de document", "numero_document"),
    ("Adreça habitual", "adreca_personal"),
    ("Municipi de l'adreça", "municipi_adreca"),
    ("Comarca / província de l'adreça", "comarca_provincia_adreca"),
    ("Telèfon", "telefon_personal"),
    ("Dades de la detenció", None),
    ("Número d'atestat / diligències", "diligencies_general"),
    ("Data de detenció", "data_detencio"),
    ("Hora de detenció", "hora_detencio"),
    ("Adreça de la detenció", "adreca_detencio"),
    ("Municipi de la detenció", "municipi_detencio"),
    ("Motiu de la detenció", "motiu_detencio"),
    ("Agents que practiquen la detenció", "agents_detencio"),
    ("Partit judicial", "partit_judicial_reclamacio"),
    ("Reclamació judicial", None),
    ("Òrgan reclamant", "organ_reclamant"),
    ("Número de procediment judicial", "numero_procediment_judicial"),
    ("Motiu de la reclamació judicial", "motiu_reclamacio_judicial"),
]

MULTILINE_FIELDS = {"motiu_detencio", "motiu_reclamacio_judicial"}


class ActesRoot(BoxLayout):
    fields = DictProperty({})
    generated_files = ListProperty([])
    act_type = StringProperty("A55J · Reclamació judicial")
    include_a54 = BooleanProperty(False)

    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", spacing=dp(8), padding=dp(10), **kwargs)
        self._build_header()
        self._build_form()
        self._build_actions()
        self.fill_current_datetime()

    def _build_header(self):
        title = Label(text=f"[b]{APP_TITLE}[/b]", markup=True, size_hint_y=None, height=dp(42), font_size="20sp")
        self.add_widget(title)

        warning = Label(
            text="Ús local. No guardis dades personals més temps del necessari.",
            size_hint_y=None,
            height=dp(40),
            font_size="12sp",
        )
        self.add_widget(warning)

        selector = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        selector.add_widget(Label(text="Document:", size_hint_x=.28))
        self.type_spinner = Spinner(
            text=self.act_type,
            values=("A55J · Reclamació judicial", "A55 · Detenció"),
            size_hint_x=.72,
        )
        self.type_spinner.bind(text=lambda _instance, value: setattr(self, "act_type", value))
        selector.add_widget(self.type_spinner)
        self.add_widget(selector)

        extra = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(8))
        extra.add_widget(Label(text="Incloure també A54", halign="left"))
        cb = CheckBox(size_hint_x=None, width=dp(50))
        cb.bind(active=lambda _instance, value: setattr(self, "include_a54", value))
        extra.add_widget(cb)
        self.add_widget(extra)

    def _build_form(self):
        scroll = ScrollView(do_scroll_x=False)
        form = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None)
        form.bind(minimum_height=form.setter("height"))

        for label_text, key in FIELDS:
            if key is None:
                section = Label(
                    text=f"[b]{label_text}[/b]",
                    markup=True,
                    size_hint_y=None,
                    height=dp(42),
                    halign="left",
                    valign="middle",
                )
                section.bind(size=lambda inst, value: setattr(inst, "text_size", value))
                form.add_widget(section)
                continue

            label = Label(text=label_text, size_hint_y=None, height=dp(25), halign="left", valign="middle")
            label.bind(size=lambda inst, value: setattr(inst, "text_size", value))
            form.add_widget(label)

            multiline = key in MULTILINE_FIELDS
            field = TextInput(
                multiline=multiline,
                size_hint_y=None,
                height=dp(100 if multiline else 46),
                padding=[dp(10), dp(10)],
                write_tab=False,
            )
            self.fields[key] = field
            form.add_widget(field)

        scroll.add_widget(form)
        self.add_widget(scroll)

    def _build_actions(self):
        row1 = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(8))
        generate = Button(text="GENERAR WORD")
        generate.bind(on_release=self.generate_documents)
        row1.add_widget(generate)

        share = Button(text="COMPARTIR ÚLTIM")
        share.bind(on_release=self.share_latest)
        row1.add_widget(share)
        self.add_widget(row1)

        row2 = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        now = Button(text="DATA I HORA ACTUALS")
        now.bind(on_release=lambda *_: self.fill_current_datetime())
        row2.add_widget(now)

        clear = Button(text="ESBORRAR DADES")
        clear.bind(on_release=self.confirm_clear)
        row2.add_widget(clear)
        self.add_widget(row2)

    def collect_data(self) -> dict[str, str]:
        return {key: widget.text.strip() for key, widget in self.fields.items()}

    def fill_current_datetime(self):
        now = datetime.now()
        if "data_detencio" in self.fields:
            self.fields["data_detencio"].text = now.strftime("%d/%m/%Y")
        if "hora_detencio" in self.fields:
            self.fields["hora_detencio"].text = now.strftime("%H:%M")

    def template_names(self) -> list[str]:
        names = ["A55J.docx" if self.act_type.startswith("A55J") else "A55.docx"]
        if self.include_a54:
            names.append("A54.docx")
        return names

    def generate_documents(self, *_args):
        data = self.collect_data()
        if not data.get("cognom_personal"):
            self.show_message("Falta informació", "Introdueix almenys el primer cognom.")
            return

        app = App.get_running_app()
        context = normalize_context(data)
        generated = []
        errors = []

        for template_name in self.template_names():
            template_path = Path(app.template_dir) / template_name
            output_path = Path(app.output_dir) / build_output_name(template_name, context)
            try:
                render_docx_template(template_path, output_path, context)
                generated.append(str(output_path))
            except DocumentGenerationError as exc:
                errors.append(f"{template_name}: {exc}")

        self.generated_files = generated
        if generated and not errors:
            names = "\n".join(Path(path).name for path in generated)
            self.show_message("Documents generats", f"S'han creat correctament:\n\n{names}\n\nCarpeta:\n{app.output_dir}")
        elif generated:
            self.show_message("Generació parcial", f"Creats: {len(generated)}\n\nErrors:\n" + "\n".join(errors))
        else:
            self.show_message("No s'ha pogut generar", "\n".join(errors) or "Error desconegut")

    def share_latest(self, *_args):
        if not self.generated_files:
            self.show_message("Cap document", "Genera primer una acta.")
            return
        path = self.generated_files[-1]
        if sys.platform == "android":
            try:
                from android import mActivity
                from jnius import autoclass, cast

                Intent = autoclass("android.content.Intent")
                File = autoclass("java.io.File")
                FileProvider = autoclass("androidx.core.content.FileProvider")
                Uri = autoclass("android.net.Uri")

                context = mActivity.getApplicationContext()
                authority = context.getPackageName() + ".fileprovider"
                uri = FileProvider.getUriForFile(context, authority, File(path))
                intent = Intent(Intent.ACTION_SEND)
                intent.setType("application/vnd.openxmlformats-officedocument.wordprocessingml.document")
                intent.putExtra(Intent.EXTRA_STREAM, cast("android.os.Parcelable", uri))
                intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                mActivity.startActivity(Intent.createChooser(intent, "Compartir acta"))
                return
            except Exception as exc:
                self.show_message("No s'ha pogut compartir", f"El document està guardat a:\n{path}\n\nDetall: {exc}")
                return
        self.show_message("Document guardat", f"En Android s'obrirà el menú de compartir.\n\nRuta actual:\n{path}")

    def confirm_clear(self, *_args):
        content = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        content.add_widget(Label(text="Vols esborrar totes les dades del formulari?"))
        buttons = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        popup = Popup(title="Confirmació", content=content, size_hint=(.9, .35))
        cancel = Button(text="Cancel·lar")
        cancel.bind(on_release=popup.dismiss)
        accept = Button(text="Esborrar")
        accept.bind(on_release=lambda *_: (self.clear_form(), popup.dismiss()))
        buttons.add_widget(cancel)
        buttons.add_widget(accept)
        content.add_widget(buttons)
        popup.open()

    def clear_form(self):
        for widget in self.fields.values():
            widget.text = ""
        self.generated_files = []
        self.fill_current_datetime()

    @staticmethod
    def show_message(title: str, message: str):
        content = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        label = Label(text=message, halign="left", valign="middle")
        label.bind(size=lambda inst, value: setattr(inst, "text_size", value))
        content.add_widget(label)
        close = Button(text="Tancar", size_hint_y=None, height=dp(48))
        content.add_widget(close)
        popup = Popup(title=title, content=content, size_hint=(.92, .65))
        close.bind(on_release=popup.dismiss)
        popup.open()


class GeneradorActesApp(App):
    title = APP_TITLE

    def build(self):
        if sys.platform not in ("android", "ios"):
            Window.size = (420, 780)
        base = Path(__file__).resolve().parent
        self.template_dir = str(base / "plantilles")
        self.output_dir = str(Path(self.user_data_dir) / "actes_generades")
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)
        return ActesRoot()


if __name__ == "__main__":
    GeneradorActesApp().run()
