# ==============================================================================
# YASAL UYARI, TELİF HAKKI VE SORUMLULUK REDDİ BEYANI
# - Bu kod ve yazılım yalnızca bilgi ve tanıtım/gösterim amaçlıdır.
# - İzinsiz kopyalanamaz, çoğaltılamaz, dağıtılamaz ve ticari amaçla kullanılamaz / ticareti yapılamaz.
# - Yazılım geliştiricisinin kullanım, içerik, yayın veya doğabilecek herhangi bir sonuçtan dolayı hiçbir hukuki veya teknik sorumluluğu yoktur.
# ==============================================================================

import json
import re
import time
import streamlit as st
import streamlit.components.v1 as components

# ==============================================================================
# SİSTEM AYARLARI VE YETKİLENDİRME
# ==============================================================================
GELISTIRICI_SIFRESI = "tarum3791."  # Yazılım geliştirici giriş şifresi
VARSAYILAN_GECIS_SURESI = 100.0  # Orta mod varsayılan akış süresi (saniye)

VARSAYILAN_METIN = """Yâsin
Sûre-i Şerif’i
(36. Sûre)
(Mekke döneminde inmiştir. 83 âyettir.)

Bismillâhirrahmânirrahîm."""

VARSAYILAN_KAYNAK = "Yâsin Sûre-i Şerîf’i"

HIZ_MODLARI = {
    "Hızlı": {"saniye": 60.0, "animasyon_sn": 1.1},
    "Orta": {"saniye": 200.0, "animasyon_sn": 1.4},
    "Yavaş": {"saniye": 360.0, "animasyon_sn": 2.0},
}

st.set_page_config(
    page_title="Sure ve Ayet Akış Ekranı",
    page_icon="⏳",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ==============================================================================
# METİN İŞLEME, HIZ VE BELLEK SIFIRLAMA FONKSİYONLARI
# ==============================================================================
def kaynak_etiketi_olustur(ham_kaynak: str) -> str:
    """Kaynağı hiçbir büyük/küçük harf veya metin değişikliği yapmadan birebir döndürür."""
    if ham_kaynak and ham_kaynak.strip():
        return f"Kaynak: {ham_kaynak.strip()}"
    return "Kaynak: Belirtilmedi"

def _numarali_mi(satir: str) -> bool:
    """Satırın başında ayet numarası olup olmadığını kontrol eder."""
    return bool(re.match(r"^(?:\(\d{1,3}\)|\[\d{1,3}\]|\d{1,3}[.)])\s*\S", satir.strip()))

def sure_ayetlerini_hazirla(ham_metin: str) -> list[str]:
    """
    Kopyalanan metni hiçbir harf, noktalama veya numara eklemesi yapmadan hazırlar.
    Üstteki numarasız giriş/başlık/besmele satırlarını tek bir blok halinde birleştirir;
    numaralı veya sonraki satırları sırasıyla ayrı bölüm olarak korur.
    """
    if not ham_metin or not ham_metin.strip():
        return []

    numarasiz_on_ek: list[str] = []
    sonraki_bolumler: list[str] = []
    on_ek_kapanma_tamam = False

    for satir in ham_metin.splitlines():
        temiz = satir.strip()
        if not temiz:
            continue

        if not on_ek_kapanma_tamam and not _numarali_mi(temiz):
            numarasiz_on_ek.append(temiz)
        else:
            on_ek_kapanma_tamam = True
            sonraki_bolumler.append(temiz)

    parcalar: list[str] = []
    if numarasiz_on_ek:
        parcalar.append("\n".join(numarasiz_on_ek))
    parcalar.extend(sonraki_bolumler)
    return parcalar

def hiz_modunu_uygula(mod_adi: str) -> None:
    """Seçilen Hızlı / Orta / Yavaş moduna göre geçiş süresini ve kayma hızını günceller."""
    st.session_state.hiz_modu = mod_adi
    st.session_state.gecis_suresi = float(HIZ_MODLARI[mod_adi]["saniye"])
    st.session_state.animasyon_suresi = float(HIZ_MODLARI[mod_adi]["animasyon_sn"])
    st.session_state.akis_anahtari += 10

def verileri_tamamen_sifirla(yetki_durumu_korunsun: bool = True) -> None:
    """Bellekteki sure, kaynak, bölüm listesi ve akış durumunu tamamen sıfırlar."""
    mevcut_yetki = st.session_state.get("gelistirici_yetkisi", False) if yetki_durumu_korunsun else False
    mevcut_hiz = st.session_state.get("gecis_suresi", VARSAYILAN_GECIS_SURESI)
    mevcut_mod = st.session_state.get("hiz_modu", "Orta")
    mevcut_anim = st.session_state.get("animasyon_suresi", 1.4)
    taslak_sayaci = st.session_state.get("taslak_sayaci", 0) + 1

    st.session_state.clear()

    st.session_state.ham_sure = ""
    st.session_state.ham_kaynak = ""
    st.session_state.ayetler = []
    st.session_state.oynatiliyor = False
    st.session_state.gecis_suresi = float(mevcut_hiz)
    st.session_state.hiz_modu = mevcut_mod
    st.session_state.animasyon_suresi = float(mevcut_anim)
    st.session_state.gelistirici_yetkisi = mevcut_yetki
    st.session_state.taslak_sayaci = taslak_sayaci
    st.session_state.akis_anahtari = 1

# ==============================================================================
# OTURUM DURUMU (SESSION STATE) İLK BAŞLATMA (KALICI KAYIT YOKTUR)
# ==============================================================================
if "ham_sure" not in st.session_state:
    st.session_state.ham_sure = VARSAYILAN_METIN
if "ham_kaynak" not in st.session_state:
    st.session_state.ham_kaynak = VARSAYILAN_KAYNAK
if "ayetler" not in st.session_state:
    st.session_state.ayetler = sure_ayetlerini_hazirla(VARSAYILAN_METIN)
if "oynatiliyor" not in st.session_state:
    st.session_state.oynatiliyor = True
if "hiz_modu" not in st.session_state:
    st.session_state.hiz_modu = "Orta"
if "gecis_suresi" not in st.session_state:
    st.session_state.gecis_suresi = VARSAYILAN_GECIS_SURESI
if "animasyon_suresi" not in st.session_state:
    st.session_state.animasyon_suresi = 1.4
if "gelistirici_yetkisi" not in st.session_state:
    st.session_state.gelistirici_yetkisi = False
if "taslak_sayaci" not in st.session_state:
    st.session_state.taslak_sayaci = 0
if "akis_anahtari" not in st.session_state:
    st.session_state.akis_anahtari = 1

# ==============================================================================
# KOPYALAMA KORUMASI VE GENEL SAYFA STİLİ
# ==============================================================================
st.markdown(
    """
    <script>
    document.addEventListener('contextmenu', function(e) { e.preventDefault(); });
    document.addEventListener('copy', function(e) { e.preventDefault(); });
    document.addEventListener('cut', function(e) { e.preventDefault(); });
    document.addEventListener('keydown', function(e) {
        if ((e.ctrlKey || e.metaKey) && ['c','C','x','X','a','A','u','U'].includes(e.key)) {
            if (e.target.tagName !== 'TEXTAREA' && e.target.tagName !== 'INPUT') {
                e.preventDefault();
            }
        }
    });
    </script>
    <style>
    .stApp {
        background: #e2e8f0;
        color: #000000;
    }
    .yasal-uyari-bandi {
        margin-top: 16px;
        padding: 12px 18px;
        background: #f8fafc;
        border: 1.5px solid #334155;
        border-radius: 12px;
        color: #0f172a;
        font-size: 0.85rem;
        font-weight: 700;
        text-align: center;
        line-height: 1.5;
        -webkit-user-select: none;
        user-select: none;
    }
    div.stButton > button {
        font-weight: 800;
        font-size: 1.0rem;
        border-radius: 12px;
        padding: 0.6rem 1.0rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ==============================================================================
# KENAR ÇUBUĞU: YAZILIM GELİŞTİRİCİ GİRİŞ, ÇIKIŞ VE YÖNETİM PANELİ
# ==============================================================================
with st.sidebar:
    st.markdown("### 🔐 Yazılım Geliştirici Paneli")

    if not st.session_state.gelistirici_yetkisi:
        st.caption("İçerik güncellemek veya silmek için geliştirici girişi yapın. Çıkış yapıldığında yönetim paneli gizlenir.")
        girilen_sifre = st.text_input("Geliştirici Şifresi", type="password", placeholder="Şifreyi giriniz...")
        if st.button("Giriş Yap", use_container_width=True):
            if girilen_sifre == GELISTIRICI_SIFRESI:
                st.session_state.gelistirici_yetkisi = True
                st.rerun()
            else:
                st.error("Hatalı şifre!")
    else:
        st.success("Geliştirici Oturumu Aktif")
        if st.button("🚪 Çıkış Yap (İşlemleri Gizle)", use_container_width=True):
            st.session_state.gelistirici_yetkisi = False
            st.rerun()

        st.divider()
        st.markdown("### 📖 Word / Metin Alanı")
        st.info("Üstteki numarasız kısımlar tek seferde birlikte görünür; metinde harf veya numara değişikliği yapılmaz.")

        k_sayac = st.session_state.taslak_sayaci

        yeni_sure = st.text_area(
            "Metni Yapıştırın:",
            value=st.session_state.ham_sure,
            height=220,
            key=f"sure_alan_{k_sayac}",
            placeholder="Word'den kopyaladığınız metni buraya yapıştırın...",
        )

        st.markdown("### 📚 Kaynak Bölümü")
        yeni_kaynak = st.text_input(
            "Kaynak (Nasıl yazılırsa öyle görünür):",
            value=st.session_state.ham_kaynak,
            key=f"kaynak_alan_{k_sayac}",
            placeholder="Örn: Yâsin Sûre-i Şerîf'i",
        )

        st.markdown("### ⚡ Kayar Yazı Hız Ayarı")
        secilen_mod = st.radio(
            "Hız Seviyesi Seçin:",
            options=["Hızlı", "Orta", "Yavaş"],
            index=["Hızlı", "Orta", "Yavaş"].index(st.session_state.hiz_modu),
            horizontal=True,
            key=f"hiz_mod_{k_sayac}",
        )
        if secilen_mod != st.session_state.hiz_modu:
            hiz_modunu_uygula(secilen_mod)
            st.rerun()

        secilen_hiz = st.number_input(
            "Geçiş Süresi (Saniye):",
            min_value=1.0,
            max_value=600.0,
            value=float(st.session_state.gecis_suresi),
            step=1.0,
            key=f"hiz_alan_{k_sayac}",
        )

        col_yeni, col_guncelle = st.columns(2)

        with col_yeni:
            if st.button("📥 Yeni Yükle", type="primary", use_container_width=True):
                hazir_ayetler = sure_ayetlerini_hazirla(yeni_sure)
                if hazir_ayetler:
                    verileri_tamamen_sifirla(yetki_durumu_korunsun=True)
                    st.session_state.ham_sure = yeni_sure
                    st.session_state.ham_kaynak = yeni_kaynak.strip()
                    st.session_state.ayetler = hazir_ayetler
                    st.session_state.gecis_suresi = float(secilen_hiz)
                    st.session_state.oynatiliyor = True
                    st.session_state.akis_anahtari = 1
                    st.success(f"Yeni metin yüklendi ({len(hazir_ayetler)} bölüm).")
                    time.sleep(0.3)
                    st.rerun()
                else:
                    st.warning("Lütfen geçerli bir metin yapıştırın.")

        with col_guncelle:
            if st.button("🔄 Güncelle", use_container_width=True):
                hazir_ayetler = sure_ayetlerini_hazirla(yeni_sure)
                if hazir_ayetler:
                    st.session_state.ham_sure = yeni_sure
                    st.session_state.ham_kaynak = yeni_kaynak.strip()
                    st.session_state.ayetler = hazir_ayetler
                    st.session_state.gecis_suresi = float(secilen_hiz)
                    st.session_state.oynatiliyor = True
                    st.session_state.akis_anahtari = 1
                    st.success("Metin ve kaynak güncellendi.")
                    time.sleep(0.3)
                    st.rerun()
                else:
                    st.warning("Güncellenecek metin boş olamaz.")

        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🗑️ Sil ve Tamamen Sıfırla", use_container_width=True):
            verileri_tamamen_sifirla(yetki_durumu_korunsun=True)
            st.success("Metin, kaynak ve bellek verileri silindi.")
            time.sleep(0.3)
            st.rerun()

    st.markdown("---")
    st.info(
        "💡 *Not:* Bu web uygulaması ücretsiz sunucularda barındırılmaktadır. "
        "Uzun süre işlem yapılmadığında uygulama uyku moduna geçebilir "
        "(ekranda 'Zzzz' simgesi çıkabilir).\n\n"
        "💤 Eğer böyle bir ekranla karşılaşırsanız, ekranda beliren mavi renkli "
        "*'Yes, get this app back up!'* butonuna tıklayın ve uygulamanın "
        "yeniden uyanması için 15-30 saniye bekleyin."
    )

# ==============================================================================
# ANA EKRAN ÜST BAŞLIK, KULLANICI DURDUR/DEVAM KONTROLÜ VE GELİŞTİRİCİ PANELİ
# ==============================================================================
st.markdown("<h2 style='color:#0f172a; font-weight:900; margin-bottom:0.5rem;'>📖 Sure ve Ayet Akış Ekranı</h2>", unsafe_allow_html=True)

k_col1, k_col2, k_col3 = st.columns([1.3, 1.3, 3.4])
with k_col1:
    if st.button("⏸️ Ayeti Durdur", use_container_width=True, disabled=not bool(st.session_state.ayetler)):
        st.session_state.oynatiliyor = False
        st.session_state.akis_anahtari += 1
        st.rerun()
with k_col2:
    if st.button("▶ Devam Et", type="primary", use_container_width=True, disabled=not bool(st.session_state.ayetler)):
        st.session_state.oynatiliyor = True
        st.session_state.akis_anahtari += 1
        st.rerun()
with k_col3:
    durum_metni = "Akış Yayında (Sürekli Çevrim)" if st.session_state.oynatiliyor else "Ayet Durduruldu"
    st.markdown(
        f"<div style='padding-top:10px; font-weight:800; color:#0f172a;'>Durum: <b>{durum_metni}</b></div>",
        unsafe_allow_html=True,
    )

if st.session_state.gelistirici_yetkisi:
    st.markdown("<br>", unsafe_allow_html=True)
    hiz_col1, hiz_col2, hiz_col3, hiz_col4 = st.columns([1.2, 1.2, 1.2, 2.4])
    with hiz_col1:
        if st.button("⚡ Hızlı (60 sn)", use_container_width=True, type="primary" if st.session_state.hiz_modu == "Hızlı" else "secondary"):
            hiz_modunu_uygula("Hızlı")
            st.rerun()
    with hiz_col2:
        if st.button("⚖️ Orta (200 sn)", use_container_width=True, type="primary" if st.session_state.hiz_modu == "Orta" else "secondary"):
            hiz_modunu_uygula("Orta")
            st.rerun()
    with hiz_col3:
        if st.button("🐢 Yavaş (360 sn)", use_container_width=True, type="primary" if st.session_state.hiz_modu == "Yavaş" else "secondary"):
            hiz_modunu_uygula("Yavaş")
            st.rerun()
    with hiz_col4:
        st.markdown(
            f"<div style='padding-top:10px; font-weight:800; color:#0f172a;'>Aktif Süre Modu: <b>{st.session_state.hiz_modu}</b> ({int(st.session_state.gecis_suresi)} saniye)</div>",
            unsafe_allow_html=True,
        )

    btn1, btn2, btn3 = st.columns([1.2, 1.2, 3.6])
    with btn1:
        if st.button("▶️ Baştan Yayına Al", type="primary", use_container_width=True, disabled=not bool(st.session_state.ayetler)):
            st.session_state.oynatiliyor = True
            st.session_state.akis_anahtari = 1
            st.rerun()
    with btn2:
        if st.button("⏭️ Sonraki", use_container_width=True, disabled=not bool(st.session_state.ayetler)):
            st.session_state.akis_anahtari += 100000
            st.rerun()
    with btn3:
        st.markdown(
            f"<div style='padding-top:10px; font-weight:800; color:#334155;'>Toplam Bölüm: <b>{len(st.session_state.ayetler)}</b></div>",
            unsafe_allow_html=True,
        )

# ==============================================================================
# TARAYICI TABANLI KESİNTİSİZ KAYAN AYET SAHNESİ VE KUM SAATİ
# ==============================================================================
ayetler_json = json.dumps(st.session_state.ayetler, ensure_ascii=False)
kaynak_json = json.dumps(kaynak_etiketi_olustur(st.session_state.ham_kaynak), ensure_ascii=False)
gecis_sn = float(st.session_state.gecis_suresi)
anim_sn = float(st.session_state.animasyon_suresi)
oynatiliyor_js = "true" if st.session_state.oynatiliyor else "false"
gelistirici_js = "true" if st.session_state.gelistirici_yetkisi else "false"
akis_key = int(st.session_state.akis_anahtari)

sahne_html = f"""
<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<style>
  * {{
    box-sizing: border-box;
    -webkit-user-select: none;
    user-select: none;
  }}
  body {{
    margin: 0;
    padding: 6px 2px;
    background: transparent;
    font-family: 'Segoe UI', Arial, sans-serif;
    color: #000000;
  }}
  .ana-grid {{
    display: grid;
    grid-template-columns: 3.4fr 1.6fr;
    gap: 20px;
    align-items: stretch;
  }}
  @media (max-width: 900px) {{
    .ana-grid {{
      grid-template-columns: 1fr;
    }}
  }}
  .sahne-kapsayici {{
    background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
    border: 3px solid #0f172a;
    border-radius: 20px;
    padding: 28px 28px 20px 28px;
    min-height: 410px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    box-shadow: 0 14px 32px rgba(15, 23, 42, 0.14);
  }}
  .ayet-orta-alan {{
    flex: 1;
    max-height: 295px;
    overflow-y: auto;
    display: flex;
    align-items: center;
    justify-content: center;
    text-align: center;
    padding: 12px 10px;
    width: 100%;
  }}
  @keyframes yukariKayGir {{
    0% {{
      opacity: 0;
      transform: translateY(45px);
    }}
    100% {{
      opacity: 1;
      transform: translateY(0px);
    }}
  }}
  .kayar-ayet-metni {{
    font-size: clamp(1.35rem, 2.2vw, 2.4rem);
    font-weight: 900;
    color: #000000;
    line-height: 1.45;
    letter-spacing: 0.4px;
    width: 100%;
    white-space: pre-line;
    word-break: break-word;
    overflow-wrap: break-word;
    animation: yukariKayGir {anim_sn}s cubic-bezier(0.22, 1, 0.36, 1) forwards;
  }}
  .sahne-alt-bar {{
    border-top: 2px solid #cbd5e1;
    padding-top: 14px;
    margin-top: 12px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
  }}
  .alt-bilgi-etiketi {{
    font-size: 0.95rem;
    font-weight: 800;
    color: #334155;
  }}
  .kaynak-rozeti {{
    background: #0f172a;
    color: #ffffff;
    padding: 7px 18px;
    border-radius: 999px;
    font-size: 0.92rem;
    font-weight: 800;
  }}
  .kum-saati-kutu {{
    background: linear-gradient(180deg, #ffffff 0%, #f1f5f9 100%);
    border: 3px solid #0f172a;
    border-radius: 20px;
    min-height: 410px;
    padding: 24px 20px;
    display: flex;
    flex-direction: row;
    justify-content: center;
    align-items: center;
    gap: 18px;
    box-shadow: 0 14px 32px rgba(15, 23, 42, 0.12);
  }}
  .kum-saati-sol {{
    display: flex;
    flex-direction: column;
    align-items: center;
    flex-shrink: 0;
  }}
  .hourglass {{
    position: relative;
    width: 82px;
    height: 140px;
    border-top: 8px solid #0f172a;
    border-bottom: 8px solid #0f172a;
    border-radius: 8px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    align-items: center;
  }}
  .hourglass-active {{
    animation: kumSaatiTersDon 6s ease-in-out infinite;
  }}
  .hg-top, .hg-bottom {{
    width: 68px;
    height: 60px;
    border: 3px solid #334155;
    position: relative;
    overflow: hidden;
    background: rgba(15, 23, 42, 0.04);
  }}
  .hg-top {{
    border-radius: 4px 4px 34px 34px;
    border-bottom: none;
  }}
  .hg-bottom {{
    border-radius: 34px 34px 4px 4px;
    border-top: none;
  }}
  .sand-top {{
    position: absolute;
    bottom: 0;
    left: 0;
    width: 100%;
    height: 85%;
    background: linear-gradient(180deg, #d97706, #92400e);
  }}
  .hourglass-active .sand-top {{
    animation: ustKumAzal 3s linear infinite;
  }}
  .sand-bottom {{
    position: absolute;
    bottom: 0;
    left: 0;
    width: 100%;
    height: 15%;
    background: linear-gradient(180deg, #f59e0b, #b45309);
  }}
  .hourglass-active .sand-bottom {{
    animation: altKumDol 3s linear infinite;
  }}
  .sand-stream {{
    position: absolute;
    top: 58px;
    left: 50%;
    transform: translateX(-50%);
    width: 4px;
    height: 0px;
    background: #d97706;
    z-index: 5;
  }}
  .hourglass-active .sand-stream {{
    height: 64px;
    animation: kumAkisi 0.4s linear infinite;
  }}
  @keyframes ustKumAzal {{
    0% {{ height: 90%; }}
    82% {{ height: 5%; }}
    100% {{ height: 5%; }}
  }}
  @keyframes altKumDol {{
    0% {{ height: 5%; }}
    82% {{ height: 90%; }}
    100% {{ height: 90%; }}
  }}
  @keyframes kumAkisi {{
    0% {{ opacity: 0.65; }}
    50% {{ opacity: 1; }}
    100% {{ opacity: 0.65; }}
  }}
  @keyframes kumSaatiTersDon {{
    0%, 80% {{ transform: rotate(0deg); }}
    90%, 100% {{ transform: rotate(180deg); }}
  }}
  .saat-durum-yazi {{
    margin-top: 16px;
    font-weight: 900;
    font-size: 0.9rem;
    letter-spacing: 1px;
    color: #0f172a;
    text-align: center;
  }}
  .kum-saati-sag-not {{
    border-left: 2px solid #cbd5e1;
    padding-left: 16px;
    color: #000000;
    font-weight: 900;
    font-size: 1.02rem;
    line-height: 1.5;
  }}
  .kum-saati-ayet-kaynak {{
    display: block;
    margin-top: 8px;
    font-size: 0.86rem;
    font-weight: 800;
    color: #334155;
  }}
</style>
</head>
<body oncontextmenu="return false;">
  <div class="ana-grid">
    <div class="sahne-kapsayici">
      <div class="ayet-orta-alan" id="ayetSahne"></div>
      <div class="sahne-alt-bar">
        <div class="alt-bilgi-etiketi" id="altBilgi"></div>
        <div class="kaynak-rozeti" id="kaynakRozeti"></div>
      </div>
    </div>

    <div class="kum-saati-kutu">
      <div class="kum-saati-sol">
        <div class="hourglass" id="kumSaati">
          <div class="hg-top"><div class="sand-top"></div></div>
          <div class="sand-stream"></div>
          <div class="hg-bottom"><div class="sand-bottom"></div></div>
        </div>
        <div class="saat-durum-yazi" id="saatDurum"></div>
      </div>
      <div class="kum-saati-sag-not">
        Ömrünüz hızlı bir şekilde geçmektedir. Hiç düşünmez misiniz?
        <span class="kum-saati-ayet-kaynak">(Yasin Suresi, 68. Ayet)</span>
      </div>
    </div>
  </div>

  <script>
    const ayetler = {ayetler_json};
    const kaynakMetni = {kaynak_json};
    const gecisSn = Math.max(1, Math.round({gecis_sn}));
    const oynatiliyor = {oynatiliyor_js};
    const gelistiriciAktif = {gelistirici_js};
    const akisKey = {akis_key};

    const STORAGE_KEY = "sure_akis_durum_v8";

    function imzaOzetOlustur(dizi) {{
      if (!Array.isArray(dizi) || dizi.length === 0) return "0:0";
      const birlesik = dizi.join("\\n");
      const ilk = birlesik.slice(0, 24);
      const son = birlesik.slice(-24);
      return `${{dizi.length}}:${{birlesik.length}}:${{ilk}}:${{son}}`;
    }}

    function durumOku() {{
      try {{
        if (window.sessionStorage) {{
          const ss = window.sessionStorage.getItem(STORAGE_KEY);
          if (ss) return JSON.parse(ss);
        }}
      }} catch (e) {{}}
      try {{
        if (window.name && window.name.startsWith(STORAGE_KEY + ":")) {{
          return JSON.parse(window.name.slice((STORAGE_KEY + ":").length));
        }}
      }} catch (e) {{}}
      return null;
    }}

    function durumYaz(veri) {{
      const dizge = JSON.stringify(veri);
      try {{
        if (window.sessionStorage) {{
          window.sessionStorage.setItem(STORAGE_KEY, dizge);
        }}
      }} catch (e) {{}}
      try {{
        window.name = STORAGE_KEY + ":" + dizge;
      }} catch (e) {{}}
    }}

    const listeImzasi = imzaOzetOlustur(ayetler);
    const onceki = durumOku();

    let indeks = 0;
    let kalanSn = gecisSn;

    if (onceki && onceki.imza === listeImzasi && ayetler.length > 0 && akisKey !== 1) {{
      indeks = Math.min(Math.max(0, onceki.indeks || 0), ayetler.length - 1);
      kalanSn = (typeof onceki.kalanSn === "number" && onceki.kalanSn > 0) ? onceki.kalanSn : gecisSn;
    }}

    let donguTimer = null;

    const sahneEl = document.getElementById("ayetSahne");
    const altBilgiEl = document.getElementById("altBilgi");
    const kaynakRozetiEl = document.getElementById("kaynakRozeti");
    const kumSaatiEl = document.getElementById("kumSaati");
    const saatDurumEl = document.getElementById("saatDurum");

    kaynakRozetiEl.textContent = "📜 " + kaynakMetni;

    function boyutAyarla(divEl, metin) {{
      const uzunluk = metin.length;
      if (uzunluk > 550) {{
        divEl.style.fontSize = "1.15rem";
      }} else if (uzunluk > 350) {{
        divEl.style.fontSize = "1.35rem";
      }} else if (uzunluk > 200) {{
        divEl.style.fontSize = "1.6rem";
      }} else if (uzunluk > 90) {{
        divEl.style.fontSize = "1.95rem";
      }} else {{
        divEl.style.fontSize = "2.35rem";
      }}
    }}

    function kaydet() {{
      durumYaz({{
        imza: listeImzasi,
        indeks: indeks,
        kalanSn: kalanSn,
        oynatiliyor: oynatiliyor
      }});
    }}

    function renderAyet(idx, animasyonVer = true) {{
      if (!ayetler || ayetler.length === 0) {{
        sahneEl.innerHTML = '<div class="kayar-ayet-metni" style="font-size:1.7rem;">Veri yok — Metin yüklenmedi</div>';
        altBilgiEl.textContent = gelistiriciAktif ? "Sol menüden metin yükleyin" : kaynakMetni;
        kumSaatiEl.classList.remove("hourglass-active");
        saatDurumEl.textContent = "Durdu";
        return;
      }}

      sahneEl.innerHTML = "";
      const div = document.createElement("div");
      div.className = "kayar-ayet-metni";
      if (!animasyonVer) {{
        div.style.animation = "none";
      }}
      div.textContent = ayetler[idx];
      boyutAyarla(div, ayetler[idx]);
      sahneEl.appendChild(div);

      if (oynatiliyor) {{
        kumSaatiEl.classList.add("hourglass-active");
        saatDurumEl.textContent = "Zaman akıyor";
      }} else {{
        kumSaatiEl.classList.remove("hourglass-active");
        saatDurumEl.textContent = "Durdu";
      }}

      renderBilgi();
      kaydet();
    }}

    function renderBilgi() {{
      if (!ayetler || ayetler.length === 0) return;
      if (!gelistiriciAktif) {{
        altBilgiEl.textContent = kaynakMetni;
        return;
      }}
      const durum = oynatiliyor ? `Çevrimde • Sonraki: ${{kalanSn}} sn` : "Duraklatıldı";
      altBilgiEl.textContent = `${{durum}} • ${{indeks + 1}} / ${{ayetler.length}}`;
    }}

    function adimTick() {{
      if (!oynatiliyor || !ayetler || ayetler.length === 0) return;

      if (kalanSn > 1) {{
        kalanSn -= 1;
        renderBilgi();
        kaydet();
      }} else {{
        indeks = (indeks + 1) % ayetler.length;
        kalanSn = gecisSn;
        renderAyet(indeks, true);
      }}
    }}

    if (donguTimer) {{
      clearInterval(donguTimer);
      donguTimer = null;
    }}

    if (akisKey === 1 && ayetler.length > 0) {{
      indeks = 0;
      kalanSn = gecisSn;
      renderAyet(0, true);
    }} else if (akisKey >= 100000 && ayetler.length > 0) {{
      indeks = (indeks + 1) % ayetler.length;
      kalanSn = gecisSn;
      renderAyet(indeks, true);
    }} else if (ayetler.length > 0) {{
      renderAyet(indeks, oynatiliyor);
    }} else {{
      renderAyet(0, false);
    }}

    if (oynatiliyor && ayetler.length > 0) {{
      donguTimer = setInterval(adimTick, 1000);
    }}
  </script>
</body>
</html>
"""

components.html(sahne_html, height=450, scrolling=False)

# ==============================================================================
# YASAL KORUMA VE SORUMLULUK REDDİ BANDI
# ==============================================================================
st.markdown(
    """
    <div class="yasal-uyari-bandi">
        Bu kod bilgi amaçlıdır; kopyalanamaz, çoğaltılamaz ve ticareti yapılamaz. Yazılım geliştiricisinin hiçbir sorumluluğu yoktur.
    </div>
    """,
    unsafe_allow_html=True,
)