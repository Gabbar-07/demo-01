import pandas as pd
import plotly.express as px
from sqlalchemy import create_engine, text
import streamlit as st
from streamlit_option_menu import option_menu

st.set_page_config(
    page_title="Flipkart Product Analytics",
    page_icon="🛒",
    layout="wide",
)

DB_URI = (
    "mysql+pymysql://root:Rana%408412@localhost:3306/flipkart_analytics"
)


@st.cache_resource
def get_engine():
  return create_engine(DB_URI, pool_pre_ping=True)


engine = get_engine()


@st.cache_data(ttl=600)
def run_query(query: str, params: dict = None) -> pd.DataFrame:
  with engine.connect() as conn:
    return pd.read_sql(text(query), conn, params=params)


def execute_write(query: str, params: dict = None):
  with engine.begin() as conn:
    conn.execute(text(query), params or {})
  st.cache_data.clear()


def classify_rating(rating: float) -> str:
  if rating >= 4.0:
    return "Excellent"
  elif rating >= 3.0:
    return "Good"
  return "Average"


with st.sidebar:
  st.title("🛒 Flipkart BI")
  selected_page = option_menu(
      menu_title="Navigation",
      options=[
          "Dashboard",
          "Data Explorer",
          "SQL Query Explorer",
          "CRUD Operations",
      ],
      icons=["speedometer2", "search", "terminal", "database-gear"],
      menu_icon="cast",
      default_index=0,
  )

if selected_page == "Dashboard":
  st.title("📊 Executive Product & Market Dashboard")

  try:
    df = run_query("SELECT * FROM flipkart_other_products")
  except Exception as e:
    st.error(f"Database connection error: {e}")
    st.stop()

  if df.empty:
    st.warning(
        "No records found in `flipkart_other_products`. Please load data first."
    )
    st.stop()

  col1, col2, col3, col4 = st.columns(4)
  col1.metric("Total Products", f"{len(df):,}")
  col2.metric("Avg Customer Rating", f"{df['rating'].mean():.2f} ⭐")
  col3.metric("Avg Discount %", f"{df['discount_percentage'].mean():.1f}%")
  col4.metric("Avg Retail Price", f"₹{df['retail_price'].mean():,.0f}")

  st.divider()
  c1, c2 = st.columns((2, 1))
  with c1:
    st.subheader("Top Categories by Product Count")
    cat_counts = (
        df["category"]
        .value_counts()
        .head(10)
        .reset_index()
        .rename(columns={"category": "Category", "count": "Products"})
    )
    fig_cat = px.bar(
        cat_counts,
        x="Products",
        y="Category",
        orientation="h",
        color="Products",
        color_continuous_scale="Blues",
    )
    fig_cat.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig_cat, use_container_width=True)

  with c2:
    st.subheader("Stock Availability")
    stock_counts = df["stock_status"].value_counts().reset_index()
    fig_stock = px.pie(
        stock_counts,
        names="stock_status",
        values="count",
        hole=0.45,
        color_discrete_sequence=px.colors.qualitative.Set2,
    )
    st.plotly_chart(fig_stock, use_container_width=True)

  c3, c4 = st.columns(2)
  with c3:
    st.subheader("Avg Retail vs. Discount Price (Top 8 Categories)")
    top_cats = df["category"].value_counts().head(8).index
    price_comp = (
        df[df["category"].isin(top_cats)]
        .groupby("category")[["retail_price", "discount_price"]]
        .mean()
        .reset_index()
        .melt(id_vars="category", var_name="Price Type", value_name="Amount")
    )
    fig_price = px.bar(
        price_comp,
        x="category",
        y="Amount",
        color="Price Type",
        barmode="group",
    )
    st.plotly_chart(fig_price, use_container_width=True)

  with c4:
    st.subheader("Rating vs. Customer Review Volume")
    fig_scatter = px.scatter(
        df.sample(min(len(df), 1000), random_state=42),
        x="rating",
        y="num_reviews",
        color="rating_category",
        hover_data=["product_name", "brand"],
        opacity=0.7,
    )
    st.plotly_chart(fig_scatter, use_container_width=True)

elif selected_page == "Data Explorer":
  st.title("🔍 Interactive Product Data Explorer")

  df_all = run_query("SELECT * FROM flipkart_other_products")

  with st.expander("Filter Products", expanded=True):
    f1, f2, f3 = st.columns(3)
    selected_cats = f1.multiselect(
        "Category", options=sorted(df_all["category"].dropna().unique())
    )
    selected_brands = f2.multiselect(
        "Brand", options=sorted(df_all["brand"].dropna().unique())
    )
    selected_stock = f3.multiselect(
        "Stock Status", options=sorted(df_all["stock_status"].dropna().unique())
    )

    f4, f5, f6 = st.columns(3)
    selected_sellers = f4.multiselect(
        "Seller", options=sorted(df_all["seller_name"].dropna().unique())
    )
    min_rating = f5.slider("Minimum Rating", 0.0, 5.0, 0.0, 0.1)
    max_price = float(df_all["discount_price"].max() or 100000)
    price_range = f6.slider(
        "Discount Price Range (₹)", 0.0, max_price, (0.0, max_price)
    )

  filtered_df = df_all.copy()
  if selected_cats:
    filtered_df = filtered_df[filtered_df["category"].isin(selected_cats)]
  if selected_brands:
    filtered_df = filtered_df[filtered_df["brand"].isin(selected_brands)]
  if selected_stock:
    filtered_df = filtered_df[filtered_df["stock_status"].isin(selected_stock)]
  if selected_sellers:
    filtered_df = filtered_df[filtered_df["seller_name"].isin(selected_sellers)]

  filtered_df = filtered_df[
      (filtered_df["rating"] >= min_rating)
      & (filtered_df["discount_price"].between(price_range[0], price_range[1]))
  ]

  st.markdown(f"**Showing {len(filtered_df):,} matching products**")
  st.dataframe(filtered_df, use_container_width=True, height=450)

  csv_bytes = filtered_df.to_csv(index=False).encode("utf-8")
  st.download_button(
      label="⬇️ Download Filtered Data as CSV",
      data=csv_bytes,
      file_name="filtered_flipkart_products.csv",
      mime="text/csv",
  )


elif selected_page == "SQL Query Explorer":
  st.title("💻 Business SQL Query Explorer")

  PREDEFINED_QUERIES = {
      "1. Overall Listings & Avg Rating": """
          SELECT COUNT(*) AS total_listings, ROUND(AVG(rating), 2) AS avg_rating
          FROM flipkart_other_products;
      """,
      "2. Retail Price Summary (Min, Max, Avg)": """
          SELECT MIN(retail_price) AS min_price, MAX(retail_price) AS max_price, ROUND(AVG(retail_price), 2) AS avg_price
          FROM flipkart_other_products;
      """,
      "3. High Discount Products (> 30%)": """
          SELECT product_id, product_name, category, retail_price, discount_price, discount_percentage
          FROM flipkart_other_products
          WHERE discount_percentage > 30
          ORDER BY discount_percentage DESC
          LIMIT 50;
      """,
      "4. Top Rated Products (Rating >= 4.0)": """
          SELECT product_id, product_name, brand, category, rating, num_reviews
          FROM flipkart_other_products
          WHERE rating >= 4.0
          ORDER BY rating DESC, num_reviews DESC
          LIMIT 50;
      """,
      "5. Category & Sub-Category Breakdown": """
          SELECT category, sub_category, COUNT(*) AS listing_count
          FROM flipkart_other_products
          GROUP BY category, sub_category
          ORDER BY listing_count DESC;
      """,
      "6. Categories with > 100 Listings (HAVING)": """
          SELECT category, COUNT(*) AS total_listings, ROUND(AVG(discount_percentage), 2) AS avg_discount_pct
          FROM flipkart_other_products
          GROUP BY category
          HAVING COUNT(*) > 100
          ORDER BY total_listings DESC;
      """,
      "7. Brands with > 10 Listings (HAVING)": """
          SELECT brand, COUNT(*) AS total_listings, ROUND(AVG(rating), 2) AS avg_rating
          FROM flipkart_other_products
          WHERE brand != 'Unknown'
          GROUP BY brand
          HAVING COUNT(*) > 10
          ORDER BY total_listings DESC;
      """,
      "8. Top 10 Highest Discount % Products": """
          SELECT product_id, product_name, brand, retail_price, discount_price, discount_percentage
          FROM flipkart_other_products
          ORDER BY discount_percentage DESC
          LIMIT 10;
      """,
      "9. Seller Performance (> 10,000 Total Reviews)": """
          SELECT seller_name, COUNT(*) AS products, ROUND(AVG(rating), 2) AS avg_rating, SUM(num_reviews) AS total_reviews
          FROM flipkart_other_products
          GROUP BY seller_name
          HAVING SUM(num_reviews) > 10000
          ORDER BY total_reviews DESC;
      """,
      "10. Subquery: Above-Average Discount Price": """
          SELECT product_id, product_name, category, discount_price
          FROM flipkart_other_products
          WHERE discount_price > (SELECT AVG(discount_price) FROM flipkart_other_products)
          ORDER BY discount_price DESC
          LIMIT 50;
      """,
      "11. JOIN with Seller Summary View": """
          SELECT p.product_name, p.rating AS product_rating, p.num_reviews, p.stock_status,
                 s.seller_name, s.seller_avg_rating, s.seller_total_reviews
          FROM flipkart_other_products p
          JOIN seller_summary_view s ON p.seller_name = s.seller_name
          ORDER BY s.seller_total_reviews DESC
          LIMIT 50;
      """,
  }

  query_choice = st.selectbox(
      "Choose a Predefined Business Query:", list(PREDEFINED_QUERIES.keys())
  )
  sql_text = st.text_area(
      "SQL Query Editor (You can also run custom SELECT queries):",
      value=PREDEFINED_QUERIES[query_choice].strip(),
      height=140,
  )

  if st.button("▶️ Run Query", type="primary"):
    if not sql_text.strip().lower().startswith("select"):
      st.error(
          "Only SELECT statements are permitted in the SQL Query Explorer."
      )
    else:
      try:
        res_df = run_query(sql_text)
        st.success(f"Returned {len(res_df)} rows.")
        st.dataframe(res_df, use_container_width=True)
      except Exception as e:
        st.error(f"SQL Execution Error: {e}")

elif selected_page == "CRUD Operations":
  st.title("🛠️ Manage Product Records (MySQL CRUD)")

  tab_create, tab_read, tab_update, tab_delete = st.tabs(
      ["➕ Create", "📄 Read", "✏️ Update", "🗑️ Delete"]
  )

  with tab_create:
    st.subheader("Add New Product")
    with st.form("create_form"):
      c1, c2 = st.columns(2)
      new_id = c1.number_input("Product ID (Unique)", min_value=1, step=1)
      new_name = c2.text_input("Product Name")
      new_cat = c1.text_input("Category", value="Electronics")
      new_subcat = c2.text_input("Sub-Category", value="Accessories")
      new_brand = c1.text_input("Brand", value="Generic")
      new_seller = c2.text_input("Seller Name", value="RetailNet")
      new_retail = c1.number_input(
          "Retail Price (₹)", min_value=1.0, value=1000.0
      )
      new_disc = c2.number_input(
          "Discount Price (₹)", min_value=0.0, value=800.0
      )
      new_rating = c1.slider("Rating", 0.0, 5.0, 4.2, 0.1)
      new_reviews = c2.number_input("Number of Reviews", min_value=0, value=10)
      new_stock = st.selectbox(
          "Stock Status", ["In Stock", "Out Of Stock", "Limited Stock"]
      )

      submitted = st.form_submit_button("Insert Product")
      if submitted:
        if not new_name.strip():
          st.error("Product Name is required.")
        elif new_disc > new_retail:
          st.error("Discount price cannot exceed retail price.")
        else:
          disc_amt = round(new_retail - new_disc, 2)
          disc_pct = round((disc_amt / new_retail) * 100, 2)
          rating_cat = classify_rating(new_rating)
          insert_sql = """
              INSERT INTO flipkart_other_products (
                  product_id, product_name, category, sub_category, brand,
                  retail_price, discount_price, discount_percentage,
                  discount_amount, price_difference, rating, num_reviews,
                  seller_name, stock_status, rating_category
              ) VALUES (
                  :product_id, :product_name, :category, :sub_category, :brand,
                  :retail_price, :discount_price, :discount_percentage,
                  :discount_amount, :price_difference, :rating, :num_reviews,
                  :seller_name, :stock_status, :rating_category
              )
          """
          try:
            execute_write(
                insert_sql,
                {
                    "product_id": int(new_id),
                    "product_name": new_name.strip(),
                    "category": new_cat.strip(),
                    "sub_category": new_subcat.strip(),
                    "brand": new_brand.strip(),
                    "retail_price": float(new_retail),
                    "discount_price": float(new_disc),
                    "discount_percentage": disc_pct,
                    "discount_amount": disc_amt,
                    "price_difference": disc_amt,
                    "rating": float(new_rating),
                    "num_reviews": int(new_reviews),
                    "seller_name": new_seller.strip(),
                    "stock_status": new_stock,
                    "rating_category": rating_cat,
                },
            )
            st.success(f"Product ID {new_id} added successfully!")
          except Exception as e:
            st.error(f"Insert failed: {e}")

  with tab_read:
    st.subheader("Lookup Product by ID or Name")
    search_term = st.text_input("Enter Product ID or keyword:")
    if search_term:
      if search_term.isdigit():
        res = run_query(
            "SELECT * FROM flipkart_other_products WHERE product_id = :pid",
            {"pid": int(search_term)},
        )
      else:
        res = run_query(
            "SELECT * FROM flipkart_other_products WHERE product_name LIKE :kw"
            " LIMIT 50",
            {"kw": f"%{search_term}%"},
        )
      st.dataframe(res, use_container_width=True)
  with tab_update :
    st.subheader("Update Existing Product")
    upd_id = st.number_input(
        "Enter Product ID to Update", min_value=1, step=1, key="upd_id"
    )
    existing = run_query(
        "SELECT * FROM flipkart_other_products WHERE product_id = :pid",
        {"pid": int(upd_id)},
    )
    if existing.empty:
      st.info("Enter a valid Product ID above to load its current values.")
    else:
      row = existing.iloc[0]
      with st.form("update_form"):
        u_retail = st.number_input(
            "Retail Price (₹)",
            min_value=1.0,
            value=float(row["retail_price"]),
        )
        u_disc = st.number_input(
            "Discount Price (₹)",
            min_value=0.0,
            value=float(row["discount_price"]),
        )
        u_rating = st.slider(
            "Rating", 0.0, 5.0, float(row["rating"]), 0.1
        )
        stock_opts = ["In Stock", "Out Of Stock", "Limited Stock"]
        curr_idx = (
            stock_opts.index(row["stock_status"])
            if row["stock_status"] in stock_opts
            else 0
        )
        u_stock = st.selectbox("Stock Status", stock_opts, index=curr_idx)

        if st.form_submit_button("Save Changes"):
          if u_disc > u_retail:
            st.error("Discount price cannot exceed retail price.")
          else:
            disc_amt = round(u_retail - u_disc, 2)
            disc_pct = round((disc_amt / u_retail) * 100, 2)
            upd_sql = """
                UPDATE flipkart_other_products
                SET retail_price = :retail_price,
                    discount_price = :discount_price,
                    discount_amount = :discount_amount,
                    price_difference = :price_difference,
                    discount_percentage = :discount_percentage,
                    rating = :rating,
                    rating_category = :rating_category,
                    stock_status = :stock_status
                WHERE product_id = :product_id
            """
            execute_write(
                upd_sql,
                {
                    "retail_price": float(u_retail),
                    "discount_price": float(u_disc),
                    "discount_amount": disc_amt,
                    "price_difference": disc_amt,
                    "discount_percentage": disc_pct,
                    "rating": float(u_rating),
                    "rating_category": classify_rating(u_rating),
                    "stock_status": u_stock,
                    "product_id": int(upd_id),
                },
            )
            st.success(f"Product ID {upd_id} updated!")


  with tab_delete:
    st.subheader("Delete Product Record")
    del_id = st.number_input(
        "Product ID to Delete", min_value=1, step=1, key="del_id"
    )
    if st.button("🗑️ Delete Product", type="primary"):
      check = run_query(
          "SELECT product_id, product_name FROM flipkart_other_products WHERE"
          " product_id = :pid",
          {"pid": int(del_id)},
      )
      if check.empty:
        st.warning(f"Product ID {del_id} does not exist.")
      else:
        execute_write(
            "DELETE FROM flipkart_other_products WHERE product_id = :pid",
            {"pid": int(del_id)},
        )
        st.success(
            f"Deleted Product ID {del_id} ({check.iloc[0]['product_name']})."
        )
