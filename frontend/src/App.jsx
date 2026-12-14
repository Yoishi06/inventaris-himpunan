import { useEffect, useState } from 'react';
import { Link, Navigate, Route, Routes, useLocation, useNavigate, useParams } from 'react-router-dom';
import { api, apiData, getToken, setToken } from './api';

function App() {
  const [user, setUser] = useState(null);
  const [items, setItems] = useState([]);
  const [categories, setCategories] = useState([]);
  const [members, setMembers] = useState([]);
  const [loans, setLoans] = useState([]);
  const [cart, setCart] = useState(() => {
    try { return JSON.parse(localStorage.getItem('ih_cart')) ?? []; } catch { return []; }
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadData = async (account) => {
    const [itemsResponse, categoriesResponse, loansResponse, membersResponse] = await Promise.all([
      api('/items'), api('/categories'), api('/loans'),
      account.role === 'admin' ? api('/members') : Promise.resolve({ data: [] }),
    ]);
    setItems(apiData(itemsResponse));
    setCategories(apiData(categoriesResponse));
    setLoans(apiData(loansResponse));
    setMembers(apiData(membersResponse));
  };

  useEffect(() => {
    let active = true;
    const restoreSession = async () => {
      if (!getToken()) {
        setLoading(false);
        return;
      }
      try {
        const me = await api('/auth/me');
        const account = me?.user;
        if (!active) return;
        if (!account) {
          setToken(null);
          setUser(null);
          return;
        }
        await loadData(account);
        if (active) setUser(account);
      } catch (requestError) {
        if (active) {
          if (requestError.status === 401) {
            setToken(null);
            setUser(null);
          }
          setError(requestError.message);
        }
      } finally {
        if (active) setLoading(false);
      }
    };
    restoreSession();
    return () => { active = false; };
  }, []);

  useEffect(() => localStorage.setItem('ih_cart', JSON.stringify(cart)), [cart]);

  const login = async (identity, password) => {
    try {
      const result = await api('/auth/login', { method: 'POST', auth: false, body: { identity, password } });
      setToken(result.token);
      setUser(result.user);
      await loadData(result.user);
      setError('');
      return result.user;
    } catch (requestError) {
      setError(requestError.message);
      return requestError.message;
    }
  };

  const logout = async () => {
    try { await api('/auth/logout', { method: 'POST' }); } catch { /* Clear the local session even if the API is unavailable. */ }
    setToken(null);
    setUser(null);
    setCart([]);
    setItems([]);
    setCategories([]);
    setMembers([]);
    setLoans([]);
  };

  const mutate = async (request, refresh = []) => {
    try {
      await request();
      setError('');
      for (const reload of refresh) {
        try {
          await reload();
        } catch (requestError) {
          setError(`Perubahan tersimpan, tetapi data terbaru gagal dimuat: ${requestError.message}`);
        }
      }
      return true;
    } catch (requestError) {
      setError(requestError.message);
      return false;
    }
  };
  const refreshItems = async () => setItems(apiData(await api('/items')));
  const refreshCategories = async () => setCategories(apiData(await api('/categories')));
  const refreshMembers = async () => setMembers(apiData(await api('/members')));
  const refreshLoans = async () => setLoans(apiData(await api('/loans')));
  const saveItem = (data) => mutate(() => api(data.id ? `/items/${data.id}` : '/items', { method: data.id ? 'PUT' : 'POST', body: data }), [refreshItems]);
  const deleteItem = (id) => mutate(() => api(`/items/${id}`, { method: 'DELETE' }), [refreshItems]);
  const saveCategory = (data) => mutate(() => api(data.id ? `/categories/${data.id}` : '/categories', { method: data.id ? 'PUT' : 'POST', body: data }), [refreshCategories]);
  const deleteCategory = (id) => mutate(() => api(`/categories/${id}`, { method: 'DELETE' }), [refreshCategories]);
  const saveMember = (data) => {
    const body = { ...data };
    if (!body.password) delete body.password;
    return mutate(() => api(data.id ? `/members/${data.id}` : '/members', { method: data.id ? 'PUT' : 'POST', body }), [refreshMembers]);
  };
  const deleteMember = (id) => mutate(() => api(`/members/${id}`, { method: 'DELETE' }), [refreshMembers]);
  const createLoan = (data) => mutate(() => api('/loans', { method: 'POST', body: data }), [refreshLoans]);
  const decideLoan = (loan, status) => mutate(() => api(`/loans/${loan.id}/decision`, { method: 'PATCH', body: { status } }), [refreshLoans, refreshItems]);
  const returnLoan = (loan, data) => mutate(() => api(`/loans/${loan.id}/return`, { method: 'POST', body: data }), [refreshLoans, refreshItems]);

  return (
    <>
    {error && <div className="api-error" role="alert"><span>{error}</span><button onClick={() => setError('')} aria-label="Tutup">×</button></div>}
    {loading ? <div className="app-loading">Menghubungkan ke server…</div> :
    <Routes>
      <Route path="/login" element={<LoginPage onLogin={login} />} />
      <Route path="/" element={<Navigate to={user ? (user.role === 'admin' ? '/admin' : '/member') : '/login'} replace />} />
      <Route element={<RequireAuth user={user} role="member" />}>
        <Route element={<MemberLayout user={user} cart={cart} onLogout={logout} />}>
          <Route path="/member" element={<MemberHome items={items} categories={categories} />} />
          <Route path="/member/items" element={<InventoryPage items={items} categories={categories} />} />
          <Route path="/member/items/:id" element={<ItemDetail items={items} categories={categories} cart={cart} setCart={setCart} />} />
          <Route path="/member/cart" element={<BorrowCart items={items} cart={cart} setCart={setCart} />} />
          <Route path="/member/checkout" element={<BorrowCheckout items={items} cart={cart} setCart={setCart} onSubmit={createLoan} />} />
          <Route path="/member/loans" element={<MemberLoans loans={loans} items={items} />} />
          <Route path="/member/loans/:id" element={<LoanDetail loans={loans} items={items} />} />
        </Route>
      </Route>
      <Route element={<RequireAuth user={user} role="admin" />}>
        <Route element={<AdminLayout user={user} onLogout={logout} />}> 
          <Route path="/admin" element={<AdminDashboard loans={loans} items={items} members={members} />} />
          <Route path="/admin/items" element={<AdminItems items={items} categories={categories} loans={loans} onSave={saveItem} onDelete={deleteItem} />} />
          <Route path="/admin/categories" element={<AdminCategories categories={categories} items={items} onSave={saveCategory} onDelete={deleteCategory} />} />
          <Route path="/admin/members" element={<AdminMembers members={members} onSave={saveMember} onDelete={deleteMember} />} />
          <Route path="/admin/loans" element={<AdminLoans loans={loans} items={items} members={members} onProcess={decideLoan} />} />
          <Route path="/admin/returns" element={<AdminReturns loans={loans} items={items} members={members} onReturn={returnLoan} />} />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
    }
    </>
  );
}

function RequireAuth({ user, role }) { return user?.role === role ? <OutletShim /> : <Navigate to="/login" replace />; }
function OutletShim() { return <>{/* React Router renders nested routes through this fragment wrapper. */}<OutletProxy /></>; }
import { Outlet as OutletProxy } from 'react-router-dom';

function LoginPage({ onLogin }) {
  const navigate = useNavigate();
  const [nim, setNim] = useState('');
  const [password, setPassword] = useState('');
  const [show, setShow] = useState(false);
  const [error, setError] = useState('');

  const submit = async (e) => {
    e.preventDefault();
    setError('');
    const result = await onLogin(nim.trim(), password);
    if (!result || typeof result === 'string') return setError(typeof result === 'string' ? result : 'Login gagal.');
    navigate(result.role === 'admin' ? '/admin' : '/member');
  };

  return <div className="login-page">
    <div className="login-decoration top-left" /><div className="login-decoration bottom-right" />
    <div className="login-card">
      <div className="login-panel">
        <div className="brand-mark">T</div>
        <p className="eyebrow">HMTI • INVENTORY</p>
        <h1>Selamat datang kembali.</h1>
        <p className="muted">Masuk menggunakan akun yang telah dibuat oleh admin.</p>
        <form onSubmit={submit} className="form-stack">
          <label>NIM / ID Admin<input value={nim} onChange={e => setNim(e.target.value)} placeholder="Masukkan NIM atau ID" /></label>
          <label>Password<div className="password-wrap"><input type={show ? 'text' : 'password'} value={password} onChange={e => setPassword(e.target.value)} placeholder="Masukkan password" /><button type="button" onClick={() => setShow(!show)}>{show ? 'Sembunyikan' : 'Lihat'}</button></div></label>
          {error && <div className="alert error">{error}</div>}
          <button className="btn primary wide">Masuk</button>
        </form>
        <div className="demo-box"><strong>Akun demo</strong><br />Anggota: <code>2405551038 / member123</code><br />Admin: <code>admin / admin123</code></div>
      </div>
      <div className="login-art"><div className="art-logo">T</div><span>HMTI</span><small>Sistem Peminjaman Inventaris</small></div>
    </div>
  </div>;
}

function MemberLayout({ user, cart, onLogout }) {
  const [menuOpen, setMenuOpen] = useState(false);
  const location = useLocation();

  useEffect(() => {
    setMenuOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    if (!menuOpen) return;
    const closeOnEscape = (event) => {
      if (event.key === 'Escape') setMenuOpen(false);
    };
    document.addEventListener('keydown', closeOnEscape);
    return () => document.removeEventListener('keydown', closeOnEscape);
  }, [menuOpen]);

  return (
    <div className={`member-shell ${menuOpen ? 'menu-open' : ''}`}>
      <header className="topbar">
        <button
          type="button"
          className="menu-toggle"
          onClick={() => setMenuOpen((open) => !open)}
          aria-label={menuOpen ? 'Tutup menu navigasi' : 'Buka menu navigasi'}
          aria-expanded={menuOpen}
          aria-controls="member-navigation"
        >
          {menuOpen ? '×' : '☰'}
        </button>
        <Link className="brand" to="/member"><span className="mini-logo">T</span><span>HMTI <small>INVENTORY</small></span></Link>
        <nav id="member-navigation" onClick={() => setMenuOpen(false)}><NavLink to="/member">Beranda</NavLink><NavLink to="/member/items">Inventaris</NavLink><NavLink to="/member/loans">Peminjaman Saya</NavLink></nav>
        <div className="top-actions"><Link className="cart-link" to="/member/cart">🛒 <span>{cart.length}</span></Link><div className="user-chip">{user.name}<small>Anggota</small></div><button className="icon-btn" onClick={onLogout} title="Keluar">↪</button></div>
      </header>
      <button
        type="button"
        className="mobile-menu-overlay"
        onClick={() => setMenuOpen(false)}
        aria-label="Tutup menu navigasi"
        tabIndex={menuOpen ? 0 : -1}
      />
      <main><OutletProxy /></main>
      <footer className="footer">HMTI Inventory • Sistem Peminjaman Inventaris</footer>
    </div>
  );
}
function AdminLayout({ user, onLogout }) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const location = useLocation();

  useEffect(() => {
    setSidebarOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    if (!sidebarOpen) return;
    const closeOnEscape = (event) => {
      if (event.key === 'Escape') setSidebarOpen(false);
    };
    document.addEventListener('keydown', closeOnEscape);
    return () => document.removeEventListener('keydown', closeOnEscape);
  }, [sidebarOpen]);

  return (
    <div className={`admin-shell ${sidebarOpen ? 'sidebar-open' : ''}`}>
      <button
        type="button"
        className="sidebar-toggle"
        onClick={() => setSidebarOpen((open) => !open)}
        aria-label={sidebarOpen ? 'Tutup menu sidebar' : 'Buka menu sidebar'}
        aria-expanded={sidebarOpen}
        aria-controls="admin-sidebar"
      >
        {sidebarOpen ? '×' : '☰'}
      </button>
      <aside className="sidebar" id="admin-sidebar" onClick={() => setSidebarOpen(false)}>
        <Link className="brand admin-brand" to="/admin"><span className="mini-logo">T</span><span>HMTI<small>ADMIN</small></span></Link>
        <div className="side-label">MENU UTAMA</div>
        <NavLink to="/admin">▦ <span>Dashboard</span></NavLink>
        <NavLink to="/admin/items">▣ <span>Inventaris</span></NavLink>
        <NavLink to="/admin/categories">◫ <span>Kategori</span></NavLink>
        <NavLink to="/admin/members">♙ <span>Anggota</span></NavLink>
        <NavLink to="/admin/loans">↗ <span>Peminjaman</span></NavLink>
        <NavLink to="/admin/returns">↙ <span>Pengembalian</span></NavLink>
        <div className="side-bottom"><div className="admin-profile"><span className="avatar">A</span><div><strong>{user.name}</strong><small>Administrator</small></div></div><button className="logout-side" onClick={onLogout}>↪ Keluar</button></div>
      </aside>
      <button
        type="button"
        className="sidebar-overlay"
        onClick={() => setSidebarOpen(false)}
        aria-label="Tutup menu sidebar"
        tabIndex={sidebarOpen ? 0 : -1}
      />
      <section className="admin-main"><header className="admin-top"><div><span className="muted">HMTI Inventory</span><h2>Panel Administrasi</h2></div><span className="date-badge">● Sistem aktif</span></header><main><OutletProxy /></main></section>
    </div>
  );
}
function NavLink({ to, children }) { const location = useLocation(); const active = location.pathname === to || (to !== '/member' && location.pathname.startsWith(to)); return <Link className={active ? 'nav-active' : ''} to={to}>{children}</Link>; }

function MemberHome({ items, categories }) {
  const featured = items.slice(0, 4);
  return <div className="member-content"><section className="hero"><div><span className="eyebrow">INVENTARIS HIMPUNAN</span><h1>Pinjam kebutuhan<br /><em>kegiatanmu.</em></h1><p>Temukan inventaris yang tersedia, pilih kebutuhanmu, lalu ajukan peminjaman dengan mudah.</p><Link className="btn primary" to="/member/items">Lihat Inventaris →</Link></div><div className="hero-visual"><div className="hero-circle">📦</div><span className="floating-tag">{items.length} jenis barang</span><span className="floating-tag second">{categories.length} kategori</span></div></section><section className="section"><div className="section-head"><div><span className="eyebrow">PILIHAN INVENTARIS</span><h2>Barang yang sering digunakan</h2></div><Link to="/member/items">Lihat semua →</Link></div><div className="product-grid">{featured.map(item => <ProductCard key={item.id} item={item} categories={categories} />)}</div></section><section className="info-strip"><div>① <strong>Pilih barang</strong><span>Temukan inventaris sesuai kebutuhan kegiatan.</span></div><div>② <strong>Ajukan peminjaman</strong><span>Masukkan jumlah, tanggal, dan keperluan.</span></div><div>③ <strong>Tunggu persetujuan</strong><span>Admin akan memeriksa pengajuanmu.</span></div></section></div>;
}

function InventoryPage({ items, categories }) {
  const [query, setQuery] = useState(''); const [cat, setCat] = useState('all');
  const filtered = items.filter(i => (i.name + i.code).toLowerCase().includes(query.toLowerCase()) && (cat === 'all' || i.categoryId === Number(cat)));
  return <div className="member-content page-pad"><div className="page-heading"><div><span className="eyebrow">KATALOG</span><h1>Semua Inventaris</h1><p>Jelajahi barang yang dapat dipinjam untuk kegiatan himpunan.</p></div></div><div className="catalog-tools"><div className="search-box">⌕<input value={query} onChange={e => setQuery(e.target.value)} placeholder="Cari kamera, tripod, proyektor..." /></div><select value={cat} onChange={e => setCat(e.target.value)}><option value="all">Semua kategori</option>{categories.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select></div><div className="category-pills"><button className={cat==='all'?'selected':''} onClick={()=>setCat('all')}>Semua</button>{categories.map(c => <button key={c.id} className={cat===String(c.id)?'selected':''} onClick={()=>setCat(String(c.id))}>{c.name}</button>)}</div><div className="catalog-count">Menampilkan <strong>{filtered.length}</strong> dari {items.length} barang</div><div className="product-grid">{filtered.map(item => <ProductCard key={item.id} item={item} categories={categories} />)}</div></div>;
}

function ProductCard({ item, categories }) { const cat = categories.find(c => c.id === item.categoryId)?.name; return <Link className="product-card" to={`/member/items/${item.id}`}><div className="product-image"><span>{item.emoji}</span><b>{item.quantity > 0 ? 'Tersedia' : 'Tidak tersedia'}</b></div><div className="product-info"><small>{cat}</small><h3>{item.name}</h3><p>{item.code}</p><div className="product-bottom"><span>{item.quantity} unit</span><span className="arrow">→</span></div></div></Link>; }

function ItemDetail({ items, categories, cart, setCart }) { const { id } = useParams(); const item = items.find(i => i.id === Number(id)); const cat = categories.find(c => c.id === item?.categoryId)?.name; const [qty, setQty] = useState(1); const navigate = useNavigate(); if (!item) return <NotFound />; const add = () => { const existing = cart.find(x => x.itemId === item.id); if (existing) setCart(cart.map(x => x.itemId === item.id ? {...x, quantity: Math.min(item.quantity, x.quantity + qty)} : x)); else setCart([...cart, { itemId: item.id, quantity: qty }]); navigate('/member/cart'); }; return <div className="member-content page-pad"><Link className="back-link" to="/member/items">← Kembali ke inventaris</Link><div className="detail-grid"><div className="detail-image"><span>{item.emoji}</span><small>{item.code}</small></div><div className="detail-copy"><span className="eyebrow">{cat}</span><h1>{item.name}</h1><p className="detail-code">Kode inventaris • {item.code}</p><div className="availability"><span className="status-dot" /> {item.quantity} unit tersedia</div><p>{item.description}</p><div className="detail-meta"><div><small>Kondisi</small><strong>{item.condition}</strong></div><div><small>Lokasi</small><strong>{item.location}</strong></div></div><div className="quantity-row"><span>Jumlah</span><div><button onClick={()=>setQty(Math.max(1,qty-1))}>−</button><b>{qty}</b><button onClick={()=>setQty(Math.min(item.quantity,qty+1))}>+</button></div></div><button className="btn primary wide" disabled={item.quantity === 0} onClick={add}>{item.quantity ? 'Tambah ke Peminjaman' : 'Barang tidak tersedia'}</button></div></div></div>; }

function BorrowCart({ items, cart, setCart }) { const navigate = useNavigate(); const rows = cart.map(c => ({...c, item: items.find(i => i.id === c.itemId)})).filter(x=>x.item); const change = (id, qty) => setCart(cart.map(c => c.itemId === id ? {...c, quantity: qty} : c).filter(c=>c.quantity>0)); return <div className="member-content page-pad narrow"><div className="page-heading"><span className="eyebrow">PEMINJAMAN</span><h1>Keranjang Peminjaman</h1><p>Pilih barang yang ingin diajukan dalam satu transaksi.</p></div>{!rows.length ? <EmptyState title="Keranjang masih kosong" text="Pilih barang dari inventaris untuk mulai membuat pengajuan." action={<Link className="btn primary" to="/member/items">Jelajahi Inventaris</Link>} /> : <><div className="cart-list">{rows.map(({item,quantity})=><div className="cart-row" key={item.id}><div className="cart-thumb">{item.emoji}</div><div className="cart-main"><small>{item.code}</small><h3>{item.name}</h3><span>{item.quantity} unit tersedia</span></div><div className="quantity-control"><button onClick={()=>change(item.id,Math.max(0,quantity-1))}>−</button><b>{quantity}</b><button onClick={()=>change(item.id,Math.min(item.quantity,quantity+1))}>+</button></div><button className="text-danger" onClick={()=>change(item.id,0)}>Hapus</button></div>)}</div><div className="cart-summary"><div><span>{rows.length} jenis barang</span><strong>Siap diajukan</strong></div><button className="btn primary" onClick={()=>navigate('/member/checkout')}>Lanjutkan Peminjaman →</button></div></>}</div>; }

function BorrowCheckout({ items, cart, setCart, onSubmit }) {
  const [purpose, setPurpose] = useState('');
  const [loanDate, setLoanDate] = useState(todayString());
  const [dueDate, setDueDate] = useState(addDaysString(1));
  const [done, setDone] = useState(false);
  const [saving, setSaving] = useState(false);
  const rows = cart.map(line => ({ ...line, item: items.find(item => item.id === line.itemId) })).filter(line => line.item);
  const submit = async event => {
    event.preventDefault();
    if (!purpose.trim() || !rows.length || saving) return;
    setSaving(true);
    const created = await onSubmit({ loanDate, dueDate, purpose, items: rows.map(row => ({ itemId: row.item.id, quantity: row.quantity })) });
    setSaving(false);
    if (created) { setCart([]); setDone(true); }
  };
  if (done) return <div className="member-content page-pad narrow"><div className="success-card"><div className="success-icon">✓</div><span className="eyebrow">PENGAJUAN TERKIRIM</span><h1>Pengajuan berhasil dibuat.</h1><p>Pengajuanmu sekarang berstatus <strong>PENDING</strong>. Admin akan memeriksa dan memberikan keputusan.</p><div><Link className="btn primary" to="/member/loans">Lihat Peminjaman</Link><Link className="btn ghost" to="/member/items">Kembali ke Inventaris</Link></div></div></div>;
  return <div className="member-content page-pad narrow"><Link className="back-link" to="/member/cart">← Kembali ke keranjang</Link><div className="checkout-grid"><form className="form-card" onSubmit={submit}><span className="eyebrow">FORMULIR</span><h1>Ajukan Peminjaman</h1><label>Tanggal peminjaman<input type="date" min={todayString()} value={loanDate} onChange={event => setLoanDate(event.target.value)} /></label><label>Tanggal pengembalian<input type="date" min={loanDate} value={dueDate} onChange={event => setDueDate(event.target.value)} /></label><label>Keperluan<textarea rows="4" required value={purpose} onChange={event => setPurpose(event.target.value)} placeholder="Contoh: Dokumentasi kegiatan himpunan" /></label><button className="btn primary wide" disabled={saving}>{saving ? 'Mengirim…' : 'Kirim Pengajuan'}</button></form><div className="checkout-summary"><span className="eyebrow">RINGKASAN</span><h3>{rows.length} jenis barang</h3>{rows.map(row => <p key={row.item.id}>{row.item.name} × {row.quantity}</p>)}</div></div></div>;
}
function MemberLoans({ loans, items }) {
  return <div className="member-content page-pad narrow"><div className="page-heading"><span className="eyebrow">RIWAYAT</span><h1>Peminjaman Saya</h1><p>Pantau status pengajuan dan riwayat peminjaman inventaris.</p></div>{!loans.length ? <EmptyState title="Belum ada peminjaman" text="Pengajuan yang kamu buat akan muncul di sini." /> : <div className="loan-cards">{loans.map(loan => <LoanCard key={loan.id} loan={loan} items={items} />)}</div>}</div>;
}
function LoanCard({ loan, items }) {
  const detailItems = loan.details?.length
    ? loan.details.map(detail => `${detail.item?.name || items.find(item => item.id === detail.itemId)?.name || 'Barang'} × ${detail.quantity}`).join(' • ')
    : 'Detail barang akan dimuat saat dibuka';
  return <Link className="loan-card" to={`/member/loans/${loan.id}`}><div><div className="loan-top"><strong>{loan.code}</strong><Status status={loan.status} /></div><p>{detailItems}</p><small>{formatDate(loan.loanDate)} — {formatDate(loan.dueDate)}</small></div><span>→</span></Link>;
}
function LoanDetail({ loans, items }) {
  const { id } = useParams();
  const loan = loans.find(entry => entry.id === Number(id));
  if (!loan) return <NotFound />;
  const detailItems = loan.details?.length
    ? loan.details.map(detail => {
        const item = detail.item || items.find(entry => entry.id === detail.itemId);
        return <div className="detail-item" key={detail.itemId}><span>{item?.emoji}</span><div><strong>{item?.name}</strong><small>{item?.code}</small></div><b>× {detail.quantity}</b></div>;
      })
    : <p className="muted">Detail barang tidak tersedia dari daftar. Silakan refresh halaman.</p>;
  return <div className="member-content page-pad narrow"><Link className="back-link" to="/member/loans">← Kembali</Link><div className="loan-detail-card"><div className="loan-top"><div><span className="eyebrow">{loan.code}</span><h1>Detail Peminjaman</h1></div><Status status={loan.status} /></div><div className="detail-data"><div><small>Peminjam</small><strong>{loan.member?.name || 'Anda'}</strong></div><div><small>Tanggal pinjam</small><strong>{formatDate(loan.loanDate)}</strong></div><div><small>Batas kembali</small><strong>{formatDate(loan.dueDate)}</strong></div><div><small>Keperluan</small><strong>{loan.purpose}</strong></div></div><h3>Barang</h3>{detailItems}</div></div>;
}
function AdminDashboard({ loans, items, members }) {
  const pending = loans.filter(loan => loan.status === 'PENDING').length;
  const approved = loans.filter(loan => loan.status === 'APPROVED');
  const borrowed = approved.reduce((sum, loan) => sum + (loan.details?.reduce((count, detail) => count + detail.quantity, 0) ?? 0), 0);
  const available = items.reduce((sum, item) => sum + item.quantity, 0);
  const total = available + borrowed;
  return <div className="admin-page"><div className="admin-heading"><div><span className="eyebrow">OVERVIEW</span><h1>Dashboard</h1><p>Ringkasan aktivitas inventaris dan peminjaman.</p></div><Link className="btn primary" to="/admin/loans">Lihat Pengajuan</Link></div><div className="stats-grid"><Stat icon="▣" label="Total Unit" value={total}/><Stat icon="✓" label="Tersedia" value={available}/><Stat icon="↗" label="Dipinjam" value={borrowed}/><Stat icon="!" label="Menunggu" value={pending} accent/></div><div className="admin-panels"><section className="panel"><div className="panel-head"><h3>Pengajuan terbaru</h3><Link to="/admin/loans">Lihat semua →</Link></div><LoanTable loans={loans.slice(0,5)} items={items} members={members} compact/></section><section className="panel quick-panel"><h3>Aksi cepat</h3><Link to="/admin/items">＋ Tambah inventaris</Link><Link to="/admin/categories">＋ Tambah kategori</Link><Link to="/admin/members">＋ Tambah anggota</Link><Link to="/admin/returns">↙ Catat pengembalian</Link></section></div></div>;
}
function Stat({icon,label,value,accent}) { return <div className={'stat-card '+(accent?'accent':'')}><span>{icon}</span><div><small>{label}</small><strong>{value}</strong></div></div>; }

function AdminItems({ items, categories, loans, onSave, onDelete }) {
  const [modal, setModal] = useState(null);
  const [query, setQuery] = useState('');
  const [deleteWarning, setDeleteWarning] = useState(null);
  
  // Check if item has any loan history
  const itemHasLoans = (itemId) => {
    return loans.some(loan => 
      loan.details?.some(detail => detail.item_id === itemId)
    );
  };

  const filtered = items.filter(item => (item.name + item.code).toLowerCase().includes(query.toLowerCase()));
  
  const handleDeleteClick = async (item) => {
    if (itemHasLoans(item.id)) {
      setDeleteWarning(item);
      return;
    }
    if (confirm('Hapus barang ini?') && await onDelete(item.id)) {
      setModal(null);
    }
  };

  const confirmDeleteWithWarning = () => {
    // Just close the warning modal - user should go to Loans tab to handle loans first
    setDeleteWarning(null);
  };

  const save = async data => { if (await onSave({ ...data, emoji: data.emoji || '📦' })) setModal(null); };
  
  return <div className="admin-page">
    <AdminTitle title="Inventaris" subtitle="Kelola seluruh barang yang tersedia di himpunan." action={<button className="btn primary" onClick={() => setModal({})}>＋ Tambah Barang</button>} />
    <div className="toolbar"><div className="search-box">⌕<input value={query} onChange={event => setQuery(event.target.value)} placeholder="Cari barang..." /></div><span>{filtered.length} barang</span></div>
    <div className="table-card">
      <table>
        <thead><tr><th>Barang</th><th>Kategori</th><th>Stok tersedia</th><th>Kondisi</th><th>Lokasi</th><th>Aksi</th></tr></thead>
        <tbody>
          {filtered.map(item => {
            const hasLoans = itemHasLoans(item.id);
            return <tr key={item.id}>
              <td><div className="table-product"><span>{item.emoji}</span><div><strong>{item.name}</strong><small>{item.code}</small></div></div></td>
              <td>{categories.find(category => category.id === item.categoryId)?.name}</td>
              <td><strong>{item.quantity}</strong> unit</td>
              <td><span className="condition">{item.condition}</span></td>
              <td>{item.location}</td>
              <td>
                <div className="action-row">
                  <button onClick={() => setModal(item)}>Edit</button>
                  <button 
                    className={`danger ${hasLoans ? 'disabled' : ''}`}
                    disabled={hasLoans}
                    onClick={() => handleDeleteClick(item)}
                    title={hasLoans ? 'Memiliki riwayat peminjaman, tidak bisa dihapus' : 'Hapus barang'}
                  >
                    Hapus
                  </button>
                </div>
              </td>
            </tr>;
          })}
        </tbody>
      </table>
    </div>
    {modal !== null && <ItemModal value={modal} categories={categories} onClose={() => setModal(null)} onSave={save}/>}
    {deleteWarning && (
      <div className="modal-backdrop" onClick={() => setDeleteWarning(null)}>
        <div className="modal warning-modal" onClick={e => e.stopPropagation()}>
          <div className="modal-head">
            <h2>⚠ Barang Memiliki Riwayat Peminjaman</h2>
            <button onClick={() => setDeleteWarning(null)}>×</button>
          </div>
          <div style={{padding: '10px 0'}}>
            <p><strong>{deleteWarning.name}</strong> ({deleteWarning.code}) tercatat dalam riwayat peminjaman.</p>
            <p className="muted" style={{marginTop: '8px'}}>Menghapus barang ini akan gagal dengan error <strong>409 Conflict</strong>.</p>
            <div style={{marginTop: '16px', padding: '12px', background: '#fff8f0', borderRadius: '8px', border: '1px solid #f0e4d8'}}>
              <p style={{margin: 0, fontSize: '13px', fontWeight: 600}}>💡 Solusi:</p>
              <ol style={{margin: '8px 0 0 20px', fontSize: '12px', color: 'var(--muted)', lineHeight: 1.8}}>
                <li>Buka menu <strong>Peminjaman</strong> (sidebar kiri)</li>
                <li>Cari peminjaman yang melibatkan barang ini</li>
                <li>Klik <strong>Detail →</strong> lalu <strong>Tolak</strong> (jika PENDING) atau <strong>Catat Pengembalian</strong> (jika APPROVED)</li>
                <li>Kembali ke sini, tombol Hapus akan aktif</li>
              </ol>
            </div>
          </div>
          <div className="modal-actions">
            <button className="btn primary" onClick={() => { setDeleteWarning(null); window.location.hash = '#/admin/loans'; }}>Buka Menu Peminjaman</button>
            <button className="btn ghost" onClick={() => setDeleteWarning(null)}>Tutup</button>
          </div>
        </div>
      </div>
    )}
  </div>;
}
function ItemModal({value,categories,onClose,onSave}) { const [f,setF]=useState({code:'',name:'',categoryId:categories[0]?.id||1,quantity:1,condition:'Baik',location:'Ruang Inventaris',description:'',...value}); const update=(k,v)=>setF({...f,[k]:v}); return <Modal title={value.id?'Edit Barang':'Tambah Barang'} onClose={onClose}><div className="form-grid"><label>Kode<input value={f.code} onChange={e=>update('code',e.target.value)} /></label><label>Nama barang<input value={f.name} onChange={e=>update('name',e.target.value)} /></label><label>Kategori<select value={f.categoryId} onChange={e=>update('categoryId',Number(e.target.value))}>{categories.map(c=><option key={c.id} value={c.id}>{c.name}</option>)}</select></label><label>Jumlah<input type="number" min="0" value={f.quantity} onChange={e=>update('quantity',Number(e.target.value))}/></label><label>Kondisi<select value={f.condition} onChange={e=>update('condition',e.target.value)}><option>Baik</option><option>Rusak Ringan</option><option>Rusak Berat</option></select></label><label>Lokasi<input value={f.location} onChange={e=>update('location',e.target.value)} /></label><label className="full">Deskripsi<textarea rows="3" value={f.description} onChange={e=>update('description',e.target.value)} /></label></div><div className="modal-actions"><button className="btn ghost" onClick={onClose}>Batal</button><button className="btn primary" onClick={()=>onSave(f)}>Simpan</button></div></Modal>; }

function AdminCategories({ categories, items, onSave, onDelete }) {
  const [modal, setModal] = useState(null);
  const remove = async id => { if (items.some(item => item.categoryId === id)) return alert('Kategori masih digunakan oleh inventaris.'); if (confirm('Hapus kategori ini?')) await onDelete(id); };
  const save = async data => { if (await onSave(data)) setModal(null); };
  return <div className="admin-page"><AdminTitle title="Kategori" subtitle="Kelola pengelompokan inventaris." action={<button className="btn primary" onClick={() => setModal({})}>＋ Tambah Kategori</button>} /><div className="category-admin-grid">{categories.map(category => <div className="category-admin-card" key={category.id}><div className="category-icon">◫</div><div><h3>{category.name}</h3><p>{category.description}</p><small>{items.filter(item => item.categoryId === category.id).length} jenis barang</small></div><div className="action-row"><button onClick={() => setModal(category)}>Edit</button><button className="danger" onClick={() => remove(category.id)}>Hapus</button></div></div>)}</div>{modal !== null && <CategoryModal value={modal} onClose={() => setModal(null)} onSave={save}/>}</div>;
}
function CategoryModal({value,onClose,onSave}) { const [f,setF]=useState({name:'',description:'',...value}); return <Modal title={value.id?'Edit Kategori':'Tambah Kategori'} onClose={onClose}><div className="form-stack"><label>Nama kategori<input value={f.name} onChange={e=>setF({...f,name:e.target.value})}/></label><label>Deskripsi<textarea rows="4" value={f.description} onChange={e=>setF({...f,description:e.target.value})}/></label></div><div className="modal-actions"><button className="btn ghost" onClick={onClose}>Batal</button><button className="btn primary" onClick={()=>onSave(f)}>Simpan</button></div></Modal>; }

function AdminMembers({ members, onSave, onDelete }) {
  const [modal, setModal] = useState(null);
  const save = async data => { if (await onSave(data)) setModal(null); };
  const remove = async id => { if (confirm('Hapus anggota ini?')) await onDelete(id); };
  return <div className="admin-page"><AdminTitle title="Anggota" subtitle="Kelola akun anggota yang telah lolos seleksi." action={<button className="btn primary" onClick={() => setModal({})}>＋ Tambah Anggota</button>} /><div className="table-card"><table><thead><tr><th>Anggota</th><th>NIM</th><th>Email</th><th>Status</th><th>Aksi</th></tr></thead><tbody>{members.map(member => <tr key={member.id}><td><div className="table-product"><span className="avatar small">{member.name[0]}</span><div><strong>{member.name}</strong><small>Akun terdaftar</small></div></div></td><td>{member.nim}</td><td>{member.email}</td><td><span className="badge success">{member.status}</span></td><td><div className="action-row"><button onClick={() => setModal(member)}>Edit</button><button className="danger" onClick={() => remove(member.id)}>Hapus</button></div></td></tr>)}</tbody></table></div>{modal !== null && <MemberModal value={modal} onClose={() => setModal(null)} onSave={save}/>}</div>;
}
function MemberModal({ value, onClose, onSave }) {
  const [form, setForm] = useState({ name: '', nim: '', email: '', password: '', ...value });
  const update = (key, val) => setForm(current => ({ ...current, [key]: val }));
  return <Modal title={value.id ? 'Edit Anggota' : 'Tambah Anggota'} onClose={onClose}><div className="form-stack"><label>Nama lengkap<input value={form.name} onChange={event => update('name', event.target.value)}/></label><label>NIM<input value={form.nim} onChange={event => update('nim', event.target.value)}/></label><label>Email<input type="email" value={form.email} onChange={event => update('email', event.target.value)}/></label>{!value.id && <label>Password sementara<input type="password" minLength="8" value={form.password} onChange={event => update('password', event.target.value)} placeholder="Minimal 8 karakter"/></label>}</div><div className="modal-actions"><button className="btn ghost" onClick={onClose}>Batal</button><button className="btn primary" onClick={() => onSave(form)}>Simpan</button></div></Modal>;
}
function AdminLoans({ loans, items, members, onProcess }) {
  const [selected, setSelected] = useState(null);
  const process = async (loan, status) => { if (await onProcess(loan, status)) setSelected(null); };
  return <div className="admin-page"><AdminTitle title="Peminjaman" subtitle="Periksa, setujui, atau tolak pengajuan anggota."/><div className="filter-tabs"><span>Semua <b>{loans.length}</b></span><span>Pending <b>{loans.filter(loan => loan.status === 'PENDING').length}</b></span><span>Approved <b>{loans.filter(loan => loan.status === 'APPROVED').length}</b></span><span>Returned <b>{loans.filter(loan => loan.status === 'RETURNED').length}</b></span></div><div className="table-card"><LoanTable loans={loans} items={items} members={members} onSelect={setSelected}/></div>{selected && <LoanReview loan={selected} items={items} members={members} onClose={() => setSelected(null)} onProcess={process}/>}</div>;
}
function LoanTable({ loans, items, members, onSelect }) {
  return <table><thead><tr><th>Pengajuan</th><th>Peminjam</th><th>Barang (Stok)</th><th>Tanggal</th><th>Status</th>{onSelect && <th>Aksi</th>}</tr></thead><tbody>{loans.map(loan => <tr key={loan.id}><td><strong>{loan.code}</strong></td><td>{loan.member?.name || members.find(member => member.id === loan.memberId)?.name || 'Anggota'}</td><td>{loan.details?.map(detail => { const item = detail.item || items.find(i => i.id === detail.itemId); const stock = item?.quantity ?? 0; const name = item?.name || 'Barang'; return <span key={detail.itemId} className="loan-item-badge">{name} <span className={stock >= detail.quantity ? 'stock-ok' : 'stock-low'}>(stok: {stock}/{detail.quantity})</span></span>; }).filter(Boolean) || '—'}</td><td>{formatDate(loan.loanDate)}</td><td><Status status={loan.status}/></td>{onSelect && <td><button className="table-action" onClick={() => onSelect(loan)}>Detail →</button></td>}</tr>)}</tbody></table>;
}
function LoanReview({ loan, items, members, onClose, onProcess }) {
  const [saving, setSaving] = useState(false);
  const [fullLoan, setFullLoan] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    async function fetchDetail() {
      try {
        const response = await api(`/loans/${loan.id}`);
        if (active) {
          setFullLoan(response);
        }
      } catch (err) {
        console.error('Gagal memuat detail pinjaman:', err);
      } finally {
        if (active) setLoading(false);
      }
    }
    fetchDetail();
    return () => { active = false; };
  }, [loan.id]);

  const process = async status => { 
    setSaving(true); 
    await onProcess(fullLoan || loan, status); 
    setSaving(false); 
  };

  const displayLoan = fullLoan || loan;
  
  // Check if any item has insufficient stock
  const hasInsufficientStock = displayLoan.details?.some(detail => {
    const item = detail.item || items.find(entry => entry.id === detail.itemId);
    return (item?.quantity ?? 0) < detail.quantity;
  }) ?? false;

  const detailItems = displayLoan.details?.length
    ? displayLoan.details.map(detail => {
        const item = detail.item || items.find(entry => entry.id === detail.itemId);
        const stock = item?.quantity ?? 0;
        const sufficient = stock >= detail.quantity;
        return (
          <div className="review-item" key={detail.itemId}>
            <span>{item?.emoji}</span>
            <div>
              <strong>{item?.name}</strong>
              <small>
                <span className={sufficient ? 'stock-ok' : 'stock-low'}>
                  Stok: {stock} unit
                </span>
                {' '}•{' '}
                Diminta: {detail.quantity}
              </small>
            </div>
            <b>× {detail.quantity}</b>
          </div>
        );
      })
    : loading ? <p className="muted">Memuat detail barang…</p> : <p className="muted">Tidak ada detail barang.</p>;

  return <Modal title={`Pengajuan ${displayLoan.code}`} onClose={onClose}>
    <div className="review-box">
      <div><small>Peminjam</small><strong>{displayLoan.member?.name || members.find(member => member.id === displayLoan.memberId)?.name}</strong><span>{displayLoan.member?.nim || members.find(member => member.id === displayLoan.memberId)?.nim}</span></div>
      <div><small>Periode</small><strong>{formatDate(displayLoan.loanDate)} — {formatDate(displayLoan.dueDate)}</strong></div>
      <div><small>Keperluan</small><strong>{displayLoan.purpose}</strong></div>
    </div>
    <h3>Barang yang diajukan</h3>
    {detailItems}
    {hasInsufficientStock && displayLoan.status === 'PENDING' && (
      <div className="alert warning" style={{marginTop: '12px', marginBottom: '12px'}}>
        ⚠ Beberapa barang stok tidak mencukupi. Approve diblokir hingga stok tersedia.
      </div>
    )}
    <div className="modal-actions">
      {displayLoan.status === 'PENDING' ? (
        <>
          <button className="btn danger-btn" disabled={saving} onClick={() => process('REJECTED')}>Tolak</button>
          <button 
            className="btn primary" 
            disabled={saving || hasInsufficientStock}
            onClick={() => process('APPROVED')}
            title={hasInsufficientStock ? 'Stok tidak mencukupi untuk approve' : ''}
          >
            {saving ? 'Memproses…' : 'Setujui Pengajuan'}
          </button>
        </>
      ) : (
        <button className="btn ghost" onClick={onClose}>Tutup</button>
      )}
    </div>
  </Modal>;
}
function AdminReturns({ loans, items, members, onReturn }) {
  const [tab, setTab] = useState('waiting'); // 'waiting' | 'history'
  const waitingLoans = loans.filter(loan => loan.status === 'APPROVED');
  const returnedLoans = loans.filter(loan => loan.status === 'RETURNED');
  const [selected, setSelected] = useState(null);
  const save = async (loan, data) => { if (await onReturn(loan, data)) setSelected(null); };

  const currentLoans = tab === 'waiting' ? waitingLoans : returnedLoans;
  const isEmpty = currentLoans.length === 0;
  const emptyTitle = tab === 'waiting' ? 'Tidak ada pengembalian menunggu' : 'Belum ada riwayat pengembalian';
  const emptyText = tab === 'waiting' 
    ? 'Transaksi yang berstatus APPROVED akan muncul di sini.'
    : 'Barang yang dikembalikan akan tercatat di sini.';

  const waitingCount = waitingLoans.length;
  const returnedCount = returnedLoans.length;
  const waitingLabel = 'Menunggu Pengembalian (' + waitingCount + ')';
  const historyLabel = 'Riwayat Pengembalian (' + returnedCount + ')';

  return <div className="admin-page">
    <AdminTitle title="Pengembalian" subtitle={tab === 'waiting' ? 'Catat barang yang dikembalikan oleh anggota.' : 'Riwayat barang yang sudah dikembalikan.'} />
    <div className="filter-tabs" style={{marginBottom: '20px'}}>
      <button 
        className={tab === 'waiting' ? 'nav-active' : ''} 
        onClick={() => setTab('waiting')}
        style={{background: tab === 'waiting' ? '#8a5a32' : '#fff', color: tab === 'waiting' ? '#fff' : '#211d1a', borderColor: tab === 'waiting' ? '#8a5a32' : '#e7e0d9'}}
      >
        {waitingLabel}
      </button>
      <button 
        className={tab === 'history' ? 'nav-active' : ''} 
        onClick={() => setTab('history')}
        style={{background: tab === 'history' ? '#8a5a32' : '#fff', color: tab === 'history' ? '#fff' : '#211d1a', borderColor: tab === 'history' ? '#8a5a32' : '#e7e0d9'}}
      >
        {historyLabel}
      </button>
    </div>
    {isEmpty ? (
      <EmptyState title={emptyTitle} text={emptyText} />
    ) : (
      <div className="return-grid">
        {currentLoans.map(loan => (
          <div className="return-card" key={loan.id}>
            <div className="loan-top">
              <strong>{loan.code}</strong>
              <Status status={loan.status} />
            </div>
            <h3>{loan.member?.name || members.find(member => member.id === loan.memberId)?.name}</h3>
            <p>{loan.details?.map(detail => `${detail.item?.name || items.find(item => item.id === detail.itemId)?.name || 'Barang'} × ${detail.quantity}`).join(' • ') || 'Detail barang tidak tersedia'}</p>
            <small>
              {tab === 'waiting' 
                ? `Batas kembali ${formatDate(loan.dueDate)}`
                : `Dikembalikan ${loan.returned_at ? formatDate(loan.returned_at) : '-'} ${loan.return_condition ? `· Kondisi: ${loan.return_condition}` : ''}`}
            </small>
            {tab === 'waiting' && (
              <button className="btn primary wide" onClick={() => setSelected(loan)}>Catat Pengembalian</button>
            )}
            {tab === 'history' && loan.return_notes && (
              <small className="muted" style={{display: 'block', marginTop: '8px'}}>Catatan: {loan.return_notes}</small>
            )}
          </div>
        ))}
      </div>
    )}
    {selected && <ReturnModal loan={selected} onClose={() => setSelected(null)} onSave={save} />}
  </div>;
}
function ReturnModal({ loan, onClose, onSave }) {
  const [condition, setCondition] = useState('Baik');
  const [notes, setNotes] = useState('');
  const [returnedAt, setReturnedAt] = useState(todayString());
  const [saving, setSaving] = useState(false);
  const [fullLoan, setFullLoan] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    async function fetchDetail() {
      try {
        const response = await api(`/loans/${loan.id}`);
        if (active) setFullLoan(response);
      } catch (err) {
        console.error('Gagal memuat detail pinjaman:', err);
      } finally {
        if (active) setLoading(false);
      }
    }
    fetchDetail();
    return () => { active = false; };
  }, [loan.id]);

  const displayLoan = fullLoan || loan;
  const save = async () => { setSaving(true); await onSave(displayLoan, { returnedAt, condition, notes }); setSaving(false); };

  const detailItems = displayLoan.details?.length
    ? displayLoan.details.map(detail => <div className="return-item" key={detail.itemId}><span>{detail.item?.emoji}</span><div><strong>{detail.item?.name}</strong><small>{detail.item?.code}</small></div><b>× {detail.quantity}</b></div>)
    : loading ? <p className="muted">Memuat detail barang…</p> : <p className="muted">Tidak ada detail barang.</p>;

  return <Modal title={`Pengembalian ${displayLoan.code}`} onClose={onClose}><h3>Barang yang dikembalikan</h3>{detailItems}<div className="form-stack"><label>Tanggal pengembalian<input type="date" max={todayString()} value={returnedAt} onChange={event => setReturnedAt(event.target.value)}/></label><label>Kondisi setelah kembali<select value={condition} onChange={event => setCondition(event.target.value)}><option>Baik</option><option>Rusak Ringan</option><option>Rusak Berat</option></select></label><label>Catatan<textarea value={notes} onChange={event => setNotes(event.target.value)} rows="3" placeholder="Catatan tambahan (opsional)"/></label></div><div className="modal-actions"><button className="btn ghost" onClick={onClose}>Batal</button><button className="btn primary" disabled={saving} onClick={save}>{saving ? 'Menyimpan…' : 'Simpan Pengembalian'}</button></div></Modal>;
}
function AdminTitle({title,subtitle,action}) { return <div className="admin-heading"><div><span className="eyebrow">MANAJEMEN</span><h1>{title}</h1><p>{subtitle}</p></div>{action}</div>; }
function Modal({title,onClose,children}) { return <div className="modal-backdrop" onMouseDown={e=>e.target===e.currentTarget&&onClose()}><div className="modal"><div className="modal-head"><h2>{title}</h2><button onClick={onClose}>×</button></div>{children}</div></div>; }
function EmptyState({title,text,action}) { return <div className="empty-state"><div>📦</div><h2>{title}</h2><p>{text}</p>{action}</div>; }
function Status({status}) { return <span className={'status '+status.toLowerCase()}>{status}</span>; }
function NotFound(){return <div className="empty-state"><div>404</div><h2>Halaman tidak ditemukan</h2><Link className="btn primary" to="/">Kembali</Link></div>}
function todayString(){const d=new Date();return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;}
function addDaysString(days){const d=new Date();d.setDate(d.getDate()+days);return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;}
function formatDate(v){return new Date(v+'T00:00:00').toLocaleDateString('id-ID',{day:'2-digit',month:'short',year:'numeric'});}

export default App;
