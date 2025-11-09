"""Tkinter GUI für den Virtual CC Manager."""

from __future__ import annotations

import logging
from pathlib import Path
from tkinter import END, Button, Label, StringVar, Tk, messagebox, simpledialog
from tkinter.scrolledtext import ScrolledText

from .cc_generation import VirtualCard, create_virtual_cc, validate_cc_data
from .encryption import EncryptionError
from .rar_loader import RarIntegrationError, ensure_rar_tool_available, load_modules_from_rar
from .storage import CardStorage

LOG_PATH = Path("data/app.log")


def configure_logging() -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(LOG_PATH, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )


class VirtualCCApp(Tk):
    """Simple Tkinter front-end to manage virtual cards."""

    def __init__(self) -> None:
        super().__init__()
        self.title("Virtual CC Manager")
        self.resizable(False, False)

        self.card_number_var = StringVar()
        self.expiry_var = StringVar()
        self.cvc_var = StringVar()
        self.identifier_var = StringVar()

        self.storage = CardStorage()
        self.loaded_modules = {}

        self._build_ui()
        self._log("Anwendung gestartet.")
        self._setup_rar_support()

    def _build_ui(self) -> None:
        Label(self, text="Kartennummer").grid(row=0, column=0, sticky="w", padx=10, pady=5)
        self.card_entry = self._create_entry(self.card_number_var, 0)

        Label(self, text="Ablaufdatum (MM/YY)").grid(row=1, column=0, sticky="w", padx=10, pady=5)
        self.expiry_entry = self._create_entry(self.expiry_var, 1)

        Label(self, text="CVC").grid(row=2, column=0, sticky="w", padx=10, pady=5)
        self.cvc_entry = self._create_entry(self.cvc_var, 2)

        Label(self, text="Kartennummer-ID").grid(row=3, column=0, sticky="w", padx=10, pady=5)
        Label(self, textvariable=self.identifier_var).grid(row=3, column=1, sticky="w")

        Button(self, text="Erstellen", command=self._handle_create).grid(row=4, column=0, padx=10, pady=5, sticky="ew")
        Button(self, text="Validieren", command=self._handle_validate).grid(row=4, column=1, padx=10, pady=5, sticky="ew")
        Button(self, text="Verschlüsseln", command=self._handle_encrypt).grid(row=5, column=0, padx=10, pady=5, sticky="ew")
        Button(self, text="Entschlüsseln", command=self._handle_decrypt).grid(row=5, column=1, padx=10, pady=5, sticky="ew")

        self.status_text = ScrolledText(self, height=10, width=60, state="disabled")
        self.status_text.grid(row=6, column=0, columnspan=2, padx=10, pady=10)

        for column in range(2):
            self.grid_columnconfigure(column, weight=1)

    def _create_entry(self, variable: StringVar, row: int):
        entry = self._new_entry(variable)
        entry.grid(row=row, column=1, sticky="ew", padx=10, pady=5)
        return entry

    def _new_entry(self, variable: StringVar):
        from tkinter import Entry

        entry = Entry(self, textvariable=variable)
        entry.configure(show="*" if variable is self.cvc_var else "")
        return entry

    def _setup_rar_support(self) -> None:
        try:
            ensure_rar_tool_available()
            rar_path = Path("resources/extra_scripts.rar")
            if rar_path.exists() and rar_path.stat().st_size > 0:
                # Optional: try to load bootstrap hooks
                self.loaded_modules = load_modules_from_rar([])
            else:
                self._log("Keine RAR-Erweiterungen gefunden.")
        except RarIntegrationError as exc:
            self._log(f"RAR-Integration deaktiviert: {exc}", error=True)

    def _log(self, message: str, *, error: bool = False) -> None:
        logger = logging.getLogger("VirtualCCApp")
        logger.log(logging.ERROR if error else logging.INFO, message)
        self.status_text.configure(state="normal")
        self.status_text.insert(END, message + "\n")
        self.status_text.configure(state="disabled")
        self.status_text.see(END)

    def _request_key(self) -> bytes | None:
        key_text = simpledialog.askstring(
            "Verschlüsselungsschlüssel",
            "Bitte 16- oder 24-zeichenlangen Schlüssel eingeben:",
            parent=self,
            show="*",
        )
        if key_text is None:
            return None
        key_bytes = key_text.encode("utf-8")
        if len(key_bytes) not in (16, 24):
            messagebox.showerror("Ungültiger Schlüssel", "Schlüssel muss 16 oder 24 Zeichen lang sein.")
            self._log("Ungültiger Schlüssel eingegeben.", error=True)
            return None
        self.after(0, lambda: None)  # ensure Tk events flush before clearing
        key_text = ""  # best effort cleanup
        return key_bytes

    def _handle_create(self) -> None:
        card = create_virtual_cc()
        self._display_card(card)
        self._log(f"Virtuelle Karte {card.identifier} erstellt.")

    def _display_card(self, card: VirtualCard) -> None:
        self.card_number_var.set(card.number)
        self.expiry_var.set(card.expiry_date)
        self.cvc_var.set(card.cvc)
        self.identifier_var.set(card.identifier)

    def _handle_validate(self) -> None:
        number = self.card_number_var.get()
        expiry = self.expiry_var.get()
        cvc = self.cvc_var.get()
        valid, errors = validate_cc_data(number, expiry, cvc, enforce_luhn=True)
        if valid:
            messagebox.showinfo("Validierung", "Kartendaten sind gültig.")
            self._log("Kartendaten validiert.")
        else:
            messagebox.showerror("Validierung fehlgeschlagen", "\n".join(errors))
            self._log("Validierung fehlgeschlagen: " + "; ".join(errors), error=True)

    def _collect_card_payload(self) -> dict[str, str]:
        return {
            "identifier": self.identifier_var.get() or "",
            "number": self.card_number_var.get(),
            "expiry_date": self.expiry_var.get(),
            "cvc": self.cvc_var.get(),
        }

    def _handle_encrypt(self) -> None:
        payload = self._collect_card_payload()
        valid, errors = validate_cc_data(payload["number"], payload["expiry_date"], payload["cvc"], enforce_luhn=True)
        if not valid:
            messagebox.showerror("Ungültige Daten", "\n".join(errors))
            self._log("Speichern abgebrochen: Daten ungültig.", error=True)
            return
        key = self._request_key()
        if key is None:
            return
        try:
            self.storage.add_record(payload, key)
        except EncryptionError as exc:
            messagebox.showerror("Fehler", str(exc))
            self._log(f"Verschlüsselung fehlgeschlagen: {exc}", error=True)
        else:
            self._log("Kartendaten verschlüsselt und gespeichert.")
            self._clear_sensitive_fields()
        finally:
            self._wipe_key(key)

    def _handle_decrypt(self) -> None:
        key = self._request_key()
        if key is None:
            return
        try:
            records = self.storage.load_records(key)
        except EncryptionError as exc:
            messagebox.showerror("Fehler", str(exc))
            self._log(f"Entschlüsselung fehlgeschlagen: {exc}", error=True)
            self._wipe_key(key)
            return
        if not records:
            messagebox.showinfo("Entschlüsselung", "Keine Datensätze gespeichert.")
            self._log("Keine Datensätze zum Anzeigen.")
        else:
            latest = records[-1]
            messagebox.showinfo(
                "Entschlüsselung",
                f"Letzter Datensatz:\nID: {latest.get('identifier','')}\nNummer: {latest.get('number','')}\nAblauf: {latest.get('expiry_date','')}",
            )
            self._log("Letzten Datensatz angezeigt.")
        for record in records:
            record.clear()
        del records
        self._wipe_key(key)

    def _clear_sensitive_fields(self) -> None:
        self.card_number_var.set("")
        self.expiry_var.set("")
        self.cvc_var.set("")

    def _wipe_key(self, key: bytes) -> None:
        mutable = bytearray(key)
        for index in range(len(mutable)):
            mutable[index] = 0

    def run(self) -> None:
        self.mainloop()


def main() -> None:
    configure_logging()
    app = VirtualCCApp()
    app.run()


if __name__ == "__main__":
    main()
