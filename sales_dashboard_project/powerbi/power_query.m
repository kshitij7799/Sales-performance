// Power Query (M) - Home > Transform data > New source > Blank query > Advanced editor
// 1) Create a parameter  ProjectFolder  (Text) = full path of this project folder,
//    e.g.  C:\Users\you\sales_dashboard_project
// 2) Paste the query below and name it  sales_clean

let
    Source = Csv.Document(
        File.Contents(ProjectFolder & "\data\processed\sales_clean.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(
        Promoted,
        {
            {"row_id", Int64.Type}, {"date", type date}, {"year", Int64.Type},
            {"quarter", type text}, {"month", Int64.Type}, {"month_name", type text},
            {"year_month", type text}, {"region", type text}, {"rep_alias", type text},
            {"product_id", type text}, {"category", type text}, {"units_sold", Int64.Type},
            {"unit_price", type number}, {"revenue", type number}, {"discount_pct", type number},
            {"discount_amount", type number}, {"net_revenue", type number}, {"target", type number},
            {"variance", type number}, {"achievement_pct", type number},
            {"target_met", type logical}, {"anomaly_flag", type logical}, {"anomaly_type", type text}
        },
        "en-US"
    ),
    NoNulls = Table.SelectRows(Typed, each [revenue] <> null and [date] <> null)
in
    NoNulls
