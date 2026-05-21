-- =====================================================
-- DATABASE: luwes_trans
-- Luwes Trans & RentCar - Madiun, Jawa Timur
-- =====================================================

CREATE DATABASE IF NOT EXISTS luwes_trans
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE luwes_trans;

-- -----------------------------------------------------
-- 1. TABEL USERS (Admin)
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id          INT PRIMARY KEY AUTO_INCREMENT,
    nama        VARCHAR(100) NOT NULL,
    username    VARCHAR(50)  NOT NULL UNIQUE,
    password    VARCHAR(255) NOT NULL,
    role        ENUM('admin', 'superadmin') DEFAULT 'admin',
    foto        VARCHAR(255) DEFAULT NULL,
    telp        VARCHAR(20)  DEFAULT NULL,
    is_active   TINYINT(1)   DEFAULT 1,
    created_at  DATETIME     DEFAULT CURRENT_TIMESTAMP,
    updated_at  DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- -----------------------------------------------------
-- 2. TABEL ARMADA (Kendaraan)
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS armada (
    id              INT PRIMARY KEY AUTO_INCREMENT,
    nama_mobil      VARCHAR(100) NOT NULL,
    merek           VARCHAR(50)  NOT NULL,
    model           VARCHAR(50)  NOT NULL,
    tahun           YEAR         NOT NULL,
    plat_nomor      VARCHAR(20)  NOT NULL UNIQUE,
    jenis           ENUM('MPV','SUV','Sedan','Minibus','Pickup','Truck') NOT NULL,
    kapasitas       INT          NOT NULL COMMENT 'jumlah penumpang',
    warna           VARCHAR(30)  DEFAULT NULL,
    bahan_bakar     ENUM('Bensin','Solar','Listrik') DEFAULT 'Bensin',
    transmisi       ENUM('Manual','Matic') DEFAULT 'Manual',
    tarif_harian    DECIMAL(10,0) NOT NULL,
    tarif_mingguan  DECIMAL(10,0) DEFAULT NULL,
    tarif_bulanan   DECIMAL(10,0) DEFAULT NULL,
    dengan_sopir    TINYINT(1)   DEFAULT 1,
    tanpa_sopir     TINYINT(1)   DEFAULT 0,
    foto_utama      VARCHAR(255) DEFAULT NULL,
    foto_2          VARCHAR(255) DEFAULT NULL,
    foto_3          VARCHAR(255) DEFAULT NULL,
    deskripsi       TEXT         DEFAULT NULL,
    fasilitas       TEXT         DEFAULT NULL COMMENT 'AC, GPS, dll - simpan sebagai JSON',
    status          ENUM('tersedia','disewa','perawatan','nonaktif') DEFAULT 'tersedia',
    created_at      DATETIME     DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- -----------------------------------------------------
-- 3. TABEL PELANGGAN
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS pelanggan (
    id              INT PRIMARY KEY AUTO_INCREMENT,
    nama_lengkap    VARCHAR(100) NOT NULL,
    nik             VARCHAR(20)  NOT NULL COMMENT 'Nomor KTP',
    no_telepon      VARCHAR(20)  NOT NULL,
    email           VARCHAR(100) DEFAULT NULL,
    alamat          TEXT         DEFAULT NULL,
    kota            VARCHAR(50)  DEFAULT NULL,
    foto_ktp        VARCHAR(255) DEFAULT NULL,
    foto_sim        VARCHAR(255) DEFAULT NULL,
    jenis_sim       ENUM('A','B1','B2','C','D') DEFAULT 'A',
    status          ENUM('aktif','blacklist') DEFAULT 'aktif',
    catatan_admin   TEXT         DEFAULT NULL,
    total_sewa      INT          DEFAULT 0 COMMENT 'total berapa kali sewa',
    created_at      DATETIME     DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- -----------------------------------------------------
-- 4. TABEL PEMESANAN (Booking)
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS pemesanan (
    id              INT PRIMARY KEY AUTO_INCREMENT,
    kode_booking    VARCHAR(20)  NOT NULL UNIQUE,
    id_pelanggan    INT          NOT NULL,
    id_armada       INT          NOT NULL,
    tgl_pesan       DATETIME     DEFAULT CURRENT_TIMESTAMP,
    tgl_mulai       DATE         NOT NULL,
    tgl_selesai     DATE         NOT NULL,
    durasi_hari     INT          NOT NULL,
    jenis_sewa      ENUM('dengan_sopir','tanpa_sopir') DEFAULT 'dengan_sopir',
    lokasi_antar    VARCHAR(255) DEFAULT NULL COMMENT 'alamat antar jemput jika ada',
    keperluan       VARCHAR(255) DEFAULT NULL COMMENT 'wisata, dinas, dll',
    total_biaya     DECIMAL(12,0) NOT NULL,
    dp_amount       DECIMAL(12,0) DEFAULT 0,
    sisa_bayar      DECIMAL(12,0) DEFAULT 0,
    status          ENUM(
                      'menunggu',
                      'dikonfirmasi',
                      'dp_dibayar',
                      'aktif',
                      'selesai',
                      'dibatalkan',
                      'ditolak'
                    ) DEFAULT 'menunggu',
    catatan_pelanggan TEXT        DEFAULT NULL,
    catatan_admin   TEXT         DEFAULT NULL,
    created_at      DATETIME     DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (id_pelanggan) REFERENCES pelanggan(id) ON DELETE RESTRICT,
    FOREIGN KEY (id_armada)    REFERENCES armada(id)    ON DELETE RESTRICT
) ENGINE=InnoDB;

-- -----------------------------------------------------
-- 5. TABEL PEMBAYARAN
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS pembayaran (
    id              INT PRIMARY KEY AUTO_INCREMENT,
    id_pemesanan    INT          NOT NULL,
    jenis_bayar     ENUM('dp','pelunasan','denda','pengembalian') DEFAULT 'dp',
    jumlah          DECIMAL(12,0) NOT NULL,
    metode          ENUM('transfer_bank','tunai','qris') DEFAULT 'transfer_bank',
    bank_tujuan     VARCHAR(50)  DEFAULT NULL,
    no_rekening     VARCHAR(50)  DEFAULT NULL,
    atas_nama       VARCHAR(100) DEFAULT NULL,
    bukti_transfer  VARCHAR(255) DEFAULT NULL,
    tgl_bayar       DATETIME     DEFAULT CURRENT_TIMESTAMP,
    status          ENUM('menunggu','dikonfirmasi','ditolak') DEFAULT 'menunggu',
    dikonfirmasi_oleh INT        DEFAULT NULL,
    tgl_konfirmasi  DATETIME     DEFAULT NULL,
    catatan         TEXT         DEFAULT NULL,
    FOREIGN KEY (id_pemesanan)      REFERENCES pemesanan(id) ON DELETE RESTRICT,
    FOREIGN KEY (dikonfirmasi_oleh) REFERENCES users(id)     ON DELETE SET NULL
) ENGINE=InnoDB;

-- -----------------------------------------------------
-- 6. TABEL TESTIMONI
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS testimoni (
    id              INT PRIMARY KEY AUTO_INCREMENT,
    id_pemesanan    INT          NOT NULL,
    id_pelanggan    INT          NOT NULL,
    rating          TINYINT      NOT NULL CHECK (rating BETWEEN 1 AND 5),
    komentar        TEXT         DEFAULT NULL,
    foto            VARCHAR(255) DEFAULT NULL,
    is_publish      TINYINT(1)   DEFAULT 0 COMMENT 'admin approve dulu sebelum tampil',
    created_at      DATETIME     DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_pemesanan)  REFERENCES pemesanan(id)  ON DELETE CASCADE,
    FOREIGN KEY (id_pelanggan)  REFERENCES pelanggan(id)  ON DELETE CASCADE
) ENGINE=InnoDB;

-- -----------------------------------------------------
-- 7. TABEL PENGATURAN (Profil Usaha)
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS pengaturan (
    id              INT PRIMARY KEY AUTO_INCREMENT,
    nama_usaha      VARCHAR(100) DEFAULT 'Luwes Trans & RentCar',
    tagline         VARCHAR(255) DEFAULT NULL,
    alamat          TEXT         DEFAULT NULL,
    kota            VARCHAR(50)  DEFAULT 'Madiun',
    provinsi        VARCHAR(50)  DEFAULT 'Jawa Timur',
    no_telepon      VARCHAR(20)  DEFAULT NULL,
    no_whatsapp     VARCHAR(20)  DEFAULT NULL,
    email           VARCHAR(100) DEFAULT NULL,
    instagram       VARCHAR(100) DEFAULT NULL,
    facebook        VARCHAR(100) DEFAULT NULL,
    logo            VARCHAR(255) DEFAULT NULL,
    maps_embed      TEXT         DEFAULT NULL,
    jam_operasional VARCHAR(100) DEFAULT '07.00 - 21.00 WIB',
    rekening_1      VARCHAR(255) DEFAULT NULL COMMENT 'format: BankName|NoRek|AtasNama',
    rekening_2      VARCHAR(255) DEFAULT NULL,
    dp_persen       INT          DEFAULT 30 COMMENT 'persentase DP default',
    updated_at      DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- =====================================================
-- DATA AWAL (SEED)
-- =====================================================

-- Admin default (password: admin123)
-- password di-hash menggunakan werkzeug generate_password_hash
-- password default: admin123  (ganti setelah pertama login!)
INSERT INTO users (nama, username, password, role) VALUES
('Administrator', 'admin', 'scrypt:32768:8:1$UFRmm8eIiT6pT9Qm$a565260e67cfe1ffb6b4b4997c50a117ffbadec3c90a0afbe06889f0b310a6823f858e08424846330ad81e6bcddd393765f36f3a9ef8edfa5d2d7dcc2e2a264a', 'superadmin');

-- Pengaturan usaha default
INSERT INTO pengaturan (
    nama_usaha, tagline, alamat, kota, provinsi,
    no_telepon, no_whatsapp, jam_operasional, dp_persen
) VALUES (
    'Luwes Trans & RentCar',
    'Perjalanan Nyaman, Harga Bersahabat',
    'Madiun, Jawa Timur',
    'Madiun',
    'Jawa Timur',
    '08xxxxxxxxxx',
    '08xxxxxxxxxx',
    '07.00 - 21.00 WIB',
    30
);

-- Contoh data armada
INSERT INTO armada (
    nama_mobil, merek, model, tahun, plat_nomor, jenis,
    kapasitas, warna, bahan_bakar, transmisi,
    tarif_harian, tarif_mingguan, tarif_bulanan,
    dengan_sopir, tanpa_sopir, deskripsi, status
) VALUES
(
    'Toyota Avanza', 'Toyota', 'Avanza', 2022, 'AE 1234 AB',
    'MPV', 7, 'Putih', 'Bensin', 'Manual',
    350000, 2100000, 7000000, 1, 1,
    'Mobil keluarga nyaman untuk perjalanan dalam dan luar kota.',
    'tersedia'
),
(
    'Toyota Innova Reborn', 'Toyota', 'Innova Reborn', 2023, 'AE 5678 CD',
    'MPV', 7, 'Silver', 'Solar', 'Matic',
    550000, 3300000, 11000000, 1, 0,
    'Mobil premium untuk perjalanan bisnis dan keluarga.',
    'tersedia'
),
(
    'Daihatsu Xenia', 'Daihatsu', 'Xenia', 2021, 'AE 9012 EF',
    'MPV', 7, 'Hitam', 'Bensin', 'Manual',
    300000, 1800000, 6000000, 1, 1,
    'Mobil irit dan nyaman untuk perjalanan harian.',
    'tersedia'
),
(
    'Toyota Hiace Commuter', 'Toyota', 'Hiace', 2022, 'AE 3456 GH',
    'Minibus', 14, 'Putih', 'Solar', 'Manual',
    850000, 5100000, 17000000, 1, 0,
    'Minibus besar ideal untuk rombongan wisata atau acara.',
    'tersedia'
);

-- =====================================================
-- INDEXES untuk performa query
-- =====================================================
CREATE INDEX idx_pemesanan_status      ON pemesanan(status);
CREATE INDEX idx_pemesanan_tgl_mulai   ON pemesanan(tgl_mulai);
CREATE INDEX idx_pemesanan_kode        ON pemesanan(kode_booking);
CREATE INDEX idx_armada_status         ON armada(status);
CREATE INDEX idx_pelanggan_nik         ON pelanggan(nik);
CREATE INDEX idx_pelanggan_telp        ON pelanggan(no_telepon);
CREATE INDEX idx_pembayaran_status     ON pembayaran(status);
CREATE INDEX idx_testimoni_publish     ON testimoni(is_publish);