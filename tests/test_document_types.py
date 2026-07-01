"""簡易水保申報書欄位 schema 契約測試。

`SIMPLE_SOIL_WATER_FIELDS` 是 AI prompt、解析結果、申報書渲染三條下游的單一事實
來源。這些測試把「schema 長什麼樣」釘成契約：任何新增/刪除/改名/款次重排都會讓
測試紅，而不是只在「欄位總數改變」時才被攔（114 年版改版正是沿用 key 但變更語意、
總數不變的那類改動，數量斷言守不住）。
"""

from src.services.document_types import FORM_VERSION, SIMPLE_SOIL_WATER_FIELDS

# 依 order 排列的完整 34 欄 (name, type, group)。改 schema 必須同步改這份預期。
EXPECTED_FIELDS = [
    ("report_date", "text", "basic_info"),
    ("receiving_agency", "text", "basic_info"),
    ("plan_name", "text", "basic_info"),
    ("case_number", "text", "basic_info"),
    ("obligor_name", "text", "obligor_info"),
    ("obligor_id", "text", "obligor_info"),
    ("obligor_phone", "text", "obligor_info"),
    ("obligor_address", "text", "obligor_info"),
    ("plan_area", "text", "location_info"),
    ("land_use_zone", "text", "location_info"),
    ("land_parcels", "table", "location_info"),
    ("land_ownership", "text", "location_info"),
    ("dev_type_farm_road", "boolean", "development_type"),
    ("dev_type_slope_work", "boolean", "development_type"),
    ("dev_type_indigenous_mining", "boolean", "development_type"),
    ("dev_type_quarry", "boolean", "development_type"),
    ("dev_type_existing_road", "boolean", "development_type"),
    ("dev_type_other_road", "boolean", "development_type"),
    ("dev_type_trail", "boolean", "development_type"),
    ("dev_type_agri_facility", "boolean", "development_type"),
    ("dev_type_building", "boolean", "development_type"),
    ("dev_type_park_etc", "boolean", "development_type"),
    ("dev_type_stockpile", "boolean", "development_type"),
    ("dev_type_other_excavation", "boolean", "development_type"),
    ("dev_type_other", "boolean", "development_type"),
    ("scale_details", "table", "development_scale"),
    ("cut_fill_total", "text", "development_scale"),
    ("no_violation", "boolean", "checklist"),
    ("no_special_conservation_area", "boolean", "checklist"),
    ("no_national_park", "boolean", "checklist"),
    ("no_reservoir_watershed", "boolean", "checklist"),
    ("no_other_restrictions", "boolean", "checklist"),
    ("conditions_notes", "text", "approval_info"),
    ("facilities", "table", "facilities"),
]

# 114 年版開發種類 13 款 key→款次標籤。label 會 denormalize 進 DB 並印上申報書，
# 款次重排（109→114 那類改動）必須被攔。
EXPECTED_DEV_TYPE_LABELS = {
    "dev_type_farm_road": "一、修築農路",
    "dev_type_slope_work": "二、整坡作業",
    "dev_type_indigenous_mining": "三、原住民採取礦物",
    "dev_type_quarry": "四、採取土石",
    "dev_type_existing_road": "五、改善或維護既有鐵路、公路或農路",
    "dev_type_other_road": "六、修建其他道路",
    "dev_type_trail": "七、修建步道",
    "dev_type_agri_facility": "八、農作產銷設施等開發建築用地",
    "dev_type_building": "九、開發建築用地",
    "dev_type_park_etc": "十、設置公園、墳墓、運動場地",
    "dev_type_stockpile": "十一、堆積土石",
    "dev_type_other_excavation": "十二、其他開挖整地",
    "dev_type_other": "十三、其他法令規定",
}


def test_field_count_is_34():
    """114 年版簡易水保申報書共 34 欄。"""
    assert len(SIMPLE_SOIL_WATER_FIELDS) == 34


def test_field_names_exact_set():
    """欄位 name 集合須與預期完全一致（攔改名/新增/刪除）。"""
    actual = {f["name"] for f in SIMPLE_SOIL_WATER_FIELDS}
    expected = {name for name, _, _ in EXPECTED_FIELDS}
    assert actual == expected


def test_field_name_type_group_in_order():
    """依 order 排序後，每欄的 (name, type, group) 須與預期逐一吻合。"""
    actual = [
        (f["name"], f["type"], f["group"])
        for f in sorted(SIMPLE_SOIL_WATER_FIELDS, key=lambda f: f["order"])
    ]
    assert actual == EXPECTED_FIELDS


def test_order_is_sequential_and_unique():
    """order 為 1..34 連續且不重複。"""
    orders = sorted(f["order"] for f in SIMPLE_SOIL_WATER_FIELDS)
    assert orders == list(range(1, 35))


def test_every_field_has_required_attributes():
    """每欄須具備 name/type/group/order/label/description。"""
    for f in SIMPLE_SOIL_WATER_FIELDS:
        for attr in ("name", "type", "group", "order", "label", "description"):
            assert attr in f and f[attr] not in (None, ""), f"{f.get('name')} 缺 {attr}"


def test_development_type_key_label_map():
    """開發種類 13 款 key→款次標籤須與 114 年版完全一致。"""
    actual = {
        f["name"]: f["label"]
        for f in SIMPLE_SOIL_WATER_FIELDS
        if f["group"] == "development_type"
    }
    assert actual == EXPECTED_DEV_TYPE_LABELS


def test_form_version_is_114():
    """欄位定義對齊的書表版本為 114 年版。"""
    assert FORM_VERSION == "114"


def test_get_dev_type_fields_derives_13_in_order():
    """衍生器回傳 13 款 (name, label)，依 order，與手抄清單等價。"""
    from src.services.document_types import get_dev_type_fields

    result = get_dev_type_fields()
    expected = [
        (n, EXPECTED_DEV_TYPE_LABELS[n])
        for n, _t, g in EXPECTED_FIELDS
        if g == "development_type"
    ]
    assert result == expected
    assert len(result) == 13


def test_get_checklist_fields_derives_5_in_order():
    """衍生器回傳 5 項檢核事項 (name, label)，依 order。"""
    from src.services.document_types import get_checklist_fields

    result = get_checklist_fields()
    names = [name for name, _label in result]
    assert names == [
        "no_violation",
        "no_special_conservation_area",
        "no_national_park",
        "no_reservoir_watershed",
        "no_other_restrictions",
    ]
    assert all(label for _name, label in result)
