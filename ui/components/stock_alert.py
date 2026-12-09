# Fichier: ui/components/stock_alert.py
# Rôle: Afficher l'avertissement "stock insuffisant" (la vente est faite quand même).


from translations import get_text
from services.stock_service import texte_alerte_stock
from ui.components.messages import avertir


def avertir_stock(parent, alertes):
    """Affiche la liste des produits passés en stock négatif. Ne bloque rien."""
    if not alertes:
        return
    message = get_text("stock_warning_intro") + "\n\n" + texte_alerte_stock(alertes, get_text("stock_warning_line"))
    avertir(parent, message, get_text("stock_warning_title"))
