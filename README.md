# Koncepty článků – Virtuální kartářka

Tahle větev NENÍ web. Obsahuje připravené články, které se postupně publikují do větve `main`.

- `koncepty/plan.json` – pořadí a údaje pro zapojení článků (karta v magazínu, llms.txt, zpětné odkazy)
- `koncepty/NN-slug.html` – hotové stránky článků, datum je zástupný text `{{DATUM}}`
- `koncepty/vk_publish.py` – skript, který další článek zveřejní:

```
python3 koncepty/vk_publish.py CESTA_K_MAIN koncepty
```

Naplánovaná úloha „Virtuální kartářka: nový článek“ ho spouští každou neděli a publikuje, pokud od posledního článku uplynulo aspoň 12 dní.
Chceš-li článek upravit před vydáním, uprav jeho HTML soubor zde ve větvi `koncepty`.
