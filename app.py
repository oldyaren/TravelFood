import os
import re
import sqlite3
import uuid
from flask import Flask, jsonify, request
from flask_cors import CORS
from flasgger import Swagger
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

# 讓回傳的 JSON 直接顯示繁體中文（相容不同版本 Flask）
try:
    app.json.ensure_ascii = False
except Exception:
    app.config["JSON_AS_ASCII"] = False

CORS(app)  # 啟用 CORS 跨來源存取，允許前端呼叫此 API
swagger = Swagger(app)  # 初始化 Swagger（預設網址為 /apidocs）

# 確保資料庫檔案固定建立在與 app.py 同一層資料夾
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "products.db")


# ==========================================
# SQLite 資料庫初始化與預設資料寫入
# ==========================================
def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # 讓查詢結果可用欄位名稱存取
    return conn


def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. 產品資料表（NexusERP 原有功能）
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            num INTEGER NOT NULL,
            remark TEXT DEFAULT ''
        )
    """)

    # 若產品資料表為空，自動寫入 6 筆初始範例產品
    cursor.execute("SELECT COUNT(*) FROM products")
    count = cursor.fetchone()[0]
    if count == 0:
        default_products = [
            ("c7a9e2b1-4f3a-4d8e-9b2c-1a2b3c4d5e01", "咖啡", "飲料", 49, 50, "現煮美式咖啡"),
            ("c7a9e2b1-4f3a-4d8e-9b2c-1a2b3c4d5e02", "紅茶", "飲料", 30, 80, "古早味紅茶"),
            ("c7a9e2b1-4f3a-4d8e-9b2c-1a2b3c4d5e03", "綠茶", "飲料", 25, 60, "無糖茉莉綠茶"),
            ("c7a9e2b1-4f3a-4d8e-9b2c-1a2b3c4d5e04", "保久乳", "乳製品", 35, 40, "原味保久乳250ml"),
            ("c7a9e2b1-4f3a-4d8e-9b2c-1a2b3c4d5e05", "餅乾", "零食", 45, 18, "經典奶油酥餅"),
            ("c7a9e2b1-4f3a-4d8e-9b2c-1a2b3c4d5e06", "泡麵", "食品", 55, 8, "紅燒牛肉風味麵"),
        ]
        cursor.executemany(
            "INSERT INTO products (id, name, category, price, num, remark) VALUES (?, ?, ?, ?, ?, ?)",
            default_products,
        )

    # 2. 會員資料表（供 Vue.js 會員系統使用）
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS members (
            id TEXT PRIMARY KEY,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            email TEXT NOT NULL DEFAULT '',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 若會員資料表為空，預建 1 組展示用測試帳號（demo / demo123）
    cursor.execute("SELECT COUNT(*) FROM members")
    member_count = cursor.fetchone()[0]
    demo_member_id = "m0000001-0000-4000-8000-000000000001"
    if member_count == 0:
        cursor.execute(
            "INSERT INTO members (id, username, password_hash, email) VALUES (?, ?, ?, ?)",
            (
                demo_member_id,
                "demo",
                generate_password_hash("demo123"),
                "demo@nexuserp.local",
            ),
        )

    # 3. 待辦事項資料表（綁定會員 ID）
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS todos (
            id TEXT PRIMARY KEY,
            member_id TEXT NOT NULL,
            title TEXT NOT NULL,
            completed INTEGER NOT NULL DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 若待辦資料表為空，為測試帳號預建 3 筆初始待辦事項
    cursor.execute("SELECT COUNT(*) FROM todos")
    todo_count = cursor.fetchone()[0]
    if todo_count == 0:
        default_todos = [
            ("t0000001-0000-4000-8000-000000000001", demo_member_id, "檢視 NexusERP 前後端整合專案", 1),
            ("t0000002-0000-4000-8000-000000000002", demo_member_id, "測試 Vue 3 會員登入與資料庫同步", 0),
            ("t0000003-0000-4000-8000-000000000003", demo_member_id, "點擊待辦事項編輯或切換篩選頁籤", 0),
        ]
        cursor.executemany(
            "INSERT INTO todos (id, member_id, title, completed) VALUES (?, ?, ?, ?)",
            default_todos,
        )

    conn.commit()
    conn.close()


# 直接在載入時初始化資料庫（本機執行與 Render gunicorn 皆會執行）
init_db()


def row_to_dict(row):
    return {
        "id": row["id"],
        "name": row["name"],
        "category": row["category"],
        "price": row["price"],
        "num": row["num"],
        "remark": row["remark"],
    }


def parse_json_data():
    data = request.get_json(silent=True)
    if data is None or not isinstance(data, dict):
        return None
    return data


def validate_product_data(data, mode):
    editable_fields = ["name", "category", "price", "num", "remark"]
    cleaned_data = {}

    if mode == "post":
        for field in ["name", "category", "price", "num"]:
            if field not in data or data[field] is None:
                return None, "請提供完整的產品名稱、分類、價格與庫存數量"
    elif mode == "put":
        for field in editable_fields:
            if field not in data or data[field] is None:
                return None, "PUT 完整更新必須提供所有欄位（name、category、price、num、remark）"
    elif mode == "patch":
        if not any(field in data for field in editable_fields):
            return None, "PATCH 更新請至少提供一個要修改的欄位"

    if "name" in data:
        name = data["name"]
        if not isinstance(name, str) or name.strip() == "":
            return None, "產品名稱必須為非空白文字格式"
        cleaned_data["name"] = name.strip()

    if "category" in data:
        category = data["category"]
        if not isinstance(category, str) or category.strip() == "":
            return None, "產品分類必須為非空白文字格式"
        cleaned_data["category"] = category.strip()

    if "price" in data:
        price = data["price"]
        if isinstance(price, bool) or not isinstance(price, (int, float)) or price < 0:
            return None, "產品價格必須為非負數字"
        cleaned_data["price"] = price

    if "num" in data:
        num = data["num"]
        if isinstance(num, bool) or not isinstance(num, int) or num < 0:
            return None, "庫存數量必須為非負整數"
        cleaned_data["num"] = num

    if "remark" in data:
        remark = data["remark"]
        if not isinstance(remark, str):
            return None, "產品備註必須為文字格式"
        cleaned_data["remark"] = remark
    elif mode == "post":
        cleaned_data["remark"] = ""

    return cleaned_data, None


# ==========================================
# API 路由實作（SQLite 資料庫 CRUD）
# ==========================================
# ==========================================
# API 路由實作（SQLite 資料庫 CRUD）
# ==========================================
@app.route("/info", methods=["GET", "POST"])
def info():
    """
    系統健康檢查 API
    ---
    tags:
      - 系統狀態
    responses:
      200:
        description: API 運作正常
    """
    return jsonify({"message": "NexusERP Flask + SQLite API 運作正常!"}), 200


@app.route("/product", methods=["GET"])
def product_get_all():
    """
    取得所有產品列表
    ---
    tags:
      - 產品管理 (CRUD)
    responses:
      200:
        description: 成功回傳所有產品陣列
    """
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM products ORDER BY rowid ASC").fetchall()
    conn.close()
    return jsonify([row_to_dict(r) for r in rows]), 200


@app.route("/product/<string:id>", methods=["GET"])
def product_get(id):
    """
    依 ID 取得單一產品
    ---
    tags:
      - 產品管理 (CRUD)
    parameters:
      - name: id
        in: path
        type: string
        required: true
        description: 產品 UUID
    responses:
      200:
        description: 成功回傳產品資料
      404:
        description: 查無此產品
    """
    conn = get_db_connection()
    row = conn.execute("SELECT * FROM products WHERE id = ?", (id,)).fetchone()
    conn.close()
    if row is None:
        return jsonify({"error": "查無此產品"}), 404
    return jsonify(row_to_dict(row)), 200


@app.route("/product", methods=["POST"])
def product_add():
    """
    新增產品
    ---
    tags:
      - 產品管理 (CRUD)
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - name
            - category
            - price
            - num
          properties:
            name:
              type: string
              example: "烏龍茶"
            category:
              type: string
              example: "飲料"
            price:
              type: number
              example: 35
            num:
              type: integer
              example: 100
            remark:
              type: string
              example: "台灣高山烏龍"
    responses:
      201:
        description: 產品新增成功
      400:
        description: 欄位格式錯誤或缺少必填欄位
      409:
        description: 產品名稱重複
    """
    data = parse_json_data()
    if data is None:
        return jsonify({"error": "請傳送有效的 JSON 物件格式資料"}), 400

    cleaned_data, error_msg = validate_product_data(data, "post")
    if error_msg is not None:
        return jsonify({"error": error_msg}), 400

    conn = get_db_connection()
    dup = conn.execute(
        "SELECT id FROM products WHERE name = ?", (cleaned_data["name"],)
    ).fetchone()
    if dup is not None:
        conn.close()
        return jsonify({"error": "產品名稱已存在，不可以重複"}), 409

    new_id = str(uuid.uuid4())
    conn.execute(
        "INSERT INTO products (id, name, category, price, num, remark) VALUES (?, ?, ?, ?, ?, ?)",
        (
            new_id,
            cleaned_data["name"],
            cleaned_data["category"],
            cleaned_data["price"],
            cleaned_data["num"],
            cleaned_data["remark"],
        ),
    )
    conn.commit()
    new_row = conn.execute("SELECT * FROM products WHERE id = ?", (new_id,)).fetchone()
    conn.close()
    return jsonify(row_to_dict(new_row)), 201


@app.route("/product/<string:id>", methods=["PUT"])
def product_update_full(id):
    """
    完整更新產品資料 (PUT)
    ---
    tags:
      - 產品管理 (CRUD)
    parameters:
      - name: id
        in: path
        type: string
        required: true
        description: 產品 UUID
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - name
            - category
            - price
            - num
            - remark
          properties:
            name:
              type: string
              example: "拿鐵咖啡"
            category:
              type: string
              example: "飲料"
            price:
              type: number
              example: 65
            num:
              type: integer
              example: 40
            remark:
              type: string
              example: "香濃鮮奶拿鐵"
    responses:
      200:
        description: 更新成功
      400:
        description: 欄位格式錯誤
      404:
        description: 查無此產品
      409:
        description: 產品名稱重複
    """
    data = parse_json_data()
    if data is None:
        return jsonify({"error": "請傳送有效的 JSON 物件格式資料"}), 400

    cleaned_data, error_msg = validate_product_data(data, "put")
    if error_msg is not None:
        return jsonify({"error": error_msg}), 400

    conn = get_db_connection()
    target = conn.execute("SELECT * FROM products WHERE id = ?", (id,)).fetchone()
    if target is None:
        conn.close()
        return jsonify({"error": "查無此產品"}), 404

    dup = conn.execute(
        "SELECT id FROM products WHERE name = ? AND id != ?",
        (cleaned_data["name"], id),
    ).fetchone()
    if dup is not None:
        conn.close()
        return jsonify({"error": "產品名稱已存在，不可以重複"}), 409

    conn.execute(
        "UPDATE products SET name = ?, category = ?, price = ?, num = ?, remark = ? WHERE id = ?",
        (
            cleaned_data["name"],
            cleaned_data["category"],
            cleaned_data["price"],
            cleaned_data["num"],
            cleaned_data["remark"],
            id,
        ),
    )
    conn.commit()
    updated = conn.execute("SELECT * FROM products WHERE id = ?", (id,)).fetchone()
    conn.close()
    return jsonify(row_to_dict(updated)), 200


@app.route("/product/<string:id>", methods=["PATCH"])
def product_update_partial(id):
    """
    部分更新產品資料 (PATCH)
    ---
    tags:
      - 產品管理 (CRUD)
    parameters:
      - name: id
        in: path
        type: string
        required: true
        description: 產品 UUID
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            name:
              type: string
              example: "特調咖啡"
            category:
              type: string
              example: "飲料"
            price:
              type: number
              example: 55
            num:
              type: integer
              example: 30
            remark:
              type: string
              example: "限量特調"
    responses:
      200:
        description: 部分更新成功
      400:
        description: 欄位格式錯誤
      404:
        description: 查無此產品
      409:
        description: 產品名稱重複
    """
    data = parse_json_data()
    if data is None:
        return jsonify({"error": "請傳送有效的 JSON 物件格式資料"}), 400

    cleaned_data, error_msg = validate_product_data(data, "patch")
    if error_msg is not None:
        return jsonify({"error": error_msg}), 400

    conn = get_db_connection()
    target = conn.execute("SELECT * FROM products WHERE id = ?", (id,)).fetchone()
    if target is None:
        conn.close()
        return jsonify({"error": "查無此產品"}), 404

    if "name" in cleaned_data:
        dup = conn.execute(
            "SELECT id FROM products WHERE name = ? AND id != ?",
            (cleaned_data["name"], id),
        ).fetchone()
        if dup is not None:
            conn.close()
            return jsonify({"error": "產品名稱已存在，不可以重複"}), 409

    allowed_cols = {"name", "category", "price", "num", "remark"}
    set_clauses = []
    values = []
    for k, v in cleaned_data.items():
        if k in allowed_cols:
            set_clauses.append(f"{k} = ?")
            values.append(v)

    values.append(id)
    conn.execute(f"UPDATE products SET {', '.join(set_clauses)} WHERE id = ?", tuple(values))
    conn.commit()
    updated = conn.execute("SELECT * FROM products WHERE id = ?", (id,)).fetchone()
    conn.close()
    return jsonify(row_to_dict(updated)), 200


@app.route("/product/<string:id>", methods=["DELETE"])
def product_delete(id):
    """
    刪除產品
    ---
    tags:
      - 產品管理 (CRUD)
    parameters:
      - name: id
        in: path
        type: string
        required: true
        description: 產品 UUID
    responses:
      200:
        description: 刪除成功並回傳被刪除的產品資料
      404:
        description: 查無此產品
    """
    conn = get_db_connection()
    target = conn.execute("SELECT * FROM products WHERE id = ?", (id,)).fetchone()
    if target is None:
        conn.close()
        return jsonify({"error": "查無此產品"}), 404

    deleted_obj = row_to_dict(target)
    conn.execute("DELETE FROM products WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return jsonify(deleted_obj), 200



def todo_row_to_dict(row):
    return {
        "id": row["id"],
        "member_id": row["member_id"],
        "title": row["title"],
        "completed": bool(row["completed"]),
    }


# ==========================================
# 會員管理 API（註冊 / 登入）
# ==========================================
@app.route("/member/register", methods=["POST"])
def member_register():
    """
    會員註冊
    ---
    tags:
      - 會員管理 (Member)
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - username
            - password
            - email
          properties:
            username:
              type: string
              example: "user01"
            password:
              type: string
              example: "pass1234"
            email:
              type: string
              example: "user01@example.com"
    responses:
      201:
        description: 註冊成功
      400:
        description: 欄位格式錯誤
      409:
        description: 帳號已存在
    """
    data = parse_json_data()
    if data is None:
        return jsonify({"error": "請傳送有效的 JSON 物件格式資料"}), 400

    username = data.get("username", "")
    password = data.get("password", "")
    email = data.get("email", "")

    if not isinstance(username, str) or not re.match(r"^[A-Za-z0-9_]{3,20}$", username.strip()):
        return jsonify({"error": "帳號須為 3 至 20 碼英文字母、數字或底線"}), 400

    if not isinstance(password, str) or len(password) < 6 or len(password) > 50:
        return jsonify({"error": "密碼長度須為 6 至 50 個字元"}), 400

    if not isinstance(email, str) or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email.strip()):
        return jsonify({"error": "請輸入有效的 Email 格式"}), 400

    clean_username = username.strip()
    clean_email = email.strip()

    conn = get_db_connection()
    dup = conn.execute(
        "SELECT id FROM members WHERE username = ?", (clean_username,)
    ).fetchone()
    if dup is not None:
        conn.close()
        return jsonify({"error": "此帳號已被註冊，請更換其他帳號"}), 409

    new_id = str(uuid.uuid4())
    conn.execute(
        "INSERT INTO members (id, username, password_hash, email) VALUES (?, ?, ?, ?)",
        (new_id, clean_username, generate_password_hash(password), clean_email),
    )
    conn.commit()
    conn.close()

    return jsonify({
        "message": "註冊成功",
        "member": {
            "id": new_id,
            "username": clean_username,
            "email": clean_email,
        },
    }), 201


@app.route("/member/login", methods=["POST"])
def member_login():
    """
    會員登入驗證
    ---
    tags:
      - 會員管理 (Member)
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - username
            - password
          properties:
            username:
              type: string
              example: "demo"
            password:
              type: string
              example: "demo123"
    responses:
      200:
        description: 登入成功
      400:
        description: 缺少帳號或密碼
      401:
        description: 帳號或密碼錯誤
    """
    data = parse_json_data()
    if data is None:
        return jsonify({"error": "請傳送有效的 JSON 物件格式資料"}), 400

    username = data.get("username", "")
    password = data.get("password", "")

    if not isinstance(username, str) or username.strip() == "" or not isinstance(password, str) or password == "":
        return jsonify({"error": "請輸入帳號與密碼"}), 400

    conn = get_db_connection()
    member = conn.execute(
        "SELECT * FROM members WHERE username = ?", (username.strip(),)
    ).fetchone()
    conn.close()

    if member is None or not check_password_hash(member["password_hash"], password):
        return jsonify({"error": "帳號或密碼錯誤"}), 401

    return jsonify({
        "message": "登入成功",
        "member": {
            "id": member["id"],
            "username": member["username"],
            "email": member["email"],
        },
    }), 200


# ==========================================
# 待辦事項 API（Todos CRUD）
# ==========================================
@app.route("/todos", methods=["GET"])
def todos_get_all():
    """
    取得指定會員的所有待辦事項
    ---
    tags:
      - 待辦事項管理 (Todos)
    parameters:
      - name: member_id
        in: query
        type: string
        required: true
        description: 會員 UUID
    responses:
      200:
        description: 成功回傳待辦事項陣列
      400:
        description: 缺少 member_id 參數
    """
    member_id = request.args.get("member_id", "").strip()
    if not member_id:
        return jsonify({"error": "請提供 member_id 參數"}), 400

    conn = get_db_connection()
    rows = conn.execute(
        "SELECT * FROM todos WHERE member_id = ? ORDER BY created_at ASC, rowid ASC",
        (member_id,),
    ).fetchall()
    conn.close()
    return jsonify([todo_row_to_dict(r) for r in rows]), 200


@app.route("/todos", methods=["POST"])
def todos_add():
    """
    新增待辦事項
    ---
    tags:
      - 待辦事項管理 (Todos)
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - member_id
            - title
          properties:
            member_id:
              type: string
              example: "m0000001-0000-4000-8000-000000000001"
            title:
              type: string
              example: "完成 Vue 3 API 串接"
            completed:
              type: boolean
              example: false
    responses:
      201:
        description: 新增成功
      400:
        description: 欄位格式錯誤
      404:
        description: 查無此會員
    """
    data = parse_json_data()
    if data is None:
        return jsonify({"error": "請傳送有效的 JSON 物件格式資料"}), 400

    member_id = data.get("member_id", "")
    title = data.get("title", "")
    completed = data.get("completed", False)

    if not isinstance(member_id, str) or member_id.strip() == "":
        return jsonify({"error": "請提供有效的會員 ID"}), 400
    if not isinstance(title, str) or title.strip() == "":
        return jsonify({"error": "待辦事項內容不可為空白"}), 400
    if not isinstance(completed, bool):
        return jsonify({"error": "completed 欄位必須為布林值"}), 400

    conn = get_db_connection()
    member = conn.execute("SELECT id FROM members WHERE id = ?", (member_id.strip(),)).fetchone()
    if member is None:
        conn.close()
        return jsonify({"error": "查無此會員"}), 404

    new_id = str(uuid.uuid4())
    conn.execute(
        "INSERT INTO todos (id, member_id, title, completed) VALUES (?, ?, ?, ?)",
        (new_id, member_id.strip(), title.strip(), 1 if completed else 0),
    )
    conn.commit()
    new_row = conn.execute("SELECT * FROM todos WHERE id = ?", (new_id,)).fetchone()
    conn.close()
    return jsonify(todo_row_to_dict(new_row)), 201


@app.route("/todos/clear", methods=["DELETE"])
def todos_clear():
    """
    清除指定會員的所有待辦事項
    ---
    tags:
      - 待辦事項管理 (Todos)
    parameters:
      - name: member_id
        in: query
        type: string
        required: true
        description: 會員 UUID
    responses:
      200:
        description: 已清除所有待辦事項
      400:
        description: 缺少 member_id 參數
    """
    member_id = request.args.get("member_id", "").strip()
    if not member_id:
        return jsonify({"error": "請提供 member_id 參數"}), 400

    conn = get_db_connection()
    cursor = conn.execute("DELETE FROM todos WHERE member_id = ?", (member_id,))
    deleted_count = cursor.rowcount
    conn.commit()
    conn.close()
    return jsonify({"message": "已清除所有任務", "deleted_count": deleted_count}), 200


@app.route("/todos/<string:id>", methods=["PATCH"])
def todos_update(id):
    """
    更新待辦事項（標題或完成狀態）
    ---
    tags:
      - 待辦事項管理 (Todos)
    parameters:
      - name: id
        in: path
        type: string
        required: true
        description: 待辦事項 UUID
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            title:
              type: string
              example: "更新後的任務名稱"
            completed:
              type: boolean
              example: true
    responses:
      200:
        description: 更新成功
      400:
        description: 欄位格式錯誤
      404:
        description: 查無此待辦事項
    """
    data = parse_json_data()
    if data is None:
        return jsonify({"error": "請傳送有效的 JSON 物件格式資料"}), 400

    set_clauses = []
    values = []

    if "title" in data:
        title = data["title"]
        if not isinstance(title, str) or title.strip() == "":
            return jsonify({"error": "待辦事項內容不可為空白"}), 400
        set_clauses.append("title = ?")
        values.append(title.strip())

    if "completed" in data:
        completed = data["completed"]
        if not isinstance(completed, bool):
            return jsonify({"error": "completed 欄位必須為布林值"}), 400
        set_clauses.append("completed = ?")
        values.append(1 if completed else 0)

    if not set_clauses:
        return jsonify({"error": "請至少提供 title 或 completed 其中一個要修改的欄位"}), 400

    conn = get_db_connection()
    target = conn.execute("SELECT * FROM todos WHERE id = ?", (id,)).fetchone()
    if target is None:
        conn.close()
        return jsonify({"error": "查無此待辦事項"}), 404

    values.append(id)
    conn.execute(f"UPDATE todos SET {', '.join(set_clauses)} WHERE id = ?", tuple(values))
    conn.commit()
    updated = conn.execute("SELECT * FROM todos WHERE id = ?", (id,)).fetchone()
    conn.close()
    return jsonify(todo_row_to_dict(updated)), 200


@app.route("/todos/<string:id>", methods=["DELETE"])
def todos_delete(id):
    """
    刪除單筆待辦事項
    ---
    tags:
      - 待辦事項管理 (Todos)
    parameters:
      - name: id
        in: path
        type: string
        required: true
        description: 待辦事項 UUID
    responses:
      200:
        description: 刪除成功
      404:
        description: 查無此待辦事項
    """
    conn = get_db_connection()
    target = conn.execute("SELECT * FROM todos WHERE id = ?", (id,)).fetchone()
    if target is None:
        conn.close()
        return jsonify({"error": "查無此待辦事項"}), 404

    deleted_obj = todo_row_to_dict(target)
    conn.execute("DELETE FROM todos WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return jsonify(deleted_obj), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8081))
    app.run(debug=True, host="0.0.0.0", port=port)
    