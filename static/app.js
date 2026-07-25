// ---------- Helper format Rupiah ----------
function formatRupiah(angka) {
    return "Rp " + Number(angka).toLocaleString("id-ID", { minimumFractionDigits: 0 });
}

// ---------- Ambil & tampilkan data transaksi ----------
async function muatTransaksi() {
    const res = await fetch("/api/transaksi");
    const data = await res.json();

    // Update ringkasan
    document.getElementById("totalPemasukan").innerText = formatRupiah(data.ringkasan.total_pemasukan);
    document.getElementById("totalPengeluaran").innerText = formatRupiah(data.ringkasan.total_pengeluaran);
    document.getElementById("saldo").innerText = formatRupiah(data.ringkasan.saldo);

    // Update tabel
    const tbody = document.getElementById("bodyTransaksi");
    tbody.innerHTML = "";

    if (data.transaksi.length === 0) {
        tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;color:#95a5a6;">Belum ada transaksi</td></tr>`;
        return;
    }

    data.transaksi.forEach(t => {
        const tr = document.createElement("tr");
        tr.innerHTML = `
            <td>${t.tanggal}</td>
            <td>${t.keterangan}</td>
            <td>${t.kategori}</td>
            <td><span class="badge ${t.jenis}">${t.jenis}</span></td>
            <td>${formatRupiah(t.jumlah)}</td>
            <td><button class="btn-delete" onclick="hapusTransaksi(${t.id})">Hapus</button></td>
        `;
        tbody.appendChild(tr);
    });
}

// ---------- Tambah transaksi baru ----------
document.getElementById("formTransaksi").addEventListener("submit", async function (e) {
    e.preventDefault();

    const payload = {
        tanggal: document.getElementById("tanggal").value,
        keterangan: document.getElementById("keterangan").value,
        kategori: document.getElementById("kategori").value,
        jenis: document.getElementById("jenis").value,
        jumlah: document.getElementById("jumlah").value
    };

    const res = await fetch("/api/transaksi", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
    });

    if (res.ok) {
        document.getElementById("formTransaksi").reset();
        muatTransaksi();
    } else {
        alert("Gagal menambahkan transaksi. Pastikan semua field terisi.");
    }
});

// ---------- Hapus transaksi ----------
async function hapusTransaksi(id) {
    if (!confirm("Yakin ingin menghapus transaksi ini?")) return;

    const res = await fetch(`/api/transaksi/${id}`, { method: "DELETE" });
    if (res.ok) {
        muatTransaksi();
    } else {
        alert("Gagal menghapus transaksi.");
    }
}

// ---------- Jalankan saat halaman dimuat ----------
document.addEventListener("DOMContentLoaded", muatTransaksi);
