"""Test texts for the OCR comparison: one technical document page and one drawing sheet per language.

All texts were written for this test (no third-party content). Numbers, codes and units are
mixed in on purpose, because the translator must keep them exact.
"""

TEXTS = {
    "zh": {
        "font": "cjk_sc",
        "title": "某商业综合楼施工说明（第二版）",
        "paras": [
            "本工程位于城市新区东侧，总建筑面积 48,650 平方米，地上 18 层，地下 2 层，建筑高度 79.80 米。"
            "结构形式为钢筋混凝土框架—剪力墙结构，抗震设防烈度为 7 度，设计使用年限 50 年。",
            "混凝土强度等级：基础垫层 C15，基础及地下室底板 C35（抗渗等级 P8），框架柱 C40，梁板 C30。"
            "钢筋采用 HRB400 级，保护层厚度：板 15 mm，梁 25 mm，柱 30 mm。",
            "施工前应核对建筑、结构、给排水及电气图纸，发现矛盾及时与设计单位联系，不得擅自修改。"
            "所有预留洞口须在浇筑混凝土前留设，严禁事后凿洞。",
        ],
        "table": [
            ["编号", "名称", "数量", "备注"],
            ["M-1021", "钢质防火门", "24 樘", "甲级，向疏散方向开启"],
            ["C-1518", "铝合金推拉窗", "136 樘", "中空玻璃 6+12A+6"],
            ["FM-0921", "防火卷帘", "8 套", "耐火极限 3.00 h"],
            ["LT-01", "电梯", "4 台", "载重 1350 kg"],
        ],
        "labels": [
            "一层平面图 1:100", "门厅", "消防控制室", "配电间", "男卫生间", "女卫生间", "楼梯间",
            "设备机房", "走廊", "办公室", "会议室", "±0.000", "3600", "7200", "Ø200 排水管",
            "防火分区一", "管道井", "无障碍坡道 i=1:12", "注：未注明墙体厚度均为 200 mm",
            "详见结施-05", "图号 JS-101", "设计", "校对", "审核", "日期 2026-11-30",
        ],
    },
    "ja": {
        "font": "cjk_jp",
        "title": "事務所ビル新築工事 特記仕様書",
        "paras": [
            "本工事は地上 9 階、地下 1 階の鉄骨鉄筋コンクリート造事務所ビルの新築工事である。"
            "延床面積は 12,480 平方メートル、最高高さは 38.5 メートルとする。",
            "コンクリートの設計基準強度は Fc=30 N/mm² とし、スランプは 18 cm を標準とする。"
            "鉄筋は SD345 を使用し、かぶり厚さは柱・梁 40 mm、スラブ 30 mm 以上とする。",
            "施工者は着工前に施工計画書を提出し、監理者の承認を受けること。"
            "設計図書間に食い違いがある場合は、速やかに監理者と協議すること。",
        ],
        "table": [
            ["記号", "名称", "数量", "備考"],
            ["SD-1", "鋼製扉", "18 箇所", "特定防火設備"],
            ["AW-3", "アルミサッシ", "64 箇所", "複層ガラス"],
            ["EV-1", "乗用エレベーター", "2 基", "積載量 900 kg"],
            ["PS-2", "パイプスペース", "9 箇所", "点検口付き"],
        ],
        "labels": [
            "1階平面図 S=1/100", "エントランスホール", "事務室", "会議室", "倉庫", "男子便所",
            "女子便所", "階段室", "機械室", "廊下", "受付", "FL±0", "6000", "8400", "排水管 φ150",
            "防火区画", "パイプシャフト", "スロープ 勾配1/12", "注記：寸法は芯々とする",
            "構造図 S-05 参照", "図面番号 A-101", "設計", "照査", "承認", "2026年11月30日",
        ],
    },
    "ko": {
        "font": "cjk_kr",
        "title": "근린생활시설 신축공사 시방서",
        "paras": [
            "본 공사는 지상 7층, 지하 2층 규모의 철근콘크리트조 근린생활시설 신축공사이다. "
            "연면적은 9,860 제곱미터이며 최고 높이는 29.40 미터이다.",
            "콘크리트 설계기준강도는 24 MPa로 하고, 철근은 SD400을 사용한다. "
            "피복두께는 기둥과 보 40 mm, 슬래브 20 mm 이상으로 한다.",
            "시공자는 착공 전에 시공계획서를 제출하여 감리자의 승인을 받아야 한다. "
            "도면 간 불일치가 있을 경우 즉시 감리자와 협의한다.",
        ],
        "table": [
            ["기호", "명칭", "수량", "비고"],
            ["SD-1", "방화문", "22 개소", "갑종 방화문"],
            ["AW-2", "알루미늄 창호", "48 개소", "복층유리 24 mm"],
            ["EV-1", "승객용 엘리베이터", "2 대", "적재하중 1150 kg"],
            ["PS-1", "배관 샤프트", "6 개소", "점검구 설치"],
        ],
        "labels": [
            "1층 평면도 1/100", "출입구", "사무실", "회의실", "창고", "남자화장실", "여자화장실",
            "계단실", "기계실", "복도", "로비", "±0", "4500", "9000", "배수관 Ø100", "방화구획",
            "배관 샤프트", "경사로 1:12", "주: 벽체 두께는 200 mm로 한다", "구조도 S-03 참조",
            "도면번호 A-101", "설계", "검토", "승인", "2026.11.30",
        ],
    },
    "en": {
        "font": "latin",
        "title": "General Construction Notes - Office Building",
        "paras": [
            "The building is a nine-storey reinforced concrete frame with a gross floor area of 12,350 m2. "
            "All dimensions are in millimetres unless noted otherwise; do not scale from the drawings.",
            "Concrete shall be grade C32/40 for columns and walls and C28/35 for slabs and beams. "
            "Reinforcement shall be B500B; minimum cover 40 mm to columns and 25 mm to slabs.",
            "The contractor shall verify all levels and setting-out on site before work begins. "
            "Any discrepancy between architectural and structural drawings must be reported to the engineer.",
        ],
        "table": [
            ["Mark", "Description", "Qty", "Remarks"],
            ["D-101", "Steel fire door, 60 min", "18", "Self-closing, panic bar"],
            ["W-204", "Aluminium casement window", "72", "Double glazed 6/16/6"],
            ["LF-01", "Passenger lift", "2", "Rated load 1000 kg"],
            ["RS-03", "Fire shutter", "4", "EI 120"],
        ],
        "labels": [
            "GROUND FLOOR PLAN 1:100", "ENTRANCE LOBBY", "RECEPTION", "MEETING ROOM", "STORE",
            "PLANT ROOM", "STAIR CORE", "CORRIDOR", "OPEN PLAN OFFICE", "ACCESSIBLE WC", "FFL +0.000",
            "3600", "7200", "Ø150 uPVC DRAIN", "FIRE COMPARTMENT LINE", "RISER", "RAMP 1:12",
            "NOTE: ALL WALLS 200 THK U.N.O.", "SEE STRUCTURAL DWG S-205", "DRAWING No. A-101 REV C",
            "DRAWN", "CHECKED", "APPROVED", "DATE 30/11/2026", "SCALE 1:100 @ A3",
        ],
    },
    "fr": {
        "font": "latin",
        "title": "Notice descriptive des travaux - Immeuble de bureaux",
        "paras": [
            "Le bâtiment comprend un rez-de-chaussée et six étages en béton armé, pour une surface "
            "de plancher de 8 450 m². Les cotes sont exprimées en millimètres, sauf indication contraire.",
            "Le béton des poteaux et voiles sera de classe C30/37 ; celui des dalles et poutres de classe "
            "C25/30. Les armatures seront en acier B500B, avec un enrobage minimal de 30 mm.",
            "L'entreprise vérifiera sur place l'ensemble des cotes et niveaux avant le début des travaux. "
            "Toute différence entre les plans d'architecte et les plans de structure sera signalée au maître d'œuvre.",
        ],
        "table": [
            ["Repère", "Désignation", "Qté", "Observations"],
            ["P-101", "Porte coupe-feu métallique", "16", "EI 60, ferme-porte"],
            ["F-204", "Fenêtre aluminium à la française", "58", "Double vitrage 4/16/4"],
            ["ASC-1", "Ascenseur de personnes", "2", "Charge 630 kg"],
            ["VS-03", "Volet de désenfumage", "6", "Commande à distance"],
        ],
        "labels": [
            "PLAN DU REZ-DE-CHAUSSÉE 1/100", "HALL D'ENTRÉE", "ACCUEIL", "SALLE DE RÉUNION",
            "LOCAL TECHNIQUE", "RANGEMENT", "CAGE D'ESCALIER", "CIRCULATION", "BUREAUX PAYSAGERS",
            "SANITAIRES PMR", "NIV. ±0,00", "3600", "7200", "Évacuation EU Ø100",
            "Limite de compartimentage", "Gaine technique", "Rampe d'accès 5 %",
            "Nota : cloisons de 100 mm sauf indication", "Voir plan de structure S-205",
            "Plan n° A-101 indice C", "Dessiné", "Vérifié", "Approuvé", "Date : 30/11/2026",
            "Échelle 1/100",
        ],
    },
    "de": {
        "font": "latin",
        "title": "Baubeschreibung - Bürogebäude mit Tiefgarage",
        "paras": [
            "Das Gebäude besteht aus Erdgeschoss, fünf Obergeschossen und einer Tiefgarage in Stahlbetonbauweise. "
            "Die Bruttogrundfläche beträgt 9.720 m²; alle Maße in Millimetern, soweit nicht anders angegeben.",
            "Für Stützen und Wände ist Beton der Festigkeitsklasse C30/37, für Decken C25/30 vorzusehen. "
            "Betonstahl B500B; die Betondeckung beträgt mindestens 35 mm, in der Tiefgarage 45 mm.",
            "Der Auftragnehmer hat vor Baubeginn sämtliche Maße und Höhen vor Ort zu prüfen. "
            "Widersprüche zwischen Architekten- und Tragwerksplänen sind der Bauleitung unverzüglich zu melden.",
        ],
        "table": [
            ["Pos.", "Bezeichnung", "Menge", "Bemerkung"],
            ["T-101", "Stahl-Brandschutztür T30", "14", "Mit Obentürschließer"],
            ["F-204", "Aluminium-Drehkippfenster", "66", "Dreifachverglasung"],
            ["AZ-01", "Personenaufzug", "2", "Tragkraft 1.000 kg"],
            ["RWA-3", "Rauchabzugsklappe", "5", "Fernauslösung"],
        ],
        "labels": [
            "GRUNDRISS ERDGESCHOSS M 1:100", "EINGANGSHALLE", "EMPFANG", "BESPRECHUNG", "LAGER",
            "TECHNIKRAUM", "TREPPENHAUS", "FLUR", "GROSSRAUMBÜRO", "BARRIEREFREIES WC", "OKFF ±0,00",
            "3600", "7200", "Abwasserleitung DN 100", "Brandabschnittsgrenze", "Installationsschacht",
            "Rampe 6 % Gefälle", "Hinweis: Wandstärken 24 cm, sofern nicht anders angegeben",
            "Siehe Tragwerksplan S-205", "Plan-Nr. A-101 Index C", "Gezeichnet", "Geprüft",
            "Freigegeben", "Datum 30.11.2026", "Maßstab 1:100",
        ],
    },
    "es": {
        "font": "latin",
        "title": "Memoria descriptiva - Edificio de oficinas",
        "paras": [
            "El edificio consta de planta baja y ocho plantas de hormigón armado, con una superficie construida "
            "de 10.240 m². Todas las cotas se expresan en milímetros, salvo indicación contraria.",
            "El hormigón de pilares y muros será HA-30/B/20/IIa; el de forjados y vigas, HA-25. "
            "El acero de armaduras será B500S, con un recubrimiento mínimo de 30 mm.",
            "El contratista comprobará en obra todas las cotas y niveles antes del inicio de los trabajos. "
            "Cualquier discrepancia entre los planos de arquitectura y de estructura se comunicará a la dirección facultativa.",
        ],
        "table": [
            ["Ref.", "Descripción", "Cant.", "Observaciones"],
            ["P-101", "Puerta cortafuegos metálica", "20", "EI2 60-C5"],
            ["V-204", "Ventana de aluminio abatible", "84", "Doble acristalamiento"],
            ["ASC-1", "Ascensor de pasajeros", "3", "Carga 800 kg"],
            ["CH-02", "Compuerta cortafuegos", "12", "Rearme manual"],
        ],
        "labels": [
            "PLANTA BAJA E 1:100", "VESTÍBULO", "RECEPCIÓN", "SALA DE REUNIONES", "ALMACÉN",
            "CUARTO DE INSTALACIONES", "NÚCLEO DE ESCALERA", "PASILLO", "OFICINA DIÁFANA",
            "ASEO ACCESIBLE", "N.P.T. ±0,00", "3600", "7200", "Bajante PVC Ø110",
            "Límite de sector de incendio", "Patinillo", "Rampa 8 %",
            "Nota: tabiques de 100 mm salvo indicación", "Ver plano de estructura E-205",
            "Plano n.º A-101 rev. C", "Dibujado", "Revisado", "Aprobado", "Fecha 30/11/2026",
            "Escala 1:100",
        ],
    },
    "ru": {
        "font": "latin",
        "title": "Пояснительная записка - Административное здание",
        "paras": [
            "Здание запроектировано девятиэтажным с монолитным железобетонным каркасом, общая площадь "
            "составляет 11 380 м². Все размеры указаны в миллиметрах, если не оговорено иное.",
            "Класс бетона колонн и стен принят B30, перекрытий и балок - B25. Арматура класса А500С, "
            "защитный слой бетона для колонн 40 мм, для плит перекрытия 25 мм.",
            "До начала работ подрядчик обязан проверить на месте все размеры и отметки. "
            "О любых расхождениях между архитектурными и конструктивными чертежами следует сообщить проектировщику.",
        ],
        "table": [
            ["Марка", "Наименование", "Кол.", "Примечание"],
            ["Д-101", "Дверь стальная противопожарная", "16", "EI 60, с доводчиком"],
            ["О-204", "Окно алюминиевое поворотное", "70", "Двухкамерный стеклопакет"],
            ["Л-1", "Лифт пассажирский", "2", "Грузоподъёмность 1000 кг"],
            ["КПД-3", "Клапан дымоудаления", "8", "С электроприводом"],
        ],
        "labels": [
            "ПЛАН 1-ГО ЭТАЖА М 1:100", "ВЕСТИБЮЛЬ", "ОХРАНА", "ПЕРЕГОВОРНАЯ", "КЛАДОВАЯ",
            "ВЕНТКАМЕРА", "ЛЕСТНИЧНАЯ КЛЕТКА", "КОРИДОР", "ОФИС", "САНУЗЕЛ ДЛЯ МГН", "Отм. ±0,000",
            "3600", "7200", "Канализация К1 Ø110", "Граница пожарного отсека", "Шахта коммуникаций",
            "Пандус уклон 1:12", "Примечание: толщина перегородок 120 мм", "См. лист КЖ-05",
            "Лист АР-101 изм. 3", "Разработал", "Проверил", "Утвердил", "Дата 30.11.2026",
            "Масштаб 1:100",
        ],
    },
    "ar": {
        "font": "arabic",
        "title": "المواصفات العامة لمبنى إداري",
        "paras": [
            "يتكون المبنى من طابق أرضي وستة طوابق بهيكل من الخرسانة المسلحة، بمساحة إجمالية تبلغ 7800 متر مربع. "
            "جميع الأبعاد بالمليمتر ما لم يذكر خلاف ذلك.",
            "تكون مقاومة الخرسانة للأعمدة والجدران 30 ميغاباسكال وللبلاطات 25 ميغاباسكال. "
            "يستخدم حديد التسليح من الدرجة B500 بغطاء خرساني لا يقل عن 30 مم.",
            "على المقاول التحقق من جميع الأبعاد والمناسيب في الموقع قبل بدء الأعمال، "
            "وإبلاغ المهندس المشرف فورا عن أي تعارض بين المخططات المعمارية والإنشائية.",
        ],
        "table": [
            ["الرمز", "الوصف", "العدد", "ملاحظات"],
            ["D-101", "باب معدني مقاوم للحريق", "12", "60 دقيقة"],
            ["W-204", "نافذة ألمنيوم", "40", "زجاج مزدوج"],
            ["L-01", "مصعد ركاب", "2", "حمولة 1000 كغ"],
            ["S-03", "ستارة مقاومة للحريق", "3", "تشغيل آلي"],
        ],
        "labels": [
            "مسقط الطابق الأرضي 1:100", "المدخل الرئيسي", "الاستقبال", "قاعة الاجتماعات", "مخزن",
            "غرفة الكهرباء", "بيت الدرج", "ممر", "مكاتب", "دورة مياه", "منسوب 0.00", "3600", "7200",
            "ماسورة صرف 110 مم", "حد منطقة الحريق", "مجرى الخدمات", "منحدر بميل 1:12",
            "ملاحظة: سماكة الجدران 200 مم", "انظر المخطط الإنشائي S-205", "رقم اللوحة A-101",
            "رسم", "تدقيق", "اعتماد", "التاريخ 2026/11/30",
        ],
    },
}
