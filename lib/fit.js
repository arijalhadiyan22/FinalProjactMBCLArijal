// Aturan potongan berbasis proporsi tubuh. Dipakai oleh mesin offline dan disuntikkan ke prompt Claude.

export function bodyAnalysis({ beratKg, tinggiCm, perutCm }) {
  const m = tinggiCm / 100;
  const bmi = beratKg && m ? +(beratKg / (m * m)).toFixed(1) : null;
  const whtr = perutCm && tinggiCm ? +(perutCm / tinggiCm).toFixed(2) : null;
  const perutInci = perutCm ? Math.round(perutCm / 2.54) : null;
  const rules = [
    'Potongan regular atau relaxed; hindari slim/skinny karena menekan perut dan menonjolkan lipatan.',
    'Dominasi warna gelap dan solid di area tengah tubuh; warna terang atau motif besar taruh di area bahu/wajah.',
    'Garis vertikal (kancing terbuka, outer terbuka, strip halus) memanjangkan siluet; hindari strip horizontal lebar.',
    'Atasan jatuh di pangkal paha dan tidak terlalu ketat atau terlalu kebesaran; kemeja boleh dikeluarkan jika panjangnya pas.',
    'Celana mid-rise lurus (straight) dengan pinggang elastis/adjustable; hindari low-rise dan tapered ekstrem.',
    'Tinggi 168 cm: usahakan satu warna senada dari celana ke sepatu, hindari celana terlalu panjang menumpuk di mata kaki.',
    'Kerah V/terbuka atau kerah polo tegak lebih menyeimbangkan dibanding kerah bulat tinggi.',
    'Bahan jatuh dan agak tebal (katun tebal, linen, piqué) lebih rapi daripada bahan tipis menempel.',
  ];
  if (whtr && whtr > 0.6) rules.push('Rasio perut/tinggi tinggi: prioritaskan kenyamanan, ukuran ikuti lingkar perut, bukan ukuran bahu.');
  return { bmi, whtr, perutInci, rules };
}
