import streamlit as st
from supabase_config import supabase
import pandas as pd
from datetime import datetime, date
import plotly.express as px
from streamlit_folium import st_folium
import folium

# 页面配置
st.set_page_config(page_title="食品厂ERP管理系统", layout="wide", page_icon="🏭")

# 登录功能
def login():
    st.title("🏭 食品厂ERP管理系统 - 登录")
    email = st.text_input("账号（邮箱）")
    password = st.text_input("密码", type="password")
    if st.button("登录"):
        # 查询用户
        user = supabase.table("users").select("*").eq("email", email).eq("password", password).execute()
        if user.data:
            st.session_state["user"] = user.data[0]
            st.success("登录成功！")
            st.rerun()
        else:
            st.error("账号或密码错误！")

# 主菜单
def main_menu():
    user = st.session_state["user"]
    st.sidebar.title(f"欢迎，{user['role']}")
    st.sidebar.write(f"账号：{user['email']}")
    
    # 菜单选项
    menu = st.sidebar.selectbox("选择功能模块", [
        "📊 经营驾驶舱",
        "📦 商品库存系统",
        "🧾 打单系统（三联单）",
        "🥜 材料管理系统",
        "👥 客户地图与管理",
        "👷 员工与权限管理",
        "📰 政策资讯与采购辅助",
        "📤 数据导出与备份"
    ])
    
    # 根据菜单显示对应功能
    if menu == "📊 经营驾驶舱":
        dashboard()
    elif menu == "📦 商品库存系统":
        inventory_system()
    elif menu == "🧾 打单系统（三联单）":
        order_system()
    elif menu == "🥜 材料管理系统":
        material_system()
    elif menu == "👥 客户地图与管理":
        customer_map()
    elif menu == "👷 员工与权限管理":
        employee_system()
    elif menu == "📰 政策资讯与采购辅助":
        news_and_purchase()
    elif menu == "📤 数据导出与备份":
        export_backup()
    
    # 退出登录
    if st.sidebar.button("退出登录"):
        st.session_state.pop("user")
        st.rerun()

# ---------------------- 1. 经营驾驶舱 ----------------------
def dashboard():
    st.title("📊 经营驾驶舱")
    
    # 日期筛选
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("开始日期", date(date.today().year, 1, 1))
    with col2:
        end_date = st.date_input("结束日期", date.today())
    
    # 获取已入账订单
    orders = supabase.table("orders").select("*").gte("order_date", start_date).lte("order_date", end_date).eq("status", "已结清").execute()
    orders_df = pd.DataFrame(orders.data) if orders.data else pd.DataFrame()
    
    # 获取费用
    expenses = supabase.table("expenses").select("*").gte("date", start_date).lte("date", end_date).execute()
    expenses_df = pd.DataFrame(expenses.data) if expenses.data else pd.DataFrame()
    
    # 计算核心指标
    total_revenue = orders_df["paid_amount"].sum() if not orders_df.empty else 0
    total_expenses = expenses_df["amount"].sum() if not expenses_df.empty else 0
    total_profit = total_revenue - total_expenses
    
    # 显示指标卡片
    col1, col2, col3 = st.columns(3)
    col1.metric("💰 已入账营收", f"¥{total_revenue:,.2f}")
    col2.metric("📉 总支出", f"¥{total_expenses:,.2f}")
    col3.metric("📈 净利润", f"¥{total_profit:,.2f}")
    
    # 图表：营收趋势
    if not orders_df.empty:
        orders_df["order_date"] = pd.to_datetime(orders_df["order_date"])
        revenue_trend = orders_df.groupby("order_date")["paid_amount"].sum().reset_index()
        fig = px.line(revenue_trend, x="order_date", y="paid_amount", title="营收趋势图")
        st.plotly_chart(fig, use_container_width=True)

# ---------------------- 2. 商品库存系统 ----------------------
def inventory_system():
    st.title("📦 商品库存系统")
    
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["📥 入库管理", "🎁 礼品赠送", "🚚 应急出库", "📊 库存查询", "➕ 新增商品"])
    
    # 入库管理
    with tab1:
        st.subheader("商品入库")
        products = supabase.table("products").select("*").execute()
        product_names = [p["name"] for p in products.data] if products.data else []
        selected_product = st.selectbox("选择商品", product_names)
        quantity = st.number_input("入库数量", min_value=0.0)
        trans_date = st.date_input("入库日期", date.today())
        notes = st.text_input("备注")
        
        if st.button("确认入库"):
            # 获取商品id
            product = next(p for p in products.data if p["name"] == selected_product)
            # 插入库存流水
            supabase.table("inventory").insert({
                "product_id": product["id"],
                "quantity": quantity,
                "transaction_type": "入库",
                "transaction_date": trans_date.isoformat(),
                "notes": notes
            }).execute()
            st.success("入库成功！")
    
    # 礼品赠送
    with tab2:
        st.subheader("礼品赠送登记")
        products = supabase.table("products").select("*").execute()
        product_names = [p["name"] for p in products.data] if products.data else []
        selected_product = st.selectbox("选择赠送商品", product_names)
        quantity = st.number_input("赠送数量", min_value=0.0)
        gift_date = st.date_input("赠送日期", date.today())
        notes = st.text_input("赠送原因")
        
        if st.button("确认赠送"):
            product = next(p for p in products.data if p["name"] == selected_product)
            # 插入礼品表
            supabase.table("gifts").insert({
                "product_id": product["id"],
                "quantity": quantity,
                "date": gift_date.isoformat(),
                "notes": notes
            }).execute()
            # 扣减库存
            supabase.table("inventory").insert({
                "product_id": product["id"],
                "quantity": -quantity,
                "transaction_type": "赠送",
                "transaction_date": gift_date.isoformat(),
                "notes": notes
            }).execute()
            st.success("赠送登记成功，库存已扣减！")
    
    # 库存查询
    with tab4:
        st.subheader("当前库存查询")
        # 计算每个商品的当前库存
        products = supabase.table("products").select("*").execute()
        inventory_data = []
        for p in products.data:
            inv = supabase.table("inventory").select("quantity").eq("product_id", p["id"]).execute()
            total_qty = sum(i["quantity"] for i in inv.data) if inv.data else 0
            inventory_data.append({
                "商品名称": p["name"],
                "单位": p["unit"],
                "当前库存": total_qty
            })
        inv_df = pd.DataFrame(inventory_data)
        st.dataframe(inv_df, use_container_width=True)
    
    # 新增商品
    with tab5:
        st.subheader("新增商品")
        new_name = st.text_input("商品名称")
        new_unit = st.text_input("主单位（如件、包）")
        # 简单单位进制设置
        st.write("单位进制设置（例如：1件=12包）")
        sub_unit = st.text_input("副单位名称")
        sub_unit_num = st.number_input("1主单位=多少副单位", min_value=1)
        if st.button("新增商品"):
            unit_conv = {sub_unit: sub_unit_num, new_unit: 1} if sub_unit else None
            supabase.table("products").insert({
                "name": new_name,
                "unit": new_unit,
                "unit_conversion": unit_conv
            }).execute()
            st.success("商品新增成功！")

# ---------------------- 3. 打单系统（核心） ----------------------
def order_system():
    st.title("🧾 打单系统（红黄白三联单）")
    
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["📝 新开订单", "🔍 订单查询", "💸 未结清管理", "📋 费用登记", "🔄 退货管理"])
    
    # 新开订单
    with tab1:
        st.subheader("新开三联单")
        
        # 1. 选择客户
        customers = supabase.table("customers").select("*").execute()
        customer_names = [c["name"] for c in customers.data] if customers.data else []
        selected_customer = st.selectbox("选择客户", ["请选择"] + customer_names)
        
        if selected_customer != "请选择":
            customer = next(c for c in customers.data if c["name"] == selected_customer)
            st.write(f"客户等级：{customer['tier']}")
            
            # 2. 选择商品和数量
            st.write("---")
            st.subheader("商品明细")
            products = supabase.table("products").select("*, product_prices(*)").execute()
            product_options = [f"{p['name']} ({customer['tier']}价)" for p in products.data]
            
            order_items = []
            num_items = st.number_input("商品种类数", min_value=1, max_value=20)
            for i in range(int(num_items)):
                col1, col2, col3 = st.columns(3)
                with col1:
                    p_name = st.selectbox(f"商品{i+1}", product_options, key=f"p{i}")
                with col2:
                    qty = st.number_input(f"数量{i+1}", min_value=0.0, key=f"q{i}")
                with col3:
                    # 获取对应等级的价格
                    selected_p = next(p for p in products.data if p['name'] == p_name.split(" (")[0])
                    price = next(pp['price'] for pp in selected_p['product_prices'] if pp['tier'] == customer['tier']) if selected_p['product_prices'] else 0
                    st.write(f"单价：¥{price}")
                if qty > 0:
                    order_items.append({
                        "product_id": selected_p["id"],
                        "quantity": qty,
                        "price": price
                    })
            
            # 3. 订单信息
            st.write("---")
            col1, col2, col3 = st.columns(3)
            with col1:
                order_date = st.date_input("订单日期", date.today())
            with col2:
                payment_method = st.selectbox("付款方式", ["支付宝", "微信", "现金", "赊账"])
            with col3:
                paid_amount = st.number_input("本次付款金额", min_value=0.0)
            
            # 4. 计算总金额
            total_amount = sum(item["quantity"] * item["price"] for item in order_items)
            st.metric("订单总金额", f"¥{total_amount:,.2f}")
            
            # 5. 提交订单
            if st.button("保存订单并打单"):
                # 插入订单表
                order = supabase.table("orders").insert({
                    "customer_id": customer["id"],
                    "order_date": order_date.isoformat(),
                    "total_amount": total_amount,
                    "paid_amount": paid_amount,
                    "payment_method": payment_method if payment_method != "赊账" else None,
                    "status": "已结清" if paid_amount >= total_amount else "未结清"
                }).execute()
                order_id = order.data[0]["id"]
                
                # 插入订单明细
                for item in order_items:
                    supabase.table("order_items").insert({
                        "order_id": order_id,
                        "product_id": item["product_id"],
                        "quantity": item["quantity"],
                        "price": item["price"]
                    }).execute()
                    # 扣减库存
                    supabase.table("inventory").insert({
                        "product_id": item["product_id"],
                        "quantity": -item["quantity"],
                        "transaction_type": "出库",
                        "transaction_date": order_date.isoformat(),
                        "notes": f"订单{order_id}"
                    }).execute()
                
                st.success("订单保存成功！")
                
                # 显示三联单预览
                st.write("---")
                st.subheader("📄 三联单预览（直接打印即可）")
                st.write(f"客户：{selected_customer}")
                st.write(f"日期：{order_date}")
                st.write("商品明细：")
                for item in order_items:
                    p = next(p for p in products.data if p["id"] == item["product_id"])
                    st.write(f"- {p['name']} x {item['quantity']} = ¥{item['quantity']*item['price']}")
                st.write(f"总金额：¥{total_amount}，已付：¥{paid_amount}")

# ---------------------- 4. 材料管理系统 ----------------------
def material_system():
    st.title("🥜 材料管理系统")
    st.write("功能包括：材料入库、消耗登记、库存查询（实现逻辑与商品库存类似，此处展示核心框架）")
    
    # 简单展示材料列表
    materials = supabase.table("materials").select("*").execute()
    if materials.data:
        st.dataframe(pd.DataFrame(materials.data), use_container_width=True)
    else:
        st.info("暂无材料，请先在数据库添加或在此处新增")
    
    # 新增材料
    with st.expander("➕ 新增材料"):
        new_mat_name = st.text_input("材料名称")
        new_mat_unit = st.text_input("单位")
        if st.button("新增材料"):
            supabase.table("materials").insert({"name": new_mat_name, "unit": new_mat_unit}).execute()
            st.success("材料新增成功！")

# ---------------------- 5. 客户地图与管理 ----------------------
def customer_map():
    st.title("👥 客户地图与管理")
    
    # 初始化地图
    m = folium.Map(location=[23.26, 116.46], zoom_start=10)  # 潮汕地区中心
    
    # 获取客户
    customers = supabase.table("customers").select("*").execute()
    for c in customers.data:
        # 标记颜色
        color_map = {
            "待送货": "red",
            "已发车": "orange",
            "已送达": "green",
            "未下单": "gray"
        }
        color = color_map.get(c["status"], "blue")
        
        # 添加标记
        if c["lat"] and c["lng"]:
            folium.Marker(
                location=[c["lat"], c["lng"]],
                popup=f"{c['name']} - {c['status']}",
                icon=folium.Icon(color=color)
            ).add_to(m)
    
    # 显示地图
    st_folium(m, width=1000, height=500)
    
    # 客户列表
    st.write("---")
    st.subheader("客户列表")
    if customers.data:
        st.dataframe(pd.DataFrame(customers.data), use_container_width=True)

# ---------------------- 6. 员工与权限管理 ----------------------
def employee_system():
    st.title("👷 员工与权限管理")
    user = st.session_state["user"]
    
    if user["role"] != "超级管理员":
        st.warning("只有超级管理员可以访问此模块！")
        return
    
    tab1, tab2 = st.tabs(["👥 员工管理", "🔐 账号管理"])
    
    # 员工管理
    with tab1:
        st.subheader("员工列表")
        employees = supabase.table("employees").select("*").execute()
        if employees.data:
            st.dataframe(pd.DataFrame(employees.data), use_container_width=True)
        
        with st.expander("➕ 新增员工"):
            name = st.text_input("员工姓名")
            phone = st.text_input("电话")
            role = st.text_input("岗位")
            salary = st.number_input("月薪", min_value=0.0)
            if st.button("新增员工"):
                supabase.table("employees").insert({
                    "name": name, "phone": phone, "role": role, "salary": salary
                }).execute()
                st.success("员工新增成功！")

# ---------------------- 7. 政策资讯与采购辅助 ----------------------
def news_and_purchase():
    st.title("📰 政策资讯与采购辅助")
    
    tab1, tab2 = st.tabs(["📰 政策资讯", "🏪 潮汕供应商"])
    
    # 政策资讯（手动添加示例，实际可对接爬虫）
    with tab1:
        st.subheader("最新食品行业政策")
        # 示例数据
        sample_news = [
            {"title": "广东省食品生产安全新规解读", "url": "https://www.gd.gov.cn", "source": "广东省政府", "date": "2026-03-20"},
            {"title": "潮汕地区食品加工行业扶持政策", "url": "https://www.shantou.gov.cn", "source": "汕头市政府", "date": "2026-03-15"}
        ]
        for n in sample_news:
            st.markdown(f"📅 {n['date']} | [{n['title']}]({n['url']}) ({n['source']})")
    
    # 供应商
    with tab2:
        st.subheader("潮汕地区食品原料供应商")
        # 示例数据
        sample_suppliers = [
            {"name": "汕头花生批发市场", "phone": "0754-12345678", "address": "汕头市金平区", "region": "潮汕"},
            {"name": "潮州白糖供应商", "phone": "0768-87654321", "address": "潮州市湘桥区", "region": "潮汕"}
        ]
        st.dataframe(pd.DataFrame(sample_suppliers), use_container_width=True)

# ---------------------- 8. 数据导出与备份 ----------------------
def export_backup():
    st.title("📤 数据导出与备份")
    
    # 导出订单
    st.subheader("导出订单数据")
    if st.button("导出订单Excel"):
        orders = supabase.table("orders").select("*, customers(name)").execute()
        df = pd.DataFrame(orders.data)
        df.to_excel("orders_export.xlsx", index=False)
        st.success("导出成功！文件保存在程序同目录下")

# ---------------------- 程序入口 ----------------------
if "user" not in st.session_state:
    login()
else:
    main_menu()