export const initialCategories = [
  { id: 1, name: 'Multimedia', description: 'Peralatan dokumentasi dan produksi konten.' },
  { id: 2, name: 'Elektronik', description: 'Peralatan elektronik untuk kegiatan.' },
  { id: 3, name: 'Perlengkapan', description: 'Perlengkapan pendukung kegiatan himpunan.' },
];

export const initialItems = [
  { id: 1, code: 'INV001', name: 'Kamera', categoryId: 1, quantity: 2, condition: 'Baik', location: 'Ruang Multimedia', description: 'Kamera untuk dokumentasi kegiatan himpunan.', emoji: '📷' },
  { id: 2, code: 'INV002', name: 'Tripod', categoryId: 1, quantity: 4, condition: 'Baik', location: 'Ruang Multimedia', description: 'Tripod kamera untuk dokumentasi dan produksi konten.', emoji: '🎥' },
  { id: 3, code: 'INV003', name: 'Proyektor', categoryId: 2, quantity: 2, condition: 'Baik', location: 'Ruang Inventaris', description: 'Proyektor untuk presentasi dan kegiatan internal.', emoji: '📽️' },
  { id: 4, code: 'INV004', name: 'Speaker', categoryId: 2, quantity: 2, condition: 'Baik', location: 'Ruang Inventaris', description: 'Speaker portable untuk kegiatan himpunan.', emoji: '🔊' },
  { id: 5, code: 'INV005', name: 'Microphone', categoryId: 2, quantity: 4, condition: 'Baik', location: 'Ruang Inventaris', description: 'Microphone untuk acara, rapat, dan dokumentasi.', emoji: '🎙️' },
  { id: 6, code: 'INV006', name: 'Kabel HDMI', categoryId: 2, quantity: 5, condition: 'Baik', location: 'Ruang Inventaris', description: 'Kabel HDMI untuk koneksi perangkat presentasi.', emoji: '🔌' },
  { id: 7, code: 'INV007', name: 'Laptop', categoryId: 2, quantity: 3, condition: 'Baik', location: 'Ruang Inventaris', description: 'Laptop operasional untuk kebutuhan kegiatan.', emoji: '💻' },
  { id: 8, code: 'INV008', name: 'Meja Lipat', categoryId: 3, quantity: 8, condition: 'Baik', location: 'Gudang Himpunan', description: 'Meja lipat untuk kegiatan dan acara.', emoji: '🪑' },
];

export const initialMembers = [
  { id: 1, name: 'Teguh Anjay', nim: '2405551038', email: 'teguh@example.com', status: 'Aktif' },
  { id: 2, name: 'Ida Bagus Made', nim: '2405551039', email: 'made@example.com', status: 'Aktif' },
  { id: 3, name: 'Komang Sancaya', nim: '2405551040', email: 'komang@example.com', status: 'Aktif' },
];

export const initialLoans = [
  {
    id: 1, code: 'PJ-001', memberId: 1, loanDate: '2026-09-28', dueDate: '2026-09-30', purpose: 'Dokumentasi kegiatan', status: 'PENDING',
    details: [{ itemId: 1, quantity: 1 }, { itemId: 2, quantity: 2 }],
  },
  {
    id: 2, code: 'PJ-002', memberId: 2, loanDate: '2026-09-27', dueDate: '2026-09-29', purpose: 'Rapat divisi', status: 'APPROVED',
    details: [{ itemId: 3, quantity: 1 }],
  },
  {
    id: 3, code: 'PJ-003', memberId: 3, loanDate: '2026-09-24', dueDate: '2026-09-26', purpose: 'Produksi konten', status: 'RETURNED',
    details: [{ itemId: 5, quantity: 1 }],
  },
];

export const demoAccounts = [
  { nim: '2405551038', password: 'member123', role: 'member', name: 'Teguh Anjay' },
  { nim: 'admin', password: 'admin123', role: 'admin', name: 'Admin HMTI' },
];
