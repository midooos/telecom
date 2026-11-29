"""Profilage d'un fichier texte délimité -> section Markdown pour docs/DATA_PROFILE.md (SCRUM-17).

Usage (depuis la racine du repo, venv activé) :
    python scripts/profile_file.py data/raw/DATA_Refill_M05.txt
    python scripts/profile_file.py data/raw/DATA_Refill_M05.txt --key MSISDN >> docs/DATA_PROFILE.md
Le fichier n'est jamais modifié ; seules des statistiques sont affichées (pas de lignes brutes
au-delà de 3 lignes d'exemple : vérifie qu'elles ne contiennent pas de données personnelles).
"""
import argparse
import csv
import re
import sys
from pathlib import Path

import pandas as pd

DATE_PATTERNS = {
    "YYYY-MM-DD": r"^\d{4}-\d{2}-\d{2}$",
    "YYYY-MM-DD hh:mm:ss": r"^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(:\d{2})?",
    "DD/MM/YYYY": r"^\d{2}/\d{2}/\d{4}$",
    "DD/MM/YYYY hh:mm": r"^\d{2}/\d{2}/\d{4} \d{2}:\d{2}",
    "YYYYMMDD": r"^\d{8}$",
    "YYYYMM": r"^\d{6}$",
}


def detect_encoding(path):
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            with open(path, encoding=enc) as f:
                f.read(2_000_000)
            return enc
        except UnicodeDecodeError:
            continue
    return "latin-1"


def detect_sep(path, enc):
    with open(path, encoding=enc, errors="replace") as f:
        sample = f.read(100_000)
    try:
        return csv.Sniffer().sniff(sample, delimiters=";,|\t").delimiter
    except csv.Error:
        return ";"


def guess_date_format(s):
    vals = s.dropna().astype(str).head(2000)
    if vals.empty:
        return None
    for name, pat in DATE_PATTERNS.items():
        if vals.str.match(pat).mean() > 0.95:
            return name
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--sep", help="forcer le séparateur")
    ap.add_argument("--key", help="colonne candidate comme clé de jointure")
    a = ap.parse_args()

    p = Path(a.path)
    enc = detect_encoding(p)
    sep = a.sep or detect_sep(p, enc)
    df = pd.read_csv(p, sep=sep, dtype=str, encoding=enc, low_memory=False,
                     keep_default_na=False, na_values=["", "NULL", "null", "NaN", "nan", "NA", "\\N"])
    n, m = df.shape
    sepname = {"\t": "tabulation", ";": "point-virgule", ",": "virgule", "|": "barre verticale"}.get(sep, sep)

    print(f"## {p.name}\n")
    print(f"- **Volumétrie** : {n:,} lignes × {m} colonnes ; taille {p.stat().st_size/1e6:.1f} Mo")
    print(f"- **Format** : séparateur = {sepname}, encodage = {enc}")
    dup_full = int(df.duplicated().sum())
    print(f"- **Doublons (lignes entièrement identiques)** : {dup_full:,}")

    rows = []
    date_cols = []
    for c in df.columns:
        s = df[c]
        nn = s.dropna()
        miss = s.isna().mean() * 100
        num = pd.to_numeric(nn, errors="coerce")
        is_num = len(nn) > 0 and num.notna().mean() > 0.98
        dfmt = guess_date_format(s)
        if dfmt:
            kind = f"date ({dfmt})"
            date_cols.append((c, dfmt))
        elif is_num:
            kind = "entier" if (num.dropna() % 1 == 0).all() else "décimal"
        else:
            kind = "texte"
        if kind.startswith("date"):
            rng = f"{nn.min()} → {nn.max()}"
        elif is_num:
            rng = f"min {num.min():.12g} · médiane {num.median():.12g} · max {num.max():.12g}"
        else:
            rng = f"{nn.nunique()} valeurs distinctes"
        rows.append((c, kind, f"{miss:.1f} %", int(nn.nunique()), rng))

    print("\n| Colonne | Type déduit | Manquants | Distincts | Plage / résumé |")
    print("|---|---|---|---|---|")
    for r in rows:
        print("| " + " | ".join(str(x) for x in r) + " |")

    # Valeurs extrêmes (numériques)
    print("\n**Valeurs extrêmes à vérifier** (négatifs, ou max > 10× le 99e percentile) :")
    flagged = False
    for c, kind, *_ in rows:
        if kind in ("entier", "décimal"):
            v = pd.to_numeric(df[c], errors="coerce").dropna()
            if v.empty:
                continue
            neg = int((v < 0).sum())
            p99 = v.quantile(0.99)
            big = p99 > 0 and v.max() > 10 * p99
            if neg or big:
                flagged = True
                print(f"- `{c}` : {neg} valeur(s) négative(s) ; max = {v.max():g} vs p99 = {p99:g}")
    if not flagged:
        print("- Aucune détectée automatiquement.")

    # Clé de jointure
    print("\n**Clé de jointure (candidates)** :")
    cands = [a.key] if a.key else [c for c, k, _, d, _ in rows if d >= 0.5 * n and k != "décimal"][:3]
    for c in cands:
        if c in df.columns:
            u = df[c].nunique()
            print(f"- `{c}` : {u:,} valeurs distinctes sur {n:,} lignes "
                  f"({'unique' if u == n else 'répétée : plusieurs lignes par valeur'}), "
                  f"{df[c].isna().sum():,} manquantes")
    if not cands:
        print("- Aucune colonne ne ressort comme identifiant ; à préciser avec l'encadrante.")

    if date_cols:
        print("\n**Période couverte** :")
        for c, f in date_cols:
            s = df[c].dropna().astype(str)
            print(f"- `{c}` ({f}) : du {s.min()} au {s.max()}")

    print("\n**Aperçu (3 lignes, à anonymiser avant de partager)** :\n")
    try:
        print(df.head(3).to_markdown(index=False))
    except ImportError:  # tabulate absent
        print(df.head(3).to_string())


if __name__ == "__main__":
    sys.exit(main())