/* Dashboard translator: English (default) <-> Arabic (Egyptian, colloquial).
   Every visible string is looked up here by its exact English text, so the Python templates
   stay in English and nothing else has to change. Data the owner typed (product names,
   customer names...) is never in this table, so it is never touched.
   To fix or add a translation: edit the table below. Missing strings simply stay in English. */
(function () {
    "use strict";

    var T = {
        /* ---- shell / navigation ---- */
        "Main navigation": "القايمة الرئيسية", "Control centre": "مركز التحكم", "Dashboard": "لوحة التحكم",
        "Overview": "نظرة عامة", "Team & access": "الفريق والصلاحيات", "New user": "يوزر جديد", "Edit": "تعديل", "Can open": "يقدر يفتح", "Username": "اسم المستخدم", "Password": "كلمة السر", "Email (optional)": "الإيميل (اختياري)", "Account is active": "الحساب شغّال", "Remove user": "امسح اليوزر", "No team members yet": "لسه مفيش أعضاء في الفريق", "Disabled": "موقوف", "Active": "شغّال", "Back": "رجوع",  "Basics": "الأساسيات", "HANYFIT MEALS": "وجبات هاني فيت", "Hanyfit Meals": "وجبات هاني فيت", "Orders": "الطلبات", "Order": "الطلب", "Customers": "العملاء", "Subscriptions": "الاشتراكات",
        "Meals": "الوجبات", "Meals & subscriptions": "الوجبات والاشتراكات", "Products": "المنتجات", "Product": "المنتج",
        "Supplements": "المكملات", "Sportswear": "الملابس الرياضية", "Shop": "المتجر", "Stock alerts": "تنبيهات المخزون", "Media library": "مكتبة الصور",
        "Reviews": "التقييمات", "Coupons": "الكوبونات", "Brands": "الماركات", "Categories": "الأقسام", "Closed dates": "أيام الإجازة",
        "Delivery slots": "مواعيد التوصيل", "Plan prices": "أسعار الباقات", "Manage": "إدارة", "Site": "الموقع", "Look": "الشكل",
        "Open menu": "افتح القايمة", "Open the website": "افتح الموقع", "View on the website": "شوفه على الموقع", "← Back to the store": "← ارجع للمتجر",
        "Switch language": "غيّر اللغة", "Switch light/dark theme": "غيّر الوضع فاتح/غامق", "Log out": "تسجيل خروج", "Owner": "المالك", "owner": "المالك",
        "Dashboard access": "صلاحية الداشبورد", "Good to see you, owner": "نورت يا ريس", "Search or jump to…": "دوّر أو روح لـ…", "Search the dashboard": "دوّر في الداشبورد",
        "Type to search pages and actions…": "اكتب عشان تدور في الصفحات والإجراءات…", "Ctrl K": "Ctrl K", "Search": "بحث", "Clear": "مسح", "Filter": "فلتر",
        "Everything that needs a decision today, across sportswear, supplements and meals.": "كل اللي محتاج قرار النهارده، في الهدوم والمكملات والوجبات.",
        "Sign in": "تسجيل الدخول", "Dashboard sign in": "دخول الداشبورد", "Username": "اسم المستخدم", "Password": "كلمة السر", "Store owner and staff access only.": "للمالك وفريق العمل بس.",

        /* ---- buttons / common actions ---- */
        "Save": "احفظ", "Save and add another": "احفظ وضيف تاني", "Save and keep editing": "احفظ وكمّل تعديل", "Create": "أنشئ", "Update": "حدّث",
        "Cancel": "إلغاء", "Delete": "امسح", "Edit": "تعديل", "Remove": "شيل", "Remove this row": "شيل الصف ده", "Add another row": "ضيف صف تاني",
        "Yes, delete": "أيوه، امسح", "Show": "اظهر", "Hide": "اخفي", "View all": "شوف الكل", "Restock": "زوّد المخزون", "Select all": "اختار الكل", "Select row": "اختار الصف",
        "selected": "مختار", "to": "إلى", "Not sure?": "مش متأكد؟", "it instead and bring it back any time.": "ده بدل المسح وترجّعه في أي وقت.",
        "Upload picture": "ارفع صورة", "Upload pictures": "ارفع صور", "https://... or upload a picture": "https://... أو ارفع صورة",
        "Upload a picture or paste a full https:// URL.": "ارفع صورة أو الصق لينك كامل https://",
        "Tap to review →": "اضغط للمراجعة ←", "Back to brands": "رجوع للماركات", "Back to categories": "رجوع للأقسام", "Back to closed dates": "رجوع لأيام الإجازة",
        "Back to coupons": "رجوع للكوبونات", "Back to delivery slots": "رجوع لمواعيد التوصيل", "Back to meals": "رجوع للوجبات", "Back to plan prices": "رجوع لأسعار الباقات", "Back to products": "رجوع للمنتجات",

        /* ---- status / filters ---- */
        "Active": "شغّال", "active": "شغّال", "Hidden": "مخفي", "Visible": "ظاهر", "Visibility": "الظهور", "Visibility: all": "الظهور: الكل", "In stock": "متوفر", "Sold out": "خلص", "Running low": "قرّب يخلص",
        "Stock": "المخزون", "Stock: all": "المخزون: الكل", "Status": "الحالة", "All statuses": "كل الحالات", "All payments": "كل المدفوعات", "All countries": "كل الدول", "All plans": "كل الباقات",
        "All orders": "كل الطلبات", "All time": "من البداية", "Today": "النهارده", "Since midnight": "من نص الليل", "Last 7 days": "آخر 7 أيام", "Last 30 days": "آخر 30 يوم", "7 days": "7 أيام", "30 days": "30 يوم", "90 days": "90 يوم",
        "New": "جديد", "Confirmed": "اتأكد", "Processing": "بيتجهّز", "Shipped": "اتشحن", "Delivered": "اتسلّم", "Cancelled": "ملغي", "Refunded": "اترجّع فلوسه", "Failed": "فشل", "Expired": "انتهى", "Paused": "موقوف",
        "Paid": "مدفوع", "Pending": "منتظر", "Payment": "الدفع", "Online payment": "دفع أونلاين", "Method": "الطريقة", "On sale": "عليه خصم", "Featured": "مميز", "Best seller": "الأكتر مبيعًا", "Best sellers": "الأكتر مبيعًا",
        "Is active": "شغّال", "Is featured": "مميز", "Is best seller": "الأكتر مبيعًا", "Meals only": "وجبات بس", "Subscriptions only": "اشتراكات بس", "Brand: all": "الماركة: الكل", "Category: all": "القسم: الكل",
        "Goal: all": "الهدف: الكل", "Meal type: all": "نوع الوجبة: الكل", "awaiting confirmation": "مستني التأكيد",
        "Order status": "حالة الطلب", "Update status": "حدّث الحالة", "Orders by status": "الطلبات حسب الحالة", "Order #, name, phone, email": "رقم الطلب، الاسم، التليفون، الإيميل", "Name or phone": "الاسم أو التليفون",

        /* ---- overview ---- */
        "Where the money comes from": "الفلوس جاية منين", "Trends": "الاتجاهات", "Revenue": "الإيرادات", "Revenue today": "إيرادات النهارده", "Total orders": "إجمالي الطلبات", "New orders": "طلبات جديدة", "Paid orders": "طلبات مدفوعة",
        "Paid orders to ship": "طلبات مدفوعة جاهزة للشحن", "Average order value": "متوسط قيمة الطلب", "Avg. order value": "متوسط الطلب", "Cancellation rate": "نسبة الإلغاء", "Cancelled orders": "طلبات ملغية", "Payment conversion": "نسبة إتمام الدفع",
        "Renewal rate": "نسبة التجديد", "Recent orders": "آخر الطلبات", "Recent customers": "آخر العملاء", "Top products": "أعلى المنتجات", "Most visited pages (30d)": "أكتر الصفحات زيارة (30 يوم)", "Visitors (30d)": "الزوار (30 يوم)", "Visitors today": "زوار النهارده",
        "Visitors (page views vs unique)": "الزوار (مشاهدات مقابل زوار مختلفين)", "Sales (paid orders, revenue by day)": "المبيعات (الطلبات المدفوعة، إيراد كل يوم)", "Last 30 days · paid orders in EGP": "آخر 30 يوم · الطلبات المدفوعة بالجنيه",
        "All time, paid orders": "من البداية، الطلبات المدفوعة", "Revenue (expected, excludes cancelled/failed orders)": "الإيرادات المتوقعة (من غير الملغي والفاشل)", "Total created": "إجمالي اللي اتعمل", "Unique phone numbers": "أرقام تليفونات مختلفة",
        "Goal distribution (units sold)": "توزيع الأهداف (الوحدات المباعة)", "Best-selling meals": "أكتر وجبات مبيعًا", "Meals in catalogue": "الوجبات في المنيو", "Meal orders": "طلبات الوجبات", "Open delivery slots": "مواعيد توصيل متاحة", "Popular delivery times": "أكتر مواعيد التوصيل طلبًا",
        "Active subscriptions": "اشتراكات شغّالة", "Active coupons": "كوبونات شغّالة", "Sportswear sizes sold out": "مقاسات هدوم خلصت", "Supplement options sold out": "اختيارات مكملات خلصت", "Running low (your alert levels)": "قرّبت تخلص (حسب مستويات تنبيهك)",
        "Running low (10)": "قرّبت تخلص (10)", "Sold out (5)": "خلصت (5)", "No meal sales yet.": "لسه مفيش مبيعات وجبات.", "No delivery-slot data yet.": "لسه مفيش بيانات مواعيد.", "No paid orders yet.": "لسه مفيش طلبات مدفوعة.",
        "No subscriptions match these filters.": "مفيش اشتراكات مطابقة للفلاتر دي.", "No categories yet": "لسه مفيش أقسام", "No closed dates yet": "لسه مفيش أيام إجازة", "No coupons yet": "لسه مفيش كوبونات", "No pictures yet": "لسه مفيش صور", "No reviews yet": "لسه مفيش تقييمات",
        "Add the first category": "ضيف أول قسم", "Add the first closed date": "ضيف أول يوم إجازة", "Add the first coupon": "ضيف أول كوبون",

        /* ---- stock alerts ---- */
        "Alert at": "نبّهني عند", "Alert level": "مستوى التنبيه", "Item": "الصنف", "Qty": "الكمية", "Reason": "السبب", "Placed": "اتعمل", "Quantity": "الكمية", "Sizes and stock": "المقاسات والمخزون",
        "Flavours and sizes": "النكهات والأحجام", "Stock alerts: 15": "تنبيهات المخزون: 15",
        "You set the warning level for each size or flavour when you add the product (the “Alert at” box). Type the new quantity after a delivery and press Update.": "إنت بتحدد مستوى التنبيه لكل مقاس أو نكهة وقت إضافة المنتج (خانة «نبّهني عند»). اكتب الكمية الجديدة بعد التوريد واضغط حدّث.",
        "Type the quantity you have for each size you sell; sizes left empty are ignored. \"Alert at\" is your own warning level: when a size drops to that number, the dashboard tells you it is about to run out": "اكتب الكمية اللي معاك لكل مقاس بتبيعه؛ المقاسات الفاضية بتتجاهل. «نبّهني عند» هو مستوى التنبيه بتاعك: لما المقاس ينزل للرقم ده الداشبورد بيقولك إنه قرّب يخلص",

        /* ---- order detail / table headers ---- */
        "Customer": "العميل", "Phone": "التليفون", "Email": "الإيميل", "Address": "العنوان", "City": "المدينة", "Country": "الدولة", "Governorate / Region": "المحافظة / المنطقة", "Governorate": "المحافظة", "Region": "المنطقة",
        "Date": "التاريخ", "Total": "الإجمالي", "Subtotal": "المجموع الفرعي", "Shipping": "الشحن", "Delivery": "التوصيل", "Delivery details": "بيانات التوصيل", "Currency": "العملة", "Discount": "الخصم", "Plan": "الباقة", "Goal": "الهدف", "Type": "النوع",
        "Egypt": "مصر", "Saudi Arabia": "السعودية", "EG": "مصر", "SA": "السعودية", "EGP": "جنيه", "SAR": "ريال", "Slot": "الميعاد", "Weekday": "اليوم", "Start time": "بداية", "End time": "نهاية", "Notes": "ملاحظات",

        /* ---- list pages / forms ---- */
        "Name": "الاسم", "Slug": "الرابط المختصر", "Description": "الوصف", "Short description": "وصف مختصر", "Details": "تفاصيل", "How to use": "طريقة الاستخدام", "Ingredients": "المكونات", "Image": "الصورة", "Image 2": "صورة تانية",
        "Front image": "الصورة الأمامية", "Back image": "الصورة الخلفية", "Cover image": "صورة الغلاف", "Logo": "اللوجو", "Icon": "الأيقونة", "Pictures": "الصور", "Display": "العرض", "Display order": "ترتيب العرض", "Selling": "البيع", "Limits": "الحدود",
        "Price": "السعر", "Price (EGP)": "السعر (جنيه)", "Price (SAR)": "السعر (ريال)", "Compare-at price (EGP)": "السعر قبل الخصم (جنيه)", "Compare-at price (SAR)": "السعر قبل الخصم (ريال)", "From (EGP)": "ابتداءً من (جنيه)", "From": "ابتداءً من",
        "Size": "المقاس", "Size label": "الحجم", "Flavor": "النكهة", "Servings": "عدد الحصص", "Sku": "كود المنتج", "Brand": "الماركة", "Category": "القسم", "Parent": "القسم الأب", "Badge": "شارة", "Meal": "الوجبة", "Meal type": "نوع الوجبة",
        "Calories": "السعرات", "Protein g": "بروتين (جم)", "Carbs g": "كارب (جم)", "Fat g": "دهون (جم)", "Daily capacity": "السعة اليومية", "Capacity / day": "السعة / يوم", "Meals per day": "وجبات في اليوم", "Plan type": "نوع الباقة", "Plan price": "سعر الباقة",
        "Code": "الكود", "Discount type": "نوع الخصم", "Discount value": "قيمة الخصم", "Percentage": "نسبة مئوية", "Fixed amount (EGP)": "مبلغ ثابت (جنيه)", "Min subtotal": "أقل مبلغ للطلب", "Max discount amount": "أقصى خصم", "Usage limit": "أقصى عدد استخدامات",
        "Per customer limit": "حد لكل عميل", "Applies to": "بيتطبق على", "Expires at": "ينتهي في", "Closed date": "يوم إجازة", "Cutoff hours before": "قفل الحجز قبل (ساعات)", "Cut-off (h)": "قفل (س)", "Monthly": "شهري", "Weekly": "أسبوعي",
        "Rating": "التقييم", "Comment": "التعليق", "Search keywords": "كلمات البحث", "Hidden": "مخفي", "Showing 1–10 of 10": "عرض 1–10 من 10", "Showing 1–13 of 13": "عرض 1–13 من 13", "Showing 1–14 of 14": "عرض 1–14 من 14", "Showing 1–15 of 15": "عرض 1–15 من 15",
        "Showing 1–2 of 2": "عرض 1–2 من 2", "Showing 1–9 of 9": "عرض 1–9 من 9",
        "Search brands…": "دوّر في الماركات…", "Search categories…": "دوّر في الأقسام…", "Search closed dates…": "دوّر في أيام الإجازة…", "Search coupons…": "دوّر في الكوبونات…", "Search delivery slots…": "دوّر في المواعيد…", "Search meals…": "دوّر في الوجبات…",
        "Search plan prices…": "دوّر في أسعار الباقات…", "Search products…": "دوّر في المنتجات…", "Search reviews…": "دوّر في التقييمات…",
        "New brand": "ماركة جديدة", "New category": "قسم جديد", "New closed date": "يوم إجازة جديد", "New coupon": "كوبون جديد", "New delivery slot": "ميعاد توصيل جديد", "New meal": "وجبة جديدة", "New plan price": "سعر باقة جديد", "New product": "منتج جديد", "New supplement": "مكمل جديد",
        "New category (Sportswear)": "قسم جديد (ملابس رياضية)", "New product (Sportswear)": "منتج جديد (ملابس رياضية)", "New supplement (Supplements)": "مكمل جديد (مكملات)",
        "Edit brand": "تعديل الماركة", "Edit category": "تعديل القسم", "Edit delivery slot": "تعديل الميعاد", "Edit meal": "تعديل الوجبة", "Edit plan price": "تعديل سعر الباقة", "Edit product": "تعديل المنتج", "Edit supplement": "تعديل المكمل",
        "Delete brand": "مسح الماركة", "Delete category": "مسح القسم", "Delete delivery slot": "مسح الميعاد", "Delete meal": "مسح الوجبة", "Delete plan price": "مسح سعر الباقة", "Delete product": "مسح المنتج", "Delete supplement": "مسح المكمل",
        "This removes the brand for good. Existing orders keep their own copy of the details.": "ده هيمسح الماركة نهائيًا. الطلبات القديمة بتحتفظ بنسختها من البيانات.",
        "This removes the category for good. Existing orders keep their own copy of the details.": "ده هيمسح القسم نهائيًا. الطلبات القديمة بتحتفظ بنسختها من البيانات.",
        "This removes the delivery slot for good. Existing orders keep their own copy of the details.": "ده هيمسح الميعاد نهائيًا. الطلبات القديمة بتحتفظ بنسختها من البيانات.",
        "This removes the meal for good. Existing orders keep their own copy of the details.": "ده هيمسح الوجبة نهائيًا. الطلبات القديمة بتحتفظ بنسختها من البيانات.",
        "This removes the plan price for good. Existing orders keep their own copy of the details.": "ده هيمسح سعر الباقة نهائيًا. الطلبات القديمة بتحتفظ بنسختها من البيانات.",
        "This removes the product for good. Existing orders keep their own copy of the details.": "ده هيمسح المنتج نهائيًا. الطلبات القديمة بتحتفظ بنسختها من البيانات.",
        "This removes the supplement for good. Existing orders keep their own copy of the details.": "ده هيمسح المكمل نهائيًا. الطلبات القديمة بتحتفظ بنسختها من البيانات.",

        /* ---- help texts ---- */
        "Gym wear for men and women: prices, pictures, sizes and stock.": "هدوم جيم للرجالة والستات: الأسعار والصور والمقاسات والمخزون.",
        "Protein, creatine and more. Each flavour/size is its own row with its own price and stock.": "بروتين وكرياتين وغيره. كل نكهة/حجم ليه صف لوحده بسعره ومخزونه.",
        "The meal catalogue: macros, price and daily capacity.": "منيو الوجبات: الماكروز والسعر والسعة اليومية.",
        "Subscription price per plan, goal and meals per day.": "سعر الاشتراك لكل باقة وهدف وعدد وجبات في اليوم.",
        "Discount codes for meals and subscriptions.": "أكواد خصم للوجبات والاشتراكات.",
        "Which weekdays and time windows meals are delivered in.": "الأيام والمواعيد اللي بتتوصّل فيها الوجبات.",
        "Days with no deliveries (holidays, travel).": "الأيام اللي مفيهاش توصيل (إجازات، سفر).",
        "Customer ratings. Hide one to remove it from the site without deleting it.": "تقييمات العملاء. اخفي أي تقييم عشان يتشال من الموقع من غير ما تمسحه.",
        "The makers of your supplements. A logo is optional.": "الشركات المصنّعة للمكملات. اللوجو اختياري.",
        "The shelves shoppers browse: Men, Women, Leggings, Hoodies... Create as many as you like.": "الأقسام اللي الزباين بيتصفحوها: رجالي، حريمي، ليجنز، هوديز... اعمل منها زي ما تحب.",
        "Protein, Creatine, Pre-Workout... shown in the store's side rail and menu.": "بروتين، كرياتين، بري ووركاوت... بتظهر في القايمة الجانبية للمتجر.",
        "Type the price in pounds (EGP) AND in riyals (SAR). Fill the 'compare at' pair only for a sale: it shows as the struck-through old price.": "اكتب السعر بالجنيه (EGP) وبالريال (SAR) الاتنين. املا خانتين «قبل الخصم» لو فيه عرض بس: بتظهر كسعر قديم متشطّب.",
        "One row per thing you sell. Type the price in EGP and in SAR. Enter the quantity you have; \"Alert at\" is the level where the dashboard warns you it is about to run out (0 = no warning).": "صف لكل حاجة بتبيعها. اكتب السعر بالجنيه وبالريال. اكتب الكمية اللي معاك؛ «نبّهني عند» هو المستوى اللي الداشبورد ينبّهك عنده إنه قرّب يخلص (0 = من غير تنبيه).",
        "Price for customers in Egypt, in Egyptian pounds.": "السعر للعملاء في مصر، بالجنيه المصري.", "Price for customers in Saudi Arabia, in SAR.": "السعر للعملاء في السعودية، بالريال السعودي.",
        "Old price in SAR, shown struck through. Leave empty if not on sale.": "السعر القديم بالريال، بيظهر متشطّب. سيبه فاضي لو مفيش عرض.",
        "Original price (EGP), shown struck through. Leave empty if not on sale.": "السعر القديم بالجنيه، بيظهر متشطّب. سيبه فاضي لو مفيش عرض.",
        "Price in EGP. Meals are Egypt-only in this phase.": "السعر بالجنيه. الوجبات في مصر بس حاليًا.",
        "Total price in EGP for the whole plan duration (7 or 30 days).": "السعر الإجمالي بالجنيه لمدة الباقة كلها (7 أو 30 يوم).",
        "Leave empty to create it from the name.": "سيبه فاضي وهيتعمل من الاسم.", "Leave blank for no limit.": "سيبه فاضي لو مفيش حد.", "Lower numbers appear first.": "الأرقام الأصغر بتظهر الأول.",
        "Leave empty for a top-level category (e.g. Men, Women).": "سيبه فاضي لو ده قسم رئيسي (زي رجالي، حريمي).", "Pick a parent to make this a sub-category (Women › Leggings).": "اختار قسم أب عشان ده يبقى قسم فرعي (حريمي › ليجنز).",
        "Where shoppers will find it. A product can sit in several (e.g. Women and Leggings).": "هيلاقوه فين. المنتج ممكن يبقى في أكتر من قسم (زي حريمي وليجنز).",
        "Choose every category the product belongs to, e.g. Women and Leggings.": "اختار كل الأقسام اللي المنتج تبعها، زي حريمي وليجنز.",
        "Optional ribbon on the picture, e.g. New, Bestseller, Limited.": "شريط اختياري على الصورة، زي جديد، الأكتر مبيعًا، كمية محدودة.",
        "Optional second image, revealed on hover.": "صورة تانية اختيارية، بتظهر لما تقف عليها.", "Optional second image.": "صورة تانية اختيارية.", "Optional. Static path or full https:// URL.": "اختياري. مسار ثابت أو لينك https:// كامل.",
        "Static path or full https:// URL.": "مسار ثابت أو لينك https:// كامل.", "Static path (images/meals/chicken-rice.webp) or full https:// URL.": "مسار ثابت (images/meals/chicken-rice.webp) أو لينك https:// كامل.",
        "The back picture appears when the shopper hovers (or taps Turn).": "الصورة الخلفية بتظهر لما الزبون يقف عليها (أو يضغط «لف»).",
        "A cover picture makes the tile on the store page much stronger.": "صورة الغلاف بتخلّي المربع في صفحة المتجر أحلى بكتير.", "Optional picture for the category tile. Upload one or paste a URL.": "صورة اختيارية لمربع القسم. ارفع صورة أو الصق لينك.",
        "Remix Icon class shown when there is no cover picture.": "كلاس أيقونة Remix بيظهر لو مفيش صورة غلاف.", "A Remix Icon class, e.g. ri-flashlight-fill (see remixicon.com).": "كلاس أيقونة Remix، زي ri-flashlight-fill (شوف remixicon.com).",
        "A Remix Icon class, e.g. ri-flask-fill. Browse icons at remixicon.com.": "كلاس أيقونة Remix، زي ri-flask-fill. شوف الأيقونات في remixicon.com.",
        "Search keywords: extra words people type, e.g. Arabic names (بروتين، كرياتين).": "كلمات البحث: كلمات إضافية الناس بتكتبها، زي الأسماء بالعربي (بروتين، كرياتين).",
        "Extra words people may type, e.g. Arabic names: بروتين واي مكمل.": "كلمات إضافية ممكن الناس تكتبها، زي الأسماء بالعربي: بروتين واي مكمل.",
        "Fabric, fit and care. Shown under the description.": "الخامة والقصّة والعناية. بتظهر تحت الوصف.", "Supplement facts / ingredients.": "القيم الغذائية / المكونات.", "Per serving.": "للحصة الواحدة.", "Directions / serving suggestion.": "طريقة الاستخدام / اقتراح التقديم.",
        "Mix one serving with water or milk as directed on the label.": "اخلط حصة واحدة بالمية أو اللبن زي المكتوب على العبوة.",
        "Daily capacity 0 means unlimited.": "السعة اليومية 0 يعني من غير حد.", "Caps the discount for percentage coupons. Ignored for fixed-amount coupons.": "بيحدد أقصى خصم لكوبونات النسبة. بيتجاهل في الكوبونات بمبلغ ثابت.",
        "Redemptions allowed per phone number. Blank = unlimited.": "عدد مرات الاستخدام لكل رقم تليفون. فاضي = من غير حد.", "Total redemptions allowed. Blank = unlimited.": "إجمالي مرات الاستخدام المسموحة. فاضي = من غير حد.",
        "Hours before start_time after which this slot can no longer be booked. 0 = no cutoff.": "عدد الساعات قبل بداية الميعاد اللي بعدها الحجز بيقفل. 0 = من غير قفل.",
        "Maximum units of this meal that can be delivered on a single day. 0 means unlimited. See MealDailyAvailability for per-date overrides and live reservation counts.": "أقصى عدد وحدات من الوجبة دي تتوصّل في اليوم الواحد. 0 يعني من غير حد.",
        "Every picture you upload from the dashboard lives here. Pictures are shrunk automatically so the site stays fast. A picture still used by a product can't be deleted.": "كل صورة بترفعها من الداشبورد بتتحفظ هنا. الصور بتتصغّر لوحدها عشان الموقع يفضل سريع. الصورة المستخدمة في منتج مينفعش تتمسح.",
        "Upload product photos here, or straight from a product's edit page.": "ارفع صور المنتجات هنا، أو مباشرة من صفحة تعديل المنتج.",
        "Meal catalogue, coupons and delivery slots are edited from the Django admin (same login, same permission) -- the links in the sidebar open them directly.": "منيو الوجبات والكوبونات ومواعيد التوصيل بتتعدل من لوحة Django الإدارية (نفس الدخول ونفس الصلاحية).",

        /* ---- weekdays / goals ---- */
        "Monday": "الاتنين", "Tuesday": "التلات", "Wednesday": "الأربع", "Thursday": "الخميس", "Friday": "الجمعة", "Saturday": "السبت", "Sunday": "الحد",
        "Fat Loss": "تنشيف", "Muscle Gain": "تضخيم", "Maintain Weight": "ثبات الوزن", "Breakfast": "فطار", "Lunch": "غدا", "Dinner": "عشا", "Snacks": "سناكس",

        /* ---- media / misc ---- */
        "Media library · HANY Dashboard": "مكتبة الصور · داشبورد HANY", "Search": "بحث"
    };

    /* Patterns for strings that contain data (numbers, names) */
    var RULES = [
        [/^(\d[\d,.]*) EGP$/, function (m) { return m[1] + " جنيه"; }],
        [/^(\d[\d,.]*) SAR$/, function (m) { return m[1] + " ريال"; }],
        [/^(\d+) left$/, function (m) { return "فاضل " + m[1]; }],
        [/^(\d+) sold out$/, function (m) { return m[1] + " خلصوا"; }],
        [/^(\d+) orders?$/, function (m) { return m[1] + " طلب"; }],
        [/^(\d+) paid$/, function (m) { return m[1] + " مدفوع"; }],
        [/^(\d+) sold$/, function (m) { return "اتباع " + m[1]; }],
        [/^(\d+) unique$/, function (m) { return m[1] + " زائر مختلف"; }],
        [/^(\d+) units · (\d+)% of sales$/, function (m) { return m[1] + " وحدة · " + m[2] + "% من المبيعات"; }],
        [/^(\d+) unique · (\d+) last 7d$/, function (m) { return m[1] + " زائر مختلف · " + m[2] + " آخر 7 أيام"; }],
        [/^All \((\d+)\)$/, function (m) { return "الكل (" + m[1] + ")"; }],
        [/^Running low \((\d+)\)$/, function (m) { return "قرّبت تخلص (" + m[1] + ")"; }],
        [/^Sold out \((\d+)\)$/, function (m) { return "خلصت (" + m[1] + ")"; }],
        [/^Stock alerts: (\d+)$/, function (m) { return "تنبيهات المخزون: " + m[1]; }],
        [/^Alert at (\d+)$/, function (m) { return "نبّهني عند " + m[1]; }],
        [/^(.*) · (Sportswear|Supplements) · alert at (\d+)$/, function (m, t) { return m[1] + " · " + t(m[2]) + " · تنبيه عند " + m[3]; }],
        [/^Showing (\d+)[–-](\d+) of (\d+)$/, function (m) { return "عرض " + m[1] + "–" + m[2] + " من " + m[3]; }],
        [/^Order (HA-[\w-]+)$/, function (m) { return "الطلب " + m[1]; }],
        [/^(New|Confirmed|Processing|Shipped|Delivered|Cancelled) · (\d+)$/, function (m, t) { return t(m[1]) + " · " + m[2]; }],
        [/^New quantity for (.*)$/, function (m) { return "الكمية الجديدة لـ " + m[1]; }],
        [/^Delete “(.*)”\?$/, function (m) { return "تمسح «" + m[1] + "»؟"; }],
        [/^(.*) · HANY Dashboard$/, function (m, t) { return t(m[1]) + " · داشبورد HANY"; }],
        [/^(Edit|New|Delete) (.+)$/, function (m, t) { var a = { Edit: "تعديل", New: "جديد", Delete: "مسح" }[m[1]]; var b = t(m[2]); return b === m[2] ? null : a + " " + b; }],
        [/^(.*) \/$/, function (m, t) { var b = t(m[1]); return b === m[1] ? null : b + " /"; }],
        [/^(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday) (\d\d:\d\d-\d\d:\d\d)$/, function (m, t) { return t(m[1]) + " " + m[2]; }],
        [/^(Monthly|Weekly) \/ (Fat Loss|Muscle Gain|Maintain Weight) \/ (\d)\/day$/, function (m, t) { return t(m[1]) + " / " + t(m[2]) + " / " + m[3] + " في اليوم"; }]
    ];


    /* Added: flash messages, dates, upload progress */
    Object.assign(T, {"HanyFit Meals /": "وجبات هاني فيت /", "All clear": "كله تمام", "unit": "وحدة", "% of sales": "% من المبيعات", "· alert at": "· تنبيه عند", "left": "فاضل", "Stock levels look healthy.": "المخزون كويس.", "paid": "مدفوع", "No paid orders yet": "لسه مفيش طلبات مدفوعة", "sold out": "خلصوا", "unique": "زائر مختلف", "unique ·": "زائر مختلف ·", "last 7d": "آخر 7 أيام", "New ·": "جديد ·", "Confirmed ·": "اتأكد ·", "Processing ·": "بيتجهّز ·", "Shipped ·": "اتشحن ·", "Delivered ·": "اتسلّم ·", "Cancelled ·": "ملغي ·", "Not enough data yet to draw a chart.": "لسه مفيش بيانات كفاية للرسم البياني.", "No orders yet. Once your first order comes in, it will show up here.": "لسه مفيش طلبات. أول طلب هيظهر هنا.", "sold": "اتباع", "No customers yet.": "لسه مفيش عملاء.", "No visits recorded yet.": "لسه مفيش زيارات متسجلة.", "Meal catalogue, coupons and delivery slots are edited from the Django admin (same login, same permission) -- the links in the sidebar open them directly. Orders that include meals show up in the normal": "الوجبات والكوبونات ومواعيد التوصيل بتتعدل من لوحة Django (نفس الدخول والصلاحية)، واللينكات في القايمة الجانبية بتفتحها. طلبات الوجبات بتظهر في", "list, filtered to meal items. Subscription status and day-by-day deliveries are tracked here in": "القايمة العادية متفلترة على الوجبات. حالة الاشتراك والتوصيل اليومي بتتابع هنا في", "Units sold": "الوحدات المباعة", "Time window": "وقت التوصيل", "Orders + subscriptions": "الطلبات + الاشتراكات", "Incorrect username or password.": "اسم المستخدم أو كلمة السر غلط.", "disabled": "موقوف", "order": "طلب", "Page": "صفحة", "of": "من", "No orders match these filters.": "مفيش طلبات مطابقة للفلاتر دي.", "Clear filters": "امسح الفلاتر", "Subscription #": "رقم الاشتراك", "Deliveries": "التوصيلات", "No deliveries scheduled yet.": "لسه مفيش توصيلات متحددة.", "meal(s)/day": "وجبة/يوم", "Delivery time:": "ميعاد التوصيل:", "(daily)": "(يوميًا)", "Delivery days:": "أيام التوصيل:", "Price:": "السعر:", "EGP coupon": "جنيه خصم كوبون", "Payment:": "الدفع:", "Preferences": "التفضيلات", "Allergies:": "الحساسية:", "Dislikes:": "مش بيحب:", "Notes:": "ملاحظات:", "← Back to Subscriptions": "ارجع للاشتراكات ←", "HanyFit Meals delivery": "توصيل وجبات هاني فيت", "Delivery date": "تاريخ التوصيل", "Delivery time": "ميعاد التوصيل", "Invoice ID": "رقم الفاتورة", "Paid at": "اتدفع في", "Meals/day": "وجبات/يوم", "Start": "البداية", "End": "النهاية", "All (": "الكل (", "Running low (": "قرّبت تخلص (", "Sold out (": "خلصت (", "No stock problems. Everything is above its alert level.": "مفيش مشاكل مخزون. كله فوق مستوى التنبيه.", "In use": "مستخدمة", "Unused": "مش مستخدمة", "Open": "افتح", "Copy address": "انسخ اللينك", "pictures": "صورة", "Previous": "السابق", "Next": "التالي", "Delete “": "تمسح «", "This removes the": "ده هيمسح", "for good. Existing orders keep their own copy of the details.": "نهائيًا. الطلبات القديمة محتفظة بنسخة من التفاصيل.", "This removes the coupon for good. Existing orders keep their own copy of the details.": "ده هيمسح الكوبون نهائيًا. الطلبات القديمة محتفظة بنسخة من التفاصيل.", "checked": "متعلّم", "This person can only open the sections you tick. They can never see this Team page or create other users.": "الشخص ده يقدر يفتح الأقسام اللي تعلّم عليها بس. مش هيشوف صفحة الفريق ولا يعمل يوزرات.", "open": "مفتوح", "Give someone a login that opens only the sections you choose. Only you (the owner) can see this page.": "اعمل لحد دخول يفتح الأقسام اللي تختارها بس. انت (المالك) بس اللي بتشوف الصفحة دي.", "User": "اليوزر", "Create a user and tick what they are allowed to open.": "اعمل يوزر وعلّم على المسموح له يفتحه.", "Back to": "ارجع لـ", ": all": ": الكل", "Yes": "أيوه", "No": "لأ", "Showing": "عرض", "Nothing matches": "مفيش نتايج", "Try a different search or clear the filters.": "جرب بحث تاني أو امسح الفلاتر.", "yet": "لسه", "Add the first": "ضيف أول", "hidden": "مخفي", "Add the first product": "ضيف أول منتج", "No products yet": "لسه مفيش منتجات", "Add the first brand": "ضيف أول ماركة", "No brands yet": "لسه مفيش ماركات", "Add the first plan price": "ضيف أول سعر باقة", "No plan prices yet": "لسه مفيش أسعار باقات", "Used": "اتستخدم", "Expires": "ينتهي", "Limit": "الحد", "Edit coupon": "تعديل الكوبون", "Delete coupon": "مسح الكوبون", "Nutrition": "القيم الغذائية", "Sportswear (products, categories)": "الملابس الرياضية (المنتجات، الأقسام)", "Supplements (products, brands, categories)": "المكملات (المنتجات، الماركات، الأقسام)", "HanyFit Meals (meals, subscriptions, coupons, slots)": "وجبات هاني فيت (الوجبات، الاشتراكات، الكوبونات، المواعيد)", "Overview (sales numbers)": "نظرة عامة (أرقام المبيعات)", "Type the quantity you have for each size you sell; sizes left empty are ignored. \"Alert at\" is your own warning level: when a size drops to that number, the dashboard tells you it is about to run out (0 = no warning).": "اكتب الكمية اللي معاك لكل مقاس بتبيعه؛ المقاسات الفاضية بتتجاهل. «نبّهني عند» هو مستوى التنبيه: لما المقاس ينزل للرقم ده الداشبورد بيقولك إنه قرّب يخلص (0 = من غير تنبيه).", "Saved.": "اتحفظ.", "User removed.": "اليوزر اتمسح.", "Some fields need attention. They are marked below.": "في خانات محتاجة مراجعة، متعلّم عليها تحت.", "Select at least one row first.": "اختار صف واحد على الأقل.", "Some of those are in use and can't be deleted. Hide them instead.": "في عناصر مستخدمة ومينفعش تتمسح. اخفيها بدل كده.", "Unknown action.": "إجراء غير معروف.", "That picture is still used by a product, so it was kept.": "الصورة دي لسه مستخدمة في منتج، فماتمسحتش.", "Picture deleted.": "الصورة اتمسحت.", "Type the quantity you now have, as a whole number.": "اكتب الكمية الموجودة دلوقتي كرقم صحيح.", "Not a valid status.": "حالة غير صحيحة.", "Could not update that delivery.": "معرفناش نحدّث التوصيل ده.", "Done": "تم"});
    var MONTHS = { Jan: "يناير", Feb: "فبراير", Mar: "مارس", Apr: "أبريل", May: "مايو", Jun: "يونيو", Jul: "يوليو", Aug: "أغسطس", Sep: "سبتمبر", Oct: "أكتوبر", Nov: "نوفمبر", Dec: "ديسمبر" };
    RULES.push(
        [/^(\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)( \d{4})?(, \d\d:\d\d)?$/, function (m) { return m[1] + " " + MONTHS[m[2]] + (m[3] || "") + (m[4] || ""); }],
        [/^(Created|Saved|Deleted) (.+?) “(.*)”\.$/, function (m, t) { return { Created: "اتعمل", Saved: "اتحفظ", Deleted: "اتمسح" }[m[1]] + " " + t(m[2]) + " «" + m[3] + "»."; }],
        [/^(Showing|Hid|Deleted) (\d+) (.+)\.$/, function (m, t) { return { Showing: "اتعرض", Hid: "اتخفى", Deleted: "اتمسح" }[m[1]] + " " + m[2] + " " + t(m[3]) + "."; }],
        [/^Updated stock for “(.*)”: (\d+) in stock\.$/, function (m) { return "مخزون «" + m[1] + "» بقى " + m[2] + "."; }],
        [/^Subscription marked (.+)\.$/, function (m, t) { return "حالة الاشتراك بقت " + t(m[1]) + "."; }],
        [/^Delivery for (.+) updated\.$/, function (m) { return "توصيل " + m[1] + " اتحدّث."; }],
        [/^Uploading (\d+)…$/, function (m) { return "بيترفع " + m[1] + "…"; }],
        [/^(\d+) uploaded, (\d+) failed$/, function (m) { return "اترفع " + m[1] + "، وفشل " + m[2]; }],
        [/^Good to see you, (.*)$/, function (m) { return "نورت يا " + m[1]; }]
    );

    Object.assign(T, {"Website visitors": "زوار الموقع", "Analytics": "التحليلات", "Page views": "مشاهدات الصفحات", "12 months": "12 شهر", "Visitors": "الزوار", "Paid orders": "طلبات مدفوعة", "Units sold": "القطع المباعة", "vs previous period": "عن الفترة اللي قبلها", "Visitors over time": "الزوار على مدار الوقت", "Sales over time": "المبيعات على مدار الوقت", "Products sold": "المنتجات المباعة", "Shop": "المتجر", "Sales before discounts": "المبيعات قبل الخصم"});

    var lang = "en";
    var store = new WeakMap();     // text node / element -> original English text(s)
    var observer = null;

    function tr(s) {
        var raw = String(s);
        var core = raw.replace(/\s+/g, " ").trim();
        if (!core) { return raw; }
        var out = lookup(core);
        if (out === core) { return raw; }
        var lead = raw.match(/^\s*/)[0], trail = raw.match(/\s*$/)[0];
        return lead + out + trail;
    }
    function lookup(core) {
        if (Object.prototype.hasOwnProperty.call(T, core)) { return T[core]; }
        for (var i = 0; i < RULES.length; i++) {
            var m = core.match(RULES[i][0]);
            if (m) {
                var r = RULES[i][1](m, lookup);
                if (r) { return r; }
            }
        }
        if (core.indexOf(" · ") > 0) {                       // "A · B": translate each side
            var parts = core.split(" · "), changed = false;
            parts = parts.map(function (p) { var q = lookup(p); if (q !== p) { changed = true; } return q; });
            if (changed) { return parts.join(" · "); }
        }
        return core;
    }

    var SKIP = { SCRIPT: 1, STYLE: 1, TEXTAREA: 1, CODE: 1, PRE: 1 };
    var ATTRS = ["placeholder", "title", "aria-label", "alt"];

    function walk(node) {
        if (node.nodeType === 3) { text(node); return; }
        if (node.nodeType !== 1 || SKIP[node.tagName] || node.hasAttribute("data-no-i18n")) { return; }
        attrs(node);
        for (var c = node.firstChild; c; c = c.nextSibling) { walk(c); }
    }
    function text(n) {
        if (!store.has(n)) {
            if (!n.nodeValue.trim()) { return; }
            store.set(n, n.nodeValue);
        }
        var orig = store.get(n);
        n.nodeValue = lang === "ar" ? tr(orig) : orig;
    }
    function attrs(el) {
        var saved = store.get(el) || {};
        ATTRS.concat(el.tagName === "INPUT" && /^(submit|button)$/.test(el.type) ? ["value"] : []).forEach(function (a) {
            if (!el.hasAttribute(a)) { return; }
            if (!(a in saved)) { saved[a] = el.getAttribute(a); store.set(el, saved); }
            el.setAttribute(a, lang === "ar" ? tr(saved[a]) : saved[a]);
        });
    }

    var titleOrig = null;
    function apply(l) {
        lang = l;
        var root = document.documentElement;
        root.setAttribute("lang", l);
        root.setAttribute("dir", l === "ar" ? "rtl" : "ltr");
        root.setAttribute("data-dash-lang", l);
        if (observer) { observer.disconnect(); }
        walk(document.body);
        if (titleOrig === null) { titleOrig = document.title; }
        document.title = l === "ar" ? tr(titleOrig) : titleOrig;
        var btn = document.getElementById("dash-lang");
        if (btn) { btn.textContent = l === "ar" ? "English" : "عربي"; }
        try { localStorage.setItem("dashLang", l); } catch (e) {}
        if (l === "ar") { watch(); }
        window.dispatchEvent(new CustomEvent("dashlangchange", { detail: l }));
    }
    function watch() {
        observer = new MutationObserver(function (list) {
            observer.disconnect();
            list.forEach(function (rec) {
                if (rec.type === "childList") { rec.addedNodes.forEach(walk); }
                else if (rec.type === "characterData") { store.delete(rec.target); text(rec.target); }
            });
            observer.observe(document.body, { childList: true, subtree: true, characterData: true });
        });
        observer.observe(document.body, { childList: true, subtree: true, characterData: true });
    }

    window.DashI18n = { apply: apply, tr: function (s) { return lang === "ar" ? tr(s) : s; }, get lang() { return lang; } };

    function init() {
        var btn = document.getElementById("dash-lang");
        if (btn) {
            btn.addEventListener("click", function () { apply(lang === "ar" ? "en" : "ar"); });
        }
        var saved = "en";
        try { saved = localStorage.getItem("dashLang") || "en"; } catch (e) {}
        if (saved === "ar") { apply("ar"); }
    }
    if (document.readyState === "loading") { document.addEventListener("DOMContentLoaded", init); } else { init(); }
})();
