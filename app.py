from flask import Flask,render_template,request,jsonify,redirect,url_for,session
import mysql.connector as mysql
from mysql.connector import errorcode
from mysql.connector import Error
from werkzeug.security import generate_password_hash as hashpw 
from werkzeug.security import check_password_hash as checkhash
from datetime import date,datetime
from dotenv import load_dotenv as ldv
import os
from functools import wraps

ldv()
app=Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")
host=os.getenv("DB_HOST")
user=os.getenv("DB_USER")
password=os.getenv("DB_PASSWORD")
database = os.getenv("DB_NAME")

if not app.secret_key:
    raise ValueError("No secret key set for Flask application")

if not all([host,user,password,database]):
    raise ValueError("Database configuration incomplete")

# ✅ FIXED: db_connect now raises instead of returning jsonify
def db_connect():
    return mysql.connect(
        host=host,
        user=user,
        password=password,
        database=database
    )

def login_required(f):
    @wraps(f)
    def wrapper(*args,**kwargs):
        if "user_id" not in session:
            return redirect(url_for("log"))
        return f(*args,**kwargs)
    return wrapper

@app.route('/')
def index():
    return render_template('html/index.html')

@app.route('/log')
def log():
    return render_template('html/auth.html')

@app.route('/reg')
def reg():
    return render_template('html/regist.html')

@app.route('/userhome')
@login_required
def home():
    db = None
    cur = None
    try:
        db = db_connect()
        cur = db.cursor(dictionary=True)
        cur.execute("SELECT username FROM userinfo WHERE userid = %s", (session["user_id"],))
        user = cur.fetchone()
    except mysql.Error as e:
        return jsonify({"status":"ERROR","message":"Database error","error":str(e)}),500
    finally:
        if cur:
            cur.close()
        if db:
            db.close()

    if not user:
        return redirect(url_for("log"))
    return render_template('html/home.html', username=user["username"])

def registaction(usr,pw,dob):
    if not usr or not pw or not dob:
        return {"status":"ERROR","message":"Missing required fields."},400

    hashedpw = hashpw(pw)

    db = None
    cur = None
    try:
        db = db_connect()
        cur = db.cursor(buffered=True,dictionary=True)
        sql = """INSERT INTO userinfo(username,password_hash,Dob) VALUES(%s,%s,%s)"""
        cur.execute(sql,(usr,hashedpw,dob))
        db.commit()
    except mysql.Error as e:
        if db:
            db.rollback()
        return {"status":"ERROR","message":"Database error","error":str(e)},500
    finally:
        if cur:
            cur.close()
        if db:
            db.close()

    return {"status":"SUCCESS","message":"Registration successful."},200

def calculate_age(dob):
    today = date.today()
    if not isinstance(dob,date):
        return "Invalid Date of Birth.",400
    real_age = today.year - dob.year - (
        (today.month, today.day) < (dob.month, dob.day)
    )
    if real_age <= 0:
        return "Age or Date of Birth invalid.",400
    return real_age

@app.route('/regist', methods=["POST"])
def regist():
    data = request.get_json()
    if not data:
        return jsonify({"message":"Data fetching was unsuccessful."}),400

    username = data.get("username")
    pw = data.get("password")
    dobstr = data.get("dob")

    if not all([username,pw,dobstr]):
        return jsonify({"status":"ERROR","message":"Some data was missing."}),400

    try:
        dob = datetime.strptime(dobstr, "%Y-%m-%d").date()
    except ValueError:
        return jsonify({"status":"ERROR","message":"Date of Birth format invalid."}),400

    age = calculate_age(dob)
    if isinstance(age, tuple):
        return jsonify({"message": age[0]}), age[1]

    result, status = registaction(username,pw,dob)
    return jsonify(result), status

@app.route('/login',methods=["POST"])
def login():
    db = None
    cur = None

    data = request.get_json()
    if not data:
        return jsonify({"message":"Missing Data."}),400

    username = data.get("username")
    password = data.get("userpass")

    if not all([username,password]):
        return jsonify({"status":"ERROR","message":"Username or Password Missing"}),400

    try:
        db = db_connect()
        cur = db.cursor(buffered=True,dictionary=True)
        sql = """SELECT userid,password_hash FROM userinfo WHERE username=%s"""
        cur.execute(sql,(username,))
        user = cur.fetchone()
    except mysql.Error as e:
        return jsonify({"status":"ERROR","message":"Database Error.","error":str(e)}),500
    finally:
        if cur:
            cur.close()
        if db:
            db.close()

    if not user:
        return jsonify({"status":"ERROR","message":"User not found."}),404

    if not checkhash(user["password_hash"],password):
        return jsonify({"status":"ERROR","message":"Password wrong."}),401

    session["user_id"] = user["userid"]

    return jsonify({"status":"SUCCESS","message":"Welcome Back.","redirect":"/userhome"}),200

@app.route('/notes',methods=["GET"])
@login_required
def getnote():
    db = None
    cur = None
    try:
        db = db_connect()
        cur = db.cursor(dictionary=True)
        sql = """SELECT note_id,title,content,created_at FROM user_notes WHERE user_id=%s"""
        cur.execute(sql,(session["user_id"],))
        notes = cur.fetchall()
    except mysql.Error as e:
        return jsonify({"status":"ERROR","message":"Database Error.","error":str(e)}),500
    finally:
        if cur:
            cur.close()
        if db:
            db.close()

    return jsonify({"status":"SUCCESS","notes":notes or []})

@app.route('/notes',methods=["POST"])
@login_required
def create_note():
    db = None
    cur = None
    data = request.get_json()
    if not data:
        return jsonify({"status":"ERROR","message":"Missing JSON Data"}),400

    title = data.get("title")
    content = data.get("content")

    if not title or not content:
        return jsonify({"status":"ERROR","message":"Missing Input Data."}),400

    try:
        db = db_connect()
        cur = db.cursor()
        sql = """INSERT INTO user_notes(user_id,title,content) VALUES(%s,%s,%s)"""
        cur.execute(sql,(session["user_id"],title,content))
        db.commit()
    except mysql.Error as e:
        if db:
            db.rollback()
        return jsonify({"status":"ERROR","message":"Database Error.","error":str(e)}),500
    finally:
        if cur:
            cur.close()
        if db:
            db.close()

    return jsonify({"status":"SUCCESS","message":"Note created."})

@app.route('/notes', methods=["PUT"])
@login_required
def updatenote():
    db = None
    cur = None

    data = request.get_json()
    if not data:
        return jsonify({"status": "ERROR", "message": "Missing JSON Data"}), 400

    content = data.get("content")
    getids = data.get("noteid")

    if not getids:
        return jsonify({"status": "ERROR", "message": "Raw note id had error when fetched."}), 400

    # Allow single ID or list
    if isinstance(getids, list):
        try:
            noteids = [int(i) for i in getids]
        except ValueError:
            return jsonify({"status": "ERROR", "message": "Note IDs must be integers."}), 400
    else:
        try:
            noteids = [int(getids)]
        except ValueError:
            return jsonify({"status": "ERROR", "message": "Note IDs must be integers."}), 400

    if not content:
        return jsonify({"status": "ERROR", "message": "Missing Input Data."}), 400

    try:
        db = db_connect()
        cur = db.cursor(buffered=True, dictionary=True)

        placeholders = ",".join(["%s"] * len(noteids))

        sql = f"""
            UPDATE user_notes
            SET content = CONCAT(content, %s)
            WHERE user_id = %s
            AND note_id IN ({placeholders})
        """

        cur.execute(sql, (" " + content, session["user_id"], *noteids))
        db.commit()

        return jsonify({"status": "SUCCESS", "message": "Note Updated."})

    except mysql.Error as e:
        if db:
            db.rollback()
        return jsonify({
            "status": "ERROR", 
            "message": "Database Error.",
            "error": str(e)
        }), 500

    finally:
        if cur:
            cur.close()
        if db:
            db.close()

@app.route('/notes',methods=["DELETE"])
@login_required
def delnotes():
    db = None
    cur = None
    data = request.get_json()
    if not data:
        return jsonify({"status":"ERROR","message":"Data fetching failure."}),400

    ids = data.get("ids")
    if not ids:
        return jsonify({"status":"ERROR","message":"No note(s) selected."}),400

    try:
        noteids = [int(i) for i in ids]
    except:
        return jsonify({"status":"ERROR","message":"Note IDs must be integers."}),400

    try:
        db = db_connect()
        cur = db.cursor()
        placeholders = ",".join(["%s"]*len(noteids))
        sql = f"""DELETE FROM user_notes WHERE user_id=%s AND note_id IN ({placeholders})"""
        cur.execute(sql,(session["user_id"],*noteids))
        db.commit()
    except mysql.Error as e:
        if db:
            db.rollback()
        return jsonify({"status":"ERROR","message":"Database Error.","error":str(e)}),500
    finally:
        if cur:
            cur.close()
        if db:
            db.close()

    return jsonify({"status":"SUCCESS","message":"Note Deleted."})

if __name__ == "__main__":
    app.run(debug=True)
