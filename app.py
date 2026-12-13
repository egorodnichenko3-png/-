import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

st.set_page_config(page_title="Аналитический дашборд продаж", layout="wide")

@st.cache_data
def load_data():
    items = pd.read_csv('items.csv', encoding='utf-8')
    orders = pd.read_csv('orders.csv', encoding='utf-8')
    users = pd.read_csv('users.csv', encoding='utf-8')
    return orders, users, items

orders, users, items = load_data()

df = pd.merge(orders, users, on='user_id', how='left')
df = pd.merge(df, items, on='item_id', how='left')

df = df.dropna(subset=['order_id'])

df['order_date'] = pd.to_datetime(df['order_date'], errors='coerce')
df['price_per_unit'] = pd.to_numeric(df['price_per_unit'], errors='coerce')
df['quantity'] = pd.to_numeric(df['quantity'], errors='coerce')

df['category'] = df['category'].fillna('Unknown')

df['revenue'] = df['price_per_unit'] * df['quantity']

df['day_of_week'] = df['order_date'].dt.day_name()

st.title("📊 Аналитический дашборд продаж")

st.sidebar.header("🔍 Фильтры")

min_date = df['order_date'].min().date()
max_date = df['order_date'].max().date()
date_range = st.sidebar.date_input(
    "Период заказов",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

all_categories = sorted(df['category'].unique().tolist())
selected_categories = st.sidebar.multiselect(
    "Категория товара",
    options=all_categories,
    default=all_categories
)

all_segments = sorted(df['user_segment'].dropna().unique().tolist())
selected_segments = st.sidebar.multiselect(
    "Сегмент клиента",
    options=all_segments,
    default=all_segments
)

df_filtered = df.copy()

if len(date_range) == 2:
    start_date, end_date = date_range
    df_filtered = df_filtered[
        (df_filtered['order_date'].dt.date >= start_date) &
        (df_filtered['order_date'].dt.date <= end_date)
    ]

df_filtered = df_filtered[df_filtered['category'].isin(selected_categories)]
df_filtered = df_filtered[df_filtered['user_segment'].isin(selected_segments)]

if df_filtered.empty:
    st.warning("Нет данных для выбранных фильтров. Измените условия.")
    st.stop()

st.header("📈 Ключевые показатели")

total_orders = len(df_filtered)
total_revenue = df_filtered['revenue'].sum()
unique_users = df_filtered['user_id'].nunique()
avg_check = total_revenue / total_orders if total_orders > 0 else 0

col1, col2, col3, col4 = st.columns(4)
col1.metric("Общее количество заказов", total_orders)
col2.metric("Общая выручка", f"{total_revenue:,.2f}")
col3.metric("Уникальных пользователей", unique_users)
col4.metric("Средний чек", f"{avg_check:,.2f}")

st.header("📉 Визуализация")

tab1, tab2, tab3 = st.tabs([
    "Топ-10 товаров по выручке",
    "Выручка по категориям",
    "Заказы по дням недели"
])

with tab1:
    top_items = df_filtered.groupby('item_name')['revenue'].sum().nlargest(10)
    fig1, ax1 = plt.subplots(figsize=(10, 6))
    ax1.barh(top_items.index, top_items.values, color='skyblue')
    ax1.set_xlabel('Выручка')
    ax1.set_title('Топ-10 товаров по выручке')
    ax1.invert_yaxis()
    plt.tight_layout()
    st.pyplot(fig1)

with tab2:
    revenue_by_cat = df_filtered.groupby('category')['revenue'].sum()
    fig2, ax2 = plt.subplots(figsize=(8, 8))
    ax2.pie(revenue_by_cat.values, labels=revenue_by_cat.index,
            autopct='%1.1f%%', startangle=90)
    ax2.set_title('Доля категорий в выручке')
    plt.tight_layout()
    st.pyplot(fig2)

with tab3:
    days_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday',
                  'Friday', 'Saturday', 'Sunday']
    days_ru = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']
    orders_by_day = df_filtered.groupby('day_of_week').size().reindex(days_order, fill_value=0)
    fig3, ax3 = plt.subplots(figsize=(10, 5))
    ax3.bar(days_ru, orders_by_day.values, color='lightgreen')
    ax3.set_xlabel('День недели')
    ax3.set_ylabel('Количество заказов')
    ax3.set_title('Количество заказов по дням недели')
    ax3.grid(axis='y', alpha=0.3)
    plt.tight_layout()
    st.pyplot(fig3)

st.header("📋 Сырые данные")

st.dataframe(df_filtered, use_container_width=True)

st.header("💡 Аналитические выводы")

top_category = revenue_by_cat.idxmax()
top_category_share = (revenue_by_cat.max() / total_revenue) * 100
top_item = top_items.index[0]
top_item_revenue = top_items.iloc[0]
peak_day = orders_by_day.idxmax()
peak_day_ru = days_ru[days_order.index(peak_day)]
peak_day_count = orders_by_day.max()

st.markdown(f"""
**Основные выводы по выбранному периоду:**

1. **Категория-лидер:** основная выручка приходится на категорию *{top_category}* 
   — {revenue_by_cat.max():,.2f} руб. ({top_category_share:.1f}% от общей выручки).

2. **Топ-товар:** лидером продаж является *{top_item}* с выручкой {top_item_revenue:,.2f} руб.

3. **Пик активности:** наибольшее количество заказов приходится на *{peak_day_ru}* 
   — {peak_day_count} заказов.

4. **Средний чек:** составляет {avg_check:,.2f} руб. при {total_orders} заказах 
   от {unique_users} уникальных клиентов.

**Рекомендация:** усилить маркетинг категории *{top_category}* и учитывать 
пики спроса в *{peak_day_ru}* при планировании работы персонала.
""")
