import mysql.connector
from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'deposito_app'
}

# KONEKSI DATABASE DAN CRUD
class Database:
    def __init__(self):
        self.conn = mysql.connector.connect(**DB_CONFIG)
        self.cursor = self.conn.cursor()
    
    def create(self, bulan, jumlah):
        query = "INSERT INTO data_deposito (bulan, jumlah_deposito) VALUES (%s, %s)"
        self.cursor.execute(query, (bulan, jumlah))
        self.conn.commit()
    
    def read(self):
        query = "SELECT * FROM data_deposito ORDER BY bulan ASC"
        self.cursor.execute(query)
        return self.cursor.fetchall()
    
    def delete(self, id):
        query = "DELETE FROM data_deposito WHERE id = %s"
        self.cursor.execute(query, (id,))
        self.conn.commit()
    
    def get_model_parameters(self):
        query = "SELECT slope, intercept FROM model_parameters ORDER BY timestamp DESC LIMIT 1"
        self.cursor.execute(query)
        return self.cursor.fetchone()
    
    def save_model_parameters(self, slope, intercept):
        query = "INSERT INTO model_parameters (slope, intercept) VALUES (%s, %s)"
        self.cursor.execute(query, (slope, intercept))
        self.conn.commit()

# Linear Regression Model dengan 1 neuron
class DepositoPredictor:
    def __init__(self, bulan_list, jumlah_list):
        self.bulan = bulan_list
        self.jumlah = jumlah_list
        self.slope = None
        self.intercept = None
    
    def train(self):
        # Model dilatih dengan metode least squares sederhana
        n = len(self.bulan)
        sum_x = sum(self.bulan)
        sum_y = sum(self.jumlah)
        sum_xy = sum(x * y for x, y in zip(self.bulan, self.jumlah))
        sum_x2 = sum(x ** 2 for x in self.bulan)
        self.slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x ** 2)
        self.intercept = (sum_y - self.slope * sum_x) / n
    
    def predict(self, bulan_target):
        # Prediksi deposito untuk bulan tertentu
        if self.slope is None or self.intercept is None:
            return None
        return self.slope * bulan_target + self.intercept
    
    def get_parameters(self):
        return self.slope, self.intercept
    
# ALGORITMA PENCARIAN LINEAR
class PencarianDeposito:
    # Cari data deposito sesuai bulan
    @staticmethod
    def linear_search(data, target_bulan):
        for row in data:
            if row[1] == target_bulan:
                return row
        return None

# ROUTE FLASK untuk GUI
db = Database()

@app.route('/')
def index():
    # Halaman depan
    data = db.read()
    model_params = db.get_model_parameters()
    return render_template('index.html', data=data, model_params=model_params)

@app.route('/tambah', methods=['POST'])
def tambah_data():
    bulan = int(request.form['bulan'])
    jumlah = float(request.form['jumlah'])
    db.create(bulan, jumlah)
    return redirect(url_for('index'))

@app.route('/latih')
def latih_model():
    data = db.read()
    if len(data) < 2:
        return "Data tidak cukup untuk melatih model (minimal 2 data).", 400
    
    # Ekstrak data untuk pelatihan model
    bulan_list = [row[1] for row in data]
    jumlah_list = [row[2] for row in data]
    
    #buat dan latih model
    model = DepositoPredictor(bulan_list, jumlah_list)
    model.train()
    
    # Simpan parameter model ke database
    slope, intercept = model.get_parameters()
    db.save_model_parameters(slope, intercept)
    
    return redirect(url_for('index'))

@app.route('/hapus/<int:id>')
def hapus_data(id):
    # Hapus data deposito
    db.delete(id)
    return redirect(url_for('index'))

@app.route('/cari', methods=['POST'])
def cari_data():
    #Cari data deposito berdasarkan bulan
    target_bulan = int(request.form['target_bulan'])
    data = db.read()
    
    # Gunakan algoritma linear search
    result = PencarianDeposito.linear_search(data, target_bulan)
    model_params = db.get_model_parameters()
    
    return render_template('index.html', data=data, model_params=model_params, search_result=result)

@app.route('/prediksi', methods=['POST'])
def prediksi():
    #Prediksi deposito untuk bulan tertentu
    bulan_target = int(request.form['bulan_prediksi'])
    data = db.read()
    model_params = db.get_model_parameters()
    
    if not model_params:
        return "Model belum dilatih. Silakan latih model terlebih dahulu.", 400
    
    bulan_list = [row[1] for row in data]
    jumlah_list = [row[2] for row in data]
    model = DepositoPredictor(bulan_list, jumlah_list)
    model.slope, model.intercept = model_params
    
    # Lakukan prediksi
    hasil_prediksi = model.predict(bulan_target)
    
    return render_template('index.html', data=data, model_params=model_params, prediksi=hasil_prediksi, bulan_target=bulan_target)

if __name__ == '__main__':
    app.run(debug=True)