import os
import sqlite3
import uuid
from flask import Flask, jsonify, request
from flask_cors import CORS

from flasgger import Swagger

app = Flask(__name__)

# 讓回傳的 JSON 直接顯示繁體中文（相容不同版本 Flask）
try:
    app.json.ensure_ascii = False
except Exception:
    app.config["JSON_AS_ASCII"] = False

CORS(app)  # 啟用 CORS 跨來源存取，允許前端呼叫此 API
swagger = Swagger(app)  # 初始化 Swagger（預設網址為 /apidocs）

CORS(app)  # 啟用 CORS 跨來源存取，允許前端呼叫此 API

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

    # 若資料表為空，自動寫入 6 筆初始範例產品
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



if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8081))
    app.run(debug=True, host="0.0.0.0", port=port)