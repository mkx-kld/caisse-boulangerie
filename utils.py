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
