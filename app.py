from flask import Flask, jsonify, render_template, request, redirect, url_for
from flask_pymongo import PyMongo
from bson.objectid import ObjectId
from dotenv import load_dotenv
import certifi
import os

# Load env vars
load_dotenv()

app = Flask(__name__)
app.config["MONGO_URI"] = os.getenv("MONGO_URI")
app.secret_key = os.getenv("SECRET_KEY")

# Atlas and explicitly TLS-enabled MongoDB URIs need a CA bundle. A local
# mongodb:// URI uses plaintext by default, which is also how CI's temporary
# MongoDB service is configured.
mongo_uri = (app.config.get("MONGO_URI") or "").lower()
uses_tls = mongo_uri.startswith("mongodb+srv://") or "tls=true" in mongo_uri or "ssl=true" in mongo_uri
mongo = PyMongo(app, tlsCAFile=certifi.where()) if uses_tls else PyMongo(app)

# Health check for the running Flask service
@app.route('/health')
def health():
    try:
        mongo.cx.admin.command('ping')
        return jsonify(status='healthy', database='connected'), 200
    except Exception:
        app.logger.exception('MongoDB health check failed')
        return jsonify(status='unhealthy', database='unavailable'), 503

# Home page -> list students
@app.route('/')
def index():
    students = mongo.db.students.find()
    return render_template('index.html', students=students)

# Add student
@app.route('/add', methods=['GET', 'POST'])
def add_student():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        course = request.form['course']
        mongo.db.students.insert_one({
            "name": name,
            "email": email,
            "course": course
        })
        return redirect(url_for('index'))
    return render_template('add_student.html')

# Update student
@app.route('/update/<student_id>', methods=['GET', 'POST'])
def update_student(student_id):
    student = mongo.db.students.find_one({"_id": ObjectId(student_id)})
    if request.method == 'POST':
        new_name = request.form['name']
        new_email = request.form['email']
        new_course = request.form['course']
        mongo.db.students.update_one(
            {"_id": ObjectId(student_id)},
            {"$set": {"name": new_name, "email": new_email, "course": new_course}}
        )
        return redirect(url_for('index'))
    return render_template('update_student.html', student=student)


# Delete student
@app.route('/delete/<student_id>')
def delete_student(student_id):
    mongo.db.students.delete_one({"_id": ObjectId(student_id)})
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(host="0.0.0.0", debug=True, port=5000)


