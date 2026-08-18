# Fichier: translations.py
# Ajout des textes pour la gestion des crédits et dépenses

import json
import os
import sys

TEXTS = {
    "ar": {
        # --- Messages Généraux ---

        "error": "خطأ", "success": "نجاح", "warning": "تنبيه", "info": "معلومة",
        "confirm_delete_title": "تأكيد الحذف",
        "yes": "نعم", "no": "لا", "cancel": "إلغاء", "confirm": "تأكيد", "close": "إغلاق",
        "fill_all_fields_warning": "الرجاء ملء جميع الحقول.",
        "invalid_quantity_warning": "الرجاء إدخال كمية صحيحة (رقم أكبر من صفر).",
        "invalid_amount_warning": "الرجاء إدخال مبلغ صحيح.",
        "stock_not_sufficient": "المخزون الحالي لـ '{product}' غير كافٍ.",
        "partner_name_required": "اسم الشريك إلزامي.",
        "no_item_selected": "لم يتم تحديد أي عنصر.",
        "item_delete_confirm": "هل أنت متأكد من حذف هذا العنصر؟",

            # --- Panneau Admin: Produits ---
        "products_panel_title": "إدارة المنتجات",
        "product_form_title": "تفاصيل المنتج",
        "product_name": "اسم المنتج (بالفرنسية):",
        "product_name_ar": "اسم المنتج (بالعربية):",
        "selling_price": "سعر البيع:",
        "purchase_price": "سعر الشراء:",
        "product_category": "الصنف:",
        "product_type": "نوع المنتج:",
        "product_origin": "مصدر المنتج:",
        "stock_management_mode": "إدارة المخزون:",
        "product_composition_title": "تركيبة المنتج (اختياري)",
        "composed_of": "مكون من:",
        "quantity_used": "الكمية المستخدمة:",
        "no_ingredient": "(لا يوجد)",
        "no_photo": "لا توجد صورة",
        "choose_photo": "📷 اختيار صورة",
        "clear_fields_button": "إفراغ الحقول 🔄",
        "delete_selected_button": "حذف المحدد 🗑️",
        "edit_selected_button": "تعديل المحدد 📝",
        "add_product_button": "إضافة المنتج ➕",
        "product_list_title_admin": "قائمة المنتجات",
        "col_composition": "مكون من",
        "col_stock": "المخزون",
        "col_selling_price": "سعر البيع",
        "product_type_sale": "منتج للبيع",
        "product_type_consumption": "منتج للاستعمال الداخلي",
        "product_origin_local": "منتج محلي",
        "product_origin_bought": "منتج مشترى",
        "stock_mode_permanent": "إدارة دائمة",
        "stock_mode_daily": "إدارة يومية",
        "name_required_warning": "اسم المنتج إلزامي.",
        "product_added_success": "تمت إضافة المنتج بنجاح.",
        "select_product_to_edit_warning": "الرجاء تحديد منتج لتعديله.",
        "product_edited_success": "تم تعديل المنتج بنجاح.",
        "select_product_to_delete_warning": "الرجاء تحديد منتج لحذفه.",
        "product_delete_confirm": "هل أنت متأكد من حذف هذا المنتج؟\nهذه العملية نهائية.",
        "product_deleted_success": "تم حذف المنتج.",
        "invalid_ingredient_quantity_warning": "كمية المكون غير صالحة ولم يتم حفظها.",

        # --- Panneau Admin: Employés ---
        "employees_panel_title": "إدارة الموظفين",
        "employee_form_title": "إضافة / تعديل موظف",
        "employee_name": "اسم الموظف:",
        "employee_position": "المنصب:",
        "employee_salary": "الراتب:",
        "health_cert_date": "تاريخ شهادة الصحة:",
        "employee_list_title": "قائمة الموظفين",
        "col_name": "الاسم",
        "col_position": "المنصب",
        "col_salary": "الراتب",
        "col_cert_validity": "صلاحية الشهادة",
        "name_pos_salary_required": "يرجى ملء الاسم، المنصب والراتب.",
        "employee_name_exists": "يوجد موظف بهذا الاسم بالفعل.",
        "salary_must_be_number": "الراتب يجب أن يكون رقمًا.",
        "employee_added_success": "تمت إضافة الموظف بنجاح.",
        "select_employee_to_edit": "الرجاء تحديد موظف من القائمة لتعديله.",
        "other_employee_name_exists": "يوجد موظف آخر بهذا الاسم بالفعل.",
        "employee_edited_success": "تم تعديل الموظف بنجاح.",
        "select_employee_to_delete": "الرجاء تحديد موظف من القائمة لحذفه.",
        "employee_delete_confirm": "هل أنت متأكد من حذف هذا الموظف نهائيًا؟",
        "employee_deleted_success": "تم حذف الموظف.",
        "cert_date_not_set": "غير محدد",

                # --- Fenêtre de Connexion ---
        "login_title": "تسجيل الدخول",
        "username_label": "اسم المستخدم",
        "password_label": "كلمة المرور",
        "login_button": "دخـــول",
        "login_error_title": "خطأ في الدخول",
        "invalid_credentials_error": "اسم المستخدم أو كلمة المرور غير صحيحة.",
        "empty_field_title": "حقل فارغ",


        # --- Composants (Popups) ---
        "calculator_title": "آلة حاسبة",
        "calendar_title": "التقويم",
        "day_mon": "إث", "day_tue": "ثل", "day_wed": "أر", "day_thu": "خم", "day_fri": "جم", "day_sat": "سب", "day_sun": "أح",
        "month_jan": "جانفي", "month_feb": "فيفري", "month_mar": "مارس", "month_apr": "أفريل", "month_may": "ماي", "month_jun": "جوان",
        "month_jul": "جويلية", "month_aug": "أوت", "month_sep": "سبتمبر", "month_oct": "أكتوبر", "month_nov": "نوفمبر", "month_dec": "ديسمبر",

        # --- Fenêtre PartenaireDetailsWindow & Actions ---
        "partner_details_title": "تفاصيل الشريك",
        "payment_history_for": "سجل المعاملات لـ",
        "manage_prices_button": "🏷️ إدارة الأسعار",
        "register_payment_button": "💰 تسجيل دفعة",
        "credit_sale_button_client": "🥖 تسجيل بيع بالدين",
        "credit_sale_button_supplier": "📦 تسجيل عملية شراء",
        "final_balance_label": "الرصيد النهائي:",
        "partner_owes_us": "باقي على الشريك",
        "we_owe_partner": "باقي لنا",
        "balance_zero": "الرصيد صفر",

        # --- Colonnes & Types d'historique ---
        "col_date": "التاريخ", "col_amount": "المبلغ", "col_description": "الوصف", "col_type": "النوع",
        "trans_type_payment": "دفعة", "trans_type_sale": "بيع", "trans_type_purchase": "شراء",
        "payment_to_supplier": "دفعة للمورد", "payment_from_client": "دفعة من الزبون",

        # --- Fenêtre GererTarifsPartenaireWindow ---
        "manage_prices_title": "إدارة أسعار الشريك",
        "special_prices_for": "الأسعار الخاصة لـ",
        "col_special_price": "السعر الخاص", "col_default_price": "السعر الافتراضي",
        "col_product_name": "اسم المنتج", "save_prices_button": "💾 حفظ التغييرات",
        "save_prices_success": "تم حفظ الأسعار الخاصة بنجاح.", "invalid_price_warning": "السعر الذي تم إدخاله غير صالح وتم تجاهله.",
        "col_default_purchase_price": "سعر الشراء الافتراضي",

        # --- Fenêtre EnregistrerPaiementWindow ---
        "register_payment_for": "تسجيل دفعة لـ {nom}",
        "current_balance": "الرصيد الحالي", "amount_paid": "المبلغ المدفوع:",
        "confirm_payment_button": "✔️ تأكيد الدفعة", "payment_success_message": "تم تسجيل الدفعة بنجاح.",

        # --- Fenêtre VenteCreditWindow ---
        "credit_sale_for": "تسجيل بيع بالدين لـ",
        "add_product_to_delivery": "إضافة منتج للتوصيل",
        "product_label": "المنتج:", "quantity_label": "الكمية:", "special_price_label": "السعر الخاص:",
        "delivery_list": "قائمة التوصيل", "col_total": "المجموع", "col_price": "السعر", "col_quantity": "الكمية",
        "confirm_delivery_button": "✔️ تأكيد التوصيل وتسجيل الدين",
        "delivery_list_empty_warning": "قائمة التوصيل فارغة.",
        "confirm_delivery_message": "هل أنت متأكد من تسجيل توصيل بمبلغ {amount}؟\nسيتم إضافة هذا المبلغ إلى رصيد الزبون.",
        "delivery_success_message": "تم تسجيل التوصيل بنجاح.",

        # --- Panneau des Partenaires ---
        "partners_panel_title": "لائحة الشركاء",
        "add_edit_partner_title": "إضافة / تعديل شريك",
        "partner_name_label": "الاسم:",
        "partner_phone_label": "الهاتف:",
        "partner_type_label": "نوع الشريك:",
        "partner_payment_mode_label": "نمط الدفع:",
        "add_button": "➕ إضافة",
        "save_button": "💾 حفظ التعديل",
        "clear_button": "🔄 مسح الحقول",
        "partner_list_col_name": "الاسم",
        "partner_list_col_type": "النوع",
        "partner_list_col_balance": "الرصيد",
        "partner_type_supplier": "مورد",
        "partner_type_pro_client": "زبون محترف",
        "partner_type_private_client": "زبون فردي",
        "payment_mode_daily": "يومي",
        "payment_mode_monthly": "شهري",
        "select_partner_warning": "الرجاء تحديد شريك أولاً.",
        "delete_partner_confirm": "هل أنت متأكد من حذف هذا الشريك؟",
        "supplier_label": "المورد:",

        # --- Panneau de Stock ---
        "stock_operations_title": "عمليات المخزون",
        "selected_product_label": "المنتج المحدد:",
        "select_product_placeholder": "-- اختر منتجًا --",
        "quantity_label_stock": "الكمية:",
        "purchase_price_label": "سعر الشراء:",
        "add_button_stock": "✔️ إضافة",
        "product_list_title": "لائحة المنتجات",
        "product_col_stock": "المنتج",
        "current_stock_col": "المخزون الحالي",
        "stock_entry_log_title": "سجل الإدخالات للمنتج المحدد",
        "datetime_col": "التاريخ والوقت",
        "added_quantity_col": "الكمية المضافة",
        "user_col": "المستخدم",
        "select_product_error": "الرجاء تحديد منتج أولاً.",
        "enter_valid_quantity_error": "الرجاء إدخال كمية صحيحة.",
        "select_supplier_error": "الرجاء تحديد مورد لهذا المنتج المشترى.",
        "stock_update_success": "تم تحديث مخزون '{product_name}' بنجاح.",

        # --- Nouveaux textes pour les boutons et messages ---
        "reset_balance_button": "🔄 تصفير الرصيد",
        "confirm_reset_balance_message": "هل أنت متأكد من تصفير رصيد الشريك {partner_name}؟ سيتم ضبط الدين على 0.",
        "reset_balance_success": "تم تصفير الرصيد بنجاح.",
        "delete_button": "🗑️ حذف",

        # --- Clavier et UI générale ---
        "virtual_keyboard_title": "لوحة المفاتيح الافتراضية",
        "space_key": "مسافة",
        "confirm_button_long": "✔️ تأكيد",
        "actions_title": "إجراءات",

        # --- Panneau des Partenaires (Messages) ---
        "partner_name_type_required": "الاسم ونوع الشريك حقول إلزامية.",
        "partner_name_exists": "يوجد شريك بهذا الاسم بالفعل.",
        "partner_added_success": "تمت إضافة الشريك بنجاح.",
        "other_partner_name_exists": "يوجد شريك آخر بهذا الاسم بالفعل.",
        "partner_edited_success": "تم تعديل الشريك بنجاح.",
        "partner_deleted_success": "تم حذف الشريك وكل معاملاته بنجاح.",

        # --- Panneau d'Activité ---
        "activity_page_title": "سجل النشاط المالي",
        "filters_title": "أدوات الفرز",
        "filter_from_date": "من تاريخ:",
        "filter_to_date": "إلى تاريخ:",
        "filter_type": "نوع العملية:",
        "filter_all": "الكل",
        "filter_income": "المداخيل",
        "filter_expenses": "المصاريف",
        "filter_search": "بحث بالوصف:",
        "filter_button": "🔎 بحث",
        "reset_button": "🔄 تحديث",
        "activity_report_title": "تقرير النشاط",
        "partner_col": "الشريك",
        "sale_type": "بيع",
        "total_income_label": "إجمالي المداخيل",
        "total_expenses_label": "إجمالي المصاريف",
        "net_balance_label": "الرصيد الصافي",

        # --- Navigation Page Vendeur ---
        "sales_page_button": "🛒 البيع",
        "credit_page_button": "👥 إدارة الديون",
        "expenses_page_button": "💸 تسجيل المصاريف",

        # --- Page Crédits Vendeur ---
        "credit_management_title": "إدارة الديون (الكريدي)",
        "credit_clients_list": "قائمة الزبائن بالدين",
        "create_private_client_button": "➕ إضافة زبون فردي",
        "add_delivery_button": "🚚 إضافة توصيل (زبون محترف)",
        "client_history_title": "سجل معاملات الزبون: {name}",
        "no_client_selected": "الرجاء تحديد زبون لعرض التفاصيل",
        "client_total_due_label": "إجمالي المبلغ المستحق: {amount}",
        "client_total_credit_label": "رصيد دائن للزبون: {amount}",
        "client_total_zero_label": "لا يوجد رصيد مستحق",
        "process_payment_button": "💰 تحصيل دفعة",
        "add_pro_delivery_title": "تسجيل توصيل لزبون محترف",
        "select_pro_client_label": "اختر الزبون المحترف:",

        # --- Page Dépenses Vendeur ---
        "expenses_management_title": "تسجيل المصاريف اليومية",
        "tab_buy_product": "شراء منتج",
        "tab_pay_supplier": "دفع المورد",
        "tab_pay_salary": "دفع راتب",
        "tab_other_expense": "مصاريف أخرى",
        "product_purchase_title": "شراء منتجات أو مواد أولية",
        "select_product": "اختر المنتج:",
        "quantity": "الكمية:",
        "confirm_purchase_button": "✔️ تسجيل الشراء",
        "supplier_payment_title": "دفع مستحقات المورد",
        "select_supplier": "اختر المورد:",
        "amount_to_pay": "المبلغ المدفوع:",
        "salary_payment_title": "دفع رواتب الموظفين",
        "select_employee": "اختر الموظف:",
        "salary_amount": "مبلغ الراتب:",
        "manual_expense_title": "تسجيل مصروف يدوي",
        "description_label": "الوصف:",
        "amount_label": "المبلغ:",
        "confirm_expense_button": "✔️ تسجيل المصروف",

        # --- Textes pour la Page Vente ---
        "sales_interface_title": "واجهة البيع",
        "current_cart_title": "السلة الحالية",
        "daily_history_title": "سجل مبيعات اليوم",
        "product_col": "المنتج",
        "quantity_col": "الكمية",
        "price_col": "السعر",
        "total_col": "المجموع",
        "time_col": "الوقت",
        "total_label": "الإجمالي:",
        "select_product_prompt": "الرجاء اختيار منتج",
        "add_quantity_button": "✔ إضافة الكمية",
        "confirm_sale_button": "✅ تسجيل البيع",
        "cancel_cart_button": "❌ إلغاء السلة",
        "delete_product_button": "🗑️ حذف المنتج",
        "daily_log_button": "🧾 سجل اليوم",
        "return_to_cart_button": "➡️ العودة للسلة",
        "delete_sale_button": "🗑️ حذف البيع",
        "confirm_cancellation_title": "تأكيد الإلغاء",
        "confirm_cancellation_message": "هل تريد إلغاء البيع الحالي؟",
        "confirm_delete_sale_message": "هل أنت متأكد من حذف هذا البيع بشكل دائم؟",
        "select_item_to_delete_warning": "الرجاء اختيار منتج من السلة لحذفه.",
        "select_sale_to_delete_warning": "الرجاء اختيار بيع من السجل لحذفه.",
        "cart_empty_info": "السلة فارغة.",
        "no_user_connected_error": "لا يوجد مستخدم متصل حاليًا. لا يمكن تسجيل البيع.",
        "sale_success_message": "✅ تم تسجيل البيع بنجاح!",
        "change_calculator_title": "حساب الباقي",
        "amount_received_label": "المبلغ المستلم:",
        "change_due_label": "الباقي المستحق: {amount}",
        "amount_missing_label": "ناقص: {amount}",
        "change_due_caption": "الباقي المستحق",
        "amount_missing_caption": "ناقص",
        "validate_encash_button": "✔️ تأكيد / تحصيل",
        "received_label_short": "المستلم",
        "change_label_short": "الباقي",
        "user_label": "👤  المستخدم: {username}",
        "user_not_defined": "لم يتم تحديد المستخدم",
        "close_cash_register_button": "🔒  غلق الصندوق",
        "select_product_warning": "الرجاء اختيار منتج أولاً.",
        "return_to_cart_warning": "الرجاء العودة إلى السلة أولاً.",

        # --- Clôture de Caisse & Rapports ---
        "unsold_loss_description": "خسارة غير مباعة: {qte}x {nom}",
        "unsold_loss_success": "تم تسجيل الخسائر وإعادة ضبط المخزون اليومي بنجاح.",
        "unsold_loss_error": "حدث خطأ أثناء تسجيل الخسائر. لم يتم تعديل أي بيانات.",
        "operation_failed_error": "حدث خطأ أثناء العملية. لم يتم حفظ أي تعديل.",
        "no_user_for_closure_error": "لا يمكن بدء الإغلاق لأنه لم يتم تحديد أي مستخدم.",
        "service_end_report_title": "تقرير نهاية الخدمة",
        "final_daily_report_title": "التقرير النهائي لليوم",
        "sale_record_error": "حدث خطأ أثناء تسجيل البيع.",

        "select_partner_prompt": "الرجاء تحديد شريك لعرض التفاصيل",
        "partner_details_and_history_title": "تفاصيل وسجل المعاملات للشريك",
        # "DA" (lettres latines) volontairement identique en arabe et en
        # français : collé à un nombre, "د.ج" inversait l'ordre des chiffres
        # à l'affichage (le rendu BiDi traite le symbole arabe et les
        # chiffres comme un seul bloc RTL). "DA" reste neutre et ne perturbe
        # pas la direction du nombre.
        "currency_symbol": "DA",
        "products_page_button": "📦 المنتجات",
        "stock_page_button": "📈 المخزون",
        "partners_page_button": "🤝 الشركاء",
        "employees_page_button": "👷 الموظفين",
        "activity_page_button": "📊 النشاط اليومي",

        # --- NOUVEAU: Textes pour les Dialogues de Clôture ---
        "closure_type_title": "اختيار نوع الإغلاق",
        "closure_type_prompt": "ما هو نوع الإغلاق الذي تريد القيام به؟",
        "end_of_service_button": "إنهاء الخدمة (تغيير المستخدم)",
        "end_of_day_button": "الإغلاق النهائي لليوم (تقرير المدير)",

        "unsold_products_title": "تسجيل المنتجات غير المباعة",
        "unsold_products_prompt": "الرجاء إدخال الكمية المتبقية لكل منتج",
        "no_daily_products": "لا توجد منتجات ذات إدارة يومية.",
        "confirm_and_record_losses": "✔️ تأكيد وتسجيل الخسائر",

        "final_report_closing_time": "⏰ وقت الإغلاق",
        "final_report_initial_cash": "💰 صندوق النقد الأولي",
        "final_report_total_sales": "📈 إجمالي المبيعات",
        "final_report_total_expenses": "📉 إجمالي المصاريف",
        "final_report_final_balance": "💵 الرصيد النظري في الصندوق",
        "final_report_seller_name": "👤 اسم البائع",
        "final_report_date": "📅 التاريخ",

        "close_button_generic": "إغلاق",

        # --- NOUVEAU : Titres et textes pour les fenêtres de dialogue ---
        "edit_client_title": "تعديل معلومات الزبون",
        "add_credit_sale_title": "إضافة بيع بالدين لـ {name}",
        "add_product_button_popup": "➕ إضافة للمشتريات",
        "validate_and_add_credit": "✔️ تأكيد وإضافة للدين",
        "cart_empty_warning": "قائمة المشتريات فارغة. الرجاء إضافة منتج واحد على الأقل.",
        "product_label_popup": "المنتج:",
        "quantity_label_popup": "الكمية:",
        "price_label_popup": "السعر:",
        "cart_title_popup": "قائمة المشتريات",
        "col_product_popup": "المنتج",
        "col_quantity_popup": "الكمية",
        "col_price_popup": "السعر",
        "col_total_popup": "المجموع",

        # --- NOUVEAU : Textes pour le panneau de l'historique journalier ---
        "daily_debts_title": "سجل الديون لليوم",
        "col_client_daily": "الزبون",
        "col_details_daily": "التفاصيل",
        "col_amount_daily": "المبلغ",

        # --- NOUVEAU : Chaînes précédemment codées en dur (extraites pour la traduction) ---
        "app_title": "برنامج الخباز",
        "notif_cert_expired_title": "شهادة الصحة منتهية الصلاحية",
        "notif_cert_expired_details": "منذ {days} يوم",
        "notif_cert_expiring_title": "شهادة الصحة تنتهي قريبا",
        "notif_cert_expiring_details": "في غضون {days} يوم",
        "admin_sales_page_button": "🛒 واجهة البيع",
        "photo_error": "خطأ في الصورة",
        "list_separator": "، ",

        "stock_transform_title": "تحويل المخزون",
        "stock_transform_header": "تحويل منتج إلى آخر",
        "source_product_label": "من المنتج (المصدر):",
        "quantity_to_transform_label": "الكمية المراد تحويلها:",
        "dest_product_label": "إلى المنتج (الوجهة):",
        "confirm_transfer_button": "✔️ تأكيد التحويل",
        "empty_fields_title": "حقول فارغة",
        "cannot_transfer_to_self_error": "لا يمكن تحويل المنتج إلى نفسه.",
        "insufficient_stock_title": "مخزون غير كاف",
        "insufficient_stock_for_transfer_error": "المخزون الحالي لـ '{product}' غير كافٍ للتحويل.",
        "confirm_transfer_title": "تأكيد التحويل",
        "confirm_transfer_message": "هل أنت متأكد من تحويل {qte} من '{source}' إلى '{dest}'؟",
        "transfer_error": "حدث خطأ أثناء التحويل. لم يتم تعديل أي مخزون.",
        "transfer_success": "تم التحويل بنجاح.",

        "employee_details_title": "تفاصيل الموظف",
        "personal_info_label": " معلومات شخصية ",
        "employee_name_field": "الاسم: {value}",
        "employee_position_field": "المنصب: {value}",
        "employee_salary_field": "الراتب: {value}",
        "employee_cert_field": "صلاحية الشهادة: {value}",
        "payment_history_label": " سجل المدفوعات ",
        "col_comment": "ملاحظة",

        "categories_management_title": "إدارة الأصناف",
        "category_name_label": "اسم الصنف (بالفرنسية):",
        "category_name_ar_label": "اسم الصنف (بالعربية):",
        "edit_button_short": "📝 تعديل",
        "category_name_empty_error": "اسم الصنف لا يمكن أن يكون فارغًا.",
        "category_already_exists_error": "هذا الصنف موجود بالفعل.",
        "select_category_to_edit_warning": "الرجاء اختيار صنف لتعديله.",
        "category_name_used_error": "هذا الاسم مستخدم بالفعل لصنف آخر.",
        "select_category_to_delete_warning": "الرجاء اختيار صنف لحذفه.",
        "delete_category_confirm": "هل أنت متأكد من حذف الصنف '{name}'؟\nسيؤدي هذا إلى إزالة الصنف من جميع المنتجات المرتبطة به.",

        "purchase_registration_for": "تسجيل شراء من {name}",
        "add_product_to_purchase": "إضافة منتج للشراء",
        "price_label_short": "السعر:",
        "purchase_list": "قائمة المشتريات",
        "confirm_purchase_and_debt": "✔️ تأكيد الشراء وتسجيل الدين",
        "list_empty_warning": "القائمة فارغة.",
        "confirm_purchase_message": "هل أنت متأكد من تسجيل شراء بمبلغ {amount}؟\nسيتم إضافة هذا المبلغ إلى دين المورد.",
        "confirm_purchase_title": "تأكيد الشراء",
        "purchase_record_error": "حدث خطأ أثناء تسجيل الشراء. لم يتم حفظ أي تعديل.",
        "purchase_record_success": "تم تسجيل عملية الشراء بنجاح.",

        "notifications_title": "🔔 تذكيرات هامة",
        "notifications_header": "🔔 تذكيرات هامة !",
        "employee_field": "الموظف: {name}",
        "acknowledge_button": "حسنا، مفهوم",

        # --- NOUVEAU : Sélecteur de langue ---
        "language_switch_button": "FR",
        "no_products_configured": "لا توجد منتجات معدة للبيع في هذا الصنف.",
    },
    "fr": {
        # --- Messages Généraux ---
        "error": "Erreur", "success": "Succès", "warning": "Attention", "info": "Information",
        "confirm_delete_title": "Confirmer la suppression",
        "yes": "Oui", "no": "Non", "cancel": "Annuler", "confirm": "Confirmer", "close": "Fermer",
        "fill_all_fields_warning": "Veuillez remplir tous les champs.",
        "invalid_quantity_warning": "Veuillez saisir une quantité valide (un nombre supérieur à zéro).",
        "invalid_amount_warning": "Veuillez saisir un montant valide.",
        "stock_not_sufficient": "Le stock actuel de '{product}' est insuffisant.",
        "partner_name_required": "Le nom du partenaire est obligatoire.",
        "no_item_selected": "Aucun élément sélectionné.",
        "item_delete_confirm": "Êtes-vous sûr de vouloir supprimer cet élément ?",

        # --- Panneau Admin: Produits ---
        "products_panel_title": "Gestion des produits",
        "product_form_title": "Détails du produit",
        "product_name": "Nom du produit (français) :",
        "product_name_ar": "Nom du produit (arabe) :",
        "selling_price": "Prix de vente :",
        "purchase_price": "Prix d'achat :",
        "product_category": "Catégorie :",
        "product_type": "Type de produit :",
        "product_origin": "Origine du produit :",
        "stock_management_mode": "Gestion du stock :",
        "product_composition_title": "Composition du produit (optionnel)",
        "composed_of": "Composé de :",
        "quantity_used": "Quantité utilisée :",
        "no_ingredient": "(Aucun)",
        "no_photo": "Aucune photo",
        "choose_photo": "📷 Choisir une photo",
        "clear_fields_button": "Vider les champs 🔄",
        "delete_selected_button": "Supprimer la sélection 🗑️",
        "edit_selected_button": "Modifier la sélection 📝",
        "add_product_button": "Ajouter le produit ➕",
        "product_list_title_admin": "Liste des produits",
        "col_composition": "Composé de",
        "col_stock": "Stock",
        "col_selling_price": "Prix de vente",
        "product_type_sale": "Produit à la vente",
        "product_type_consumption": "Produit à usage interne",
        "product_origin_local": "Produit local (fait maison)",
        "product_origin_bought": "Produit acheté",
        "stock_mode_permanent": "Gestion permanente",
        "stock_mode_daily": "Gestion journalière",
        "name_required_warning": "Le nom du produit est obligatoire.",
        "product_added_success": "Produit ajouté avec succès.",
        "select_product_to_edit_warning": "Veuillez sélectionner un produit à modifier.",
        "product_edited_success": "Produit modifié avec succès.",
        "select_product_to_delete_warning": "Veuillez sélectionner un produit à supprimer.",
        "product_delete_confirm": "Êtes-vous sûr de vouloir supprimer ce produit ?\nCette action est définitive.",
        "product_deleted_success": "Produit supprimé.",
        "invalid_ingredient_quantity_warning": "Quantité de l'ingrédient invalide, non enregistrée.",

        # --- Panneau Admin: Employés ---
        "employees_panel_title": "Gestion des employés",
        "employee_form_title": "Ajouter / modifier un employé",
        "employee_name": "Nom de l'employé :",
        "employee_position": "Poste :",
        "employee_salary": "Salaire :",
        "health_cert_date": "Date du certificat médical :",
        "employee_list_title": "Liste des employés",
        "col_name": "Nom",
        "col_position": "Poste",
        "col_salary": "Salaire",
        "col_cert_validity": "Validité du certificat",
        "name_pos_salary_required": "Veuillez remplir le nom, le poste et le salaire.",
        "employee_name_exists": "Un employé portant ce nom existe déjà.",
        "salary_must_be_number": "Le salaire doit être un nombre.",
        "employee_added_success": "Employé ajouté avec succès.",
        "select_employee_to_edit": "Veuillez sélectionner un employé dans la liste à modifier.",
        "other_employee_name_exists": "Un autre employé porte déjà ce nom.",
        "employee_edited_success": "Employé modifié avec succès.",
        "select_employee_to_delete": "Veuillez sélectionner un employé dans la liste à supprimer.",
        "employee_delete_confirm": "Êtes-vous sûr de vouloir supprimer définitivement cet employé ?",
        "employee_deleted_success": "Employé supprimé.",
        "cert_date_not_set": "Non définie",

        # --- Fenêtre de Connexion ---
        "login_title": "Connexion",
        "username_label": "Nom d'utilisateur",
        "password_label": "Mot de passe",
        "login_button": "Connexion",
        "login_error_title": "Erreur de connexion",
        "invalid_credentials_error": "Nom d'utilisateur ou mot de passe incorrect.",
        "empty_field_title": "Champ vide",

        # --- Composants (Popups) ---
        "calculator_title": "Calculatrice",
        "calendar_title": "Calendrier",
        "day_mon": "Lu", "day_tue": "Ma", "day_wed": "Me", "day_thu": "Je", "day_fri": "Ve", "day_sat": "Sa", "day_sun": "Di",
        "month_jan": "Janvier", "month_feb": "Février", "month_mar": "Mars", "month_apr": "Avril", "month_may": "Mai", "month_jun": "Juin",
        "month_jul": "Juillet", "month_aug": "Août", "month_sep": "Septembre", "month_oct": "Octobre", "month_nov": "Novembre", "month_dec": "Décembre",

        # --- Fenêtre PartenaireDetailsWindow & Actions ---
        "partner_details_title": "Détails du partenaire",
        "payment_history_for": "Historique des transactions de",
        "manage_prices_button": "🏷️ Gérer les prix",
        "register_payment_button": "💰 Enregistrer un paiement",
        "credit_sale_button_client": "🥖 Enregistrer une vente à crédit",
        "credit_sale_button_supplier": "📦 Enregistrer un achat",
        "final_balance_label": "Solde final :",
        "partner_owes_us": "Le partenaire nous doit",
        "we_owe_partner": "Nous devons au partenaire",
        "balance_zero": "Solde nul",

        # --- Colonnes & Types d'historique ---
        "col_date": "Date", "col_amount": "Montant", "col_description": "Description", "col_type": "Type",
        "trans_type_payment": "Paiement", "trans_type_sale": "Vente", "trans_type_purchase": "Achat",
        "payment_to_supplier": "Paiement au fournisseur", "payment_from_client": "Paiement du client",

        # --- Fenêtre GererTarifsPartenaireWindow ---
        "manage_prices_title": "Gestion des prix du partenaire",
        "special_prices_for": "Prix spéciaux pour",
        "col_special_price": "Prix spécial", "col_default_price": "Prix par défaut",
        "col_product_name": "Nom du produit", "save_prices_button": "💾 Enregistrer les modifications",
        "save_prices_success": "Prix spéciaux enregistrés avec succès.", "invalid_price_warning": "Le prix saisi est invalide et a été ignoré.",
        "col_default_purchase_price": "Prix d'achat par défaut",

        # --- Fenêtre EnregistrerPaiementWindow ---
        "register_payment_for": "Enregistrer un paiement pour {nom}",
        "current_balance": "Solde actuel", "amount_paid": "Montant payé :",
        "confirm_payment_button": "✔️ Confirmer le paiement", "payment_success_message": "Paiement enregistré avec succès.",

        # --- Fenêtre VenteCreditWindow ---
        "credit_sale_for": "Enregistrer une vente à crédit pour",
        "add_product_to_delivery": "Ajouter un produit à la livraison",
        "product_label": "Produit :", "quantity_label": "Quantité :", "special_price_label": "Prix spécial :",
        "delivery_list": "Liste de livraison", "col_total": "Total", "col_price": "Prix", "col_quantity": "Quantité",
        "confirm_delivery_button": "✔️ Confirmer la livraison et enregistrer la dette",
        "delivery_list_empty_warning": "La liste de livraison est vide.",
        "confirm_delivery_message": "Êtes-vous sûr d'enregistrer une livraison d'un montant de {amount} ?\nCe montant sera ajouté au solde du client.",
        "delivery_success_message": "Livraison enregistrée avec succès.",

        # --- Panneau des Partenaires ---
        "partners_panel_title": "Liste des partenaires",
        "add_edit_partner_title": "Ajouter / modifier un partenaire",
        "partner_name_label": "Nom :",
        "partner_phone_label": "Téléphone :",
        "partner_type_label": "Type de partenaire :",
        "partner_payment_mode_label": "Mode de paiement :",
        "add_button": "➕ Ajouter",
        "save_button": "💾 Enregistrer la modification",
        "clear_button": "🔄 Effacer les champs",
        "partner_list_col_name": "Nom",
        "partner_list_col_type": "Type",
        "partner_list_col_balance": "Solde",
        "partner_type_supplier": "Fournisseur",
        "partner_type_pro_client": "Client professionnel",
        "partner_type_private_client": "Client particulier",
        "payment_mode_daily": "Journalier",
        "payment_mode_monthly": "Mensuel",
        "select_partner_warning": "Veuillez sélectionner un partenaire d'abord.",
        "delete_partner_confirm": "Êtes-vous sûr de vouloir supprimer ce partenaire ?",
        "supplier_label": "Fournisseur :",

        # --- Panneau de Stock ---
        "stock_operations_title": "Opérations de stock",
        "selected_product_label": "Produit sélectionné :",
        "select_product_placeholder": "-- Choisir un produit --",
        "quantity_label_stock": "Quantité :",
        "purchase_price_label": "Prix d'achat :",
        "add_button_stock": "✔️ Ajouter",
        "product_list_title": "Liste des produits",
        "product_col_stock": "Produit",
        "current_stock_col": "Stock actuel",
        "stock_entry_log_title": "Historique des entrées du produit sélectionné",
        "datetime_col": "Date et heure",
        "added_quantity_col": "Quantité ajoutée",
        "user_col": "Utilisateur",
        "select_product_error": "Veuillez sélectionner un produit d'abord.",
        "enter_valid_quantity_error": "Veuillez saisir une quantité valide.",
        "select_supplier_error": "Veuillez sélectionner un fournisseur pour ce produit acheté.",
        "stock_update_success": "Stock de '{product_name}' mis à jour avec succès.",

        # --- Nouveaux textes pour les boutons et messages ---
        "reset_balance_button": "🔄 Réinitialiser le solde",
        "confirm_reset_balance_message": "Êtes-vous sûr de vouloir réinitialiser le solde de {partner_name} ? La dette sera remise à 0.",
        "reset_balance_success": "Solde réinitialisé avec succès.",
        "delete_button": "🗑️ Supprimer",

        # --- Clavier et UI générale ---
        "virtual_keyboard_title": "Clavier virtuel",
        "space_key": "Espace",
        "confirm_button_long": "✔️ Confirmer",
        "actions_title": "Actions",

        # --- Panneau des Partenaires (Messages) ---
        "partner_name_type_required": "Le nom et le type de partenaire sont obligatoires.",
        "partner_name_exists": "Un partenaire portant ce nom existe déjà.",
        "partner_added_success": "Partenaire ajouté avec succès.",
        "other_partner_name_exists": "Un autre partenaire porte déjà ce nom.",
        "partner_edited_success": "Partenaire modifié avec succès.",
        "partner_deleted_success": "Partenaire et toutes ses transactions supprimés avec succès.",

        # --- Panneau d'Activité ---
        "activity_page_title": "Journal d'activité financière",
        "filters_title": "Outils de filtrage",
        "filter_from_date": "Du :",
        "filter_to_date": "Au :",
        "filter_type": "Type d'opération :",
        "filter_all": "Tout",
        "filter_income": "Recettes",
        "filter_expenses": "Dépenses",
        "filter_search": "Recherche par description :",
        "filter_button": "🔎 Rechercher",
        "reset_button": "🔄 Actualiser",
        "activity_report_title": "Rapport d'activité",
        "partner_col": "Partenaire",
        "sale_type": "Vente",
        "total_income_label": "Total des recettes",
        "total_expenses_label": "Total des dépenses",
        "net_balance_label": "Solde net",

        # --- Navigation Page Vendeur ---
        "sales_page_button": "🛒 Vente",
        "credit_page_button": "👥 Gestion des crédits",
        "expenses_page_button": "💸 Enregistrer une dépense",

        # --- Page Crédits Vendeur ---
        "credit_management_title": "Gestion des crédits",
        "credit_clients_list": "Liste des clients à crédit",
        "create_private_client_button": "➕ Ajouter un client particulier",
        "add_delivery_button": "🚚 Ajouter une livraison (client pro)",
        "client_history_title": "Historique des transactions du client : {name}",
        "no_client_selected": "Veuillez sélectionner un client pour voir les détails",
        "client_total_due_label": "Total dû : {amount}",
        "client_total_credit_label": "Avoir du client : {amount}",
        "client_total_zero_label": "Aucun solde en cours",
        "process_payment_button": "💰 Encaisser un paiement",
        "add_pro_delivery_title": "Enregistrer une livraison pour un client pro",
        "select_pro_client_label": "Choisir le client professionnel :",

        # --- Page Dépenses Vendeur ---
        "expenses_management_title": "Enregistrement des dépenses journalières",
        "tab_buy_product": "Achat de produit",
        "tab_pay_supplier": "Paiement fournisseur",
        "tab_pay_salary": "Paiement de salaire",
        "tab_other_expense": "Autres dépenses",
        "product_purchase_title": "Achat de produits ou matières premières",
        "select_product": "Choisir le produit :",
        "quantity": "Quantité :",
        "confirm_purchase_button": "✔️ Enregistrer l'achat",
        "supplier_payment_title": "Paiement des dus au fournisseur",
        "select_supplier": "Choisir le fournisseur :",
        "amount_to_pay": "Montant payé :",
        "salary_payment_title": "Paiement des salaires",
        "select_employee": "Choisir l'employé :",
        "salary_amount": "Montant du salaire :",
        "manual_expense_title": "Enregistrer une dépense manuelle",
        "description_label": "Description :",
        "amount_label": "Montant :",
        "confirm_expense_button": "✔️ Enregistrer la dépense",

        # --- Textes pour la Page Vente ---
        "sales_interface_title": "Interface de vente",
        "current_cart_title": "Panier actuel",
        "daily_history_title": "Historique des ventes du jour",
        "product_col": "Produit",
        "quantity_col": "Quantité",
        "price_col": "Prix",
        "total_col": "Total",
        "time_col": "Heure",
        "total_label": "Total :",
        "select_product_prompt": "Veuillez choisir un produit",
        "add_quantity_button": "✔ Ajouter la quantité",
        "confirm_sale_button": "✅ Enregistrer la vente",
        "cancel_cart_button": "❌ Annuler le panier",
        "delete_product_button": "🗑️ Supprimer le produit",
        "daily_log_button": "🧾 Historique du jour",
        "return_to_cart_button": "➡️ Retour au panier",
        "delete_sale_button": "🗑️ Supprimer la vente",
        "confirm_cancellation_title": "Confirmer l'annulation",
        "confirm_cancellation_message": "Voulez-vous annuler la vente en cours ?",
        "confirm_delete_sale_message": "Êtes-vous sûr de vouloir supprimer définitivement cette vente ?",
        "select_item_to_delete_warning": "Veuillez choisir un produit du panier à supprimer.",
        "select_sale_to_delete_warning": "Veuillez choisir une vente de l'historique à supprimer.",
        "cart_empty_info": "Le panier est vide.",
        "no_user_connected_error": "Aucun utilisateur connecté actuellement. Impossible d'enregistrer la vente.",
        "sale_success_message": "✅ Vente enregistrée avec succès !",
        "change_calculator_title": "Calcul de la monnaie",
        "amount_received_label": "Montant reçu :",
        "change_due_label": "À rendre : {amount}",
        "amount_missing_label": "Manque : {amount}",
        "change_due_caption": "À rendre",
        "amount_missing_caption": "Manque",
        "validate_encash_button": "✔️ Valider / Encaisser",
        "received_label_short": "Reçu",
        "change_label_short": "Rendu",
        "user_label": "👤  Utilisateur : {username}",
        "user_not_defined": "Utilisateur non défini",
        "close_cash_register_button": "🔒  Fermer la caisse",
        "select_product_warning": "Veuillez d'abord choisir un produit.",
        "return_to_cart_warning": "Veuillez d'abord revenir au panier.",

        # --- Clôture de Caisse & Rapports ---
        "unsold_loss_description": "Perte invendus : {qte}x {nom}",
        "unsold_loss_success": "Pertes enregistrées et stock journalier réinitialisé avec succès.",
        "unsold_loss_error": "Une erreur est survenue lors de l'enregistrement des pertes. Aucune donnée n'a été modifiée.",
        "operation_failed_error": "Une erreur est survenue durant l'opération. Aucune modification n'a été enregistrée.",
        "no_user_for_closure_error": "Impossible de démarrer la clôture : aucun utilisateur défini.",
        "service_end_report_title": "Rapport de fin de service",
        "final_daily_report_title": "Rapport final du jour",
        "sale_record_error": "Une erreur est survenue lors de l'enregistrement de la vente.",

        "select_partner_prompt": "Veuillez sélectionner un partenaire pour voir les détails",
        "partner_details_and_history_title": "Détails et historique des transactions du partenaire",
        "currency_symbol": "DA",
        "products_page_button": "📦 Produits",
        "stock_page_button": "📈 Stock",
        "partners_page_button": "🤝 Partenaires",
        "employees_page_button": "👷 Employés",
        "activity_page_button": "📊 Activité du jour",

        # --- NOUVEAU: Textes pour les Dialogues de Clôture ---
        "closure_type_title": "Choix du type de clôture",
        "closure_type_prompt": "Quel type de clôture souhaitez-vous effectuer ?",
        "end_of_service_button": "Fin de service (changer d'utilisateur)",
        "end_of_day_button": "Clôture finale du jour (rapport gérant)",

        "unsold_products_title": "Enregistrement des produits invendus",
        "unsold_products_prompt": "Veuillez saisir la quantité restante pour chaque produit",
        "no_daily_products": "Aucun produit à gestion journalière.",
        "confirm_and_record_losses": "✔️ Confirmer et enregistrer les pertes",

        "final_report_closing_time": "⏰ Heure de clôture",
        "final_report_initial_cash": "💰 Fonds de caisse initial",
        "final_report_total_sales": "📈 Total des ventes",
        "final_report_total_expenses": "📉 Total des dépenses",
        "final_report_final_balance": "💵 Solde théorique en caisse",
        "final_report_seller_name": "👤 Nom du vendeur",
        "final_report_date": "📅 Date",

        "close_button_generic": "Fermer",

        # --- NOUVEAU : Titres et textes pour les fenêtres de dialogue ---
        "edit_client_title": "Modifier les informations du client",
        "add_credit_sale_title": "Ajouter une vente à crédit pour {name}",
        "add_product_button_popup": "➕ Ajouter aux achats",
        "validate_and_add_credit": "✔️ Confirmer et ajouter à la dette",
        "cart_empty_warning": "La liste d'achats est vide. Veuillez ajouter au moins un produit.",
        "product_label_popup": "Produit :",
        "quantity_label_popup": "Quantité :",
        "price_label_popup": "Prix :",
        "cart_title_popup": "Liste des achats",
        "col_product_popup": "Produit",
        "col_quantity_popup": "Quantité",
        "col_price_popup": "Prix",
        "col_total_popup": "Total",

        # --- NOUVEAU : Textes pour le panneau de l'historique journalier ---
        "daily_debts_title": "Historique des dettes du jour",
        "col_client_daily": "Client",
        "col_details_daily": "Détails",
        "col_amount_daily": "Montant",

        # --- NOUVEAU : Chaînes précédemment codées en dur (extraites pour la traduction) ---
        "app_title": "Logiciel du Boulanger",
        "notif_cert_expired_title": "Certificat médical expiré",
        "notif_cert_expired_details": "Depuis {days} jour(s)",
        "notif_cert_expiring_title": "Certificat médical bientôt expiré",
        "notif_cert_expiring_details": "Dans {days} jour(s)",
        "admin_sales_page_button": "🛒 Interface de vente",
        "photo_error": "Erreur de la photo",
        "list_separator": ", ",

        "stock_transform_title": "Transformation de stock",
        "stock_transform_header": "Transformer un produit en un autre",
        "source_product_label": "Depuis le produit (source) :",
        "quantity_to_transform_label": "Quantité à transformer :",
        "dest_product_label": "Vers le produit (destination) :",
        "confirm_transfer_button": "✔️ Confirmer la transformation",
        "empty_fields_title": "Champs vides",
        "cannot_transfer_to_self_error": "Impossible de transformer un produit en lui-même.",
        "insufficient_stock_title": "Stock insuffisant",
        "insufficient_stock_for_transfer_error": "Le stock actuel de '{product}' est insuffisant pour la transformation.",
        "confirm_transfer_title": "Confirmer la transformation",
        "confirm_transfer_message": "Êtes-vous sûr de transformer {qte} de '{source}' en '{dest}' ?",
        "transfer_error": "Une erreur est survenue durant la transformation. Aucun stock n'a été modifié.",
        "transfer_success": "Transformation effectuée avec succès.",

        "employee_details_title": "Détails de l'employé",
        "personal_info_label": " Informations personnelles ",
        "employee_name_field": "Nom : {value}",
        "employee_position_field": "Poste : {value}",
        "employee_salary_field": "Salaire : {value}",
        "employee_cert_field": "Validité du certificat : {value}",
        "payment_history_label": " Historique des paiements ",
        "col_comment": "Remarque",

        "categories_management_title": "Gestion des catégories",
        "category_name_label": "Nom de la catégorie (français) :",
        "category_name_ar_label": "Nom de la catégorie (arabe) :",
        "edit_button_short": "📝 Modifier",
        "category_name_empty_error": "Le nom de la catégorie ne peut pas être vide.",
        "category_already_exists_error": "Cette catégorie existe déjà.",
        "select_category_to_edit_warning": "Veuillez choisir une catégorie à modifier.",
        "category_name_used_error": "Ce nom est déjà utilisé par une autre catégorie.",
        "select_category_to_delete_warning": "Veuillez choisir une catégorie à supprimer.",
        "delete_category_confirm": "Êtes-vous sûr de vouloir supprimer la catégorie '{name}' ?\nCela retirera cette catégorie de tous les produits associés.",

        "purchase_registration_for": "Enregistrer un achat auprès de {name}",
        "add_product_to_purchase": "Ajouter un produit à l'achat",
        "price_label_short": "Prix :",
        "purchase_list": "Liste des achats",
        "confirm_purchase_and_debt": "✔️ Confirmer l'achat et enregistrer la dette",
        "list_empty_warning": "La liste est vide.",
        "confirm_purchase_message": "Êtes-vous sûr d'enregistrer un achat d'un montant de {amount} ?\nCe montant sera ajouté à la dette du fournisseur.",
        "confirm_purchase_title": "Confirmer l'achat",
        "purchase_record_error": "Une erreur est survenue lors de l'enregistrement de l'achat. Aucune modification n'a été enregistrée.",
        "purchase_record_success": "Achat enregistré avec succès.",

        "notifications_title": "🔔 Rappels importants",
        "notifications_header": "🔔 Rappels importants !",
        "employee_field": "Employé : {name}",
        "acknowledge_button": "OK, compris",

        # --- NOUVEAU : Sélecteur de langue ---
        "language_switch_button": "AR",
        "no_products_configured": "Aucun produit à vendre configuré dans cette catégorie.",
    }
}

# --- Persistance de la langue choisie (redémarrage requis pour l'appliquer partout) ---
_SETTINGS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "settings.json")


def _load_language():
    try:
        with open(_SETTINGS_PATH, "r", encoding="utf-8") as f:
            lang = json.load(f).get("language", "ar")
            return lang if lang in TEXTS else "ar"
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return "ar"


current_language = _load_language()


def get_text(key):
    return TEXTS[current_language].get(key, f"[{key.upper()}]")


def get_display_name(nom_fr, nom_ar=None):
    """
    Nom à afficher pour un produit/catégorie selon la langue courante de
    l'appli : le nom arabe s'il existe et que l'appli est en arabe, sinon le
    nom français en repli (jamais de case vide). L'identification interne
    (ventes, stock, recettes) continue de se faire par id ou par le nom
    français inchangé ; cette fonction ne sert qu'à l'affichage.
    """
    if current_language == "ar" and nom_ar:
        return nom_ar
    return nom_fr


def set_language(lang):
    """Change la langue de l'interface et redémarre l'application pour l'appliquer partout."""
    if lang not in TEXTS:
        return
    os.makedirs(os.path.dirname(_SETTINGS_PATH), exist_ok=True)
    with open(_SETTINGS_PATH, "w", encoding="utf-8") as f:
        json.dump({"language": lang}, f)
    os.execv(sys.executable, [sys.executable] + sys.argv)
