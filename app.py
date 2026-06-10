from flask import Flask, render_template, request, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail, Message
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
import qrcode
import io

app = Flask(__name__)

# Konfigurasi database
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tiket.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = 'projekwebsiteuas'

# Konfigurasi email
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'virnaanggraini21@gmail.com'
app.config['MAIL_PASSWORD'] = 'hjoykvlgxvkttqfd'
app.config['MAIL_DEFAULT_SENDER'] = 'virnaanggraini21@gmail.com'

db = SQLAlchemy(app)
mail = Mail(app)

HARGA_TIKET = {
    'CAT1': 50000,
    'CAT2': 100000,
    'CAT3': 150000,
    'VIP':  250000,
}

NAMA_TIKET = {
    'CAT1': 'CAT 1',
    'CAT2': 'CAT 2',
    'CAT3': 'CAT 3',
    'VIP':  'VIP',
}


class Pembeli(db.Model):
    id           = db.Column(db.Integer, primary_key=True)
    nama         = db.Column(db.String(100), nullable=False)
    email        = db.Column(db.String(100), nullable=False)
    jenis_tiket  = db.Column(db.String(50),  nullable=False)
    jumlah_tiket = db.Column(db.Integer,     nullable=False, default=1)
    total_harga  = db.Column(db.Integer,     nullable=False, default=0)


@app.route('/', methods=['GET', 'POST'])
def home():
    if request.method == 'POST':
        nama         = request.form['nama']
        email        = request.form['email']
        jenis_tiket  = request.form['jenis_tiket']
        jumlah_tiket = int(request.form.get('jumlah_tiket', 1))

        harga_satuan = HARGA_TIKET.get(jenis_tiket, 0)
        total_harga  = harga_satuan * jumlah_tiket

        pembeli_baru = Pembeli(
            nama=nama,
            email=email,
            jenis_tiket=jenis_tiket,
            jumlah_tiket=jumlah_tiket,
            total_harga=total_harga,
        )
        db.session.add(pembeli_baru)
        db.session.commit()

        # Generate QR Code
        data_qr = f"TIKET-{pembeli_baru.id}"
        img     = qrcode.make(data_qr)
        qr_file = f"tiket_{pembeli_baru.id}.png"
        img.save(f"static/qr/{qr_file}")

        # Kirim email dengan QR code
        qr_path = f"static/qr/{qr_file}"
        msg = Message(
            subject='Tiket Kamu Sudah Siap!',
            recipients=[email]
        )
        msg.body = f"""Halo {nama},

Pemesanan tiket kamu berhasil!

Detail pesanan:
- Jenis Tiket : {NAMA_TIKET.get(jenis_tiket, jenis_tiket)}
- Jumlah      : {jumlah_tiket} tiket
- Total Bayar : Rp {total_harga:,}

QR Code tiket kamu terlampir di email ini.
Tunjukkan QR Code ini saat masuk venue.

Terima kasih!"""

        with open(qr_path, 'rb') as f:
            msg.attach(qr_file, 'image/png', f.read())

        mail.send(msg)

        return render_template(
            'success.html',
            nama=nama,
            email=email,
            jenis_tiket=NAMA_TIKET.get(jenis_tiket, jenis_tiket),
            jumlah_tiket=jumlah_tiket,
            harga_satuan=harga_satuan,
            total_harga=total_harga,
            qr_file=qr_file,
        )

    return render_template('index.html')


@app.route('/admin')
def admin():
    semua_pembeli = Pembeli.query.all()
    return render_template('admin.html', pembeli=semua_pembeli)


@app.route('/admin/export-pdf')
def export_pdf():
    semua_pembeli = Pembeli.query.all()

    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    # Header
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, height - 50, "Data Pembeli Tiket")

    c.setFont("Helvetica-Bold", 10)
    c.drawString(50,  height - 80, "ID")
    c.drawString(90,  height - 80, "Nama")
    c.drawString(230, height - 80, "Email")
    c.drawString(370, height - 80, "Jenis")
    c.drawString(430, height - 80, "Jumlah")
    c.drawString(490, height - 80, "Total Harga")

    # Garis bawah header
    c.line(50, height - 85, width - 50, height - 85)

    # Isi data
    c.setFont("Helvetica", 9)
    y = height - 100

    for p in semua_pembeli:
        if y < 60:
            c.showPage()
            y = height - 50
            c.setFont("Helvetica", 9)

        c.drawString(50,  y, str(p.id))
        c.drawString(90,  y, p.nama[:20])
        c.drawString(230, y, p.email[:25])
        c.drawString(370, y, p.jenis_tiket)
        c.drawString(430, y, str(p.jumlah_tiket))
        c.drawString(490, y, f"Rp {p.total_harga:,}")
        y -= 20

    c.save()
    buffer.seek(0)

    return send_file(
        buffer,
        mimetype='application/pdf',
        as_attachment=True,
        download_name='data_pembeli.pdf'
    )


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    
    import os
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port, debug=False)
