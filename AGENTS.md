# AGENTS.md

Istruzioni per gli agenti AI che lavorano in questo repository.

## Contesto del progetto

Progetto di analisi dati in Python (gestito con `uv`), con dipendenze:
`pandas`, `statsmodels`, `matplotlib`.

## Struttura

- `data/raw/` — dati originali, **mai modificati**
- `data/derived/` — dati trasformati/generati dagli script
- `src/` — codice sorgente (pacchetto `individualaiassignment`)
- `results/` — output, grafici e tabelle finali
- `plan.md` — piano di lavoro del progetto
- `mistakes.md` — errori incontrati e lezioni apprese

## Regole

- Scrivere i dati intermedi in `data/derived/`, non in `data/raw/`.
- Salvare i risultati (figure, tabelle) in `results/`.
- Aggiornare `plan.md` quando cambia la portata del lavoro.
- Registrare gli errori significativi in `mistakes.md`.
