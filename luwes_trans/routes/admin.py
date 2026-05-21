from flask import Blueprint, render_template, request, redirect, url_for, flash, send_from_directory
from flask_login import login_user, logout_user, login_required, current_user
from datetime import datetime, date
from functools import wraps
import os, uuid
from werkzeug.utils import secure_filename

admin_bp = Blueprint('admin', __name__)

def get_models():
    from app import (db, User, Armada, Pelanggan, Pemesanan,
                     Pembayaran, Testimoni, Pengaturan, allowed_file)
    return db, User, Armada, Pelanggan, Pemesanan, Pembayaran, Testimoni, Pengaturan, allowed_file

def superadmin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'superadmin':
            flash('Akses ditolak. Hanya superadmin.', 'danger')
            return redirect(url_for('admin.dashboard'))
        return f(*args, **kwargs)
    return decorated


# --------------------------------------------------
# LOGIN
# --------------------------------------------------
@admin_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('admin.dashboard'))

    if request.method == 'POST':
        _, User, _, _, _, _, _, _, _ = get_models()
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        user     = User.query.filter_by(username=username, is_active=True).first()

        if user and user.check_password(password):
            login_user(user, remember=False)
            flash(f'Selamat datang, {user.nama}!', 'success')
            return redirect(url_for('admin.dashboard'))
        else:
            flash('Username atau password salah.', 'danger')

    return render_template('admin/login.html')


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------
@admin_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Anda telah logout.', 'info')
    return redirect(url_for('admin.login'))


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------
@admin_bp.route('/')
@admin_bp.route('/dashboard')
@login_required
def dashboard():
    db, _, Armada, Pelanggan, Pemesanan, Pembayaran, _, _, _ = get_models()

    # Statistik ringkasan
    total_armada      = Armada.query.count()
    armada_tersedia   = Armada.query.filter_by(status='tersedia').count()
    armada_disewa     = Armada.query.filter_by(status='disewa').count()
    total_pelanggan   = Pelanggan.query.count()

    bulan_ini = datetime.now().month
    tahun_ini = datetime.now().year

    booking_bulan     = Pemesanan.query.filter(
                            db.extract('month', Pemesanan.tgl_pesan) == bulan_ini,
                            db.extract('year',  Pemesanan.tgl_pesan) == tahun_ini
                        ).count()
    menunggu_konfirmasi = Pemesanan.query.filter_by(status='menunggu').count()
    menunggu_bayar    = Pembayaran.query.filter_by(status='menunggu').count()

    # Pendapatan bulan ini (dari pembayaran dikonfirmasi)
    from sqlalchemy import func
    pendapatan_bulan  = db.session.query(func.sum(Pembayaran.jumlah)).filter(
                            Pembayaran.status == 'dikonfirmasi',
                            db.extract('month', Pembayaran.tgl_bayar) == bulan_ini,
                            db.extract('year',  Pembayaran.tgl_bayar) == tahun_ini
                        ).scalar() or 0

    # Booking terbaru
    booking_terbaru   = Pemesanan.query.order_by(Pemesanan.created_at.desc()).limit(8).all()

    # Grafik booking 6 bulan terakhir (data untuk Chart.js)
    grafik_data = []
    for i in range(5, -1, -1):
        from dateutil.relativedelta import relativedelta
        tgl = datetime.now() - relativedelta(months=i)
        jml = Pemesanan.query.filter(
                  db.extract('month', Pemesanan.tgl_pesan) == tgl.month,
                  db.extract('year',  Pemesanan.tgl_pesan) == tgl.year
              ).count()
        grafik_data.append({'bulan': tgl.strftime('%b %Y'), 'total': jml})

    return render_template('admin/dashboard.html',
                           total_armada=total_armada,
                           armada_tersedia=armada_tersedia,
                           armada_disewa=armada_disewa,
                           total_pelanggan=total_pelanggan,
                           booking_bulan=booking_bulan,
                           menunggu_konfirmasi=menunggu_konfirmasi,
                           menunggu_bayar=menunggu_bayar,
                           pendapatan_bulan=pendapatan_bulan,
                           booking_terbaru=booking_terbaru,
                           grafik_data=grafik_data)


# --------------------------------------------------
# KELOLA PEMESANAN
# --------------------------------------------------
@admin_bp.route('/pemesanan')
@login_required
def pemesanan():
    _, _, _, _, Pemesanan, _, _, _, _ = get_models()
    status_filter = request.args.get('status', '')
    cari          = request.args.get('cari', '').strip()
    page          = request.args.get('page', 1, type=int)

    query = Pemesanan.query
    if status_filter:
        query = query.filter_by(status=status_filter)
    if cari:
        query = query.filter(Pemesanan.kode_booking.ilike(f'%{cari}%'))

    pagination = query.order_by(Pemesanan.created_at.desc()).paginate(
                     page=page, per_page=15, error_out=False)
    daftar     = pagination.items
    status_list = ['menunggu','dikonfirmasi','dp_dibayar','aktif','selesai','dibatalkan','ditolak']
    return render_template('admin/pemesanan.html',
                           daftar=daftar,
                           pagination=pagination,
                           status_filter=status_filter,
                           cari=cari,
                           status_list=status_list)


@admin_bp.route('/pemesanan/<int:id>')
@login_required
def detail_pemesanan(id):
    _, _, _, _, Pemesanan, Pembayaran, _, _, _ = get_models()
    pesan    = Pemesanan.query.get_or_404(id)
    bayar    = Pembayaran.query.filter_by(id_pemesanan=id).all()
    return render_template('admin/detail_pemesanan.html', pesan=pesan, bayar=bayar)


@admin_bp.route('/pemesanan/<int:id>/ubah-status', methods=['POST'])
@login_required
def ubah_status_pemesanan(id):
    db, _, Armada, _, Pemesanan, _, _, _, _ = get_models()
    pesan      = Pemesanan.query.get_or_404(id)
    status_baru = request.form.get('status')
    catatan    = request.form.get('catatan_admin', '')
    status_valid = ['dikonfirmasi','aktif','selesai','dibatalkan','ditolak']

    if status_baru in status_valid:
        pesan.status = status_baru
        if catatan:
            pesan.catatan_admin = catatan
        # Update status armada
        if status_baru == 'aktif':
            pesan.armada.status = 'disewa'
        elif status_baru in ['selesai', 'dibatalkan', 'ditolak']:
            pesan.armada.status = 'tersedia'
        db.session.commit()
        flash(f'Status pesanan diubah ke: {status_baru}', 'success')
    else:
        flash('Status tidak valid.', 'danger')

    return redirect(url_for('admin.detail_pemesanan', id=id))


# --------------------------------------------------
# KELOLA ARMADA
# --------------------------------------------------
@admin_bp.route('/armada')
@login_required
def armada():
    _, _, Armada, _, _, _, _, _, _ = get_models()
    daftar = Armada.query.order_by(Armada.created_at.desc()).all()
    return render_template('admin/armada.html', daftar=daftar)


@admin_bp.route('/armada/tambah', methods=['GET', 'POST'])
@login_required
def tambah_armada():
    db, _, Armada, _, _, _, _, _, allowed_file = get_models()
    from flask import current_app

    if request.method == 'POST':
        try:
            def upload_foto(field):
                f = request.files.get(field)
                if f and f.filename and allowed_file(f.filename):
                    ext = f.filename.rsplit('.', 1)[1].lower()
                    nama = f'armada_{uuid.uuid4().hex}.{ext}'
                    f.save(os.path.join(current_app.config['UPLOAD_FOLDER'], nama))
                    return nama
                return None

            kendaraan = Armada(
                nama_mobil     = request.form.get('nama_mobil'),
                merek          = request.form.get('merek'),
                model          = request.form.get('model'),
                tahun          = int(request.form.get('tahun')),
                plat_nomor     = request.form.get('plat_nomor', '').upper(),
                jenis          = request.form.get('jenis'),
                kapasitas      = int(request.form.get('kapasitas')),
                warna          = request.form.get('warna'),
                bahan_bakar    = request.form.get('bahan_bakar'),
                transmisi      = request.form.get('transmisi'),
                tarif_harian   = int(request.form.get('tarif_harian')),
                tarif_mingguan = int(request.form.get('tarif_mingguan') or 0) or None,
                tarif_bulanan  = int(request.form.get('tarif_bulanan')  or 0) or None,
                dengan_sopir   = 'dengan_sopir'  in request.form,
                tanpa_sopir    = 'tanpa_sopir'   in request.form,
                deskripsi      = request.form.get('deskripsi'),
                fasilitas      = request.form.get('fasilitas'),
                status         = request.form.get('status', 'tersedia'),
                foto_utama     = upload_foto('foto_utama'),
                foto_2         = upload_foto('foto_2'),
                foto_3         = upload_foto('foto_3'),
            )
            db.session.add(kendaraan)
            db.session.commit()
            flash('Armada berhasil ditambahkan.', 'success')
            return redirect(url_for('admin.armada'))
        except Exception as e:
            db.session.rollback()
            flash(f'Gagal: {str(e)}', 'danger')

    return render_template('admin/tambah_armada.html')


@admin_bp.route('/armada/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_armada(id):
    db, _, Armada, _, _, _, _, _, allowed_file = get_models()
    from flask import current_app
    kendaraan = Armada.query.get_or_404(id)

    if request.method == 'POST':
        try:
            def upload_foto(field):
                f = request.files.get(field)
                if f and f.filename and allowed_file(f.filename):
                    ext = f.filename.rsplit('.', 1)[1].lower()
                    nama = f'armada_{uuid.uuid4().hex}.{ext}'
                    f.save(os.path.join(current_app.config['UPLOAD_FOLDER'], nama))
                    return nama
                return None

            kendaraan.nama_mobil     = request.form.get('nama_mobil')
            kendaraan.merek          = request.form.get('merek')
            kendaraan.model          = request.form.get('model')
            kendaraan.tahun          = int(request.form.get('tahun'))
            kendaraan.plat_nomor     = request.form.get('plat_nomor', '').upper()
            kendaraan.jenis          = request.form.get('jenis')
            kendaraan.kapasitas      = int(request.form.get('kapasitas'))
            kendaraan.warna          = request.form.get('warna')
            kendaraan.bahan_bakar    = request.form.get('bahan_bakar')
            kendaraan.transmisi      = request.form.get('transmisi')
            kendaraan.tarif_harian   = int(request.form.get('tarif_harian'))
            kendaraan.tarif_mingguan = int(request.form.get('tarif_mingguan') or 0) or None
            kendaraan.tarif_bulanan  = int(request.form.get('tarif_bulanan')  or 0) or None
            kendaraan.dengan_sopir   = 'dengan_sopir' in request.form
            kendaraan.tanpa_sopir    = 'tanpa_sopir'  in request.form
            kendaraan.deskripsi      = request.form.get('deskripsi')
            kendaraan.fasilitas      = request.form.get('fasilitas')
            kendaraan.status         = request.form.get('status')

            foto_baru = upload_foto('foto_utama')
            if foto_baru: kendaraan.foto_utama = foto_baru
            foto_baru = upload_foto('foto_2')
            if foto_baru: kendaraan.foto_2 = foto_baru
            foto_baru = upload_foto('foto_3')
            if foto_baru: kendaraan.foto_3 = foto_baru

            db.session.commit()
            flash('Data armada berhasil diperbarui.', 'success')
            return redirect(url_for('admin.armada'))
        except Exception as e:
            db.session.rollback()
            flash(f'Gagal: {str(e)}', 'danger')

    return render_template('admin/edit_armada.html', kendaraan=kendaraan)


@admin_bp.route('/armada/hapus/<int:id>', methods=['POST'])
@login_required
@superadmin_required
def hapus_armada(id):
    db, _, Armada, _, _, _, _, _, _ = get_models()
    kendaraan = Armada.query.get_or_404(id)
    try:
        db.session.delete(kendaraan)
        db.session.commit()
        flash('Armada berhasil dihapus.', 'success')
    except:
        db.session.rollback()
        flash('Tidak bisa menghapus armada yang memiliki riwayat pemesanan.', 'danger')
    return redirect(url_for('admin.armada'))


# --------------------------------------------------
# KELOLA PELANGGAN
# --------------------------------------------------
@admin_bp.route('/pelanggan')
@login_required
def pelanggan():
    _, _, _, Pelanggan, _, _, _, _, _ = get_models()
    status_filter = request.args.get('status', '')
    cari          = request.args.get('cari', '').strip()
    page          = request.args.get('page', 1, type=int)

    query = Pelanggan.query
    if status_filter:
        query = query.filter_by(status=status_filter)
    if cari:
        query = query.filter(
            (Pelanggan.nama_lengkap.ilike(f'%{cari}%')) |
            (Pelanggan.nik.ilike(f'%{cari}%'))          |
            (Pelanggan.no_telepon.ilike(f'%{cari}%'))
        )

    pagination = query.order_by(Pelanggan.created_at.desc()).paginate(
                     page=page, per_page=15, error_out=False)
    daftar     = pagination.items
    return render_template('admin/pelanggan.html',
                           daftar=daftar,
                           pagination=pagination,
                           status_filter=status_filter,
                           cari=cari)


@admin_bp.route('/pelanggan/<int:id>')
@login_required
def detail_pelanggan(id):
    _, _, _, Pelanggan, _, _, _, _, _ = get_models()
    orang = Pelanggan.query.get_or_404(id)
    return render_template('admin/detail_pelanggan.html', orang=orang)


@admin_bp.route('/pelanggan/<int:id>/blacklist', methods=['POST'])
@login_required
def blacklist_pelanggan(id):
    db, _, _, Pelanggan, _, _, _, _, _ = get_models()
    orang   = Pelanggan.query.get_or_404(id)
    catatan = request.form.get('catatan', '')
    orang.status        = 'blacklist' if orang.status == 'aktif' else 'aktif'
    orang.catatan_admin = catatan
    db.session.commit()
    flash(f'Status pelanggan diubah ke: {orang.status}', 'info')
    return redirect(url_for('admin.detail_pelanggan', id=id))


# --------------------------------------------------
# KEUANGAN (Konfirmasi Pembayaran)
# --------------------------------------------------
@admin_bp.route('/keuangan')
@login_required
def keuangan():
    _, _, _, _, _, Pembayaran, _, _, _ = get_models()
    status_filter = request.args.get('status', 'menunggu')
    query = Pembayaran.query
    if status_filter:
        query = query.filter_by(status=status_filter)
    daftar = query.order_by(Pembayaran.tgl_bayar.desc()).all()
    return render_template('admin/keuangan.html', daftar=daftar, status_filter=status_filter)


@admin_bp.route('/keuangan/<int:id>/konfirmasi', methods=['POST'])
@login_required
def konfirmasi_bayar(id):
    db, _, _, _, Pemesanan, Pembayaran, _, _, _ = get_models()
    bayar  = Pembayaran.query.get_or_404(id)
    aksi   = request.form.get('aksi')  # 'konfirmasi' atau 'tolak'

    if aksi == 'konfirmasi':
        bayar.status            = 'dikonfirmasi'
        bayar.dikonfirmasi_oleh = current_user.id
        bayar.tgl_konfirmasi    = datetime.now()
        # Update status pemesanan jika ini pelunasan
        if bayar.jenis_bayar == 'pelunasan':
            bayar.pemesanan.status = 'aktif'
        flash('Pembayaran berhasil dikonfirmasi.', 'success')
    elif aksi == 'tolak':
        bayar.status = 'ditolak'
        bayar.catatan = request.form.get('catatan', '')
        flash('Pembayaran ditolak.', 'warning')

    db.session.commit()
    return redirect(url_for('admin.keuangan'))


# --------------------------------------------------
# LAPORAN
# --------------------------------------------------
@admin_bp.route('/laporan')
@login_required
def laporan():
    db, _, _, _, Pemesanan, Pembayaran, _, _, _ = get_models()
    from sqlalchemy import func

    bulan = int(request.args.get('bulan', datetime.now().month))
    tahun = int(request.args.get('tahun', datetime.now().year))

    # Pendapatan
    pendapatan = db.session.query(func.sum(Pembayaran.jumlah)).filter(
                     Pembayaran.status == 'dikonfirmasi',
                     db.extract('month', Pembayaran.tgl_bayar) == bulan,
                     db.extract('year',  Pembayaran.tgl_bayar) == tahun
                 ).scalar() or 0

    # Statistik booking
    total_booking   = Pemesanan.query.filter(
                          db.extract('month', Pemesanan.tgl_pesan) == bulan,
                          db.extract('year',  Pemesanan.tgl_pesan) == tahun
                      ).count()
    booking_selesai = Pemesanan.query.filter(
                          Pemesanan.status == 'selesai',
                          db.extract('month', Pemesanan.tgl_pesan) == bulan,
                          db.extract('year',  Pemesanan.tgl_pesan) == tahun
                      ).count()
    booking_batal   = Pemesanan.query.filter(
                          Pemesanan.status.in_(['dibatalkan','ditolak']),
                          db.extract('month', Pemesanan.tgl_pesan) == bulan,
                          db.extract('year',  Pemesanan.tgl_pesan) == tahun
                      ).count()

    # Detail transaksi bulan ini
    transaksi = Pembayaran.query.filter(
                    Pembayaran.status == 'dikonfirmasi',
                    db.extract('month', Pembayaran.tgl_bayar) == bulan,
                    db.extract('year',  Pembayaran.tgl_bayar) == tahun
                ).order_by(Pembayaran.tgl_bayar.desc()).all()

    bulan_list = [
        (1,'Januari'),(2,'Februari'),(3,'Maret'),(4,'April'),
        (5,'Mei'),(6,'Juni'),(7,'Juli'),(8,'Agustus'),
        (9,'September'),(10,'Oktober'),(11,'November'),(12,'Desember')
    ]

    return render_template('admin/laporan.html',
                           pendapatan=pendapatan,
                           total_booking=total_booking,
                           booking_selesai=booking_selesai,
                           booking_batal=booking_batal,
                           transaksi=transaksi,
                           bulan=bulan, tahun=tahun,
                           bulan_list=bulan_list)


# --------------------------------------------------
# TESTIMONI (approve / unpublish)
# --------------------------------------------------
@admin_bp.route('/testimoni')
@login_required
def testimoni():
    _, _, _, _, _, Testimoni, _, _, _ = get_models()
    daftar = Testimoni.query.order_by(Testimoni.created_at.desc()).all()
    return render_template('admin/testimoni.html', daftar=daftar)


@admin_bp.route('/testimoni/<int:id>/toggle', methods=['POST'])
@login_required
def toggle_testimoni(id):
    db, _, _, _, _, Testimoni, _, _, _ = get_models()
    t = Testimoni.query.get_or_404(id)
    t.is_publish = not t.is_publish
    db.session.commit()
    flash('Status testimoni diperbarui.', 'success')
    return redirect(url_for('admin.testimoni'))


# --------------------------------------------------
# PENGATURAN
# --------------------------------------------------
@admin_bp.route('/pengaturan', methods=['GET', 'POST'])
@login_required
@superadmin_required
def pengaturan():
    db, _, _, _, _, _, _, Pengaturan, allowed_file = get_models()
    from flask import current_app
    setting = Pengaturan.query.first()
    if not setting:
        setting = Pengaturan()
        db.session.add(setting)
        db.session.commit()

    if request.method == 'POST':
        setting.nama_usaha      = request.form.get('nama_usaha')
        setting.tagline         = request.form.get('tagline')
        setting.alamat          = request.form.get('alamat')
        setting.kota            = request.form.get('kota')
        setting.provinsi        = request.form.get('provinsi')
        setting.no_telepon      = request.form.get('no_telepon')
        setting.no_whatsapp     = request.form.get('no_whatsapp')
        setting.email           = request.form.get('email')
        setting.instagram       = request.form.get('instagram')
        setting.facebook        = request.form.get('facebook')
        setting.jam_operasional = request.form.get('jam_operasional')
        setting.rekening_1      = request.form.get('rekening_1')
        setting.rekening_2      = request.form.get('rekening_2')
        setting.maps_embed      = request.form.get('maps_embed')
        setting.dp_persen       = int(request.form.get('dp_persen', 30))

        # Upload logo
        f = request.files.get('logo')
        if f and f.filename and allowed_file(f.filename):
            ext  = f.filename.rsplit('.', 1)[1].lower()
            nama = f'logo_{uuid.uuid4().hex}.{ext}'
            f.save(os.path.join(current_app.config['UPLOAD_FOLDER'], nama))
            setting.logo = nama

        db.session.commit()
        flash('Pengaturan berhasil disimpan.', 'success')
        return redirect(url_for('admin.pengaturan'))

    return render_template('admin/pengaturan.html', setting=setting)


# --------------------------------------------------
# GANTI PASSWORD
# --------------------------------------------------
@admin_bp.route('/ganti-password', methods=['GET', 'POST'])
@login_required
def ganti_password():
    db, User, _, _, _, _, _, _, _ = get_models()

    if request.method == 'POST':
        password_lama = request.form.get('password_lama', '')
        password_baru = request.form.get('password_baru', '')
        konfirmasi    = request.form.get('konfirmasi', '')

        if not current_user.check_password(password_lama):
            flash('Password lama salah.', 'danger')
        elif password_baru != konfirmasi:
            flash('Konfirmasi password tidak cocok.', 'danger')
        elif len(password_baru) < 6:
            flash('Password baru minimal 6 karakter.', 'danger')
        else:
            current_user.set_password(password_baru)
            db.session.commit()
            flash('Password berhasil diubah.', 'success')
            return redirect(url_for('admin.dashboard'))

    return render_template('admin/ganti_password.html')


# --------------------------------------------------
# SURAT PERJANJIAN (untuk print)
# --------------------------------------------------
@admin_bp.route('/surat-perjanjian/<int:id>')
@login_required
def surat_perjanjian(id):
    _, _, _, _, Pemesanan, _, _, Pengaturan, _ = get_models()
    pesan      = Pemesanan.query.get_or_404(id)
    setting    = Pengaturan.query.first()
    return render_template('admin/surat_perjanjian.html', pesan=pesan, setting=setting)


# --------------------------------------------------
# SERVE FILE UPLOADS
# --------------------------------------------------
@admin_bp.route('/uploads/<filename>')
@login_required
def serve_upload(filename):
    from flask import current_app
    return send_from_directory(current_app.config['UPLOAD_FOLDER'], filename)


# --------------------------------------------------
# EXPORT LAPORAN (CSV — bisa dibuka Excel)
# --------------------------------------------------
@admin_bp.route('/laporan/export')
@login_required
def export_laporan():
    db, _, _, _, Pemesanan, Pembayaran, _, _, _ = get_models()
    import csv, io
    from flask import Response

    bulan = int(request.args.get('bulan', datetime.now().month))
    tahun = int(request.args.get('tahun', datetime.now().year))

    transaksi = Pembayaran.query.filter(
                    Pembayaran.status == 'dikonfirmasi',
                    db.extract('month', Pembayaran.tgl_bayar) == bulan,
                    db.extract('year',  Pembayaran.tgl_bayar) == tahun
                ).order_by(Pembayaran.tgl_bayar.asc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['No', 'Kode Booking', 'Pelanggan', 'Armada',
                     'Jenis Bayar', 'Jumlah', 'Metode', 'Tanggal Bayar'])

    for i, t in enumerate(transaksi, 1):
        writer.writerow([
            i,
            t.pemesanan.kode_booking,
            t.pemesanan.pelanggan.nama_lengkap,
            t.pemesanan.armada.nama_mobil,
            t.jenis_bayar,
            int(t.jumlah),
            t.metode,
            t.tgl_bayar.strftime('%d/%m/%Y %H:%M') if t.tgl_bayar else '-'
        ])

    output.seek(0)
    nama_file = f'laporan_luwes_{tahun}_{bulan:02d}.csv'
    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': f'attachment; filename={nama_file}'}
    )