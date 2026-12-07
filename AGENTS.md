# CubeCut render talimatı

Kanonik kurallar: `C:\Users\eleme\OneDrive\Masaüstü\KESIM-SAYACI\TALIMATLAR.md`.
Her üretimde bu dosyadaki güncel kurallar uygulanır.

## Kesim ve parça eşleşmesi

- Bıçak hangi kesim düzlemindeyse yalnız o düzlemin hücreleri küpleşir.
  Hızlı gruplarda bıçak ilk düzlemden son düzleme temas halinde ilerler;
  küp çıkışı ve gövde maskesi bıçağın geçiş zamanına bağlanır.
- Parçalar kendi kaynak hücrelerinden aşağı düşer. Yatay hareket kendi
  hücre genişliğinin en fazla %10'u ve 0,012 sahne birimidir; başka kesim
  alanına veya nesnenin karşı tarafına taşınmaz.
- Planın tüm x kesimleri `validate_cut_sweeps` kontrolünden geçer. İlk,
  orta ve son turdan render kareleri incelenir. Hata varsa master yayın
  paketine konmaz; düzeltilip yeniden render edilir.
- 7 Aralık 2026 21:00 ve sonrası yayın paketleri
  `cut_alignment_version: 2` kalite kaydı olmadan yüklenmez.
