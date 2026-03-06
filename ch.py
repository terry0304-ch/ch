import streamlit as st
import pandas as pd
import datetime
import os


# ==========================================
# 🧱 積木 A：配置與數據引擎 (升級版：支援多行存儲)
# ==========================================
class DataEngine:
    ORDER_FILE = "orders.csv"
    # 重新定義欄位：將「訂單詳情」拆開，讓品項、數量、單位、備註都獨立
    ORDER_COLS = ["訂單號", "下單時間", "歸屬日", "電話", "商家名稱", "品項", "數量", "單位", "單價", "小計",
                  "品項備註", "總備註"]

    @staticmethod
    def safe_read():
        if not os.path.exists(DataEngine.ORDER_FILE):
            pd.DataFrame(columns=DataEngine.ORDER_COLS).to_csv(DataEngine.ORDER_FILE, index=False, encoding="utf_8_sig")
        return pd.read_csv(DataEngine.ORDER_FILE, encoding="utf_8_sig", dtype=str)

    @staticmethod
    def add_orders(order_list):
        """一次存入多行訂單紀錄"""
        df = pd.DataFrame(order_list)
        df.to_csv(DataEngine.ORDER_FILE, mode='a', index=False, header=not os.path.exists(DataEngine.ORDER_FILE),
                  encoding="utf_8_sig")


# ==========================================
# 🧱 積木 B：系統初始化
# ==========================================
st.set_page_config(page_title="鮮雞商城", layout="wide")

if 'cart' not in st.session_state: st.session_state.cart = {}
if 'user' not in st.session_state:
    st.session_state.user = {"商家名稱": "預設店舖", "聯絡電話": "0900000000"}

with st.sidebar:
    st.title("🐔 系統導航")
    menu = st.radio("前往頁面", ["🛒 購物商城", "📜 訂單查詢", "⚙️ 商家管理"])
    st.divider()
    if st.button("登出 / 切換帳號"):
        st.session_state.clear()
        st.rerun()

# ==========================================
# 🧱 積木 C：購物商城 (多行下單邏輯)
# ==========================================
if menu == "🛒 購物商城":
    st.title("🐔 鮮雞商城 - 蝦皮風選購")

    items = {
        "雞腿": {"price": 200, "img": "🍗", "type": "mixed", "unit_label": "支"},
        "雞胸": {"price": 150, "img": "🥩", "type": "weight", "unit_label": ""},
        "雞皮": {"price": 100, "img": "✨", "type": "weight", "unit_label": ""},
        "全雞": {"price": 600, "img": "🐔", "type": "mixed", "unit_label": "隻"},
        "雞翅": {"price": 120, "img": "🕊️", "type": "mixed", "unit_label": "支"},
        "雞腳": {"price": 80, "img": "🐾", "type": "weight", "unit_label": ""},
        "雞油": {"price": 50, "img": "🏺", "type": "weight", "unit_label": ""},
        "雞屁股": {"price": 150, "img": "🍑", "type": "mixed", "unit_label": "串"},
        "雞心": {"price": 160, "img": "❤️", "type": "mixed", "unit_label": "串"}
    }

    cols = st.columns(3)
    for idx, (name, info) in enumerate(items.items()):
        with cols[idx % 3]:
            with st.container(border=True):
                st.markdown(f"### {info['img']} {name}")
                unit_options = ["台斤", "公斤"]
                if info['type'] == "mixed": unit_options.append(info['unit_label'])
                sel_unit = st.radio(f"單位", unit_options, horizontal=True, key=f"ch_unit_{name}")
                step_val = 1.0 if sel_unit == info['unit_label'] else 0.1
                qty = st.number_input(f"數量", min_value=0.0, step=step_val, key=f"ch_qty_{name}")
                item_note = st.text_input("備註", key=f"note_{name}", placeholder="要切、去皮...")

                if qty > 0:
                    if sel_unit == info['unit_label']:
                        st.session_state.cart[name] = {"qty": qty, "unit": sel_unit, "price": "待秤重", "subtotal": 0,
                                                       "note": item_note}
                    else:
                        catty = qty if sel_unit == "台斤" else round(qty * 1.66667, 2)
                        subtotal = round(catty * info['price'])
                        st.session_state.cart[name] = {"qty": qty, "unit": sel_unit, "price": info['price'],
                                                       "subtotal": subtotal, "note": item_note}
                else:
                    st.session_state.cart.pop(name, None)

    st.divider()

    st.subheader("🛒 結帳清單")
    if st.session_state.cart:
        final_total = 0
        has_pending = False
        for item, data in st.session_state.cart.items():
            note_str = f" [{data['note']}]" if data['note'] else ""
            if data['price'] == "待秤重":
                st.write(f"🔸 {item}：{data['qty']} {data['unit']}{note_str} (待秤重)")
                has_pending = True
            else:
                st.write(f"✅ {item}：{data['qty']} {data['unit']}{note_str} -> **${data['subtotal']}**")
                final_total += data['subtotal']

        st.markdown(f"### 預算總計：`${final_total}` 元" + (" (+ 待秤重品項)" if has_pending else ""))
        total_note = st.text_input("📝 總訂單備註")

        if st.button("🚀 確認結帳送出訂單", type="primary", use_container_width=True):
            # 產生唯一的訂單編號
            order_id = str(int(datetime.datetime.now().timestamp()))
            now_time = datetime.datetime.now().strftime("%m/%d %H:%M")
            belong_date = (datetime.datetime.now() + datetime.timedelta(days=1)).strftime("%Y-%m-%d")

            # --- 重點：將購物車拆解成多行資料 ---
            rows_to_save = []
            for name, data in st.session_state.cart.items():
                rows_to_save.append({
                    "訂單號": order_id,
                    "下單時間": now_time,
                    "歸屬日": belong_date,
                    "電話": st.session_state.user['聯絡電話'],
                    "商家名稱": st.session_state.user['商家名稱'],
                    "品項": name,
                    "數量": str(data['qty']),
                    "單位": data['unit'],
                    "單價": str(data['price']),
                    "小計": str(data['subtotal']),
                    "品項備註": data['note'],
                    "總備註": total_note
                })

            DataEngine.add_orders(rows_to_save)
            st.success(f"🎉 訂單 {order_id} 已成功送出！共 {len(rows_to_save)} 項商品。")
            st.session_state.cart = {}
            st.rerun()
    else:
        st.write("目前購物車空空的喔！")

# --- 分頁 2：訂單查詢 ---
elif menu == "📜 訂單查詢":
    st.title("📜 我的訂單紀錄")
    df = DataEngine.safe_read()
    my_orders = df[df["電話"] == st.session_state.user["聯絡電話"]]
    if not my_orders.empty:
        # 依訂單號與時間排序
        my_orders = my_orders.sort_values(by=["訂單號", "品項"], ascending=[False, True])
        st.dataframe(my_orders, use_container_width=True, hide_index=True)
    else:
        st.info("尚無紀錄")

# --- 分頁 3：商家管理 ---
elif menu == "⚙️ 商家管理":
    st.title("⚙️ 商家總管理後台")
    if st.text_input("後台密碼", type="password") == "8888":
        st.dataframe(DataEngine.safe_read(), use_container_width=True)
