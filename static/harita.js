"use strict";
const RENK = ["#bdbdbd", "#c6e3b5", "#9ccf86", "#f2d06b", "#f0a54a", "#e2713b", "#c8432f", "#8e1f2a"];
const GUVEN_ADI = { dusuk: "düşük", orta: "orta", yuksek: "yüksek" };
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

document.getElementById("lejant").innerHTML = "<b>Griggs-Putnam sınıfı</b>" +
  RENK.map((r, i) => `<span><span class="renk" style="background:${r}"></span>${i}</span>`).join("");

const harita = L.map("harita").setView([39.0, 35.0], 6);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 15, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> katkıcıları',
}).addTo(harita);

function okUcu(enlem, boylam, derece, km) {
  // Rüzgârın geldiği yönün tersine (estiği yöne) km kadar uzanan nokta.
  const t = ((derece + 180) % 360) * Math.PI / 180;
  const dEnlem = (km / 111) * Math.cos(t), dBoylam = (km / (111 * Math.cos(enlem * Math.PI / 180))) * Math.sin(t);
  return [enlem + dEnlem, boylam + dBoylam];
}

async function yukle() {
  const el = document.getElementById("durum");
  let d;
  try { const r = await fetch("/api/harita"); d = await r.json(); if (!r.ok) throw new Error(); }
  catch { el.className = "uyari-kutu"; el.textContent = "Okumalar yüklenemedi. Sayfayı yenilemeyi dene."; return; }
  const hs = d.hucreler;
  el.className = "ipucu";
  el.textContent = hs.length
    ? `${hs.length} hücre, toplam ${hs.reduce((a, h) => a + h.agac_sayisi, 0)} ağaç.`
    : "Henüz haritaya eklenmiş okuma yok. Bir ağaç okuyup \"Haritaya ekle\"ye bas.";
  const sinirlar = [];
  for (const h of hs) {
    const siniflar = h.hiz.siniflar || [];
    const orta = siniflar.length ? siniflar[Math.floor(siniflar.length / 2)] : 0;
    const daire = L.circle([h.enlem, h.boylam], { radius: 5000, color: RENK[orta], fillColor: RENK[orta], fillOpacity: 0.45, weight: 2 }).addTo(harita);
    if (h.yon.hesaplandi) {
      L.polyline([[h.enlem, h.boylam], okUcu(h.enlem, h.boylam, h.yon.ruzgar_geldigi_derece, 7)],
        { color: "#1f3d26", weight: h.yon.tutarli ? 4 : 2, dashArray: h.yon.tutarli ? null : "4 4" }).addTo(harita);
    }
    const hava = Object.entries(h.hava_siniflari).map(([s, n]) => `${esc(s)}: ${n}`).join(", ");
    daire.bindPopup(`<b>${h.agac_sayisi} ağaç</b> (${h.onayli_agac} onaylı)<br>${esc(h.hiz.metin || "")}<br>${esc(h.yon.metin || "")}<br>
      Güven: ${GUVEN_ADI[h.guven]}${h.guven_nedenleri.length ? "<br><small>" + h.guven_nedenleri.map(esc).join(" ") + "</small>" : ""}
      ${hava ? "<br>Liken hava sınıfları: " + hava : ""}`);
    sinirlar.push([h.enlem, h.boylam]);
  }
  if (sinirlar.length) harita.fitBounds(L.latLngBounds(sinirlar).pad(0.5), { maxZoom: 10 });
}
yukle();
