import random
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title='Profitability Analysis Dashboard', layout='wide')


# توليد بيانات مبيعات وتكاليف واقعية تلقائياً
@st.cache_data
def load_sample_data():
  np.random.seed(42)
  random.seed(42)

  products = list((
      'Laptop Pro X',
      'Wireless Mouse',
      '27-inch Monitor',
      'Mechanical Keyboard',
      'USB-C Hub',
      'Office Chair',
  ))
  categories = {
      'Laptop Pro X': 'Electronics',
      'Wireless Mouse': 'Accessories',
      '27-inch Monitor': 'Electronics',
      'Mechanical Keyboard': 'Accessories',
      'USB-C Hub': 'Accessories',
      'Office Chair': 'Furniture',
  }
  base_prices = {
      'Laptop Pro X': 1200,
      'Wireless Mouse': 45,
      '27-inch Monitor': 350,
      'Mechanical Keyboard': 110,
      'USB-C Hub': 60,
      'Office Chair': 280,
  }
  base_costs = {
      'Laptop Pro X': 850,
      'Wireless Mouse': 18,
      '27-inch Monitor': 240,
      'Mechanical Keyboard': 55,
      'USB-C Hub': 22,
      'Office Chair': 190,
  }
  regions = list(('North', 'South', 'East', 'West'))

  records = []
  for i in range(1, 301):
    prod = random.choice(products)
    reg = random.choice(regions)
    qty = random.randint(1, 25)
    discount = random.choice(list((0.0, 0.05, 0.10, 0.15, 0.25)))

    unit_price = base_prices.get(prod)
    unit_cost = base_costs.get(prod)

    revenue = qty * unit_price * (1 - discount)
    cogs = qty * unit_cost
    operating_expense = revenue * random.uniform(0.08, 0.15)
    net_profit = revenue - cogs - operating_expense

    records.append({
        'order_id': f'ORD-{2000+i}',
        'date': (
            pd.Timestamp('2026-01-01')
            + pd.to_timedelta(random.randint(0, 180), unit='D')
        ).strftime('%Y-%m-%d'),
        'region': reg,
        'category': categories.get(prod),
        'product': prod,
        'quantity': qty,
        'discount_pct': int(discount * 100),
        'revenue': round(revenue, 2),
        'cost': round(cogs + operating_expense, 2),
        'net_profit': round(net_profit, 2),
    })

  return pd.DataFrame(records)


st.title('📈 لوحة تحليل الربحية (Profitability Analysis)')
st.markdown(
    'تحليل الإيرادات، التكاليف، هوامش الربح، وتأثير الخصومات لاكتشاف المنتجات'
    ' والمناطق الأكثر ربحية.'
)

# الشريط الجانبي
st.sidebar.header('⚙️ إعدادات البيانات')
use_sample = st.sidebar.checkbox('استخدام بيانات المبيعات التجريبية', value=True)

if use_sample:
  df = load_sample_data()
else:
  uploaded_file = st.sidebar.file_uploader(
      'ارفع ملف المبيعات (CSV)', type=list(('csv',))
  )
  if uploaded_file:
    df = pd.read_csv(uploaded_file)
  else:
    st.info(
        'يرجى رفع ملف CSV يحتوي على الأعمدة: product, category, region,'
        ' revenue, cost, net_profit'
    )
    st.stop()

# حساب هامش الربح لكل صف
df['profit_margin_pct'] = np.where(
    df['revenue'] > 0, (df['net_profit'] / df['revenue']) * 100, 0
)

# فلتر حسب المنطقة
selected_regions = st.sidebar.multiselect(
    'تصفية حسب المنطقة:',
    options=df['region'].unique(),
    default=df['region'].unique(),
)
filtered_df = df[df['region'].isin(selected_regions)]

# المؤشرات الرئيسية (KPIs)
total_rev = filtered_df['revenue'].sum()
total_cost = filtered_df['cost'].sum()
total_profit = filtered_df['net_profit'].sum()
avg_margin = (total_profit / total_rev) * 100 if total_rev > 0 else 0

col1, col2, col3, col4 = st.columns(4)
col1.metric('إجمالي الإيرادات (Revenue)', f'${total_rev:,.0f}')
col2.metric('إجمالي التكاليف (Total Cost)', f'${total_cost:,.0f}')
col3.metric('صافي الربح (Net Profit)', f'${total_profit:,.0f}')
col4.metric('هامش الربح (Profit Margin)', f'{avg_margin:.1f}%')

st.divider()

# الرسوم البيانية الصف الأول
c1, c2 = st.columns(2)

with c1:
  st.subheader('💰 صافي الربح والإيرادات حسب المنتج')
  prod_summary = (
      filtered_df.groupby('product')[list(('revenue', 'net_profit'))]
      .sum()
      .reset_index()
  )
  fig_prod = px.bar(
      prod_summary,
      x='product',
      y=list(('revenue', 'net_profit')),
      barmode='group',
      labels={'value': 'المبلغ ($)', 'product': 'المنتج', 'variable': 'المؤشر'},
  )
  st.plotly_chart(fig_prod, use_container_width=True)

with c2:
  st.subheader('🎯 هامش الربح (%) لكل فئة')
  cat_summary = (
      filtered_df.groupby('category')[list(('revenue', 'net_profit'))]
      .sum()
      .reset_index()
  )
  cat_summary['margin'] = (
      cat_summary['net_profit'] / cat_summary['revenue']
  ) * 100
  fig_cat = px.pie(
      cat_summary,
      names='category',
      values='net_profit',
      hole=0.4,
      title='توزيع الأرباح حسب الفئة',
  )
  st.plotly_chart(fig_cat, use_container_width=True)

st.divider()

# اكتشاف الطلبات الخاسرة (Unprofitable Orders)
st.subheader('⚠️ تنبيه: الطلبات الخاسرة أو ذات الربحية السلبية')
loss_df = filtered_df[filtered_df['net_profit'] < 0]

if len(loss_df) > 0:
  st.warning(
      f'تم اكتشاف {len(loss_df)} طلب يحقق خسارة مالية (غالباً بسبب ارتفاع نسبة'
      ' الخصم).'
  )
  st.dataframe(loss_df, use_container_width=True)
else:
  st.success('ممتاز! جميع الطلبات في النطاق المحدد تحقق أرباحاً إيجابية.')

# زر تحميل التقرير
csv_data = filtered_df.to_csv(index=False).encode('utf-8-sig')
st.download_button(
    label='📥 تحميل تقرير تحليل الربحية (CSV)',
    data=csv_data,
    file_name='profitability_report.csv',
    mime='text/csv',
)
