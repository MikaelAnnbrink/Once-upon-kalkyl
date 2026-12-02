import streamlit as st
import streamlit.components.v1 as components
import pandas as pd

PANTONE_121 = "#FFC845"
INK = "#2B2B2B"

st.set_page_config(
    page_title="Kostnads- och volymöversikt",
    page_icon="📊",
    layout="wide",
)

st.markdown(
    f"""
    <style>
    h1 {{
        border-bottom: 5px solid {PANTONE_121};
        padding-bottom: 6px;
    }}
    h3 {{
        border-left: 6px solid {PANTONE_121};
        padding-left: 10px;
    }}
    div[data-testid="stMetric"] {{
        background: #FFF8E1;
        border-left: 6px solid {PANTONE_121};
        padding: 12px 14px;
        border-radius: 8px;
    }}
    .heart {{
        color: {PANTONE_121};
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    '# Kostnads- och volymöversikt <span class="heart">♥</span>',
    unsafe_allow_html=True,
)
st.write(
    "Ladda upp en Excel-fil för att beräkna kostnader för Böcker, "
    "Photo Prints och Frakter, samt antal produkter per produkttyp."
)

uploaded_file = st.file_uploader(
    "Välj Excel-fil",
    type=["xlsx", "xls"],
)

if uploaded_file is None:
    st.info("Ladda upp en Excel-fil för att börja.")
    st.stop()

try:
    df = pd.read_excel(uploaded_file, sheet_name=0)
except Exception as error:
    st.error(f"Kunde inte läsa Excel-filen: {error}")
    st.stop()

required_columns = [
    "OrderLineProductName",
    "QuantityOrdered",
    "RowTotal",
]

missing_columns = [
    column for column in required_columns
    if column not in df.columns
]

if missing_columns:
    st.error(
        "Saknade kolumner i Excel-filen: "
        + ", ".join(missing_columns)
    )
    st.stop()

product_name = df["OrderLineProductName"].astype(str)
quantity = pd.to_numeric(
    df["QuantityOrdered"],
    errors="coerce",
).fillna(0)

cost = pd.to_numeric(
    df["RowTotal"],
    errors="coerce",
).fillna(0)


def contains(text):
    return product_name.str.contains(
        text,
        case=False,
        regex=False,
    )


books = contains("cover")
photo_prints = contains("Photo Prints")

freight = (
    contains("BRING")
    | contains("Frakt - order")
    | contains("MyPack")
    | contains("Postnord")
    | contains("Returfrakt")
    | contains("Varubrev")
)

freight_rows = int(freight.sum())

segment = pd.Series("", index=df.index)
segment[books] = "Böcker"
segment[photo_prints] = "Photo Prints"
segment[freight] = "Frakter"

unmatched = df[segment == ""]

if len(unmatched) > 0:
    st.error(
        f"Varning: {len(unmatched)} rader matchar inget segment. "
        "Kontrollera OrderLineId och produktnamn nedan."
    )

    st.dataframe(
        unmatched[["OrderLineId", "OrderLineProductName"]],
        use_container_width=True,
        hide_index=True,
    )

segment_costs = (
    df.assign(segment=segment)
    .groupby("segment")["RowTotal"]
    .sum()
)

segment_row_counts = segment[segment != ""].value_counts()

total_cost = cost.sum()
segment_total = segment_costs.sum()

if abs(total_cost - segment_total) > 0.01:
    st.error(
        "Varning: segmentkostnaderna summerar till "
        f"{segment_total:,.2f} kr, men total kostnad i kolumn AT är "
        f"{total_cost:,.2f} kr. Avvikelse: "
        f"{total_cost - segment_total:,.2f} kr."
    )
else:
    st.success(
        "Kontroll OK: segmentkostnaderna summerar exakt "
        "till total kostnaden."
    )

col1, col2, col3, col4, col5 = st.columns(5)

col1.metric(
    "Böcker",
    f"{segment_costs.get('Böcker', 0):,.2f} kr",
)

col2.metric(
    "Photo Prints",
    f"{segment_costs.get('Photo Prints', 0):,.2f} kr",
)

col3.metric(
    "Frakter",
    f"{segment_costs.get('Frakter', 0):,.2f} kr",
)

col4.metric(
    "Total kostnad",
    f"{total_cost:,.2f} kr",
)

col5.metric(
    "Antal fraktrader",
    freight_rows,
)

st.subheader("Kostnadsfördelning")

segment_table = pd.DataFrame(
    {
        "Segment": segment_costs.index,
        "Kostnad": segment_costs.values,
    }
)

segment_table["Andel"] = (
    segment_table["Kostnad"] / total_cost
)

segment_table["Antal rader"] = (
    segment_table["Segment"]
    .map(segment_row_counts)
    .fillna(0)
    .astype(int)
)

st.dataframe(
    segment_table.style.format(
        {
            "Kostnad": "{:,.2f} kr",
            "Andel": "{:.1%}",
            "Antal rader": "{:,}",
        }
    ),
    use_container_width=True,
    hide_index=True,
)

st.subheader("Antal produkter per produkttyp")

product_types = [
    "Hard Cover 200x200",
    "Hard Cover 200x200 Silk",
    "Hard Cover 270x270",
    "Hard Cover 270x270 Silk",
    "Soft Cover 200x200",
    "Soft Cover 200x200 Silk",
    "Photo Prints Gloss",
    "Photo Prints Matt",
]

product_counts = []

for product_type in product_types:
    count = int(
        quantity[product_name == product_type].sum()
    )

    product_counts.append(
        {
            "Produkttyp": product_type,
            "Antal produkter": count,
        }
    )

counts_table = pd.DataFrame(product_counts)

total_products = counts_table["Antal produkter"].sum()

counts_table["Andel"] = (
    counts_table["Antal produkter"] / total_products
    if total_products > 0
    else 0
)

rows_html = ""

for _, row in counts_table.iterrows():
    value = int(row["Antal produkter"])
    rows_html += (
        "<tr>"
        f"<td>{row['Produkttyp']}</td>"
        f"<td class='num'>{value:,}".replace(",", " ")
        + f"<button class='copy' title='Kopiera' "
        f"onclick='copyValue(this, \"{value}\")'>&#x2398;</button></td>"
        f"<td class='num'>{row['Andel']:.1%}</td>"
        "</tr>"
    )

table_html = f"""
<style>
  body {{ font-family: sans-serif; margin: 0; color: {INK}; }}
  table {{ width: 100%; border-collapse: collapse; }}
  th {{
    text-align: left;
    background: #FFF8E1;
    border-bottom: 3px solid {PANTONE_121};
    padding: 8px 10px;
    font-size: 14px;
  }}
  td {{
    padding: 8px 10px;
    border-bottom: 1px solid #eee;
    font-size: 14px;
  }}
  td.num, th.num {{ text-align: right; }}
  .copy {{
    margin-left: 8px;
    border: 1px solid {PANTONE_121};
    background: #fff;
    color: {INK};
    border-radius: 4px;
    cursor: pointer;
    font-size: 13px;
    padding: 0 6px;
  }}
  .copy:hover {{ background: {PANTONE_121}; }}
</style>
<table>
  <thead>
    <tr>
      <th>Produkttyp</th>
      <th class="num">Antal produkter</th>
      <th class="num">Andel</th>
    </tr>
  </thead>
  <tbody>{rows_html}</tbody>
</table>
<script>
function copyValue(button, text) {{
  var done = function() {{
    var old = button.innerHTML;
    button.innerHTML = "&#10003;";
    setTimeout(function() {{ button.innerHTML = old; }}, 1200);
  }};
  var fallback = function() {{
    var area = document.createElement("textarea");
    area.value = text;
    document.body.appendChild(area);
    area.select();
    document.execCommand("copy");
    document.body.removeChild(area);
    done();
  }};
  if (navigator.clipboard && window.isSecureContext) {{
    navigator.clipboard.writeText(text).then(done).catch(fallback);
  }} else {{
    fallback();
  }}
}}
</script>
"""

components.html(
    table_html,
    height=45 + 38 * len(counts_table),
    scrolling=False,
)

st.bar_chart(
    counts_table.set_index("Produkttyp")["Antal produkter"],
    color=PANTONE_121,
)

st.subheader("Ladda ner resultat")

csv_data = counts_table.to_csv(
    index=False,
    encoding="utf-8-sig",
).encode("utf-8-sig")

st.download_button(
    label="Ladda ner produktvolym som CSV",
    data=csv_data,
    file_name="produktvolym.csv",
    mime="text/csv",
)    
