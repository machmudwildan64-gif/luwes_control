from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config import config_aktif
import os

# --------------------------------------------------
# INISIALISASI EXTENSIONS
# --------------------------------------------------
db           = SQLAlchemy()
login_manager = LoginManager()

# --------------------------------------------------
# FACTORY FUNCTION
# --------------------------------------------------
def create_app():
    app = Flask(__name__)
    app.config.from_object(config_aktif)

    # Pastikan folder uploads ada
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    # Init extensions
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view     = 'admin.login'
    login_manager.login_message  = 'Silakan login terlebih dahulu.'
    login_manager.login_message_category = 'warning'

    # Register blueprints
    from routes.public import public_bp
    from routes.admin  import admin_bp
    app.register_blueprint(public_bp)
    app.register_blueprint(admin_bp, url_prefix='/admin')

    # Context processor — inject pengaturan ke SEMUA template otomatis
    @app.context_processor
    def inject_global():
        try:
            from app import Pengaturan
            setting = Pengaturan.query.first()
        except Exception:
            setting = None
        return dict(pengaturan_global=setting)

    # Filter Jinja2 — format angka ke Rupiah
    @app.template_filter('rupiah')
    def rupiah_filter(value):
        try:
            return 'Rp {:,.0f}'.format(float(value)).replace(',', '.')
        except (ValueError, TypeError):
            return 'Rp 0'

    # Filter Jinja2 — format tanggal Indonesia
    @app.template_filter('tgl_id')
    def tgl_id_filter(value):
        if not value:
            return '-'
        bulan = ['','Jan','Feb','Mar','Apr','Mei','Jun',
                 'Jul','Ags','Sep','Okt','Nov','Des']
        try:
            return f'{value.day} {bulan[value.month]} {value.year}'
        except Exception:
            return str(value)

    # Error handlers
    @app.errorhandler(404)
    def not_found(e):
        return render_template('404.html'), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template('500.html'), 500

    return app


# ==================================================
# MODEL - USERS
# ==================================================
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

class User(db.Model, UserMixin):
    __tablename__ = 'users'

    id         = db.Column(db.Integer, primary_key=True)
    nama       = db.Column(db.String(100), nullable=False)
    username   = db.Column(db.String(50), unique=True, nullable=False)
    password   = db.Column(db.String(255), nullable=False)
    role       = db.Column(db.Enum('admin', 'superadmin'), default='admin')
    foto       = db.Column(db.String(255))
    telp       = db.Column(db.String(20))
    is_active  = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    def set_password(self, password_plain):
        self.password = generate_password_hash(password_plain)

    def check_password(self, password_plain):
        return check_password_hash(self.password, password_plain)

    def __repr__(self):
        return f'<User {self.username}>'


# ==================================================
# MODEL - ARMADA
# ==================================================
class Armada(db.Model):
    __tablename__ = 'armada'

    id             = db.Column(db.Integer, primary_key=True)
    nama_mobil     = db.Column(db.String(100), nullable=False)
    merek          = db.Column(db.String(50),  nullable=False)
    model          = db.Column(db.String(50),  nullable=False)
    tahun          = db.Column(db.Integer,     nullable=False)
    plat_nomor     = db.Column(db.String(20),  unique=True, nullable=False)
    jenis          = db.Column(db.Enum('MPV','SUV','Sedan','Minibus','Pickup','Truck'))
    kapasitas      = db.Column(db.Integer,     nullable=False)
    warna          = db.Column(db.String(30))
    bahan_bakar    = db.Column(db.Enum('Bensin','Solar','Listrik'), default='Bensin')
    transmisi      = db.Column(db.Enum('Manual','Matic'), default='Manual')
    tarif_harian   = db.Column(db.Numeric(10,0), nullable=False)
    tarif_mingguan = db.Column(db.Numeric(10,0))
    tarif_bulanan  = db.Column(db.Numeric(10,0))
    dengan_sopir   = db.Column(db.Boolean, default=True)
    tanpa_sopir    = db.Column(db.Boolean, default=False)
    foto_utama     = db.Column(db.String(255))
    foto_2         = db.Column(db.String(255))
    foto_3         = db.Column(db.String(255))
    deskripsi      = db.Column(db.Text)
    fasilitas      = db.Column(db.Text)
    status         = db.Column(db.Enum('tersedia','disewa','perawatan','nonaktif'), default='tersedia')
    created_at     = db.Column(db.DateTime, server_default=db.func.now())
    updated_at     = db.Column(db.DateTime, server_default=db.func.now(), onupdate=db.func.now())

    pemesanan = db.relationship('Pemesanan', backref='armada', lazy=True)

    def __repr__(self):
        return f'<Armada {self.nama_mobil} - {self.plat_nomor}>'


# ==================================================
# MODEL - PELANGGAN
# ==================================================
class Pelanggan(db.Model):
    __tablename__ = 'pelanggan'

    id           = db.Column(db.Integer, primary_key=True)
    nama_lengkap = db.Column(db.String(100), nullable=False)
    nik          = db.Column(db.String(20),  nullable=False)
    no_telepon   = db.Column(db.String(20),  nullable=False)
    email        = db.Column(db.String(100))
    alamat       = db.Column(db.Text)
    kota         = db.Column(db.String(50))
    foto_ktp     = db.Column(db.String(255))
    foto_sim     = db.Column(db.String(255))
    jenis_sim    = db.Column(db.Enum('A','B1','B2','C','D'), default='A')
    status       = db.Column(db.Enum('aktif','blacklist'), default='aktif')
    catatan_admin = db.Column(db.Text)
    total_sewa   = db.Column(db.Integer, default=0)
    created_at   = db.Column(db.DateTime, server_default=db.func.now())
    updated_at   = db.Column(db.DateTime, server_default=db.func.now(), onupdate=db.func.now())

    pemesanan  = db.relationship('Pemesanan',  backref='pelanggan', lazy=True)
    testimoni  = db.relationship('Testimoni',  backref='pelanggan', lazy=True)

    def __repr__(self):
        return f'<Pelanggan {self.nama_lengkap}>'


# ==================================================
# MODEL - PEMESANAN
# ==================================================
class Pemesanan(db.Model):
    __tablename__ = 'pemesanan'

    id                = db.Column(db.Integer, primary_key=True)
    kode_booking      = db.Column(db.String(20), unique=True, nullable=False)
    id_pelanggan      = db.Column(db.Integer, db.ForeignKey('pelanggan.id'), nullable=False)
    id_armada         = db.Column(db.Integer, db.ForeignKey('armada.id'),    nullable=False)
    tgl_pesan         = db.Column(db.DateTime, server_default=db.func.now())
    tgl_mulai         = db.Column(db.Date, nullable=False)
    tgl_selesai       = db.Column(db.Date, nullable=False)
    durasi_hari       = db.Column(db.Integer, nullable=False)
    jenis_sewa        = db.Column(db.Enum('dengan_sopir','tanpa_sopir'), default='dengan_sopir')
    lokasi_antar      = db.Column(db.String(255))
    keperluan         = db.Column(db.String(255))
    total_biaya       = db.Column(db.Numeric(12,0), nullable=False)
    dp_amount         = db.Column(db.Numeric(12,0), default=0)
    sisa_bayar        = db.Column(db.Numeric(12,0), default=0)
    status            = db.Column(
                            db.Enum('menunggu','dikonfirmasi','dp_dibayar',
                                    'aktif','selesai','dibatalkan','ditolak'),
                            default='menunggu'
                        )
    catatan_pelanggan = db.Column(db.Text)
    catatan_admin     = db.Column(db.Text)
    created_at        = db.Column(db.DateTime, server_default=db.func.now())
    updated_at        = db.Column(db.DateTime, server_default=db.func.now(), onupdate=db.func.now())

    pembayaran = db.relationship('Pembayaran', backref='pemesanan', lazy=True)
    testimoni  = db.relationship('Testimoni',  backref='pemesanan', lazy=True)

    def __repr__(self):
        return f'<Pemesanan {self.kode_booking}>'


# ==================================================
# MODEL - PEMBAYARAN
# ==================================================
class Pembayaran(db.Model):
    __tablename__ = 'pembayaran'

    id                 = db.Column(db.Integer, primary_key=True)
    id_pemesanan       = db.Column(db.Integer, db.ForeignKey('pemesanan.id'), nullable=False)
    jenis_bayar        = db.Column(db.Enum('dp','pelunasan','denda','pengembalian'), default='dp')
    jumlah             = db.Column(db.Numeric(12,0), nullable=False)
    metode             = db.Column(db.Enum('transfer_bank','tunai','qris'), default='transfer_bank')
    bank_tujuan        = db.Column(db.String(50))
    no_rekening        = db.Column(db.String(50))
    atas_nama          = db.Column(db.String(100))
    bukti_transfer     = db.Column(db.String(255))
    tgl_bayar          = db.Column(db.DateTime, server_default=db.func.now())
    status             = db.Column(db.Enum('menunggu','dikonfirmasi','ditolak'), default='menunggu')
    dikonfirmasi_oleh  = db.Column(db.Integer, db.ForeignKey('users.id'))
    tgl_konfirmasi     = db.Column(db.DateTime)
    catatan            = db.Column(db.Text)

    def __repr__(self):
        return f'<Pembayaran {self.jenis_bayar} - Rp{self.jumlah}>'


# ==================================================
# MODEL - TESTIMONI
# ==================================================
class Testimoni(db.Model):
    __tablename__ = 'testimoni'

    id           = db.Column(db.Integer, primary_key=True)
    id_pemesanan = db.Column(db.Integer, db.ForeignKey('pemesanan.id'),  nullable=False)
    id_pelanggan = db.Column(db.Integer, db.ForeignKey('pelanggan.id'),  nullable=False)
    rating       = db.Column(db.Integer, nullable=False)
    komentar     = db.Column(db.Text)
    foto         = db.Column(db.String(255))
    is_publish   = db.Column(db.Boolean, default=False)
    created_at   = db.Column(db.DateTime, server_default=db.func.now())

    def __repr__(self):
        return f'<Testimoni rating={self.rating}>'


# ==================================================
# MODEL - PENGATURAN
# ==================================================
class Pengaturan(db.Model):
    __tablename__ = 'pengaturan'

    id              = db.Column(db.Integer, primary_key=True)
    nama_usaha      = db.Column(db.String(100), default='Luwes Trans & RentCar')
    tagline         = db.Column(db.String(255))
    alamat          = db.Column(db.Text)
    kota            = db.Column(db.String(50), default='Madiun')
    provinsi        = db.Column(db.String(50), default='Jawa Timur')
    no_telepon      = db.Column(db.String(20))
    no_whatsapp     = db.Column(db.String(20))
    email           = db.Column(db.String(100))
    instagram       = db.Column(db.String(100))
    facebook        = db.Column(db.String(100))
    logo            = db.Column(db.String(255))
    maps_embed      = db.Column(db.Text)
    jam_operasional = db.Column(db.String(100), default='07.00 - 21.00 WIB')
    rekening_1      = db.Column(db.String(255))
    rekening_2      = db.Column(db.String(255))
    dp_persen       = db.Column(db.Integer, default=30)
    updated_at      = db.Column(db.DateTime, server_default=db.func.now(), onupdate=db.func.now())

    def __repr__(self):
        return f'<Pengaturan {self.nama_usaha}>'


# ==================================================
# LOGIN MANAGER - load user
# ==================================================
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ==================================================
# HELPER - generate kode booking unik
# ==================================================
import random, string
from datetime import datetime

def generate_kode_booking():
    tanggal = datetime.now().strftime('%Y%m%d')
    acak    = ''.join(random.choices(string.ascii_uppercase + string.digits, k=5))
    return f'LT-{tanggal}-{acak}'


def allowed_file(filename):
    from config import config_aktif
    return (
        '.' in filename and
        filename.rsplit('.', 1)[1].lower() in config_aktif.ALLOWED_EXTENSIONS
    )


# ==================================================
# RUN APLIKASI
# ==================================================
app = create_app()

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        print("✅ Database terhubung & tabel siap.")
    app.run(debug=True, host='0.0.0.0', port=5000)