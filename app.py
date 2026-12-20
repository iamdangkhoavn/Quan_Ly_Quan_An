import hashlib
import hmac
import os
import secrets
import sqlite3
import uuid
from datetime import datetime, date, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

# ============================================================
# CẤU HÌNH
# ============================================================
APP_DIR = Path(__file__).resolve().parent
DB_PATH = APP_DIR / "quan_an.db"
UPLOAD_DIR = APP_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

CATEGORIES = ["Món ăn", "Thức uống", "Tráng miệng"]
STATUSES = ["Chờ xử lý", "Đang chế biến", "Hoàn thành", "Đã hủy"]
PAYMENT_METHODS = ["Tiền mặt", "Chuyển khoản", "Thanh toán tại quầy"]

# Ảnh minh họa từ Unsplash. Chủ quán có thể thay bằng ảnh tải lên hoặc URL riêng.
SEED_MENU = [
    ("Phở bò", "Món ăn", 45000, "Nước dùng đậm đà, bánh phở tươi.", "https://images.unsplash.com/photo-1582878826629-29b7ad1cdc43?w=900"),
    ("Bún chả", "Món ăn", 50000, "Thịt nướng than hoa, bún và rau sống.", "https://images.unsplash.com/photo-1555939594-58d7cb561ad1?w=900"),
    ("Cơm tấm sườn", "Món ăn", 45000, "Sườn nướng, bì, chả trứng.", "https://images.unsplash.com/photo-1512058564366-18510be2db19?w=900"),
    ("Bánh mì thịt", "Món ăn", 25000, "Bánh mì giòn cùng nhân thịt hấp dẫn.", "https://images.unsplash.com/photo-1600454309261-3dc9b759cde6?w=900"),
    ("Mì xào hải sản", "Món ăn", 55000, "Tôm, mực và rau củ.", "https://images.unsplash.com/photo-1569718212165-3a8278d5f624?w=900"),
    ("Gỏi cuốn", "Món ăn", 30000, "Tôm thịt, rau thơm, nước chấm.", "https://images.unsplash.com/photo-1562802378-063ec186a863?w=900"),
    ("Hủ tiếu Nam Vang", "Món ăn", 45000, "Tôm, thịt bằm và gan.", "https://images.unsplash.com/photo-1569718212165-3a8278d5f624?w=900"),
    ("Bún bò Huế", "Món ăn", 50000, "Cay nhẹ, giò heo và chả cua.", "https://images.unsplash.com/photo-1569058242253-92a9c755a0ec?w=900"),
    ("Trà đào cam sả", "Thức uống", 30000, "Trà đào thơm mát.", ""),
    ("Trà sữa trân châu", "Thức uống", 35000, "Trà sữa và trân châu dai ngon.", "https://images.unsplash.com/photo-1558857563-b371033873b8?w=900"),
    ("Cà phê sữa đá", "Thức uống", 25000, "Cà phê đậm vị Việt Nam.", "https://images.unsplash.com/photo-1509042239860-f550ce710b93?w=900"),
    ("Nước cam ép", "Thức uống", 30000, "Cam tươi ép nguyên chất.", "https://images.unsplash.com/photo-1600271886742-f049cd451bba?w=900"),
    ("Sinh tố bơ", "Thức uống", 35000, "Bơ xay béo mịn.", ""),
    ("Nước dừa tươi", "Thức uống", 25000, "Nước dừa tươi mát.", "https://images.unsplash.com/photo-1550583724-b2692b85b150?w=900"),
    ("Soda chanh dây", "Thức uống", 28000, "Soda chanh dây chua ngọt.", "https://images.unsplash.com/photo-1513558161293-c8b0ab8df8b5?w=900"),
    ("Chè khúc bạch", "Tráng miệng", 30000, "Món chè thanh mát.", "https://images.unsplash.com/photo-1488477181946-6428a0291777?w=900"),
    ("Bánh flan", "Tráng miệng", 20000, "Bánh flan mềm mịn, caramel.", "https://images.unsplash.com/photo-1551024506-0ecef7e8b4b9?w=900"),
    ("Kem dừa", "Tráng miệng", 25000, "Kem dừa thơm béo.", "" ),
]

def now_text():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def money(value):
    return f"{int(value or 0):,}đ".replace(",", ".")

def get_conn():
    conn = sqlite3.connect(DB_PATH, timeout=20)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def hash_password(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 240000)
    return salt.hex() + "$" + digest.hex()

def verify_password(password, stored):
    try:
        salt_hex, digest_hex = stored.split("$", 1)
        candidate = hash_password(password, bytes.fromhex(salt_hex)).split("$", 1)[1]
        return hmac.compare_digest(candidate, digest_hex)
    except Exception:
        return False

def init_db():
    with get_conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL DEFAULT '',
            role TEXT NOT NULL DEFAULT 'owner',
            active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS menu_items(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price INTEGER NOT NULL CHECK(price >= 0),
            description TEXT DEFAULT '',
            image_url TEXT DEFAULT '',
            available INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS orders(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            table_no TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Chờ xử lý',
            total INTEGER NOT NULL,
            payment_method TEXT NOT NULL DEFAULT 'Tiền mặt',
            payment_status TEXT NOT NULL DEFAULT 'Chưa thanh toán',
            note TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS order_items(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
            item_id INTEGER REFERENCES menu_items(id),
            item_name TEXT NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            unit_price INTEGER NOT NULL
        );
        """)
        # Bổ sung cột cho các database cũ mà không làm mất dữ liệu.
        migrations = {
            "users": [
                ("full_name", "TEXT NOT NULL DEFAULT ''"),
                ("active", "INTEGER NOT NULL DEFAULT 1"),
                ("created_at", "TEXT NOT NULL DEFAULT ''"),
            ],
            "menu_items": [("image_url", "TEXT DEFAULT ''")],
            "orders": [
                ("payment_method", "TEXT NOT NULL DEFAULT 'Tiền mặt'"),
                ("payment_status", "TEXT NOT NULL DEFAULT 'Chưa thanh toán'"),
                ("note", "TEXT DEFAULT ''"),
            ],
            "order_items": [("item_name", "TEXT NOT NULL DEFAULT ''")],
        }
        for table, cols in migrations.items():
            existing = {row["name"] for row in c.execute(f"PRAGMA table_info({table})")}
            for col, definition in cols:
                if col not in existing:
                    c.execute(f"ALTER TABLE {table} ADD COLUMN {col} {definition}")
        # Chép tên món vào chi tiết đơn cũ để giữ lịch sử nếu món bị sửa tên.
        c.execute("""UPDATE order_items SET item_name =
                     COALESCE((SELECT name FROM menu_items WHERE menu_items.id=order_items.item_id),'Món đã ngừng bán')
                     WHERE item_name=''""")
        if c.execute("SELECT COUNT(*) FROM menu_items").fetchone()[0] == 0:
            valid_seed = []
            for row in SEED_MENU:
                name, cat, price, desc, image = row
                # URL ảnh lỗi/không hợp lệ sẽ không làm hỏng chức năng.
                if "####" in image or "photo-" not in image:
                    image = ""
                valid_seed.append((name, cat, price, desc, image))
            c.executemany(
                "INSERT INTO menu_items(name,category,price,description,image_url) VALUES(?,?,?,?,?)",
                valid_seed
            )
        if c.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            c.execute(
                "INSERT INTO users(username,password_hash,full_name,role,created_at) VALUES(?,?,?,?,?)",
                ("admin", hash_password("admin123"), "Chủ quán", "owner", now_text())
            )

def query_df(sql, params=()):
    with get_conn() as c:
        return pd.read_sql_query(sql, c, params=params)

def save_uploaded_image(uploaded_file):
    if not uploaded_file:
        return ""
    ext = Path(uploaded_file.name).suffix.lower()
    if ext not in [".png", ".jpg", ".jpeg", ".webp"]:
        st.error("Chỉ hỗ trợ ảnh PNG, JPG, JPEG hoặc WEBP.")
        return ""
    filename = f"{uuid.uuid4().hex}{ext}"
    path = UPLOAD_DIR / filename
    path.write_bytes(uploaded_file.getbuffer())
    return str(Path("uploads") / filename)

def render_food_image(image_value, caption=None, width="stretch"):
    if image_value:
        try:
            if str(image_value).startswith(("https://", "http://")):
                st.image(image_value, caption=caption, width=width)
            else:
                local = APP_DIR / str(image_value)
                if local.exists():
                    st.image(str(local), caption=caption, width=width)
                else:
                    st.image("https://placehold.co/600x400?text=Food+Image", caption=caption, width=width)
        except Exception:
            st.caption(caption or "Không tải được hình ảnh.")
    else:
        st.image("https://placehold.co/600x400?text=Chua+co+hinh", caption=caption, width=width)

def set_flash(kind, message):
    st.session_state["flash"] = (kind, message)

def show_flash():
    value = st.session_state.pop("flash", None)
    if value:
        getattr(st, value[0])(value[1])

# ============================================================
# GIAO DIỆN KHÁCH HÀNG
# ============================================================
def page_customer():
    st.title("🍜 Quán ngon mỗi ngày")
    st.write("Chọn món yêu thích, thêm vào giỏ hàng và đặt món nhanh chóng.")
    show_flash()

    menu = query_df("SELECT * FROM menu_items WHERE available=1 ORDER BY category,name")
    if menu.empty:
        st.info("Quán đang cập nhật thực đơn.")
        return

    with st.container(border=True):
        search = st.text_input("🔎 Tìm món ăn", placeholder="Nhập tên món bạn muốn tìm...")
        selected_cat = st.selectbox("Danh mục", ["Tất cả"] + CATEGORIES)
    filtered = menu.copy()
    if search.strip():
        filtered = filtered[filtered["name"].str.contains(search.strip(), case=False, na=False)]
    if selected_cat != "Tất cả":
        filtered = filtered[filtered["category"] == selected_cat]

    st.subheader("Thực đơn")
    if filtered.empty:
        st.warning("Không tìm thấy món phù hợp.")
    else:
        cols = st.columns(3)
        for idx, (_, item) in enumerate(filtered.iterrows()):
            with cols[idx % 3]:
                with st.container(border=True):
                    render_food_image(item["image_url"])
                    st.markdown(f"**{item['name']}**")
                    st.caption(item["category"])
                    st.write(item["description"] or "Món ngon được chuẩn bị mỗi ngày.")
                    st.markdown(f"### {money(item['price'])}")
                    st.number_input(
                        "Số lượng", min_value=0, max_value=20, step=1,
                        key=f"qty_{int(item['id'])}", label_visibility="collapsed"
                    )

    cart = []
    for _, item in menu.iterrows():
        qty = int(st.session_state.get(f"qty_{int(item['id'])}", 0))
        if qty > 0 and int(item["available"]) == 1:
            cart.append((int(item["id"]), item["name"], qty, int(item["price"])))
    total = sum(qty * price for _, _, qty, price in cart)

    st.divider()
    st.subheader("🛒 Giỏ hàng")
    if not cart:
        st.info("Bạn chưa chọn món nào.")
    else:
        cart_df = pd.DataFrame([
            {"Món": name, "Số lượng": qty, "Đơn giá": money(price), "Thành tiền": money(qty * price)}
            for _, name, qty, price in cart
        ])
        st.dataframe(cart_df, hide_index=True, width="stretch")
        st.markdown(f"## Tổng thanh toán: {money(total)}")
        with st.form("checkout_form"):
            st.subheader("Thông tin đặt món")
            c1, c2 = st.columns(2)
            customer_name = c1.text_input("Họ và tên *")
            phone = c2.text_input("Số điện thoại *")
            table_no = c1.text_input("Số bàn (nếu dùng tại quán)")
            payment = c2.selectbox("Phương thức thanh toán", PAYMENT_METHODS)
            note = st.text_area("Ghi chú cho quán", placeholder="Ví dụ: ít cay, không hành...")
            accepted = st.checkbox("Tôi xác nhận thông tin đặt món là chính xác.")
            submitted = st.form_submit_button("🍽️ Xác nhận đặt món", type="primary", use_container_width=True)
            if submitted:
                digits = "".join(ch for ch in phone if ch.isdigit())
                if not customer_name.strip():
                    st.error("Vui lòng nhập họ tên.")
                elif len(digits) < 9 or len(digits) > 11:
                    st.error("Vui lòng nhập số điện thoại hợp lệ (9–11 chữ số).")
                elif not accepted:
                    st.error("Vui lòng xác nhận thông tin đặt món.")
                else:
                    with get_conn() as c:
                        cur = c.execute(
                            """INSERT INTO orders(customer_name,phone,table_no,total,payment_method,
                               payment_status,note,created_at) VALUES(?,?,?,?,?,?,?,?)""",
                            (customer_name.strip(), phone.strip(), table_no.strip(), total, payment,
                             "Chưa thanh toán", note.strip(), now_text())
                        )
                        order_id = cur.lastrowid
                        c.executemany(
                            """INSERT INTO order_items(order_id,item_id,item_name,quantity,unit_price)
                               VALUES(?,?,?,?,?)""",
                            [(order_id, item_id, name, qty, price) for item_id, name, qty, price in cart]
                        )
                    for item_id, _, _, _ in cart:
                        st.session_state[f"qty_{item_id}"] = 0
                    set_flash("success", f"Đặt món thành công! Mã đơn của bạn là #{order_id}. Hãy lưu mã đơn và số điện thoại để tra cứu.")
                    st.session_state["last_order_id"] = order_id
                    st.rerun()

    st.divider()
    st.subheader("🔎 Tra cứu đơn hàng")
    with st.form("track_order_form"):
        c1, c2 = st.columns(2)
        order_id_input = c1.number_input("Mã đơn hàng", min_value=1, step=1)
        phone_input = c2.text_input("Số điện thoại đặt món")
        track = st.form_submit_button("Tra cứu đơn hàng")
    if track:
        order = query_df("SELECT * FROM orders WHERE id=? AND phone=?", (int(order_id_input), phone_input.strip()))
        if order.empty:
            st.error("Không tìm thấy đơn hàng. Vui lòng kiểm tra mã đơn và số điện thoại.")
        else:
            o = order.iloc[0]
            st.success(f"Đơn hàng #{int(o['id'])} — {o['status']}")
            st.write(f"**Khách hàng:** {o['customer_name']}  |  **Ngày đặt:** {o['created_at']}")
            st.write(f"**Tổng tiền:** {money(o['total'])}  |  **Thanh toán:** {o['payment_status']}")
            details = query_df("SELECT item_name AS 'Món',quantity AS 'Số lượng',unit_price AS 'Đơn giá' FROM order_items WHERE order_id=?", (int(o['id']),))
            st.dataframe(details, hide_index=True, width="stretch")
            if o["status"] == "Chờ xử lý":
                if st.button("Yêu cầu hủy đơn hàng", key=f"cancel_{int(o['id'])}"):
                    with get_conn() as c:
                        c.execute("UPDATE orders SET status='Đã hủy' WHERE id=? AND status='Chờ xử lý'", (int(o["id"]),))
                    st.success("Đã gửi yêu cầu hủy đơn. Đơn hàng được cập nhật trạng thái Đã hủy.")
                    st.rerun()

# ============================================================
# ĐĂNG NHẬP / TÀI KHOẢN CHỦ QUÁN VÀ NHÂN VIÊN
# ============================================================
def owner_login():
    st.title("🔐 Đăng nhập quản trị")
    st.caption("Khu vực dành cho chủ quán và nhân viên được cấp tài khoản.")
    with st.form("owner_login_form"):
        username = st.text_input("Tên đăng nhập")
        password = st.text_input("Mật khẩu", type="password")
        submitted = st.form_submit_button("Đăng nhập", type="primary", use_container_width=True)
    if submitted:
        users = query_df("SELECT * FROM users WHERE username=? AND active=1", (username.strip(),))
        if not users.empty and verify_password(password, users.iloc[0]["password_hash"]):
            user = users.iloc[0]
            st.session_state["auth_user"] = {
                "id": int(user["id"]), "username": user["username"],
                "full_name": user["full_name"], "role": user["role"]
            }
            st.rerun()
        else:
            st.error("Tên đăng nhập hoặc mật khẩu không đúng, hoặc tài khoản đã bị khóa.")

def require_owner():
    user = st.session_state.get("auth_user")
    if not user:
        owner_login()
        return False
    return True

def change_password_tab():
    st.subheader("🔑 Đổi mật khẩu")
    with st.form("change_password_form"):
        old = st.text_input("Mật khẩu hiện tại", type="password")
        new = st.text_input("Mật khẩu mới", type="password")
        confirm = st.text_input("Nhập lại mật khẩu mới", type="password")
        submitted = st.form_submit_button("Cập nhật mật khẩu", type="primary")
    if submitted:
        row = query_df("SELECT password_hash FROM users WHERE id=?", (st.session_state.auth_user["id"],))
        if row.empty or not verify_password(old, row.iloc[0]["password_hash"]):
            st.error("Mật khẩu hiện tại không chính xác.")
        elif len(new) < 8:
            st.error("Mật khẩu mới phải có ít nhất 8 ký tự.")
        elif new != confirm:
            st.error("Mật khẩu nhập lại không khớp.")
        else:
            with get_conn() as c:
                c.execute("UPDATE users SET password_hash=? WHERE id=?",
                          (hash_password(new), st.session_state.auth_user["id"]))
            st.success("Đổi mật khẩu thành công.")

# ============================================================
# QUẢN LÝ ĐƠN HÀNG
# ============================================================
def tab_orders():
    st.subheader("📋 Quản lý đơn hàng")
    c1, c2, c3 = st.columns(3)
    status_filter = c1.multiselect("Trạng thái", STATUSES, default=STATUSES[:2] + ["Hoàn thành"])
    start_date = c2.date_input("Từ ngày", value=date.today() - timedelta(days=30))
    end_date = c3.date_input("Đến ngày", value=date.today())
    orders = query_df("SELECT * FROM orders ORDER BY id DESC")
    if not orders.empty:
        orders["date_only"] = pd.to_datetime(orders["created_at"], errors="coerce").dt.date
        orders = orders[(orders["date_only"] >= start_date) & (orders["date_only"] <= end_date)]
        if status_filter:
            orders = orders[orders["status"].isin(status_filter)]
    display = orders.drop(columns=["date_only"], errors="ignore")
    st.dataframe(display, hide_index=True, width="stretch")
    if orders.empty:
        st.info("Không có đơn hàng phù hợp.")
        return
    oid = st.selectbox("Chọn mã đơn để xem chi tiết", orders["id"].astype(int).tolist())
    order = orders[orders["id"] == oid].iloc[0]
    items = query_df("""SELECT item_name AS 'Món', quantity AS 'Số lượng',
                        unit_price AS 'Đơn giá', quantity*unit_price AS 'Thành tiền'
                        FROM order_items WHERE order_id=?""", (int(oid),))
    st.markdown(f"**Đơn #{oid} — {order['customer_name']} — {money(order['total'])}**")
    st.dataframe(items, hide_index=True, width="stretch")
    with st.form(f"update_order_{oid}"):
        c1, c2 = st.columns(2)
        new_status = c1.selectbox("Trạng thái đơn", STATUSES, index=STATUSES.index(order["status"]))
        payment_status = c2.selectbox("Thanh toán", ["Chưa thanh toán", "Đã thanh toán", "Hoàn tiền"],
                                      index=["Chưa thanh toán", "Đã thanh toán", "Hoàn tiền"].index(order["payment_status"])
                                      if order["payment_status"] in ["Chưa thanh toán", "Đã thanh toán", "Hoàn tiền"] else 0)
        if st.form_submit_button("Lưu cập nhật"):
            with get_conn() as c:
                c.execute("UPDATE orders SET status=?,payment_status=? WHERE id=?",
                          (new_status, payment_status, int(oid)))
            st.success("Đã cập nhật đơn hàng.")
            st.rerun()

# ============================================================
# QUẢN LÝ THỰC ĐƠN
# ============================================================
def tab_menu():
    st.subheader("🍽️ Quản lý thực đơn")
    df = query_df("SELECT id,name,category,price,description,image_url,available FROM menu_items ORDER BY id")
    if not df.empty:
        edited = st.data_editor(
            df, hide_index=True, width="stretch", disabled=["id"],
            column_config={
                "category": st.column_config.SelectboxColumn("Danh mục", options=CATEGORIES),
                "price": st.column_config.NumberColumn("Giá (VNĐ)", min_value=0, step=1000),
                "available": st.column_config.CheckboxColumn("Đang bán"),
                "image_url": st.column_config.TextColumn("Đường dẫn ảnh"),
            }
        )
        if st.button("💾 Lưu thay đổi thực đơn", type="primary"):
            with get_conn() as c:
                for _, r in edited.iterrows():
                    c.execute("""UPDATE menu_items SET name=?,category=?,price=?,description=?,
                                 image_url=?,available=? WHERE id=?""",
                              (str(r["name"]).strip(), r["category"], int(r["price"]),
                               str(r["description"] or ""), str(r["image_url"] or ""),
                               int(bool(r["available"])), int(r["id"])))
            st.success("Đã lưu thực đơn.")
            st.rerun()

    st.divider()
    st.markdown("#### ➕ Thêm món mới")
    with st.form("add_menu_item", clear_on_submit=True):
        name = st.text_input("Tên món *")
        category = st.selectbox("Danh mục", CATEGORIES)
        price = st.number_input("Giá (VNĐ)", min_value=0, step=1000)
        description = st.text_area("Mô tả")
        image_url = st.text_input("URL hình ảnh (không bắt buộc)")
        upload = st.file_uploader("Hoặc tải ảnh từ máy", type=["png", "jpg", "jpeg", "webp"], key="new_item_image")
        submit = st.form_submit_button("Thêm món")
        if submit:
            if not name.strip():
                st.error("Vui lòng nhập tên món.")
            else:
                saved_image = save_uploaded_image(upload) if upload else image_url.strip()
                with get_conn() as c:
                    c.execute("""INSERT INTO menu_items(name,category,price,description,image_url)
                                 VALUES(?,?,?,?,?)""",
                              (name.strip(), category, int(price), description.strip(), saved_image))
                st.success("Đã thêm món mới.")
                st.rerun()

    st.divider()
    st.markdown("#### 🖼️ Xem trước ảnh món ăn")
    preview_url = st.text_input("Nhập URL ảnh để xem trước", key="preview_url")
    if preview_url:
        render_food_image(preview_url)

# ============================================================
# BÁO CÁO / NHÂN VIÊN
# ============================================================
def tab_revenue():
    st.subheader("📈 Báo cáo doanh thu")
    all_orders = query_df("SELECT * FROM orders")
    completed = all_orders[all_orders["status"] == "Hoàn thành"] if not all_orders.empty else all_orders
    revenue = int(completed["total"].sum()) if not completed.empty else 0
    c1, c2, c3 = st.columns(3)
    c1.metric("Doanh thu đã hoàn thành", money(revenue))
    c2.metric("Đơn hoàn thành", len(completed))
    c3.metric("Tổng đơn", len(all_orders))
    if completed.empty:
        st.info("Chưa có đơn hoàn thành để thống kê.")
        return
    completed = completed.copy()
    completed["Ngày"] = pd.to_datetime(completed["created_at"], errors="coerce").dt.date
    daily = completed.groupby("Ngày", as_index=False)["total"].sum().rename(columns={"total": "Doanh thu"})
    st.markdown("#### Doanh thu theo ngày")
    st.line_chart(daily.set_index("Ngày"))
    st.markdown("#### Món bán chạy")
    top = query_df("""SELECT item_name AS 'Tên món', SUM(quantity) AS 'Số lượng bán',
                      SUM(quantity*unit_price) AS 'Doanh thu'
                      FROM order_items oi JOIN orders o ON o.id=oi.order_id
                      WHERE o.status='Hoàn thành'
                      GROUP BY item_name ORDER BY SUM(quantity) DESC""")
    st.dataframe(top, hide_index=True, width="stretch")
    csv = completed.to_csv(index=False).encode("utf-8-sig")
    st.download_button("⬇️ Tải báo cáo đơn hoàn thành (CSV)", csv,
                       file_name="bao_cao_doanh_thu.csv", mime="text/csv")

def tab_users():
    if st.session_state.auth_user["role"] != "owner":
        st.warning("Chỉ chủ quán mới có quyền quản lý tài khoản.")
        return
    st.subheader("👥 Quản lý tài khoản nhân viên")
    users = query_df("SELECT id,username,full_name,role,active,created_at FROM users ORDER BY id")
    st.dataframe(users, hide_index=True, width="stretch")
    with st.form("create_staff", clear_on_submit=True):
        st.markdown("#### Tạo tài khoản")
        username = st.text_input("Tên đăng nhập mới")
        full_name = st.text_input("Họ tên nhân viên")
        password = st.text_input("Mật khẩu ban đầu (ít nhất 8 ký tự)", type="password")
        role = st.selectbox("Vai trò", ["staff", "owner"], format_func=lambda x: "Nhân viên" if x == "staff" else "Chủ quán")
        submitted = st.form_submit_button("Tạo tài khoản")
        if submitted:
            if not username.strip() or not full_name.strip():
                st.error("Vui lòng nhập tên đăng nhập và họ tên.")
            elif len(password) < 8:
                st.error("Mật khẩu phải có ít nhất 8 ký tự.")
            else:
                try:
                    with get_conn() as c:
                        c.execute("""INSERT INTO users(username,password_hash,full_name,role,created_at)
                                     VALUES(?,?,?,?,?)""",
                                  (username.strip(), hash_password(password), full_name.strip(), role, now_text()))
                    st.success("Đã tạo tài khoản.")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("Tên đăng nhập đã tồn tại.")
    st.markdown("#### Khóa / mở tài khoản")
    if not users.empty:
        target = st.selectbox("Chọn tài khoản", users["id"].astype(int).tolist(),
                              format_func=lambda x: f"{x} — {users[users.id==x].iloc[0]['username']}")
        target_row = users[users["id"] == target].iloc[0]
        if int(target) == st.session_state.auth_user["id"]:
            st.caption("Bạn không thể tự khóa tài khoản đang đăng nhập.")
        else:
            new_active = not bool(target_row["active"])
            label = "Mở khóa tài khoản" if new_active else "Khóa tài khoản"
            if st.button(label):
                with get_conn() as c:
                    c.execute("UPDATE users SET active=? WHERE id=?", (int(new_active), int(target)))
                st.success("Đã cập nhật trạng thái tài khoản.")
                st.rerun()

def page_owner():
    if not require_owner():
        return
    user = st.session_state.auth_user
    st.title("👨‍🍳 Trung tâm quản lý quán ăn")
    st.caption(f"Xin chào, {user['full_name'] or user['username']} · Vai trò: {'Chủ quán' if user['role']=='owner' else 'Nhân viên'}")
    if st.sidebar.button("🚪 Đăng xuất"):
        st.session_state.pop("auth_user", None)
        st.rerun()
    tabs = st.tabs(["📋 Đơn hàng", "🍽️ Thực đơn", "📈 Doanh thu", "🔑 Đổi mật khẩu"] +
                   (["👥 Tài khoản"] if user["role"] == "owner" else []))
    with tabs[0]:
        tab_orders()
    with tabs[1]:
        tab_menu()
    with tabs[2]:
        tab_revenue()
    with tabs[3]:
        change_password_tab()
    if user["role"] == "owner":
        with tabs[4]:
            tab_users()

# ============================================================
# MAIN
# ============================================================
def main():
    st.set_page_config(page_title="Quản lý quán ăn", page_icon="🍜", layout="wide")
    st.markdown("""
    <style>
    .block-container {padding-top: 1.6rem; padding-bottom: 3rem;}
    [data-testid="stMetric"] {background: rgba(128,128,128,.08); padding: 14px; border-radius: 12px;}
    </style>
    """, unsafe_allow_html=True)
    init_db()
    st.sidebar.title("🍜 QUÁN ĂN")
    role = st.sidebar.radio("Chọn khu vực", ["Khách hàng", "Chủ quán"])
    st.sidebar.caption("Hệ thống đặt món và quản lý quán ăn")
    if role == "Khách hàng":
        page_customer()
    else:
        page_owner()

if __name__ == "__main__":
    main()
