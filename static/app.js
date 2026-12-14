// Ağaç Karnesi arayüzü. Çerçeve yok; düz JavaScript.
const $ = (id) => document.getElementById(id);
const durum = { agac: null, kabuk: null, enlem: null, boylam: null, karne: null, yer: [], model: null };

const YONLER = [["K", 0], ["KD", 45], ["D", 90], ["GD", 135], ["G", 180], ["GB", 225], ["B", 270], ["KB", 315]];
const GUVEN_ADI = { dusuk: "düşük", orta: "orta", yuksek: "yüksek" };
const EGILME_ADI = { sol: "sola", sag: "sağa", kameraya_dogru: "kameraya doğru", kameradan_uzaga: "kameradan uzağa", yok: "eğilme yok", belirsiz: "belirsiz" };
const GRUP_ADI = { igne_yaprakli: "iğne yapraklı", genis_yaprakli: "geniş yapraklı", belirsiz: "belirsiz" };
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

// --- Sağlayıcı rozeti ---
fetch("/api/saglik").then((r) => r.json()).then((d) => {
  const el = $("saglayici");
  if (d.durum !== "hazir") { el.textContent = "Sağlayıcı hatası: " + d.mesaj; el.classList.add("uyari"); return; }
  const s = d.saglayici;
  el.textContent = s.ad === "mock" ? "Deneme modu (mock): sonuçlar gerçek değil" : `Model: ${s.model}`;
  if (s.ad === "mock") el.classList.add("uyari");
}).catch(() => { $("saglayici").textContent = "Sunucuya ulaşılamadı"; $("saglayici").classList.add("uyari"); });

const azHareket = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const kaydir = (el) => el.scrollIntoView({ behavior: azHareket() ? "auto" : "smooth", block: "start" });
const adimTamam = (girdiId, tamam) => { const a = $(girdiId).closest(".adim"); if (a) a.classList.toggle("tamam", !!tamam); };
const bekleme = (metin) => `<p class="bekleme" role="status">${esc(metin)}</p>`;
const hataKutu = (metin) => `<p class="uyari-kutu" role="alert">${esc(metin)}</p>`;
const IKON = {
  pusula: '<svg class="ikon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M15 9l-2 4-4 2 2-4z"/></svg>',
  harita: '<svg class="ikon" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 4L3 6v14l6-2 6 2 6-2V4l-6 2z"/><path d="M9 4v14M15 6v14"/></svg>',
  saat: '<svg class="ikon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
  kalkan: '<svg class="ikon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l8 3v6c0 4.5-3.4 8.3-8 9-4.6-.7-8-4.5-8-9V6z"/></svg>',
};

// --- Fotoğraf: küçült ve yeniden kodla (EXIF ve GPS etiketleri böylece silinir) ---
async function kucult(dosya, enUzun = 1568) {
  const bmp = await createImageBitmap(dosya);
  const oran = Math.min(1, enUzun / Math.max(bmp.width, bmp.height));
  const c = document.createElement("canvas");
  c.width = Math.round(bmp.width * oran); c.height = Math.round(bmp.height * oran);
  c.getContext("2d").drawImage(bmp, 0, 0, c.width, c.height);
  return new Promise((ok) => c.toBlob(ok, "image/jpeg", 0.85));
}
function fotoBagla(girdiId, onizlemeId, anahtar) {
  $(girdiId).addEventListener("change", async (e) => {
    const f = e.target.files[0];
    const alan = $(girdiId).closest(".yukleme"), baslik = alan.querySelector("b");
    if (!baslik.dataset.ilk) baslik.dataset.ilk = baslik.textContent;
    if (!f) { durum[anahtar] = null; $(onizlemeId).removeAttribute("src"); alan.classList.remove("dolu"); baslik.textContent = baslik.dataset.ilk; adimTamam(girdiId, false); return; }
    try { durum[anahtar] = await kucult(f); }
    catch { durum[anahtar] = null; $("hata").textContent = "Bu fotoğraf açılamadı. Başka bir fotoğraf dene."; return; }
    $(onizlemeId).src = URL.createObjectURL(durum[anahtar]);
    alan.classList.add("dolu"); baslik.textContent = "Fotoğrafı değiştir"; adimTamam(girdiId, true);
    if (anahtar === "agac") $("hata").textContent = "";
  });
}
fotoBagla("agac_foto", "agac_onizleme", "agac");
fotoBagla("kabuk_foto", "kabuk_onizleme", "kabuk");

// --- Pusula ---
const YON_TAM = { K: "Kuzey", KD: "Kuzeydoğu", D: "Doğu", GD: "Güneydoğu", G: "Güney", GB: "Güneybatı", B: "Batı", KB: "Kuzeybatı" };
function yonIsaretle() {
  const v = $("kamera_yonu").value;
  document.querySelectorAll("#yon_butonlari button").forEach((b) => b.setAttribute("aria-pressed", String(v !== "" && +b.dataset.derece === +v)));
  adimTamam("kamera_yonu", v !== "");
}
YONLER.forEach(([ad, d]) => {
  const b = document.createElement("button");
  b.type = "button"; b.textContent = ad; b.dataset.derece = d;
  b.setAttribute("aria-label", `${YON_TAM[ad]}, ${d} derece`); b.setAttribute("aria-pressed", "false");
  b.onclick = () => { $("kamera_yonu").value = d; $("pusula_durum").textContent = `${YON_TAM[ad]} (${d}°) seçildi.`; yonIsaretle(); };
  $("yon_butonlari").appendChild(b);
});
$("kamera_yonu").addEventListener("input", yonIsaretle);

$("pusula_btn").onclick = async () => {
  const bilgi = $("pusula_durum");
  if (!window.isSecureContext) { bilgi.textContent = "Pusula yalnız HTTPS ya da localhost üzerinde çalışır; yönü elle gir."; return; }
  try {
    if (typeof DeviceOrientationEvent !== "undefined" && typeof DeviceOrientationEvent.requestPermission === "function") {
      if ((await DeviceOrientationEvent.requestPermission()) !== "granted") { bilgi.textContent = "Pusula izni verilmedi; yönü elle gir."; return; }
    }
  } catch { bilgi.textContent = "Pusula izni alınamadı; yönü elle gir."; return; }
  const okumalar = [];
  const dinle = (e) => {
    let h = null;
    if (typeof e.webkitCompassHeading === "number") h = e.webkitCompassHeading;          // iOS
    else if (e.absolute && typeof e.alpha === "number") h = (360 - e.alpha) % 360;      // Android
    if (h !== null) okumalar.push(h);
  };
  window.addEventListener("deviceorientationabsolute", dinle);
  window.addEventListener("deviceorientation", dinle);
  bilgi.textContent = "Telefonu ağaca doğru sabit tut...";
  setTimeout(() => {
    window.removeEventListener("deviceorientationabsolute", dinle);
    window.removeEventListener("deviceorientation", dinle);
    if (!okumalar.length) { bilgi.textContent = "Bu cihazda pusula okunamadı; yönü elle gir."; return; }
    // Açıların ortalaması (dairesel)
    const x = okumalar.reduce((s, a) => s + Math.cos(a * Math.PI / 180), 0);
    const y = okumalar.reduce((s, a) => s + Math.sin(a * Math.PI / 180), 0);
    const ort = Math.round(((Math.atan2(y, x) * 180 / Math.PI) + 360) % 360);
    $("kamera_yonu").value = ort; yonIsaretle();
    bilgi.textContent = `Pusula: ${ort}°. Telefonu dikey tuttuğundan emin ol.`;
  }, 1500);
};

// --- Konum ---
$("konum_btn").onclick = () => {
  const b = $("konum_durum");
  if (!navigator.geolocation) { b.textContent = "Bu tarayıcı konum vermiyor."; return; }
  b.textContent = "Konum alınıyor...";
  navigator.geolocation.getCurrentPosition((p) => {
    durum.enlem = +p.coords.latitude.toFixed(3);   // yaklaşık 100 m; yalnız atlas için
    durum.boylam = +p.coords.longitude.toFixed(3);
    b.textContent = `Eklendi (yaklaşık ${durum.enlem.toFixed(1)}, ${durum.boylam.toFixed(1)}).`;
    adimTamam("konum_btn", true);
  }, () => { b.textContent = "Konum alınamadı. İzin verdiğinden emin ol ya da bu adımı atla."; }, { enableHighAccuracy: false, timeout: 10000 });
};

// --- Gönder ---
$("form").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("hata").textContent = "";
  if (!durum.agac) { $("hata").textContent = "Önce ağacın fotoğrafını seç."; $("agac_foto").focus(); return; }
  const fd = new FormData();
  fd.append("agac_foto", durum.agac, "agac.jpg");
  if (durum.kabuk) fd.append("kabuk_foto", durum.kabuk, "kabuk.jpg");
  if ($("kamera_yonu").value !== "") fd.append("kamera_yonu", $("kamera_yonu").value);
  if (durum.enlem !== null) { fd.append("enlem", durum.enlem); fd.append("boylam", durum.boylam); }
  $("gonder").disabled = true; $("gonder").setAttribute("aria-busy", "true"); $("gonder").textContent = "Ağaç okunuyor…";
  const s = $("sonuc"), onceki = s.innerHTML, oncekiGizli = s.hidden;
  $("bos_durum").hidden = true; s.hidden = false;
  s.innerHTML = `<div class="yukleniyor" aria-busy="true">${bekleme("Model fotoğrafa bakıyor, karne hesaplanıyor…")}<div class="iskelet buyuk-kart"></div><div class="iskelet kucuk-kart"></div></div>`;
  if (window.innerWidth < 960) kaydir(s);
  try {
    const r = await fetch("/api/karne", { method: "POST", body: fd });
    const d = await r.json();
    if (!r.ok) throw new Error(d.detail || "Bilinmeyen hata");
    goster(d);
  } catch (err) {
    s.innerHTML = onceki; s.hidden = oncekiGizli; $("bos_durum").hidden = !oncekiGizli;
    $("hata").textContent = "Karne çıkarılamadı: " + (err.message === "Failed to fetch" ? "sunucuya ulaşılamadı." : err.message);
  } finally {
    $("gonder").disabled = false; $("gonder").removeAttribute("aria-busy"); $("gonder").textContent = "Karneyi çıkar";
  }
});

// --- Sonuç ---
function pusulaSvg(derece) {
  const r = (derece - 90) * Math.PI / 180, cx = 50, cy = 50;
  const x = cx + Math.cos(r) * 38, y = cy + Math.sin(r) * 38;
  return `<svg class="pusula" width="100" height="100" viewBox="0 0 100 100" role="img" aria-label="Rüzgârın geldiği yön: ${Math.round(derece)} derece">
    <circle cx="50" cy="50" r="44" fill="#fff" stroke="#dbe2dc" stroke-width="2"/>
    <text x="50" y="14" text-anchor="middle" font-size="10" fill="#56635a">K</text>
    <text x="90" y="54" text-anchor="middle" font-size="10" fill="#56635a">D</text>
    <text x="50" y="96" text-anchor="middle" font-size="10" fill="#56635a">G</text>
    <text x="10" y="54" text-anchor="middle" font-size="10" fill="#56635a">B</text>
    <line x1="${x}" y1="${y}" x2="50" y2="50" stroke="#2f6b3a" stroke-width="4" marker-end="url(#ok)"/>
    <defs><marker id="ok" markerWidth="6" markerHeight="6" refX="3" refY="3" orient="auto"><path d="M0,0 L6,3 L0,6 z" fill="#2f6b3a"/></marker></defs>
  </svg>`;
}
const kaynakListesi = (ks) => ks.map((k) => `<li>${esc(k.atif)} <a href="${esc(k.url)}" target="_blank" rel="noopener">bağlantı</a></li>`).join("");
const secenek = (degerler, adlar, secili) => degerler.map((v) => `<option value="${v}" ${v == secili ? "selected" : ""}>${esc(adlar ? adlar[v] : v)}</option>`).join("");

function gulSvg(gul, agacDerece) {
  // Geçmiş verinin rüzgâr gülü (geldiği yöne göre, hızla ağırlıklı %) ve ağacın okuduğu yön.
  const adlar = ["Kuzey", "Kuzeydoğu", "Doğu", "Güneydoğu", "Güney", "Güneybatı", "Batı", "Kuzeybatı"];
  const enCok = Math.max(...adlar.map((a) => gul[a] || 0), 1);
  const dilim = adlar.map((a, i) => {
    const r = 12 + 48 * (gul[a] || 0) / enCok, a1 = (i * 45 - 20) * Math.PI / 180, a2 = (i * 45 + 20) * Math.PI / 180;
    return `<path d="M70,70 L${70 + r * Math.sin(a1)},${70 - r * Math.cos(a1)} A${r},${r} 0 0,1 ${70 + r * Math.sin(a2)},${70 - r * Math.cos(a2)} Z" fill="#7fa8c9" fill-opacity="0.75"><title>${a}: %${gul[a] || 0}</title></path>`;
  }).join("");
  const ok = agacDerece == null ? "" : (() => { const t = agacDerece * Math.PI / 180;
    return `<line x1="70" y1="70" x2="${70 + 62 * Math.sin(t)}" y2="${70 - 62 * Math.cos(t)}" stroke="#2f6b3a" stroke-width="4" stroke-linecap="round"/>`; })();
  return `<svg viewBox="0 0 140 140" width="140" height="140" role="img" aria-label="Rüzgâr gülü">
    <circle cx="70" cy="70" r="62" fill="none" stroke="#ccc"/>${dilim}${ok}
    <text x="70" y="10" text-anchor="middle" font-size="10">K</text></svg>`;
}

const ALAN_ADI = { gp_sinifi: "Sınıf", egilme_yonu_goruntude: "Tepenin yönü", agac_grubu: "Ağaç", budanmis_ya_da_sekillendirilmis: "Budanmış" };
function farkHtml(model, son) {
  const satirlar = Object.keys(ALAN_ADI).filter((a) => model[a] !== son[a]).map((a) => {
    const ad = (v) => a === "egilme_yonu_goruntude" ? EGILME_ADI[v] : a === "agac_grubu" ? GRUP_ADI[v] : a === "budanmis_ya_da_sekillendirilmis" ? (v ? "evet" : "hayır") : v;
    return `<li>${ALAN_ADI[a]}: <s>${esc(String(ad(model[a])))}</s> → <b>${esc(String(ad(son[a])))}</b></li>`;
  });
  return satirlar.length ? `<div class="fark"><b>Senin düzeltmen</b> (model → sen)<ul>${satirlar.join("")}</ul></div>` : '<div class="fark">Modelin okumasını değiştirmeden onayladın.</div>';
}

function goster(k) {
  durum.karne = k;
  if (!k.onaylandi) durum.model = k.ruzgar.okuma;
  const r = k.ruzgar, o = r.okuma, h = r.hiz;
  const olcek = [0, 1, 2, 3, 4, 5, 6, 7].map((i) => `<li class="${i === h.sinif ? "secili" : ""}" ${i === h.sinif ? 'aria-current="true"' : ""}>${i}</li>`).join("");
  const yonKisa = r.yon.hesaplandi ? `${Math.round(r.yon.ruzgar_geldigi_derece)}° yönünden` : "yön yok";
  let html = `<div class="kart karne-bas">
    <p class="ust-satir">Rüzgâr karnesi ${k.onaylandi ? '<span class="rozet">onaylandı</span>' : ""}</p>
    <div class="karne-ozet">
      <div>
        <p class="hiz">${esc(h.metin)}</p>
        <p class="ipucu">Yıllık ortalama rüzgâr hızı için olası aralık</p>
      </div>
      ${r.yon.hesaplandi ? pusulaSvg(r.yon.ruzgar_geldigi_derece) : ""}
    </div>
    <ul class="cipler">
      <li class="cip">Griggs-Putnam ${h.sinif}</li>
      <li class="cip">${esc(yonKisa)}</li>
      <li class="cip"><span class="nokta" aria-hidden="true"></span>Güven: ${GUVEN_ADI[r.guven]}</li>
    </ul>
  </div>
  <div class="kart">
    <h2>Neden bu sonuç?</h2>
    ${k.onaylandi && durum.model ? farkHtml(durum.model, o) : ""}
    <ol class="olcek" aria-label="Griggs-Putnam ölçeği, 0 ile 7 arası">${olcek}</ol>
    <div class="olcek-ucu" aria-hidden="true"><span>iz yok</span><span>yere yatık</span></div>
    <p><b>${h.sinif}: ${esc(h.ad)}</b><br><span class="ipucu">${esc(o.gp_gerekce)}</span></p>
    <div class="bilgi-listesi">
      <div>${IKON.pusula}<p>${esc(r.yon.hesaplandi ? r.yon.metin : "Yön hesaplanmadı: " + r.yon.neden)}</p></div>
      <div>${IKON.kalkan}<p>Güven: <b class="guven-${r.guven}">${GUVEN_ADI[r.guven]}</b>${r.guven_nedenleri.length ? '<br><span class="ipucu">' + r.guven_nedenleri.map(esc).join(" ") + "</span>" : ""}</p></div>
      <div>${IKON.harita}<p>${esc(r.atlas.metin)}</p></div>
      ${r.gecmis ? `<div>${IKON.saat}<p>Geçmiş rüzgâr verisiyle: ${esc(r.gecmis.metin)}${r.gecmis.not ? '<br><span class="ipucu">' + esc(r.gecmis.not) + "</span>" : ""}${r.gecmis.kaynak ? ' <a href="https://open-meteo.com/" target="_blank" rel="noopener">Weather data by Open-Meteo.com</a>' : ""}</p></div>` : ""}
    </div>
    ${r.gecmis && r.gecmis.ozet ? '<div class="yon-satir" style="margin-top:12px">' + gulSvg(r.gecmis.ozet.ruzgar_gulu_yuzde, r.yon.hesaplandi ? r.yon.ruzgar_geldigi_derece : null) + '<p class="ipucu">Mavi dilimler geçmiş yıllarda rüzgârın geldiği yönler; yeşil çizgi ağacın gösterdiği yön.</p></div>' : ""}
    ${o.uyarilar.length ? '<p class="not-kutu">' + o.uyarilar.map(esc).join(" ") + "</p>" : ""}
    <details><summary>Kaynaklar</summary><ul class="kaynaklar">${kaynakListesi([...h.kaynaklar, ...(r.atlas.kaynaklar || [])])}</ul><p class="ipucu">${esc(h.tablo_notu)}</p></details>
  </div>`;
  if (k.liken) {
    const hv = k.liken.hava, lo = k.liken.okuma;
    html += `<div class="kart">
      <h2>Hava temizliği <span class="etiket">deneysel</span></h2>
      <p class="buyuk">${esc(hv.sinif)}: ${esc(hv.ad)}</p>
      <p class="ipucu">${esc(hv.aciklama)}</p>
      <p>Kaplama: %${esc(lo.kaplama_yuzde)} · Büyüme biçimleri: ${lo.buyume_formlari.map(esc).join(", ") || "yok"}</p>
      <p>Güven: <b class="guven-${hv.guven}">${GUVEN_ADI[hv.guven]}</b></p>
      <details><summary>Kaynaklar</summary><ul class="kaynaklar">${kaynakListesi(hv.kaynaklar)}</ul></details>
    </div>`;
  }
  html += `<div class="kart duzelt">
    <h2>Kontrol et ve onayla</h2>
    <p class="ipucu">Modelin okuması yanlışsa düzelt; karne senin onayınla yeniden hesaplanır.</p>
    <label>Sınıf <select id="d_sinif">${secenek([0,1,2,3,4,5,6,7], null, o.gp_sinifi)}</select></label>
    <label>Tepenin uzandığı yön <select id="d_egilme">${secenek(Object.keys(EGILME_ADI), EGILME_ADI, o.egilme_yonu_goruntude)}</select></label>
    <label>Ağaç <select id="d_grup">${secenek(Object.keys(GRUP_ADI), GRUP_ADI, o.agac_grubu)}</select></label>
    <label class="onay"><input type="checkbox" id="d_budanmis" ${o.budanmis_ya_da_sekillendirilmis ? "checked" : ""}> Budanmış ya da rüzgâr dışı şekil bozulması var</label>
    <label>Telefonun yönü <input type="number" id="d_yon" min="0" max="360" value="${k.kamera_yonu_derece ?? ""}"></label>
    <div class="satir"><button type="button" id="onayla" class="ana" style="width:auto;min-height:44px;box-shadow:none">Onayla ve yeniden hesapla</button>
      <button type="button" id="indir">JSON indir</button></div>
  </div>
  <div class="kart">
    <h2>Yer karnesi</h2>
    <p class="ipucu">Aynı yerdeki 3-5 ağacı ekle; tek ağacın yanıltma payı azalır, uymayan ağaç görünür olur.</p>
    <div class="satir"><button type="button" id="ekle">Bu ağacı ekle (${durum.yer.length} ağaç)</button>
      <button type="button" id="temizle">Listeyi boşalt</button></div>
    <div id="yer_sonuc">${durum.yer.length ? "" : '<p class="ipucu">Henüz ağaç eklenmedi.</p>'}</div>
  </div>
  <div class="kart">
    <h2>Danışman</h2>
    <p class="ipucu">Karneyi atlas, geçmiş rüzgâr verisi, haritadaki yakın ağaçlar, iklim ve uydu verisiyle karşılaştırıp amacına göre kısa bir not yazar.</p>
    <label>Amacın <select id="amac">
      <option value="kucuk_turbin">Küçük rüzgâr türbini</option><option value="sera">Sera</option>
      <option value="bahce">Bahçe</option><option value="genel">Genel merak</option></select></label>
    <div class="satir"><button type="button" id="danis">Danışmana sor</button></div>
    <div id="danis_sonuc"></div>
  </div>
  <div class="kart">
    <h2>Ortak harita</h2>
    <p class="ipucu">Okumayı ortak rüzgâr haritasına ekle. Yalnız yaklaşık konum (yaklaşık 10 km), sınıf, yön ve güven saklanır; fotoğraf saklanmaz.</p>
    <div class="satir"><button type="button" id="haritaya" ${k.konum ? "" : "disabled"}>Haritaya ekle</button>
      <a href="/harita" target="_blank" rel="noopener">Haritayı aç<span class="gorunmez"> (yeni sekmede)</span></a></div>
    <p id="harita_durum" class="ipucu">${k.konum ? "" : "Haritaya eklemek için konumu ekle."}</p>
  </div>`;
  const s = $("sonuc"); s.innerHTML = html; s.hidden = false; $("bos_durum").hidden = true; kaydir(s);
  $("onayla").onclick = onayla; $("indir").onclick = indir;
  $("ekle").onclick = yereEkle; $("danis").onclick = danisanSor;
  if ($("haritaya")) $("haritaya").onclick = haritayaEkle; $("temizle").onclick = () => { durum.yer = []; goster(durum.karne); };
  if (durum.yer.length) yerGoster();
}

function yereEkle() {
  durum.yer.push(durum.karne);
  $("ekle").textContent = `Bu ağacı ekle (${durum.yer.length} ağaç)`;
  yerGoster();
}

async function yerGoster() {
  $("yer_sonuc").innerHTML = bekleme("Ağaçlar birleştiriliyor…");
  const r = await fetch("/api/birlestir", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ karneler: durum.yer }) });
  const b = await r.json();
  if (!r.ok) { $("yer_sonuc").innerHTML = hataKutu(b.detail || "Birleştirilemedi."); return; }
  const aykiri = b.yon.aykiri_agaclar && b.yon.aykiri_agaclar.length
    ? `<p class="ipucu">Uymayan ağaç: ${b.yon.aykiri_agaclar.map((i) => i + 1).join(", ")}. Budanmış ya da rüzgâr gölgesinde olabilir.</p>` : "";
  $("yer_sonuc").innerHTML = `<p class="buyuk">${esc(b.hiz.metin)}</p>
    <div class="yon-satir">${b.yon.hesaplandi ? pusulaSvg(b.yon.ruzgar_geldigi_derece) : ""}<p>${esc(b.yon.metin)}</p></div>
    <p>${b.agac_sayisi} ağaç · Güven: <b class="guven-${b.guven}">${GUVEN_ADI[b.guven]}</b><br><span class="ipucu">${b.guven_nedenleri.map(esc).join(" ")}</span></p>${aykiri}`;
}

async function onayla() {
  const k = durum.karne;
  const ruzgar_okuma = { ...k.ruzgar.okuma,
    gp_sinifi: +$("d_sinif").value, egilme_yonu_goruntude: $("d_egilme").value,
    agac_grubu: $("d_grup").value, budanmis_ya_da_sekillendirilmis: $("d_budanmis").checked };
  const yon = $("d_yon").value === "" ? null : +$("d_yon").value;
  const r = await fetch("/api/hesapla", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ruzgar_okuma, liken_okuma: k.liken ? k.liken.okuma : null, kamera_yonu: yon, enlem: durum.enlem, boylam: durum.boylam }) });
  const d = await r.json();
  if (!r.ok) { $("onayla").insertAdjacentHTML("afterend", hataKutu(d.detail || "Yeniden hesaplanamadı.")); return; }
  d.saglayici = k.saglayici; goster(d);
}

function indir() {
  const k = { ...durum.karne };
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([JSON.stringify(k, null, 2)], { type: "application/json" }));
  a.download = "agac_karnesi.json"; a.click();
}


async function danisanSor() {
  const kutu = $("danis_sonuc"); kutu.innerHTML = bekleme("Danışman kaynaklara bakıyor…"); $("danis").disabled = true;
  const r = await fetch("/api/danisman", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ karne: durum.karne, amac: $("amac").value, enlem: durum.enlem, boylam: durum.boylam }) });
  const d = await r.json().catch(() => ({}));
  $("danis").disabled = false;
  if (!r.ok) { kutu.innerHTML = hataKutu(d.detail || "Danışman şu an yanıt veremedi."); return; }
  const n = d.not, liste = (xs) => xs.map((x) => `<li>${esc(x)}</li>`).join("");
  const iz = d.iz.filter((x) => x.arac !== "notu_yaz").map((x) => `<li>${x.veri_var ? "✓" : "–"} ${esc(IZ_ADI[x.arac] || x.arac)}: ${esc(x.metin || "veri döndü")}</li>`).join("");
  kutu.innerHTML = `<hr class="ayrac"><div class="not-ozet"><p class="buyuk">${esc(n.ozet)}</p><p>${esc(n.oneri)}</p></div>
    ${n.gerekceler.length ? "<p><b>Dayanak</b></p><ul>" + liste(n.gerekceler) + "</ul>" : ""}
    ${n.belirsizlikler.length ? "<p><b>Belirsiz olanlar</b></p><ul>" + liste(n.belirsizlikler) + "</ul>" : ""}
    <p><b>Sonraki adım:</b> ${esc(n.sonraki_adim)}</p>
    <p>Güven: <b class="guven-${n.guven}">${GUVEN_ADI[n.guven]}</b> <span class="etiket">${esc(n.kip)}</span></p>
    <details><summary>Danışman nelere baktı</summary><ul>${iz}</ul><ul class="kaynaklar">${kaynakListesi(d.kaynaklar)}</ul></details>
    ${veriHtml(d.veriler || {})}
    <p class="ipucu">${esc(d.uyari)}</p>`;
}

const DURUM_ADI = { uygun: "✓ uygun", sinirda: "~ sınırda", zayif: "✗ zayıf", bilgi: "bilgi" };
function veriHtml(v) {
  let html = "";
  if (v.iklim && v.iklim.sera_kriterleri.length) {
    html += `<h3>Yerin iklimi (${esc(v.iklim.ozet.yillar[0])}-${esc(v.iklim.ozet.yillar.slice(-1)[0])})</h3>
      <div class="tablo-sar"><table class="kriter"><tr><th>Ölçüt</th><th>Bu yer</th><th>Kaynaktaki eşik</th><th></th></tr>
      ${v.iklim.sera_kriterleri.map((k) => `<tr class="d-${k.durum}"><td>${esc(k.ad)}</td><td>${esc(k.deger)}</td><td>${esc(k.esik)}</td><td>${DURUM_ADI[k.durum]}</td></tr>`).join("")}</table></div>
      <p class="ipucu"><a href="https://open-meteo.com/" target="_blank" rel="noopener">Weather data by Open-Meteo.com</a></p>
      <ul class="kaynaklar">${kaynakListesi(v.iklim.kaynaklar)}</ul>`;
  }
  if (v.uydu && v.uydu.seri) {
    html += `<h3>Uydudan bitki örtüsü ve su (Sentinel-2)</h3>${seriSvg(v.uydu.seri)}
      <p>${esc(v.uydu.metin)}</p><p class="ipucu">${esc(v.uydu.atif)}</p>
      <ul class="kaynaklar">${kaynakListesi(v.uydu.kaynaklar)}</ul>`;
  }
  return html;
}

function seriSvg(seri) {
  // Aylık NDVI (yeşil) ve NDWI (mavi) çizgisi, -1..1 aralığında; kesikli çizgi NDWI su eşiği 0,3.
  const g = 300, y = 120, x = (i) => 20 + i * (g - 40) / Math.max(seri.length - 1, 1), yy = (v) => 10 + (1 - v) / 2 * (y - 20);
  const cizgi = (ad) => seri.map((s, i) => (s[ad] == null ? "" : `${i ? "L" : "M"}${x(i)},${yy(s[ad])}`)).join(" ");
  const etiket = seri.map((s, i) => `<text x="${x(i)}" y="${y + 12}" font-size="8" text-anchor="middle">${esc(s.ay.slice(5))}</text>`).join("");
  return `<svg viewBox="0 0 ${g} ${y + 16}" width="100%" role="img" aria-label="Aylık NDVI ve NDWI">
    <line x1="20" x2="${g - 20}" y1="${yy(0)}" y2="${yy(0)}" stroke="#ccc"/>
    <line x1="20" x2="${g - 20}" y1="${yy(0.3)}" y2="${yy(0.3)}" stroke="#7fa8c9" stroke-dasharray="3 3"/>
    <path d="${cizgi("ndvi")}" fill="none" stroke="#2f6b3a" stroke-width="2"/>
    <path d="${cizgi("ndwi")}" fill="none" stroke="#2c6fa6" stroke-width="2"/>${etiket}
    <text x="${g - 18}" y="12" font-size="9" text-anchor="end" fill="#2f6b3a">NDVI</text>
    <text x="${g - 18}" y="24" font-size="9" text-anchor="end" fill="#2c6fa6">NDWI</text></svg>`;
}
const IZ_ADI = { iklim_ozeti: "İklim özeti", uydu_indeksleri: "Uydu (NDVI, NDWI)", atlas_degeri: "Rüzgâr atlası", gecmis_ruzgar: "Geçmiş rüzgâr verisi", yakin_agaclar: "Haritadaki yakın ağaçlar", amac_esikleri: "Amaç için eşik" };

async function haritayaEkle() {
  const r = await fetch("/api/harita", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ karne: durum.karne }) });
  const d = await r.json();
  $("harita_durum").textContent = r.ok ? "Haritaya eklendi. Haritayı açıp görebilirsin." : (d.detail || "Haritaya eklenemedi.");
  if (r.ok) $("haritaya").disabled = true;
}
