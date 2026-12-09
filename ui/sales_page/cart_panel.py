# Fichier: ui/sales_page/cart_panel.py
# Rôle: Panier (lignes avec − / +), total, argent reçu et monnaie à rendre, bouton « تأكيد البيع ».
#       Affiche aussi l'historique des ventes du jour (bouton « سجل اليوم » de la barre du haut).

import tkinter as tk
from tkinter import ttk

from services.sales_service import SalesService
from services import materiel_service
from translations import get_text
from utils import format_currency, nombre_simple, lire_nombre
from ui.components.input_popups import CalculatorPopup
import theme
from ui.components.messages import avertir, confirmer, erreur

BILLETS = (200, 500, 1000, 2000)
LARGEUR = 450


class CartPanel(tk.Frame):
    def __init__(self, parent, controller, on_cart_change):
        super().__init__(parent, bg=theme.BLANC, width=LARGEUR, highlightthickness=1, highlightbackground=theme.BORDURE)
        self.controller = controller
        self.on_cart_change = on_cart_change   # reçoit {id produit: quantité} pour les pastilles des cartes
        self.panier = []
        self.recu = None          # argent donné par le client (None = pas encore saisi)
        self.recu_exact = False   # True = « المضبوط » : suit le total
        self.mode = 'panier'

        self.grid_propagate(False)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        self._creer_widgets()
        self.montrer_panier()

    # ------------------------------------------------------------------ construction
    def _creer_widgets(self):
        entete = tk.Frame(self, bg=theme.BLANC)
        entete.grid(row=0, column=0, sticky="ew", padx=18, pady=(12, 6))
        self.titre = tk.Label(entete, font=(theme.POLICE, 19, "bold"), bg=theme.BLANC, fg=theme.FONCE)
        self.titre.pack(side="right")
        self.btn_vider = tk.Button(entete, text=get_text("empty_cart_button"), font=(theme.POLICE, 12, "bold"),
                                   bg=theme.BLANC, fg=theme.ROUGE, activeforeground=theme.ROUGE, relief="flat", bd=0,
                                   highlightthickness=1, highlightbackground=theme.ROUGE, padx=12, cursor="hand2",
                                   command=self.controller.handle_cancel_cart)
        self.btn_vider.pack(side="left")
        self.pied_historique = tk.Frame(self, bg=theme.BLANC)
        self.btn_retour = tk.Button(self.pied_historique, text=get_text("return_to_cart_button"), font=(theme.POLICE, 12, "bold"),
                                    bg=theme.BARRE, fg=theme.BLANC, relief="flat", padx=12, cursor="hand2",
                                    command=self.montrer_panier)
        self.btn_suppr_vente = tk.Button(self.pied_historique, text=get_text("delete_sale_button"), font=(theme.POLICE, 12, "bold"),
                                         bg=theme.ROUGE, fg=theme.BLANC, relief="flat", padx=12, cursor="hand2",
                                         command=self._supprimer_vente)

        self.btn_ticket = tk.Button(self.pied_historique, text=get_text("reprint_button"), font=(theme.POLICE, 12, "bold"),
                                    bg=theme.BLEU, fg=theme.BLANC, relief="flat", padx=12, cursor="hand2",
                                    command=self._reimprimer)

        # --- Lignes du panier (zone qui défile) ---
        self.zone_lignes = tk.Frame(self, bg=theme.BLANC)
        self.zone_lignes.rowconfigure(0, weight=1)
        self.zone_lignes.columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(self.zone_lignes, bg=theme.BLANC, highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        barre = ttk.Scrollbar(self.zone_lignes, orient="vertical", command=self.canvas.yview)
        barre.grid(row=0, column=1, sticky="ns")
        self.canvas.configure(yscrollcommand=barre.set)
        self.lignes = tk.Frame(self.canvas, bg=theme.BLANC)
        self.fenetre_lignes = self.canvas.create_window((0, 0), window=self.lignes, anchor="nw")
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(self.fenetre_lignes, width=e.width))
        self.lignes.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Enter>", lambda e: self.canvas.bind_all("<MouseWheel>", self._molette))
        self.canvas.bind("<Leave>", lambda e: self.canvas.unbind_all("<MouseWheel>"))

        # --- Historique du jour ---
        self.zone_historique = tk.Frame(self, bg=theme.BLANC)
        self.zone_historique.rowconfigure(0, weight=1)
        self.zone_historique.columnconfigure(0, weight=1)
        self.historique_tree = ttk.Treeview(self.zone_historique, columns=("details", "total", "heure"),
                                            show="headings")
        for col, texte, larg in (("heure", get_text("time_col"), 60), ("total", get_text("total_label"), 105),
                                 ("details", get_text("product_col"), 245)):
            self.historique_tree.heading(col, text=texte, anchor="e")
            self.historique_tree.column(col, width=larg, anchor="e")
        self.historique_tree.grid(row=0, column=0, sticky="nsew", padx=(10, 0))
        barre_h = ttk.Scrollbar(self.zone_historique, orient="vertical", command=self.historique_tree.yview)
        barre_h.grid(row=0, column=1, sticky="ns")
        self.historique_tree.configure(yscrollcommand=barre_h.set)

        # --- Bande du total ---
        self.bande_total = tk.Frame(self, bg=theme.FONCE)
        self.lbl_nb = tk.Label(self.bande_total, font=(theme.POLICE, 14), bg=theme.FONCE, fg=theme.BLANC)
        self.lbl_nb.pack(side="right", padx=18, pady=8)
        self.lbl_total = tk.Label(self.bande_total, font=(theme.POLICE, 26, "bold"), bg=theme.FONCE, fg=theme.BLANC)
        self.lbl_total.pack(side="left", padx=18, pady=4)

        # --- Paiement ---
        self.zone_paiement = tk.Frame(self, bg=theme.BLANC)
        self.zone_paiement.columnconfigure(0, weight=1)
        tk.Label(self.zone_paiement, text=get_text("received_label"), font=(theme.POLICE, 12, "bold"),
                 bg=theme.BLANC, fg=theme.TEXTE_DISCRET, anchor="e").grid(row=0, column=0, sticky="ew")

        billets = tk.Frame(self.zone_paiement, bg=theme.BLANC)
        billets.grid(row=1, column=0, sticky="ew", pady=(4, 8))
        self.boutons_billets = {}
        choix = [("exact", get_text("exact_amount"))] + [(v, format_currency(v).split(" ")[0]) for v in BILLETS] + [("autre", get_text("other_amount"))]
        for i, (cle, texte) in enumerate(choix):
            btn = tk.Button(billets, text=texte, font=(theme.POLICE, 14, "bold"), relief="flat", bd=0, cursor="hand2",
                            highlightthickness=2, pady=2, command=lambda c=cle: self._choisir_recu(c))
            btn.grid(row=i // 3, column=2 - (i % 3), sticky="ew", padx=3, pady=3)   # de droite à gauche
            self.boutons_billets[cle] = btn
        for c in range(3):
            billets.columnconfigure(c, weight=1, uniform="billet")

        self.boite_rendu = tk.Frame(self.zone_paiement, bg=theme.FOND)
        self.boite_rendu.grid(row=2, column=0, sticky="ew")
        self.lbl_rendu_titre = tk.Label(self.boite_rendu, font=(theme.POLICE, 14, "bold"), bg=theme.FOND)
        self.lbl_rendu_titre.pack(side="right", padx=14, pady=6)
        self.lbl_rendu = tk.Label(self.boite_rendu, font=(theme.POLICE, 20, "bold"), bg=theme.FOND)
        self.lbl_rendu.pack(side="left", padx=14)

        self.btn_confirmer = tk.Button(self.zone_paiement, font=(theme.POLICE, 18, "bold"), fg=theme.BLANC,
                                       relief="flat", bd=0, cursor="hand2", pady=6, command=self._confirmer)
        self.btn_confirmer.grid(row=3, column=0, sticky="ew", pady=(10, 0))

    def _molette(self, event):
        if self.lignes.winfo_height() > self.canvas.winfo_height():
            self.canvas.yview_scroll(int(-event.delta / 120), "units")

    # ------------------------------------------------------------------ panier
    def add_item_to_cart(self, item):
        """Ajoute un produit ; s'il est déjà dans le panier, on augmente sa quantité."""
        if self.mode == 'historique':
            self.montrer_panier()
        for ligne in self.panier:
            if ligne.get('id') == item.get('id') and ligne['nom'] == item['nom']:
                ligne['qte'] += item['qte']
                break
        else:
            self.panier.append(dict(item))
        self._rafraichir()

    def get_cart_items(self):
        return self.panier

    def clear_cart(self):
        self.panier.clear()
        self.recu, self.recu_exact = None, False
        self._rafraichir()

    def _changer_quantite(self, index, delta):
        ligne = self.panier[index]
        ligne['qte'] = round(ligne['qte'] + delta, 3)
        if ligne['qte'] <= 0:
            del self.panier[index]
        self._rafraichir()

    def _saisir_quantite(self, index):
        """Clic sur la quantité : on tape directement le nombre (ex. 50 baguettes)."""
        valeur = CalculatorPopup(self, initial_value="").show()
        if valeur is None:
            return
        qte = lire_nombre(str(valeur), decimales=3)
        if qte is None or qte <= 0:
            avertir(self, get_text("invalid_quantity_warning"))
            return
        self.panier[index]['qte'] = qte
        self._rafraichir()

    def total(self):
        return SalesService.calculer_total(self.panier)

    def _rafraichir(self):
        for w in self.lignes.winfo_children():
            w.destroy()
        if not self.panier:
            tk.Label(self.lignes, text=get_text("cart_empty_hint"), font=(theme.POLICE, 14),
                     bg=theme.BLANC, fg=theme.TEXTE_DISCRET).pack(pady=(24, 12))   # petite marge : visible même sur un petit écran
        for i, ligne in enumerate(self.panier):
            self._dessiner_ligne(i, ligne)

        nb = sum(l['qte'] for l in self.panier)
        self.lbl_nb.config(text=get_text("cart_total_line").format(n=nombre_simple(nb)))
        self.lbl_total.config(text=format_currency(self.total()))
        self._maj_paiement()

        quantites = {}
        for l in self.panier:
            quantites[l.get('id')] = quantites.get(l.get('id'), 0) + l['qte']
        self.on_cart_change(quantites)

    def _dessiner_ligne(self, i, ligne):
        rangee = tk.Frame(self.lignes, bg=theme.BLANC)
        rangee.pack(fill="x", padx=(14, 6))
        tk.Frame(self.lignes, bg=theme.FOND, height=1).pack(fill="x", padx=(14, 6))

        infos = tk.Frame(rangee, bg=theme.BLANC)
        infos.pack(side="right", fill="x", expand=True, pady=6)
        tk.Label(infos, text=ligne['nom'], font=(theme.POLICE, 14, "bold"), bg=theme.BLANC, fg=theme.FONCE,
                 anchor="e", justify="right", wraplength=150).pack(fill="x")
        tk.Label(infos, text=get_text("per_unit").format(price=format_currency(ligne['prix'])),
                 font=(theme.POLICE, 11), bg=theme.BLANC, fg=theme.TEXTE_DISCRET, anchor="e").pack(fill="x")

        style_btn = dict(font=(theme.POLICE, 16, "bold"), bg=theme.FOND, relief="flat", bd=0, width=3,
                         cursor="hand2", activebackground=theme.BORDURE)
        qte = tk.Frame(rangee, bg=theme.BLANC)
        qte.pack(side="right", padx=8)
        tk.Button(qte, text="+", fg=theme.VERT, command=lambda: self._changer_quantite(i, 1), **style_btn).pack(side="right")
        lbl_q = tk.Label(qte, text=nombre_simple(ligne['qte']), font=(theme.POLICE, 15, "bold"), bg=theme.BLANC,
                         fg=theme.FONCE, width=3, cursor="hand2")
        lbl_q.pack(side="right", padx=2)
        lbl_q.bind("<Button-1>", lambda e: self._saisir_quantite(i))
        tk.Button(qte, text="−", fg=theme.ROUGE, command=lambda: self._changer_quantite(i, -1), **style_btn).pack(side="right")

        tk.Label(rangee, text=format_currency(ligne['prix'] * ligne['qte']), font=(theme.POLICE, 14, "bold"),
                 bg=theme.BLANC, fg=theme.FONCE, anchor="w", width=11).pack(side="left")

    # ------------------------------------------------------------------ paiement
    def _choisir_recu(self, cle):
        if cle == "exact":
            self.recu_exact, self.recu = True, None
        elif cle == "autre":
            valeur = CalculatorPopup(self, initial_value="").show()
            montant = lire_nombre(str(valeur)) if valeur is not None else None
            if montant is None:
                return
            self.recu_exact, self.recu = False, montant
        else:
            self.recu_exact, self.recu = False, float(cle)
        self._maj_paiement()

    def _argent_recu(self):
        return self.total() if self.recu_exact else self.recu

    def _maj_paiement(self):
        total = self.total()
        recu = self._argent_recu()
        for cle, btn in self.boutons_billets.items():
            actif = (cle == "exact" and self.recu_exact) or (not self.recu_exact and self.recu is not None and
                     ((cle == "autre" and self.recu not in BILLETS) or cle == self.recu))
            btn.config(bg=theme.TURQUOISE if actif else theme.FOND, fg=theme.BLANC if actif else theme.FONCE,
                       activebackground=theme.TURQUOISE, highlightbackground=theme.TURQUOISE if actif else theme.BORDURE)

        manque = recu is not None and recu < total
        if recu is None or total == 0:
            titre, montant, couleur, fond = get_text("change_label"), "—", theme.TEXTE_DISCRET, theme.FOND
        elif manque:
            titre, montant, couleur, fond = get_text("missing_label"), format_currency(total - recu), theme.ROUGE, theme.ROUGE_PALE
        else:
            titre, montant, couleur, fond = get_text("change_label"), format_currency(recu - total), theme.TURQUOISE, theme.VERT_PALE
        self.boite_rendu.config(bg=fond)
        self.lbl_rendu_titre.config(text=titre, fg=couleur, bg=fond)
        self.lbl_rendu.config(text=montant, fg=couleur, bg=fond)

        self.peut_payer = total > 0 and not manque
        self.btn_confirmer.config(text=get_text("confirm_sale_button"),
                                  bg=theme.VERT if self.peut_payer else theme.GRIS,
                                  activebackground=theme.VERT if self.peut_payer else theme.GRIS)

    def _confirmer(self):
        if not self.peut_payer:
            return
        if self.controller.handle_confirm_sale():
            # Vente enregistrée : bouton vert « تم ✓ » un court instant, puis panier vide
            self.btn_confirmer.config(text=get_text("sale_done_button"), bg=theme.TURQUOISE, activebackground=theme.TURQUOISE)
            self.after(1200, self._maj_paiement)

    # ------------------------------------------------------------------ historique
    def montrer_historique(self):
        self.mode = 'historique'
        self.titre.config(text=get_text("sales_history_title"))
        for w in (self.zone_lignes, self.bande_total, self.zone_paiement):
            w.grid_remove()
        self.btn_vider.pack_forget()
        self.btn_retour.pack(side="right", fill="x", expand=True, ipady=4)
        # Réimprimer le ticket de la vente choisie (si une imprimante est réglée)
        if materiel_service.imprimante_configuree():
            self.btn_ticket.pack(side="left", padx=(0, 8), ipady=4)
        else:
            self.btn_ticket.pack_forget()
        # Supprimer une vente : réservé à l'admin
        if self.controller.main_controller.role == 'admin':
            self.btn_suppr_vente.pack(side="left", padx=(0, 8), ipady=4)
        else:
            self.btn_suppr_vente.pack_forget()
        self.zone_historique.grid(row=1, column=0, sticky="nsew")
        self.pied_historique.grid(row=2, column=0, sticky="ew", padx=18, pady=14)
        self._charger_historique()

    def montrer_panier(self):
        self.mode = 'panier'
        self.titre.config(text=get_text("cart_title"))
        self.zone_historique.grid_remove()
        self.pied_historique.grid_remove()
        self.btn_vider.pack(side="left")
        self.zone_lignes.grid(row=1, column=0, sticky="nsew")
        self.bande_total.grid(row=2, column=0, sticky="ew")
        self.zone_paiement.grid(row=3, column=0, sticky="ew", padx=18, pady=(10, 16))
        self._rafraichir()

    # Anciens noms, gardés pour les autres écrans
    _toggle_view_to_history = montrer_historique
    _toggle_view_to_cart = montrer_panier

    def _reimprimer(self):
        selection = self.historique_tree.selection()
        if not selection:
            avertir(self, get_text("no_item_selected"))
            return
        materiel_service.reimprimer(int(selection[0]))

    def _charger_historique(self):
        for i in self.historique_tree.get_children():
            self.historique_tree.delete(i)
        for vente in SalesService.get_daily_sales_history():
            self.historique_tree.insert("", "end", iid=vente['id'],
                                        values=(vente['details'], format_currency(vente['total']), vente['heure']))

    def _supprimer_vente(self):
        choix = self.historique_tree.selection()
        if not choix:
            avertir(self, get_text("select_sale_to_delete_warning"))
            return
        if not confirmer(self, get_text("confirm_delete_sale_message"), get_text("confirm_delete_title")):
            return
        if not SalesService.delete_sale_from_history(choix[0]):
            erreur(self, get_text("sale_record_error"))
        self._charger_historique()
