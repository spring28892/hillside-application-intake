"""文件類型定義模組。

定義各類文件的欄位定義、分組標籤、Gemini 提示詞模板。
目前支援：簡易水土保持申報書 (simple_soil_water)
未來擴充：水土保持計畫 (soil_water_plan)
"""

import json
from typing import Any

# 目前欄位定義對齊的官方書表版本（民國年）。
# 114 年版改版時部分 field_name 沿用但語意變更（如 dev_type_park_etc 原含原民採礦），
# ParsedData.form_version 以此標記，讓申報書產製等消費端能區分新舊資料。
FORM_VERSION = "114"

# =============================================================================
# 分組定義（顯示順序與中文標題）
# =============================================================================

FIELD_GROUPS = {
    "simple_soil_water": {
        "basic_info": {"label": "基本資訊", "order": 1},
        "obligor_info": {"label": "義務人資訊", "order": 2},
        "location_info": {"label": "實施地點", "order": 3},
        "development_type": {"label": "開發種類", "order": 4},
        "development_scale": {"label": "開發規模", "order": 5},
        "checklist": {"label": "檢核事項", "order": 6},
        "approval_info": {"label": "核定資訊", "order": 7},
        "facilities": {"label": "水土保持設施", "order": 8},
    },
}

# =============================================================================
# 欄位定義（簡易水土保持申報書）
# =============================================================================

SIMPLE_SOIL_WATER_FIELDS: list[dict[str, Any]] = [
    # === 基本資訊 ===
    {
        "name": "report_date",
        "type": "text",
        "label": "申報日期",
        "group": "basic_info",
        "order": 1,
        "description": "申報日期，民國格式（如「113年4月8日」）",
    },
    {
        "name": "receiving_agency",
        "type": "text",
        "label": "受理機關",
        "group": "basic_info",
        "order": 2,
        "description": "受理機關名稱（如「○○縣政府」）",
    },
    {
        "name": "plan_name",
        "type": "text",
        "label": "計畫名稱",
        "group": "basic_info",
        "order": 3,
        "description": "完整的計畫名稱/案名",
    },
    {
        "name": "case_number",
        "type": "text",
        "label": "案件編號",
        "group": "basic_info",
        "order": 4,
        "description": "案件編號（可能為空白）",
    },
    # === 義務人資訊 ===
    {
        "name": "obligor_name",
        "type": "text",
        "label": "姓名或名稱",
        "group": "obligor_info",
        "order": 5,
        "description": "水土保持義務人的姓名或公司名稱",
    },
    {
        "name": "obligor_id",
        "type": "text",
        "label": "身分證統一編號",
        "group": "obligor_info",
        "order": 6,
        "description": "國民身分證統一編號或營利事業統一編號",
    },
    {
        "name": "obligor_phone",
        "type": "text",
        "label": "電話",
        "group": "obligor_info",
        "order": 7,
        "description": "義務人聯絡電話",
    },
    {
        "name": "obligor_address",
        "type": "text",
        "label": "住居所或營業所",
        "group": "obligor_info",
        "order": 8,
        "description": "義務人的住居所或營業所地址",
    },
    # === 實施地點 ===
    {
        "name": "plan_area",
        "type": "text",
        "label": "計畫面積（公頃）",
        "group": "location_info",
        "order": 9,
        "description": "計畫面積，單位為公頃",
    },
    {
        "name": "land_use_zone",
        "type": "text",
        "label": "使用編定別",
        "group": "location_info",
        "order": 10,
        "description": "使用編定別（如「農牧用地」）",
    },
    {
        "name": "land_parcels",
        "type": "table",
        "label": "土地座落",
        "group": "location_info",
        "order": 11,
        "description": "土地座落明細，回傳 JSON 陣列，每筆包含 county(縣市)、town(鄉鎮市區)、section(地段)、lot_number(地號)、area(面積)、ownership(權屬)。縣市和鄉鎮市區請從表單中的地址或土地座落欄位擷取。如無法拆分為多筆，整段文字放入第一筆的 section 欄位即可。",
        "meta": {
            "columns": [
                {"key": "county", "label": "縣市"},
                {"key": "town", "label": "鄉鎮市區"},
                {"key": "section", "label": "地段"},
                {"key": "lot_number", "label": "地號"},
                {"key": "area", "label": "面積"},
                {"key": "ownership", "label": "權屬"},
            ]
        },
    },
    {
        "name": "land_ownership",
        "type": "text",
        "label": "土地權屬",
        "group": "location_info",
        "order": 12,
        "description": "土地權屬概述（如「王小明、方子維」或「國有財產署」）",
    },
    # === 開發種類（114 年版 13 款勾選；審核監督辦法§3） ===
    # 注意：不同年版款次編號不同（如 109/111 年版僅 10 款、原住民採礦併於公園款）。
    # 擷取舊申報書時依「項目文字內容」判斷勾選，勿僅比對款次編號。
    {
        "name": "dev_type_farm_road",
        "type": "boolean",
        "label": "一、修築農路",
        "group": "development_type",
        "order": 13,
        "description": "是否勾選「從事農、林、漁、牧地之開發利用所需之修築農路」（114年版第一款；路基寬度未滿4公尺且長度未滿500公尺）",
    },
    {
        "name": "dev_type_slope_work",
        "type": "boolean",
        "label": "二、整坡作業",
        "group": "development_type",
        "order": 14,
        "description": "是否勾選「從事農、林、漁、牧地之開發利用所需之整坡作業」（114年版第二款；開挖整地面積未滿1公頃）",
    },
    {
        "name": "dev_type_indigenous_mining",
        "type": "boolean",
        "label": "三、原住民採取礦物",
        "group": "development_type",
        "order": 15,
        "description": "是否勾選「原住民在原住民族地區依原住民族基本法第十九條規定採取礦物」（114年版第三款；開挖整地面積未滿1,000平方公尺。舊年版可能併在「設置公園、墳墓、運動場地」款內）",
    },
    {
        "name": "dev_type_quarry",
        "type": "boolean",
        "label": "四、採取土石",
        "group": "development_type",
        "order": 16,
        "description": "是否勾選「採取土石」（114年版第四款；土石方未滿30立方公尺。舊年版為第八款）",
    },
    {
        "name": "dev_type_existing_road",
        "type": "boolean",
        "label": "五、改善或維護既有鐵路、公路或農路",
        "group": "development_type",
        "order": 17,
        "description": "是否勾選「改善或維護既有之鐵路、公路或農路」（114年版第五款；拓寬路基或改變路線之路基總面積未滿2,000平方公尺。舊年版為第四款）",
    },
    {
        "name": "dev_type_other_road",
        "type": "boolean",
        "label": "六、修建其他道路",
        "group": "development_type",
        "order": 18,
        "description": "是否勾選「修建鐵路、公路、農路以外之其他道路」（114年版第六款；路基寬度未滿4公尺且路基總面積未滿2,000平方公尺。舊年版為第三款）",
    },
    {
        "name": "dev_type_trail",
        "type": "boolean",
        "label": "七、修建步道",
        "group": "development_type",
        "order": 19,
        "description": "是否勾選「修建步道」（114年版第七款；路基寬度未滿4公尺且開挖整地面積未滿2,000平方公尺。舊年版無此獨立款）",
    },
    {
        "name": "dev_type_agri_facility",
        "type": "boolean",
        "label": "八、農作產銷設施等開發建築用地",
        "group": "development_type",
        "order": 20,
        "description": "是否勾選「農作產銷設施之農業生產設施、林業設施之林業經營設施或畜牧設施之養畜設施、養禽設施、孵化場（室）設施、青貯設施之開發建築用地」（114年版第八款；建築面積及其他開挖整地面積合計未滿1公頃。舊年版為第六款）",
    },
    {
        "name": "dev_type_building",
        "type": "boolean",
        "label": "九、開發建築用地",
        "group": "development_type",
        "order": 21,
        "description": "是否勾選「前款以外之開發建築用地」（114年版第九款；建築面積及其他開挖整地面積合計未滿500平方公尺。舊年版為第五款）",
    },
    {
        "name": "dev_type_park_etc",
        "type": "boolean",
        "label": "十、設置公園、墳墓、運動場地",
        "group": "development_type",
        "order": 22,
        "description": "是否勾選「設置公園、墳墓、運動場地」（114年版第十款；開挖整地面積未滿1,000平方公尺。舊年版為第九款且含原住民採礦/其他開挖整地）",
    },
    {
        "name": "dev_type_stockpile",
        "type": "boolean",
        "label": "十一、堆積土石",
        "group": "development_type",
        "order": 23,
        "description": "是否勾選「堆積土石」（114年版第十一款。舊年版為第七款）",
    },
    {
        "name": "dev_type_other_excavation",
        "type": "boolean",
        "label": "十二、其他開挖整地",
        "group": "development_type",
        "order": 24,
        "description": "是否勾選「其他開挖整地」（114年版第十二款；開挖整地面積未滿1,000平方公尺。舊年版無此獨立款）",
    },
    {
        "name": "dev_type_other",
        "type": "boolean",
        "label": "十三、其他法令規定",
        "group": "development_type",
        "order": 25,
        "description": "是否勾選「其他法令規定，得以簡易水土保持申報書代替者」（114年版第十三款。舊年版為第十款）",
    },
    # === 開發規模 ===
    {
        "name": "scale_details",
        "type": "table",
        "label": "開發規模明細",
        "group": "development_scale",
        "order": 26,
        "description": "開發規模明細表，回傳 JSON 陣列，每筆包含 item(項目名稱)、value(數值)、unit(單位)。只擷取有填寫數值的項目。範例：[{\"item\":\"農業整坡作業\",\"value\":\"0.43\",\"unit\":\"公頃\"},{\"item\":\"開發建築用地-建築面積\",\"value\":\"1590\",\"unit\":\"平方公尺\"}]",
        "meta": {
            "columns": [
                {"key": "item", "label": "項目"},
                {"key": "value", "label": "數值"},
                {"key": "unit", "label": "單位"},
            ]
        },
    },
    {
        "name": "cut_fill_total",
        "type": "text",
        "label": "挖填方總和",
        "group": "development_scale",
        "order": 27,
        "description": "挖、填方總和（如「194.47+194.47=388.94立方公尺」）",
    },
    # === 檢核事項（5 項勾選） ===
    {
        "name": "no_violation",
        "type": "boolean",
        "label": "無違規開發情形",
        "group": "checklist",
        "order": 28,
        "description": "「申請開發基地內土地無違規開發情形？」是否勾選「是」",
    },
    {
        "name": "no_special_conservation_area",
        "type": "boolean",
        "label": "無座落於特定水土保持區",
        "group": "checklist",
        "order": 29,
        "description": "「申請開發基地內土地無座落於特定水土保持區？」是否勾選「是」",
    },
    {
        "name": "no_national_park",
        "type": "boolean",
        "label": "無座落於國家公園範圍內",
        "group": "checklist",
        "order": 30,
        "description": "「申請開發基地內土地無座落於國家公園範圍內？」是否勾選「是」",
    },
    {
        "name": "no_reservoir_watershed",
        "type": "boolean",
        "label": "無座落於水庫集水區範圍內",
        "group": "checklist",
        "order": 31,
        "description": "「申請開發基地內土地無座落於水庫集水區範圍內？」是否勾選「是」",
    },
    {
        "name": "no_other_restrictions",
        "type": "boolean",
        "label": "無其他法令禁止或限制",
        "group": "checklist",
        "order": 32,
        "description": "「申請開發基地無其他法令禁止或限制開發者？」是否勾選「是」",
    },
    # === 核定資訊 ===
    {
        "name": "conditions_notes",
        "type": "text",
        "label": "附款或注意事項",
        "group": "approval_info",
        "order": 33,
        "description": "附款或注意事項內容，包含核定公文字號（如「113年4月29日府水保字第1130065946號」）",
    },
    # === 水土保持設施 ===
    {
        "name": "facilities",
        "type": "table",
        "label": "水土保持設施明細表",
        "group": "facilities",
        "order": 34,
        "description": "水土保持設施明細表，回傳 JSON 陣列，每筆包含 item_no(項次)、facility_name(設施名稱)、location(位置或編號)、design_quantity(設計數量)、design_dimensions(設計尺寸)、remarks(備註)",
        "meta": {
            "columns": [
                {"key": "item_no", "label": "項次"},
                {"key": "facility_name", "label": "設施名稱"},
                {"key": "location", "label": "位置或編號"},
                {"key": "design_quantity", "label": "設計數量"},
                {"key": "design_dimensions", "label": "設計尺寸"},
                {"key": "remarks", "label": "備註"},
            ]
        },
    },
]


# =============================================================================
# 文件類型註冊表
# =============================================================================

DOCUMENT_TYPES: dict[str, dict[str, Any]] = {
    "simple_soil_water": {
        "name": "簡易水土保持申報書",
        "fields": SIMPLE_SOIL_WATER_FIELDS,
        "groups": FIELD_GROUPS["simple_soil_water"],
    },
}


def get_document_type_config(document_type: str) -> dict[str, Any]:
    """取得指定文件類型的設定。

    Args:
        document_type: 文件類型識別碼。

    Returns:
        文件類型設定字典。

    Raises:
        ValueError: 不支援的文件類型。
    """
    if document_type not in DOCUMENT_TYPES:
        raise ValueError(
            f"不支援的文件類型: {document_type}。"
            f"支援的類型: {list(DOCUMENT_TYPES.keys())}"
        )
    return DOCUMENT_TYPES[document_type]


def get_fields_for_type(document_type: str) -> list[dict[str, Any]]:
    """取得指定文件類型的欄位定義列表。"""
    config = get_document_type_config(document_type)
    return config["fields"]


def get_groups_for_type(document_type: str) -> dict[str, dict[str, Any]]:
    """取得指定文件類型的分組定義。"""
    config = get_document_type_config(document_type)
    return config["groups"]


def get_field_meta_json(field: dict[str, Any]) -> str | None:
    """取得欄位的 meta JSON 字串（用於 table 欄位的 columns 定義等）。"""
    meta = field.get("meta")
    if meta:
        return json.dumps(meta, ensure_ascii=False)
    return None


def _fields_in_group(group: str) -> list[tuple[str, str]]:
    """取某分組的 (field_name, label)，依 order 排序。"""
    return [
        (f["name"], f["label"])
        for f in sorted(SIMPLE_SOIL_WATER_FIELDS, key=lambda f: f["order"])
        if f["group"] == group
    ]


def get_dev_type_fields() -> list[tuple[str, str]]:
    """114 年版開發種類 13 款 (field_name, 款次標籤)，依 order。

    產製器用此衍生開發種類勾選清單，取代手抄常數（避免 schema 改版後漂移）。
    """
    return _fields_in_group("development_type")


def get_checklist_fields() -> list[tuple[str, str]]:
    """檢核事項 5 項 (field_name, 問句標籤)，依 order。"""
    return _fields_in_group("checklist")
