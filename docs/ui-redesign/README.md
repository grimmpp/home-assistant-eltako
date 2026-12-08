# Eltako HA-Integration – Anforderungspaket Web UI (Stand 2026-12-06)

So übergibst du das Paket an Claude Code:

1. Entpacke das ZIP an einen beliebigen Ort, z. B. neben dein Repo.
2. Starte Claude Code im Root deines `home-assistant-eltako`-Checkouts, am besten im Plan Mode (Shift+Tab).
3. Füge den Inhalt von `HANDOVER-PROMPT.md` ein und ersetze den Pfad `<PFAD>`.

Claude Code führt dann `setup.sh` aus und arbeitet nach `AGENT-INSTRUCTIONS.md`.

| Inhalt | |
|---|---|
| `HANDOVER-PROMPT.md` | Prompt zum Einfügen |
| `AGENT-INSTRUCTIONS.md` | Vollständige Arbeitsanweisung (Phasen, 10 PRs, Tests, Definition of Done) |
| `CLAUDE.md` | Dauerhafte Regeln fürs Repo |
| `setup.sh` | Kopiert das Paket nach `docs/ui-redesign/` und die Testdaten nach `tests/fixtures/ui-redesign/` |
| `requirements/` | Spezifikation und UX-Konzept (md, pdf, docx) |
| `screenshots/` | 34 Ziel-Screens; `index.html` ist die Galerie |
| `mockups/` | Quellen des Click-Dummys (nur als Referenz) |
| `fixtures/` | Musterhaus PCT14 EG / 1.OG / 2.OG (201 Geräte, anonymisiert) und USB300 mit 4 Funkaktoren (fiktiv) |
| `reference/generators/` | Python-Helfer (PCT14-Parser, Frames, CRC) als Referenz |

Datenschutz: Alle Beispieldaten sind anonymisiert. Struktur und Mengen stammen aus einer echten Anlage; EnOcean-IDs, Base-IDs, Raum- und Dateinamen sind fiktiv. Die Originaldateien sind nicht im Paket.

Online (privat, nur für dich sichtbar, bis du teilst):
- Click-Dummy: https://claude.ai/artifact/FWNfGibXC59vCSJBpQudnj
- Spezifikation: https://claude.ai/artifact/23KRQjRCo9hvy15vYKGMUy
- UX-Konzept: https://claude.ai/artifact/HWryVNeFMoZkACrbcpJ3Rz
