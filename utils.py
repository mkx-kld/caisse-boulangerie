# Fichier: utils.py

from translations import get_text


def format_currency(value):
    """
    Formate un montant avec le symbole de la monnaie (symbole à droite).
    - Montant rond  : 1 250 د.ج
    - Avec centimes : 12.50 د.ج   (on n'arrondit plus 12.50 en 13)
    """
    symbol = get_text("currency_symbol")
    try:
        montant = round(float(value), 2)
    except (ValueError, TypeError):
        return f"0 {symbol}"

    if montant == int(montant):
        texte = f"{int(montant):,}"
    else:
        texte = f"{montant:,.2f}"
    return f"{texte.replace(',', ' ')} {symbol}"


def lire_nombre(texte, decimales=2):
    """
    Lit un nombre tapé par l'utilisateur : chiffres uniquement, virgule ou point,
    espaces ignorés, au plus `decimales` chiffres après la virgule.
    Refuse les négatifs, "nan", "inf", "1e9"...  Renvoie un float, ou None si invalide.
    """
    import re
    texte = (texte or "").replace(" ", "").replace(",", ".")
    motif = r"\d+" if decimales == 0 else rf"\d+(\.\d{{1,{decimales}}})?"
    return float(texte) if re.fullmatch(motif, texte) else None
