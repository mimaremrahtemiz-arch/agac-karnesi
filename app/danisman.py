"""Danışman: karneyi araçlarla bağımsız kaynaklara karşı sınayıp kullanıcının amacına
göre kısa bir karar notu yazan ajan.

İki çalışma biçimi:
- AGAC_SAGLAYICI=anthropic: Claude araç kullanan bir döngüde hangi kaynağa bakacağına
  kendisi karar verir, sonunda `notu_yaz` aracıyla yapılandırılmış notu verir.
  DURUM: gerçek modelle DENENMEDİ (bu ortamda API anahtarı yok); döngü sahte bir
  istemciyle birim testinden geçti.
- Diğer sağlayıcılar (mock): aynı araçları sabit sırayla çağıran kurallı yedek.
  Notta "kurallı (model yok)" yazar.

Her iki biçimde de hangi aracın çağrıldığı ve ne döndürdüğü "iz" listesinde döner;
arayüz bunu gösterir. Sayılar araç sonuçlarından gelir.
"""
import json
import os

from app import harita
from app.dogrulama import iklim, ruzgar_gecmisi, uydu
from app.providers.base import SaglayiciHatasi, prompt_oku
from app.ruzgar.atlas import karsilastir as atlas_karsilastir
from app.ruzgar.yon import YON_DEN, _indeks
from app.veri import kaynaklar

AMACLAR = {"kucuk_turbin": "küçük rüzgâr türbini", "sera": "sera", "bahce": "bahçe ya da meyve bahçesi",
           "genel": "genel merak"}
EN_FAZLA_TUR = 8

NOT_SEMASI = {
    "type": "object",
    "additionalProperties": False,
    "required": ["ozet", "oneri", "gerekceler", "belirsizlikler", "sonraki_adim", "guven"],
    "properties": {
        "ozet": {"type": "string", "description": "Tek cümlelik sonuç."},
        "oneri": {"type": "string", "description": "Amaca göre öneri, 1-2 cümle."},
        "gerekceler": {"type": "array", "items": {"type": "string"}, "description": "Her biri bir kaynağa dayanan kısa gerekçeler."},
        "belirsizlikler": {"type": "array", "items": {"type": "string"}},
        "sonraki_adim": {"type": "string"},
        "guven": {"type": "string", "enum": ["dusuk", "orta", "yuksek"]},
    },
}

ARACLAR = [
    {"name": "atlas_degeri", "description": "Global Wind Atlas'ta ağacın 5 km yakınında elle girilmiş bir değer varsa karnedeki hız aralığıyla karşılaştırır.",
     "input_schema": {"type": "object", "properties": {}, "additionalProperties": False}},
    {"name": "gecmis_ruzgar", "description": "Konumun son 3 yılının saatlik 10 m rüzgârını (ERA5, yaklaşık 25 km çözünürlük) karnenin hızı ve yönüyle karşılaştırır. Kapalıysa ya da ulaşılamazsa bunu söyler.",
     "input_schema": {"type": "object", "properties": {}, "additionalProperties": False}},
    {"name": "yakin_agaclar", "description": "Ortak haritada, verilen yarıçap içindeki diğer ağaç okumalarının hücre karnelerini döndürür.",
     "input_schema": {"type": "object", "properties": {"km": {"type": "number", "minimum": 1, "maximum": 100}},
                      "required": ["km"], "additionalProperties": False}},
    {"name": "iklim_ozeti", "description": "Konumun son 3 yılının iklim özeti (ERA5): yıllık yağış, su ihtiyacı göstergesi (ET0), don günü, en soğuk ay, kışın güneş ışınımı ve güneşlenme süresi, en kuvvetli rüzgâr hamlesi. Sera ve bahçe için FAO kaynaklı ölçütlerle karşılaştırmayı da döndürür.",
     "input_schema": {"type": "object", "properties": {}, "additionalProperties": False}},
    {"name": "uydu_indeksleri", "description": "Noktanın son 12 ayındaki bulutsuz Sentinel-2 görüntülerinden aylık NDVI (bitki örtüsü) ve NDWI (açık su) değerleri.",
     "input_schema": {"type": "object", "properties": {}, "additionalProperties": False}},
    {"name": "amac_esikleri", "description": "Kullanıcının amacı için kaynaklı eşikleri ve ölçüm önerisini döndürür. Kaynakta eşik yoksa bunu söyler.",
     "input_schema": {"type": "object", "properties": {}, "additionalProperties": False}},
    {"name": "notu_yaz", "description": "Son adım: kullanıcıya gidecek karar notunu yazar. Bir kez çağrılır.",
     "input_schema": NOT_SEMASI},
]


class Baglam:
    """Araçların çalıştığı bağlam: karne, tam konum (bellekte) ve amaç."""

    def __init__(self, karne: dict, enlem: float | None, boylam: float | None, amac: str):
        if amac not in AMACLAR:
            raise ValueError("Bilinmeyen amaç.")
        self.karne, self.enlem, self.boylam, self.amac = karne, enlem, boylam, amac
        self.iz: list[dict] = []
        self.veriler: dict = {}

    def _konum_yok(self):
        return {"var": False, "metin": "Konum verilmediği için bakılamadı."}

    def atlas_degeri(self):
        if self.enlem is None:
            return self._konum_yok()
        return atlas_karsilastir(self.karne["ruzgar"]["hiz"], self.enlem, self.boylam)

    def gecmis_ruzgar(self):
        if self.enlem is None:
            return self._konum_yok()
        if not ruzgar_gecmisi.acik_mi():
            return {"var": False, "metin": "Geçmiş rüzgâr karşılaştırması kapalı (AGAC_GECMIS)."}
        try:
            ozet = ruzgar_gecmisi.cek(self.enlem, self.boylam)
        except Exception as e:
            return {"var": False, "metin": f"Geçmiş rüzgâr verisine ulaşılamadı ({type(e).__name__})."}
        return ruzgar_gecmisi.karsilastir(ozet, self.karne["ruzgar"]["hiz"], self.karne["ruzgar"]["yon"])

    def yakin_agaclar(self, km: float = 25.0):
        if self.enlem is None:
            return self._konum_yok()
        h = harita.yakin_hucreler(self.enlem, self.boylam, km)
        if not h:
            return {"var": False, "metin": f"Haritada {km:.0f} km içinde başka okuma yok."}
        en_yakin = h[0]
        metin = (f"Haritada {km:.0f} km içinde {len(h)} hücrede {sum(x['agac_sayisi'] for x in h)} ağaç var; "
                 f"en yakın hücre ({en_yakin['mesafe_km']} km): {en_yakin['hiz'].get('metin') or 'hız yok'}. "
                 "Bu ağaç haritaya eklendiyse o da sayılır.")
        return {"var": True, "metin": metin, "hucreler": [{k: x[k] for k in ("mesafe_km", "agac_sayisi", "hiz", "yon", "guven")} for x in h[:5]]}

    def iklim_ozeti(self):
        if self.enlem is None:
            return self._konum_yok()
        if not ruzgar_gecmisi.acik_mi():
            return {"var": False, "metin": "İklim verisi kapalı (AGAC_GECMIS)."}
        try:
            o = iklim.cek(self.enlem, self.boylam)
        except Exception as e:
            return {"var": False, "metin": f"İklim verisine ulaşılamadı ({type(e).__name__})."}
        if not o.get("var"):
            return {"var": False, "metin": o.get("neden", "İklim verisi yok.")}
        kriterler = iklim.sera_degerlendir(o, self.karne["ruzgar"]["hiz"]["sinif"])
        self.veriler["iklim"] = {"ozet": o, "sera_kriterleri": kriterler, "kaynaklar": kaynaklar(["open_meteo", "fao2013_sera"])}
        metin = (f"{o['yillar'][0]}-{o['yillar'][-1]}: yılda ortalama {o['yillik_yagis_mm']} mm yağış, "
                 f"{o['don_gunu_yilda']} don günü, en soğuk ay {o['en_soguk_ay']} ({o['en_soguk_ay_ortalama']} °C).")
        return {"var": True, "metin": metin, "ozet": o, "sera_kriterleri": kriterler}

    def uydu_indeksleri(self):
        if self.enlem is None:
            return self._konum_yok()
        if not uydu.acik_mi():
            return {"var": False, "metin": "Uydu analizi kapalı (AGAC_UYDU)."}
        try:
            u = uydu.cek(self.enlem, self.boylam)
        except Exception as e:
            return {"var": False, "metin": f"Uydu verisine ulaşılamadı ({type(e).__name__})."}
        if u.get("var"):
            self.veriler["uydu"] = {**u, "kaynaklar": kaynaklar(["sentinel2", "tucker1979", "mcfeeters1996"])}
        return u

    def amac_esikleri(self):
        if self.amac == "kucuk_turbin":
            return {"var": True, "esik_ms": [4.0, 4.5],
                    "metin": "Küçük türbin için yıllık ortalama en az 4,0-4,5 m/s gerekir. Ölçüm en az 1 yıl, mümkünse göbek yüksekliğinde yapılmalı ve başka bir rüzgâr kaynağıyla karşılaştırılmalı.",
                    "kaynaklar": kaynaklar(["omafra_kucuk_turbin"])}
        if self.amac in ("sera", "bahce"):
            return {"var": True,
                    "metin": "FAO (2013), Akdeniz iklimi sebze seraları: yılın en kısa üç ayında günlük yaklaşık 8,5 MJ/m² ışınım ve toplam 500-550 saat ışık; iklim denetimi olmayan serada ortalama sıcaklık en az 12 °C; bitkiler donda kalıcı zarar görür. Rüzgâr, yağış ve su için kaynakta sayısal eşik yok.",
                    "kaynaklar": kaynaklar(["fao2013_sera"])}
        return {"var": False,
                "metin": "Bu amaç için kaynaklı bir hız eşiği yok. Rüzgârın yönü ve şiddet sınıfı, rüzgâr kırıcı ya da yerleşim kararında yol gösterebilir."}

    def calistir(self, ad: str, girdi: dict) -> dict:
        if ad == "atlas_degeri":
            sonuc = self.atlas_degeri()
        elif ad == "gecmis_ruzgar":
            sonuc = self.gecmis_ruzgar()
        elif ad == "yakin_agaclar":
            sonuc = self.yakin_agaclar(float(girdi.get("km", 25)))
        elif ad == "iklim_ozeti":
            sonuc = self.iklim_ozeti()
        elif ad == "uydu_indeksleri":
            sonuc = self.uydu_indeksleri()
        elif ad == "amac_esikleri":
            sonuc = self.amac_esikleri()
        else:
            sonuc = {"hata": f"Bilinmeyen araç: {ad}"}
        self.iz.append({"arac": ad, "girdi": girdi, "veri_var": bool(sonuc.get("var")),
                        "metin": sonuc.get("metin", "")})
        return sonuc


def _karne_metni(b: Baglam) -> str:
    r = b.karne["ruzgar"]
    satirlar = [
        f"Amaç: {AMACLAR[b.amac]}",
        f"Griggs-Putnam sınıfı: {r['hiz']['sinif']} ({r['hiz']['ad']}), hız aralığı: {r['hiz']['metin']}",
        f"Yön: {r['yon'].get('metin') or r['yon'].get('neden')}",
        f"Karne güveni: {r['guven']}. Nedenler: {' '.join(r['guven_nedenleri']) or 'yok'}",
        f"Kullanıcı okumayı onayladı mı: {'evet' if b.karne.get('onaylandi') else 'hayır'}",
    ]
    if b.karne.get("liken"):
        h = b.karne["liken"]["hava"]
        satirlar.append(f"Liken (deneysel): sınıf {h['sinif']}, {h['ad']}")
    return "\n".join(satirlar)


# ---------- Claude ile araç kullanan döngü ----------

def _claude(b: Baglam, istemci=None) -> dict:
    if istemci is None:
        try:
            import anthropic
        except ImportError as e:  # pragma: no cover
            raise SaglayiciHatasi("anthropic paketi kurulu değil.") from e
        istemci = anthropic.Anthropic()
    model = os.environ.get("AGAC_MODEL", "claude-opus-5-5")
    mesajlar = [{"role": "user", "content": prompt_oku("danisman") + "\n\nKarne:\n" + _karne_metni(b)}]
    for _ in range(EN_FAZLA_TUR):
        try:
            yanit = istemci.messages.create(model=model, max_tokens=8000, tools=ARACLAR, messages=mesajlar)
        except Exception as e:
            raise SaglayiciHatasi(f"Danışman modele ulaşamadı ({type(e).__name__}).") from e
        if yanit.stop_reason == "refusal":
            raise SaglayiciHatasi("Model bu isteği reddetti.")
        mesajlar.append({"role": "assistant", "content": yanit.content})
        sonuclar = []
        for blok in yanit.content:
            if blok.type != "tool_use":
                continue
            if blok.name == "notu_yaz":
                b.iz.append({"arac": "notu_yaz", "girdi": {}, "veri_var": True, "metin": "Not yazıldı."})
                return {**blok.input, "kip": "model", "model": model}
            sonuc = b.calistir(blok.name, blok.input or {})
            sonuclar.append({"type": "tool_result", "tool_use_id": blok.id,
                             "content": json.dumps(sonuc, ensure_ascii=False)})
        if not sonuclar:
            mesajlar.append({"role": "user", "content": "Lütfen notu `notu_yaz` aracıyla ver."})
        else:
            mesajlar.append({"role": "user", "content": sonuclar})
    raise SaglayiciHatasi("Danışman notu tamamlayamadı.")


# ---------- Modelsiz kurallı yedek ----------

def _kurali(b: Baglam) -> dict:
    atlas = b.calistir("atlas_degeri", {})
    gecmis = b.calistir("gecmis_ruzgar", {})
    yakin = b.calistir("yakin_agaclar", {"km": 25})
    ikl = b.calistir("iklim_ozeti", {}) if b.amac in ("sera", "bahce", "genel") else {"var": False}
    uy = b.calistir("uydu_indeksleri", {}) if b.amac in ("sera", "bahce") else {"var": False}
    esik = b.calistir("amac_esikleri", {})
    r = b.karne["ruzgar"]
    alt, ust = r["hiz"].get("alt_ms"), r["hiz"].get("ust_ms")
    gerekceler, belirsizlikler = [f"Ağaç: {r['hiz']['metin'] or 'hız aralığı yok'} (Griggs-Putnam {r['hiz']['sinif']})."], []
    kaynak_sonuclari = [("Rüzgâr atlası", atlas), ("Geçmiş rüzgâr verisi", gecmis), ("Haritadaki yakın ağaçlar", yakin)]
    if b.amac in ("sera", "bahce", "genel"):
        kaynak_sonuclari.append(("İklim özeti", ikl))
    if b.amac in ("sera", "bahce"):
        kaynak_sonuclari.append(("Uydu (NDVI, NDWI)", uy))
    for ad, s in kaynak_sonuclari:
        (gerekceler if s.get("var") else belirsizlikler).append(f"{ad}: {s.get('metin') or 'veri döndü.'}")
    celiski = atlas.get("aralik_icinde") is False or gecmis.get("hiz_uyumlu") is False
    if celiski:
        belirsizlikler.append("Bağımsız kaynaklardan biri ağacın aralığıyla uyuşmuyor.")
    yon_metin = ""
    if r["yon"].get("hesaplandi"):
        yon_metin = f"Hâkim rüzgâr {YON_DEN[_indeks(r['yon']['ruzgar_geldigi_derece'])]} esiyor."

    if alt is None:
        ozet = "Ağaçta belirgin bir rüzgâr izi okunmadı."
        oneri = "Bu ağaçtan rüzgâr hakkında sonuç çıkmıyor; açıkta duran başka ağaçlara bakın."
    elif b.amac == "kucuk_turbin":
        e_alt, e_ust = esik["esik_ms"]
        if ust is not None and ust < e_alt:
            ozet = f"Ağaca göre rüzgâr küçük türbin için düşük görünüyor ({r['hiz']['metin']}; kaynağın eşiği {e_alt}-{e_ust} m/s)."
            oneri = "Yatırım düşünmeden önce başka ağaçlara ve ölçüme bakın."
        elif alt >= e_ust:
            ozet = f"Ağaç, küçük türbin eşiğinin ({e_alt}-{e_ust} m/s) üstünde bir rüzgâr gösteriyor."
            oneri = "Umut verici bir işaret; karar için ölçüm gerekir."
        else:
            ozet = f"Ağacın gösterdiği rüzgâr küçük türbin eşiğine ({e_alt}-{e_ust} m/s) yakın, sınırda."
            oneri = "Sonucu ölçümle netleştirmek gerekir."
        gerekceler.append(esik["metin"])
    elif b.amac in ("sera", "bahce"):
        guclu = r["hiz"]["sinif"] >= 4
        kriterler = ikl.get("sera_kriterleri") or []
        zayif = [k["ad"] for k in kriterler if k["durum"] == "zayif"]
        sinirda = [k["ad"] for k in kriterler if k["durum"] == "sinirda"]
        if kriterler and b.amac == "sera":
            if zayif:
                ozet = "FAO ölçütlerine göre bu yer sera için zayıf yanlar taşıyor: " + ", ".join(zayif).lower() + "."
            elif sinirda:
                ozet = "FAO ölçütlerine göre bu yer sera için sınırda: " + ", ".join(sinirda).lower() + "."
            else:
                ozet = "FAO'nun sayısal ölçütlerine göre bu yerin ışık ve sıcaklık koşulları sera için uygun görünüyor."
        else:
            ozet = ("Bu noktada rüzgâr kuvvetli ve sürekli görünüyor." if guclu else "Bu noktada rüzgâr orta ya da hafif görünüyor.")
        oneri = (f"{yon_metin} Rüzgâr kırıcıyı o tarafa koymayı düşünün." if yon_metin else
                 "Yön okunmadığı için rüzgâr kırıcı yönü önerilemiyor.")
        if guclu:
            oneri += " Rüzgâr kuvvetli olduğu için sera yapısının rüzgâr yüküne göre hesaplanması gerekir."
        if uy.get("su_gorulen_aylar"):
            belirsizlikler.append("Uydu bazı aylarda noktada su gösteriyor; su basması riskini yerinde kontrol edin.")
        if kriterler:
            gerekceler.append(esik["metin"])
    else:
        ozet = f"Ağaca göre yıllık ortalama rüzgâr {r['hiz']['metin']}."
        oneri = yon_metin or "Yön okunmadı."
    sonraki = ("En az bir yıl, mümkünse türbin yüksekliğinde rüzgâr ölçümü yaptırın; aynı yerdeki 3-5 ağacı da karneye ekleyin."
               if b.amac == "kucuk_turbin" else "Aynı yerdeki 3-5 ağacı karneye ekleyip yer karnesine bakın.")
    guven = r["guven"]
    if celiski or len(belirsizlikler) >= 3:
        guven = "dusuk"
    return {"ozet": ozet, "oneri": oneri, "gerekceler": gerekceler, "belirsizlikler": belirsizlikler,
            "sonraki_adim": sonraki, "guven": guven, "kip": "kurallı (model yok)"}


def danis(karne: dict, enlem: float | None, boylam: float | None, amac: str, istemci=None) -> dict:
    b = Baglam(karne, enlem, boylam, amac)
    if istemci is not None or os.environ.get("AGAC_SAGLAYICI", "mock") == "anthropic":
        notu = _claude(b, istemci)
    else:
        notu = _kurali(b)
    kaynak_idler = ["wegley1980"] + (["omafra_kucuk_turbin"] if amac == "kucuk_turbin" else []) + \
        (["fao2013_sera"] if amac in ("sera", "bahce") else [])
    return {"not": notu, "iz": b.iz, "veriler": b.veriler, "kaynaklar": kaynaklar(kaynak_idler),
            "uyari": "Bu not bir ön değerlendirmedir; yatırım kararı için ölçümün yerini tutmaz."}
