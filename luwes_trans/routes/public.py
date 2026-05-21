from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from datetime import datetime, date
import os, uuid
from werkzeug.utils import secure_filename

public_bp = Blueprint('public', __name__)

# Import dari app.py - dilakukan di dalam fungsi untuk hindari circular import
def get_models():
    from app import db, Armada, Pelanggan, Pemesanan, Pembayaran, Testimoni, Pengaturan
    from app import generate_kode_booking, allowed_file
    return db, Armada, Pelanggan, Pemesanan, Pembayaran, Testimoni, Pengaturan, generate_kode_booking, allowed_file

def get_pengaturan():
    _, _, _, _, _, _, Pengaturan, _, _ = get_models()
    return Pengaturan.query.first()


# --------------------------------------------------
# BERANDA
# --------------------------------------------------
@public_bp.route('/')
def index():
    _, Armada, _, _, _, Testimoni, _, _, _ = get_models()
    pengaturan  = get_pengaturan()
    armada_unggulan = Armada.query.filter_by(status='tersedia').limit(4).all()
    testimoni_list  = Testimoni.query.filter_by(is_publish=True).order_by(
                        Testimoni.created_at.desc()).limit(6).all()
    return render_template('public/index.html',
                           pengaturan=pengaturan,
                           armada_unggulan=armada_unggulan,
                           testimoni_list=testimoni_list)


# --------------------------------------------------
# KATALOG ARMADA
# --------------------------------------------------
@public_bp.route('/armada')
def armada():
    _, Armada, _, _, _, _, _, _, _ = get_models()
    pengaturan = get_pengaturan()
    jenis_filter = request.args.get('jenis', '')
    query = Armada.query.filter(Armada.status.in_(['tersedia', 'disewa']))
    if jenis_filter:
        query = query.filter_by(jenis=jenis_filter)
    armada_list = query.order_by(Armada.tarif_harian.asc()).all()
    jenis_list  = ['MPV', 'SUV', 'Sedan', 'Minibus', 'Pickup', 'Truck']
    return render_template('public/armada.html',
                           pengaturan=pengaturan,
                           armada_list=armada_list,
                           jenis_list=jenis_list,
                           jenis_filter=jenis_filter)


# --------------------------------------------------
# DETAIL ARMADA
# --------------------------------------------------
@public_bp.route('/armada/<int:id>')
def detail_armada(id):
    _, Armada, _, _, _, _, _, _, _ = get_models()
    pengaturan = get_pengaturan()
    kendaraan  = Armada.query.get_or_404(id)
    return render_template('public/detail_armada.html',
                           pengaturan=pengaturan,
                           kendaraan=kendaraan)


# --------------------------------------------------
# FORM BOOKING
# --------------------------------------------------
@public_bp.route('/booking', methods=['GET', 'POST'])
@public_bp.route('/booking/<int:id_armada>', methods=['GET', 'POST'])
def booking(id_armada=None):
    db, Armada, Pelanggan, Pemesanan, _, _, _, generate_kode_booking, allowed_file = get_models()
    from flask import current_app
    pengaturan = get_pengaturan()

    armada_list = Armada.query.filter_by(status='tersedia').all()
    armada_pilihan = None
    if id_armada:
        armada_pilihan = Armada.query.get_or_404(id_armada)

    if request.method == 'POST':
        try:
            # --- Ambil data form ---
            id_arm      = int(request.form.get('id_armada'))
            nama        = request.form.get('nama_lengkap', '').strip()
            nik         = request.form.get('nik', '').strip()
            telepon     = request.form.get('no_telepon', '').strip()
            email       = request.form.get('email', '').strip()
            alamat      = request.form.get('alamat', '').strip()
            kota        = request.form.get('kota', '').strip()
            jenis_sim   = request.form.get('jenis_sim', 'A')
            tgl_mulai   = datetime.strptime(request.form.get('tgl_mulai'), '%Y-%m-%d').date()
            tgl_selesai = datetime.strptime(request.form.get('tgl_selesai'), '%Y-%m-%d').date()
            jenis_sewa  = request.form.get('jenis_sewa', 'dengan_sopir')
            lokasi_antar = request.form.get('lokasi_antar', '')
            keperluan   = request.form.get('keperluan', '')
            catatan     = request.form.get('catatan', '')

            # Validasi tanggal
            if tgl_selesai <= tgl_mulai:
                flash('Tanggal selesai harus setelah tanggal mulai.', 'danger')
                return redirect(request.url)

            durasi = (tgl_selesai - tgl_mulai).days

            # Upload folder
            upload_folder = current_app.config['UPLOAD_FOLDER']

            # --- Upload KTP ---
            foto_ktp_filename = None
            if 'foto_ktp' in request.files:
                f = request.files['foto_ktp']
                if f and f.filename and allowed_file(f.filename):
                    ext = f.filename.rsplit('.', 1)[1].lower()
                    foto_ktp_filename = f'ktp_{uuid.uuid4().hex}.{ext}'
                    f.save(os.path.join(upload_folder, foto_ktp_filename))

            # --- Upload SIM ---
            foto_sim_filename = None
            if 'foto_sim' in request.files:
                f = request.files['foto_sim']
                if f and f.filename and allowed_file(f.filename):
                    ext = f.filename.rsplit('.', 1)[1].lower()
                    foto_sim_filename = f'sim_{uuid.uuid4().hex}.{ext}'
                    f.save(os.path.join(upload_folder, foto_sim_filename))

            # --- Cari atau buat data pelanggan ---
            pelanggan = Pelanggan.query.filter_by(nik=nik).first()
            if not pelanggan:
                pelanggan = Pelanggan(
                    nama_lengkap=nama, nik=nik, no_telepon=telepon,
                    email=email, alamat=alamat, kota=kota,
                    jenis_sim=jenis_sim,
                    foto_ktp=foto_ktp_filename,
                    foto_sim=foto_sim_filename
                )
                db.session.add(pelanggan)
                db.session.flush()
            else:
                # Update data terbaru
                pelanggan.nama_lengkap = nama
                pelanggan.no_telepon   = telepon
                pelanggan.email        = email
                if foto_ktp_filename:
                    pelanggan.foto_ktp = foto_ktp_filename
                if foto_sim_filename:
                    pelanggan.foto_sim = foto_sim_filename

            # --- Hitung biaya ---
            kendaraan   = Armada.query.get(id_arm)
            total_biaya = int(kendaraan.tarif_harian) * durasi
            dp_persen   = pengaturan.dp_persen if pengaturan else 30
            dp_amount   = int(total_biaya * dp_persen / 100)
            sisa_bayar  = total_biaya - dp_amount

            # --- Buat pemesanan ---
            kode = generate_kode_booking()
            pemesanan = Pemesanan(
                kode_booking=kode,
                id_pelanggan=pelanggan.id,
                id_armada=id_arm,
                tgl_mulai=tgl_mulai,
                tgl_selesai=tgl_selesai,
                durasi_hari=durasi,
                jenis_sewa=jenis_sewa,
                lokasi_antar=lokasi_antar,
                keperluan=keperluan,
                total_biaya=total_biaya,
                dp_amount=dp_amount,
                sisa_bayar=sisa_bayar,
                catatan_pelanggan=catatan,
                status='menunggu'
            )
            db.session.add(pemesanan)
            db.session.commit()

            flash(f'Booking berhasil! Kode booking Anda: <strong>{kode}</strong>. Simpan kode ini untuk cek status.', 'success')
            return redirect(url_for('public.cek_booking', kode=kode))

        except Exception as e:
            db.session.rollback()
            flash(f'Terjadi kesalahan: {str(e)}', 'danger')
            return redirect(request.url)

    return render_template('public/booking.html',
                           pengaturan=pengaturan,
                           armada_list=armada_list,
                           armada_pilihan=armada_pilihan,
                           today=date.today().strftime('%Y-%m-%d'))


# --------------------------------------------------
# CEK STATUS BOOKING
# --------------------------------------------------
@public_bp.route('/cek-booking', methods=['GET', 'POST'])
def cek_booking():
    _, _, _, Pemesanan, _, _, _, _, _ = get_models()
    pengaturan = get_pengaturan()
    pemesanan  = None
    kode       = request.args.get('kode', '') or request.form.get('kode', '')

    if kode:
        pemesanan = Pemesanan.query.filter_by(kode_booking=kode.upper().strip()).first()
        if not pemesanan:
            flash('Kode booking tidak ditemukan.', 'danger')

    return render_template('public/cek_booking.html',
                           pengaturan=pengaturan,
                           pemesanan=pemesanan,
                           kode=kode)


# --------------------------------------------------
# UPLOAD BUKTI BAYAR DP
# --------------------------------------------------
@public_bp.route('/bayar/<int:id_pemesanan>', methods=['GET', 'POST'])
def bayar(id_pemesanan):
    db, _, _, Pemesanan, Pembayaran, _, Pengaturan, _, allowed_file = get_models()
    from flask import current_app
    pengaturan = get_pengaturan()
    pemesanan  = Pemesanan.query.get_or_404(id_pemesanan)

    if pemesanan.status not in ['dikonfirmasi', 'dp_dibayar']:
        flash('Pesanan ini belum bisa dibayar atau sudah dibayar.', 'warning')
        return redirect(url_for('public.cek_booking', kode=pemesanan.kode_booking))

    if request.method == 'POST':
        try:
            jumlah  = int(request.form.get('jumlah', 0))
            metode  = request.form.get('metode', 'transfer_bank')
            catatan = request.form.get('catatan', '')

            # Upload bukti transfer
            bukti_filename = None
            if 'bukti_transfer' in request.files:
                f = request.files['bukti_transfer']
                if f and f.filename and allowed_file(f.filename):
                    ext = f.filename.rsplit('.', 1)[1].lower()
                    bukti_filename = f'bukti_{uuid.uuid4().hex}.{ext}'
                    f.save(os.path.join(current_app.config['UPLOAD_FOLDER'], bukti_filename))

            pembayaran = Pembayaran(
                id_pemesanan=pemesanan.id,
                jenis_bayar='dp',
                jumlah=jumlah,
                metode=metode,
                bukti_transfer=bukti_filename,
                catatan=catatan,
                status='menunggu'
            )
            db.session.add(pembayaran)
            pemesanan.status = 'dp_dibayar'
            db.session.commit()

            flash('Bukti pembayaran berhasil dikirim. Menunggu konfirmasi admin.', 'success')
            return redirect(url_for('public.cek_booking', kode=pemesanan.kode_booking))

        except Exception as e:
            db.session.rollback()
            flash(f'Terjadi kesalahan: {str(e)}', 'danger')

    return render_template('public/bayar.html',
                           pengaturan=pengaturan,
                           pemesanan=pemesanan)


# --------------------------------------------------
# SYARAT & KETENTUAN
# --------------------------------------------------
@public_bp.route('/syarat')
def syarat():
    pengaturan = get_pengaturan()
    return render_template('public/syarat.html', pengaturan=pengaturan)


# --------------------------------------------------
# TESTIMONI
# --------------------------------------------------
@public_bp.route('/testimoni', methods=['GET', 'POST'])
def testimoni():
    db, _, _, Pemesanan, _, Testimoni, _, _, _ = get_models()
    pengaturan    = get_pengaturan()
    testimoni_list = Testimoni.query.filter_by(is_publish=True).order_by(
                        Testimoni.created_at.desc()).all()

    if request.method == 'POST':
        try:
            kode_booking = request.form.get('kode_booking', '').strip().upper()
            rating       = int(request.form.get('rating', 5))
            komentar     = request.form.get('komentar', '').strip()

            pemesanan = Pemesanan.query.filter_by(kode_booking=kode_booking).first()
            if not pemesanan:
                flash('Kode booking tidak ditemukan.', 'danger')
            elif pemesanan.status != 'selesai':
                flash('Testimoni hanya bisa diberikan setelah sewa selesai.', 'warning')
            else:
                sudah_ada = Testimoni.query.filter_by(id_pemesanan=pemesanan.id).first()
                if sudah_ada:
                    flash('Anda sudah memberikan testimoni untuk booking ini.', 'info')
                else:
                    t = Testimoni(
                        id_pemesanan=pemesanan.id,
                        id_pelanggan=pemesanan.id_pelanggan,
                        rating=rating,
                        komentar=komentar,
                        is_publish=False
                    )
                    db.session.add(t)
                    db.session.commit()
                    flash('Terima kasih! Testimoni Anda sedang direview admin.', 'success')

        except Exception as e:
            db.session.rollback()
            flash(f'Terjadi kesalahan: {str(e)}', 'danger')

    return render_template('public/testimoni.html',
                           pengaturan=pengaturan,
                           testimoni_list=testimoni_list)


# --------------------------------------------------
# BATALKAN PESANAN (oleh pelanggan)
# --------------------------------------------------
@public_bp.route('/batal/<int:id_pemesanan>', methods=['POST'])
def batal_pemesanan(id_pemesanan):
    db, _, _, Pemesanan, _, _, _, _, _ = get_models()
    pemesanan = Pemesanan.query.get_or_404(id_pemesanan)

    if pemesanan.status not in ['menunggu', 'dikonfirmasi']:
        flash('Pesanan tidak bisa dibatalkan pada status ini.', 'warning')
        return redirect(url_for('public.cek_booking', kode=pemesanan.kode_booking))

    pemesanan.status = 'dibatalkan'
    pemesanan.catatan_pelanggan = request.form.get('alasan', 'Dibatalkan oleh pelanggan')
    db.session.commit()
    flash('Pesanan berhasil dibatalkan.', 'info')
    return redirect(url_for('public.cek_booking', kode=pemesanan.kode_booking))


# --------------------------------------------------
# UPLOAD PELUNASAN
# --------------------------------------------------
@public_bp.route('/lunas/<int:id_pemesanan>', methods=['GET', 'POST'])
def lunas(id_pemesanan):
    db, _, _, Pemesanan, Pembayaran, _, _, _, allowed_file = get_models()
    from flask import current_app
    pengaturan = get_pengaturan()
    pemesanan  = Pemesanan.query.get_or_404(id_pemesanan)

    if pemesanan.status != 'aktif':
        flash('Pelunasan hanya bisa dilakukan saat status aktif.', 'warning')
        return redirect(url_for('public.cek_booking', kode=pemesanan.kode_booking))

    if request.method == 'POST':
        try:
            jumlah  = int(request.form.get('jumlah', 0))
            metode  = request.form.get('metode', 'transfer_bank')
            catatan = request.form.get('catatan', '')

            bukti_filename = None
            if 'bukti_transfer' in request.files:
                f = request.files['bukti_transfer']
                if f and f.filename and allowed_file(f.filename):
                    ext = f.filename.rsplit('.', 1)[1].lower()
                    bukti_filename = f'bukti_{uuid.uuid4().hex}.{ext}'
                    f.save(os.path.join(current_app.config['UPLOAD_FOLDER'], bukti_filename))

            pembayaran = Pembayaran(
                id_pemesanan=pemesanan.id,
                jenis_bayar='pelunasan',
                jumlah=jumlah,
                metode=metode,
                bukti_transfer=bukti_filename,
                catatan=catatan,
                status='menunggu'
            )
            db.session.add(pembayaran)
            db.session.commit()
            flash('Bukti pelunasan berhasil dikirim. Menunggu konfirmasi admin.', 'success')
            return redirect(url_for('public.cek_booking', kode=pemesanan.kode_booking))

        except Exception as e:
            db.session.rollback()
            flash(f'Terjadi kesalahan: {str(e)}', 'danger')

    return render_template('public/lunas.html', pengaturan=pengaturan, pemesanan=pemesanan)


# --------------------------------------------------
# SERVE FILE UPLOADS (untuk publik — hanya foto armada)
# --------------------------------------------------
@public_bp.route('/uploads/<filename>')
def serve_upload_publik(filename):
    from flask import current_app, send_from_directory
    # Hanya izinkan foto armada (prefix 'armada_') untuk publik
    if not filename.startswith('armada_'):
        from flask import abort
        abort(403)
    return send_from_directory(current_app.config['UPLOAD_FOLDER'], filename)