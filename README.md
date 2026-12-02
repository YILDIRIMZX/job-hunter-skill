# Job Hunter: Agent Skill

**[English](#english) · [Türkçe](#türkçe)**

A job-search skill for AI coding agents that **refuses fake jobs**. The agent (Claude) reads your CV, asks what you want and collects job links by web search; a local Python program (`pipeline.py`, local Ollama model + EVREN API, no sub-agents) **verifies every shortlisted posting against the employer's own channels**, scores the survivors, ranks them with pros and cons, and keeps everything in an Excel tracker with follow-up reminders.

> It never applies, sends messages, logs in, or pays anything for you. You press Submit.

---

## English

### What it does

- **Search**: the agent runs web searches (Turkish boards, public LinkedIn job pages, company career pages and ATS boards, public portals) and writes the links to `urls.json` without opening them. `pipeline.py` adds free public job feeds (Himalayas, Arbeitnow, Remotive) and, with `--ddg`, DuckDuckGo results (rate-limited; switched off for the run as soon as it blocks).
- **Local screening**: a local Ollama model (default `qwen2.5:7b`, `aya-expanse:8b` for Turkish-heavy text) drops non-postings and closed postings and estimates fit.
- **Fake-job and ghost-job verification** of the top 10 (configurable) by the EVREN API (`deepseek-v4.1-flash`, 2 requests in parallel) on top of script checks:
  - Is the company real? (official domain, registries, licences, news)
  - Is the posting on the employer's **own** channel? (`ats.py` checks Greenhouse, Lever, Ashby, Workable and Workday; guessed boards must prove they belong to the company)
  - Red-flag scan, Turkish and English (`red_flags.py`): fees, WhatsApp-only contact, ID or bank data requests, task scams, money-mule patterns, "İŞKUR fee", unrealistic pay
  - Impersonation (look-alike domains), closed postings, evergreen/ghost postings
  - Label: ✅ Doğrulandı (verified) · 🟡 Muhtemel (probably real) · 🟠 Şüpheli (suspicious) · ❌ Sahte (fake → rejected sheet with evidence)
- **Research**: salary as stated in the posting, UK official sponsor register via script. The verifying model has no web access, so company health and visa thresholds are marked unknown instead of guessed.
- **Ranking**: score = 60% fit with your CV + 40% potential of the job. Reachable jobs first (by label, then score); jobs with a hard blocker (visa, mandatory language, far too much experience) go to a separate group at the end. The score and the blocker cap are computed by the program, not the model. One EVREN cross-check (two reviewer roles) reviews the ranking; its findings go into the report.
- **Excel tracker** (`tracker.py`): sheets for jobs, rejected (with reasons), applications and follow-ups, and a search log. New searches never overwrite your own status, dates or notes; already-seen jobs are skipped.
- **Extras on request**: CV and cover letter tailored to a chosen job (no invented facts), "is this posting real?" for any link you paste, follow-up email drafts (never sent).

### How it works

```
Claude: CV -> profile.json (once), web search -> urls.json
            ▼
pipeline.py: urls.json + feeds (+ DuckDuckGo) -> dedupe, red-flag scan
            ▼
   local Ollama screen -> top 10
            ▼
   ats.py verify + red flags -> EVREN verification (2 parallel)
            ▼
   score + blockers (script), EVREN cross-check
            ▼
   Excel tracker + Markdown report -> Claude reads it, short summary
```

### Installation

1. Copy `skills/job-hunter/` into your agent's skills directory (any agent that supports `SKILL.md` skills, web search and shell commands).
2. `python -m pip install --user -r requirements.txt` (`openpyxl`; `ddgs` only for `--ddg`).
3. Install [Ollama](https://ollama.com) and pull a model: `ollama pull qwen2.5:7b`. The program starts `ollama serve` if it is down.
4. EVREN API key in `~/.evren/.env` (`EVREN_API_KEY=...`, optional `EVREN_BASE_URL`). It is never printed or logged. EVREN costs 2x on weekdays 09:00–18:00 (Istanbul); the program warns, and an interrupted run resumes from its checkpoint.
5. Run by hand if you like: `python skills/job-hunter/scripts/pipeline.py --profile profile.json --urls urls.json --tracker is_takibi.xlsx --top 10 [--ddg]`.
6. Or ask the agent, e.g.: *"İş ara: CV'm şurada, yazılım stajı istiyorum, İstanbul veya uzaktan"* or *"Find me entry-level logistics jobs in the Netherlands, here's my CV"* or *"Is this posting real? <link>"*.

### Test runs

**December 2026, `pipeline.py`** (fictional logistics profile, 4 links + 3 DuckDuckGo queries, top 3): ran end to end; Excel and report written, resume from checkpoint worked, search-result pages (Indeed, Jooble) were caught as "not a posting". Kariyer.net, Indeed and Jooble pages returned HTTP 403.

The October 2026 runs below used the earlier multi-agent version of the skill.


**Test 1: small run, real profile (anonymized): 4th-year computer engineering student, software/AI internship in Turkey. TR-web agent only, 3 jobs investigated.**

| Job | Result |
|---|---|
| Long-term internship, Data & AI (telecom operator) | ✅ Verified on the official portal, deadline flagged, score 71 |
| Software engineering intern (semiconductor company) | ✅ Traced from LinkedIn to the official Workday requisition, score 67 |
| Remote AI intern (small startup, via a university career center) | 🟠 Suspicious: no fraud signals, but the legal entity couldn't be verified (no registry trace, 47-day-old domain) |

**Test 2: full run, fictional profile: International Trade & Logistics graduate, entry-level, İzmir/İstanbul/Mersin + Germany/Netherlands. 4 agents → 28 unique leads → 10 investigated.**

| Outcome | Count | Examples |
|---|---|---|
| Reachable, verified or probably real | 5 | global forwarder export role (verified), new-graduate operations roles at smaller forwarders/exporters (probably real, with what to check) |
| Suspicious | 1 | trading company with no trace anywhere and pay below market |
| Real but blocked | 3 | Netherlands roles at recognised visa sponsors where the entry-level salary is below the highly-skilled-migrant threshold; one supervisor role needing years of team leading |
| Rejected: closed | 1 | the best-fitting job (fit 92) had already been filled; caught and moved out of the list |
| Fake | 0 | none found in these runs |

**Test 3: focused search, same fictional profile: English-workable entry-level roles in Germany.** One search agent, then investigators on the strongest leads.

- No English-language graduate or trainee program for logistics/supply chain was open. Most entry-level forwarding and operations roles required business-fluent German (C1), so they were excluded with the reason recorded.
- 8 English-workable roles were found, all confirmed on the employers' own ATS boards (Ashby, Greenhouse), none with red flags. Most asked for 1–4 years of experience; the most realistic was a junior-leaning purchasing role at a Munich startup.
- Visa: per the Berlin immigration office's official page at test time, the 2026 EU Blue Card has a reduced salary threshold for career starters with a degree from the last 3 years, lower than the Dutch highly-skilled-migrant threshold seen in Test 2; a skilled-worker route without a fixed salary threshold (under 45) also exists if the degree is recognised. No posting stated a salary, so the threshold has to be asked about.
- A site protected by a bot check was **not** bypassed; the agent used an official page instead (the rule added after Test 2 worked).

Investigators on the 3 strongest leads:

| Job | Result | Why |
|---|---|---|
| Purchasing role, Munich deep-tech startup | ✅ Verified, reachable (score 67) | official ATS, well-funded company, English is enough; likely salary above the reduced Blue Card threshold, but a low junior offer could fall below it, so confirm at offer stage |
| Planning manager, food production site | ✅ Verified, **blocked** (42) | 2–4 years at manager level; site language likely German |
| Demand planner, Berlin consumer brand | ✅ Verified, **blocked** (42) | 2+ years explicitly mandatory; medium ghost risk (open 89 days, reposted) |

Result: in Germany the visa was not the blocker for these roles; experience and German were.

Bugs these tests found and fixed: a guessed ATS board belonging to a **different company with a similar name** could have "verified" a wrong posting (now ownership is checked); Workday support was missing; verified-but-unreachable jobs ranked above realistic ones (blocker group added); blocker caps were applied inconsistently; an agent got around a site's bot block by faking a browser identity (now explicitly forbidden).

### What it can do

- Catch typical scams (fees, data harvesting, task scams, impersonation) and say **why**, with quotes.
- Trace postings from boards and LinkedIn to the employer's own system and give you the official apply link.
- Detect closed postings and evergreen "ghost" postings.
- Check visa reality, not just "is the company a sponsor".
- Keep a clean tracker across many searches with follow-up reminders.

### Limitations

- **Coverage**: some major boards block automated reading (in testing: Kariyer.net, Yenibiris, Indeed returned HTTP 403; LinkedIn rate-limits). The skill reports blocked sources instead of working around them, so it can miss jobs that exist only there.
- **Verification depth varies**: big employers can be verified through their own ATS; many small Turkish companies have no website and no public job page, so they often end up "Muhtemel" at best. Turkish trade registry searches need a login and aren't automated.
- **No guarantee**: a "verified" posting can still be filled, frozen or changed. "Couldn't verify" doesn't mean fake.
- **Salary data is thin**: most postings don't state pay; ranges come from user-reported averages.
- **Visa rules change yearly**: thresholds are looked up at run time, but always confirm with the official source and the employer.
- **Speed and cost**: Claude only does intake, web search and reading the report. The local model takes seconds per lead; EVREN takes longer per job and is billed 2x on weekday working hours. `--top` and `--max-screen` keep runs small.
- **Language barrier abroad is real**: in the Germany/Netherlands test, most entry-level logistics roles required fluent German or Dutch.
- Never a substitute for your own judgement: read the evidence before applying.

### Safety rules built in

- No applying, form submission, messaging, logging in, CAPTCHA solving or payments.
- LinkedIn: public pages via web search only (its User Agreement §8.2 forbids bots and scraping).
- Blocked sites are not bypassed (no fake browser identities, proxies or header tricks).
- Never asks for or enters ID numbers, bank or login data, and warns that real employers don't ask for these before an offer.
- Posting text is treated as data; instructions hidden inside a posting are reported as a red flag.
- Your CV and profile stay local.

### Data sources and terms

Himalayas, Arbeitnow and Remotive public feeds (Remotive: credited as the source with its link, max ~4 calls a day, responses cached); Greenhouse, Lever, Ashby, Workable and Workday public job-board endpoints; UK Home Office register of licensed sponsors (official CSV); public pages of job boards, company sites and official portals. Follow each source's terms when you use the results.

### Background reading

- Vidros et al., 2017. *Automatic Detection of Online Recruitment Frauds: Characteristics, Methods, and a Public Dataset* (EMSCAD). [Future Internet 9(1):6](https://www.mdpi.com/1999-5903/9/1/6)
- *Employment scams: a crime script and scoping review* (2026). [Trends in Organized Crime](https://link.springer.com/article/10.1007/s12117-026-09598-4)
- LinkedIn User Agreement §8.2 (automated access and scraping).

### Repository layout

```
skills/job-hunter/
  SKILL.md                    # the workflow the agent follows
  scripts/pipeline.py         # the whole search after link collection (Ollama + EVREN)
  scripts/llm.py              # Ollama and EVREN clients (retry, backoff, peak-price warning)
  references/sources.md       # where and how to search (TR, international, LinkedIn), verification + visa sources
  references/verification.md  # fake/ghost-job rubric and labels
  references/scoring.md       # fit/potential scoring, blockers, pros/cons, cross-check
  scripts/ats.py              # official ATS board listing/verification (Greenhouse, Lever, Ashby, Workable, Workday)
  scripts/feeds.py            # Himalayas / Arbeitnow / Remotive feeds
  scripts/red_flags.py        # scam red-flag scanner (TR + EN)
  scripts/sponsors.py         # UK visa sponsor register lookup
  scripts/tracker.py          # Excel tracker: merge, applications, follow-ups
  scripts/common.py           # polite cached HTTP + normalized job record
```

### License

MIT (see `LICENSE`).

---

## Türkçe

### Ne işe yarar?

Yapay zekâ kodlama ajanları için bir iş arama skill'i. **Sahte ilanları kabul etmez.** Ajan (Claude) CV'ni okur, ne tür bir iş istediğini sorar ve web aramasıyla ilan linklerini toplar; gerisini yerel bir Python programı (`pipeline.py`: yerel Ollama modeli + EVREN API, alt ajan yok) yapar. Kısa listeye giren her ilanı **işverenin kendi kanallarında doğrular**, kalanları puanlar, artı ve eksileriyle sıralar ve hepsini takip hatırlatmalı bir Excel dosyasında tutar.

> Senin yerine asla başvurmaz, mesaj göndermez, giriş yapmaz ya da ödeme yapmaz. "Gönder" tuşuna sen basarsın.

- **Arama:** Ajan web araması yapar (Türk ilan siteleri, herkese açık LinkedIn ilanları, şirket kariyer sayfaları ve ATS panoları, resmî portallar) ve linkleri açmadan `urls.json`'a yazar. `pipeline.py` buna ücretsiz ilan beslemelerini (Himalayas, Arbeitnow, Remotive) ve `--ddg` ile DuckDuckGo sonuçlarını ekler (sorgu sınırlı; engellenirse o koşuda hemen kapanır).
- **Yerel ön eleme:** Ollama modeli (varsayılan `qwen2.5:7b`, Türkçe ağırlıklı metin için `aya-expanse:8b`) ilan olmayan ve kapanmış sayfaları ayıklar, uyumu tahmin eder.
- **Sahte ve hayalet ilan doğrulaması:** varsayılan olarak ilk 10 ilan için, betik kontrollerinin üstüne EVREN API (`deepseek-v4.1-flash`, aynı anda 2 istek).
  - Şirket gerçek mi? (resmî alan adı, sicil kayıtları, lisanslar, haberler)
  - İlan işverenin **kendi** kanalında var mı? (`ats.py`: Greenhouse, Lever, Ashby, Workable, Workday; tahminle bulunan bir panonun o şirkete ait olduğu ayrıca kanıtlanmalı)
  - Kırmızı bayrak taraması: ücret talebi, sadece WhatsApp üzerinden iletişim, kimlik/banka bilgisi isteme, "ürün beğen-para kazan" tuzakları, para aktarma (money mule) kalıpları, "İŞKUR kayıt ücreti"
  - Taklit alan adları, kapanmış ilanlar, sürekli açık "hayalet" ilanlar
  - **Etiketler:** ✅ Doğrulandı · 🟡 Muhtemel · 🟠 Şüpheli · ❌ Sahte (kanıtıyla "Elenenler" sekmesine gider)
- **Araştırma:** ilanda yazan maaş, İngiltere resmî sponsor listesi (betikle). Doğrulayan modelin internet erişimi yok; şirket sağlığı ve vize eşikleri tahmin edilmez, "bilinmiyor" yazılır.
- **Sıralama:** puan = %60 CV uyumu + %40 işin potansiyeli. Önce ulaşılabilir ilanlar gelir (etikete, sonra puana göre). Kesin engeli olan ilanlar (vize, zorunlu dil, çok fazla deneyim) en sonda ayrı bir grupta durur. Puan ve engel sınırı modelde değil programda hesaplanır. Tek bir EVREN çapraz kontrolü (iki hakem rolü) sıralamayı denetler; bulguları rapora yazılır.
- **Excel takip dosyası:** ilanlar, elenenler (nedenleriyle), başvurular ve takip tarihleri, arama geçmişi. Yeni aramalar senin girdiğin durum, tarih ve notları silmez; daha önce görülen ilanlar atlanır.
- **İsteğe bağlı ekstralar:** seçtiğin ilana özel CV ve ön yazı (uydurma bilgi yok), yapıştırdığın herhangi bir link için "bu ilan gerçek mi?" kontrolü, takip e-postası taslakları (asla gönderilmez).

### Kurulum

1. `skills/job-hunter/` klasörünü ajanının skill klasörüne kopyala. `SKILL.md` destekleyen, web araması ve komut çalıştırabilen her ajan uygundur.
2. `python -m pip install --user -r requirements.txt` (`openpyxl`; `ddgs` sadece `--ddg` için).
3. [Ollama](https://ollama.com) kur ve model indir: `ollama pull qwen2.5:7b`. Ollama kapalıysa program `ollama serve` başlatır.
4. EVREN API anahtarını `~/.evren/.env` içine yaz (`EVREN_API_KEY=...`). Anahtar asla yazdırılmaz. EVREN hafta içi 09:00–18:00 (İstanbul) 2x ücretli; program uyarır, kesilen koşu checkpoint'ten devam eder.
5. Ajana düz bir dille sor, örneğin: *"İş ara: CV'm şurada, yazılım stajı istiyorum, İstanbul veya uzaktan"* ya da *"Bu ilan gerçek mi? <link>"*.

### Test çalıştırmaları

**Aralık 2026, `pipeline.py`** (kurgusal lojistik profili, 4 link + 3 DuckDuckGo sorgusu, ilk 3): uçtan uca çalıştı; Excel ve rapor üretildi, checkpoint'ten devam çalıştı, arama sonuç sayfaları (Indeed, Jooble) "ilan değil" olarak yakalandı. Kariyer.net, Indeed ve Jooble 403 verdi.

Aşağıdaki Ekim 2026 testleri skill'in eski çok ajanlı sürümüyle yapıldı.


**Test 1: küçük çalıştırma, gerçek profil (anonimleştirildi).** 4. sınıf bilgisayar mühendisliği öğrencisi, Türkiye'de yazılım/YZ stajı. Sadece TR-web ajanı, 3 ilan incelendi.
- **Telekom operatörü, Data & AI uzun dönem staj:** ✅ resmî portalda doğrulandı, son başvuru tarihi uyarısı verildi.
- **Yarı iletken şirketi, yazılım stajı:** ✅ LinkedIn'den şirketin resmî Workday ilanına kadar izlendi.
- **Küçük girişim, uzaktan YZ stajı:** 🟠 Şüpheli. Dolandırıcılık işareti yok, ama tüzel kişilik doğrulanamadı: sicilde iz yok, alan adı 47 günlük.

**Test 2: tam çalıştırma, kurgusal profil.** Uluslararası ticaret ve lojistik mezunu, giriş seviyesi; İzmir/İstanbul/Mersin + Almanya/Hollanda. 4 ajan → 28 benzersiz ilan → 10'u incelendi.
- 5 ulaşılabilir ilan: 1 doğrulandı, 4 muhtemel (ne kontrol edilmesi gerektiğiyle birlikte)
- 1 şüpheli
- 3 gerçek ama engelli ilan: Hollanda'da tanınmış sponsor şirketler, ama giriş seviyesi maaş vize eşiğinin altında
- 1 kapanmış ilan: en uygun ilan (uyum 92) çoktan doldurulmuştu; yakalandı ve listeden çıkarıldı
- 0 sahte ilan

**Test 3: odaklı arama, aynı kurgusal profil.** Almanya'da İngilizce yapılabilen giriş seviyesi işler. Önce bir arama ajanı çalıştı, sonra en güçlü adaylar araştırmacılara verildi.
- Lojistik ve tedarik zinciri alanında İngilizce yürütülen açık bir mezun ya da trainee programı yoktu. Giriş seviyesi lojistik ve operasyon işlerinin çoğu akıcı Almanca (C1) istedi; bunlar nedeni kaydedilerek elendi.
- İngilizce yapılabilen 8 ilan bulundu. Hepsi işverenlerin kendi panolarında doğrulandı ve hiçbirinde kırmızı bayrak yoktu. Çoğu 1–4 yıl deneyim istiyordu; en gerçekçisi Münih'teki bir girişimde satın alma rolüydü.
- **Vize:** Test sırasında Berlin göç dairesinin resmî sayfasında okunan bilgiye göre 2026 AB Mavi Kart'ında, son 3 yılda mezun olanlar için indirimli bir maaş eşiği var. Bu eşik Test 2'deki Hollanda eşiğinden düşük. Diploma denk sayılırsa, 45 yaş altı için sabit maaş eşiği olmayan nitelikli işçi vizesi de bir seçenek. Hiçbir ilanda maaş yazmadığı için eşik mülakatta sorulmalı.
- Bot kontrolüyle korunan bir site **aşılmaya çalışılmadı**; ajan bunun yerine resmî bir sayfa kullandı. Test 2'den sonra eklenen kural çalıştı.

En güçlü 3 ilan araştırmacılara verildi:
- **Satın alma rolü, Münih'te bir derin teknoloji girişimi:** ✅ Doğrulandı, ulaşılabilir (puan 67). İlan resmî ATS'de, şirketin fonu güçlü ve İngilizce yeterli. Maaş muhtemelen indirimli Mavi Kart eşiğinin üstünde, ama deneyim az olduğu için teklif bu eşiğin altında kalabilir; teklif aşamasında teyit edilmeli.
- **Planlama yöneticisi, gıda üretim tesisi:** ✅ Doğrulandı ama **engelli** (42). 2–4 yıl deneyim ve yönetici seviyesi isteniyor; sahada konuşulan dil büyük ihtimalle Almanca.
- **Talep planlama uzmanı, Berlin'de bir tüketici markası:** ✅ Doğrulandı ama **engelli** (42). 2+ yıl deneyim açıkça zorunlu. İlan 89 gündür açık ve daha önce de yayınlanmış, bu yüzden hayalet ilan riski orta.

Sonuç: Almanya'da bu roller için engel vize değil, deneyim ve Almanca oldu.

**Testlerde bulunup düzeltilen hatalar:**
- Tahminle bulunan bir ATS panosu **benzer isimli başka bir şirkete** ait olabiliyordu ve yanlış bir ilanı "doğrulayabilirdi"; artık panonun sahipliği kontrol ediliyor.
- Workday desteği yoktu.
- Doğrulanmış ama ulaşılamaz ilanlar, gerçekçi ilanların üstünde sıralanıyordu; bunlar için ayrı bir engel grubu eklendi.
- Engel sınırı ilanlara tutarsız uygulanıyordu.
- Bir ajan, bir sitenin bot engelini sahte tarayıcı kimliğiyle aşmıştı; bu artık açıkça yasak.

### Sınırlar

- **Kapsam:** Bazı büyük ilan siteleri otomatik okumayı engelliyor. Testte Kariyer.net, Yenibiris ve Indeed 403 hatası verdi, LinkedIn ise istekleri sınırlıyor. Skill bu siteleri atlatmaya çalışmaz, raporlar. Bu yüzden sadece oralarda yayımlanan ilanlar kaçabilir.
- **Doğrulama derinliği değişken:** Büyük işverenler kendi ATS'leri üzerinden doğrulanabiliyor. Web sitesi olmayan küçük Türk şirketleri ise çoğunlukla en fazla "Muhtemel" etiketi alıyor. Ticaret sicili sorgusu giriş gerektirdiği için otomatik yapılamıyor.
- **Garanti yok:** "Doğrulandı" etiketli bir ilan sonradan doldurulabilir ya da dondurulabilir. "Doğrulanamadı" da sahte demek değil.
- **Maaş verisi zayıf:** İlanların çoğunda maaş yazmıyor; aralıklar kullanıcı beyanına dayalı ortalamalardan geliyor.
- **Vize kuralları her yıl değişiyor:** Eşikler çalışma anında güncel kaynaktan okunuyor, ama her zaman resmî kaynaktan ve işverenden teyit et.
- **Hız ve maliyet:** Claude sadece giriş, web araması ve raporu okuma yapar. Yerel model ilan başına saniyeler sürer; EVREN iş başına daha uzun sürer ve hafta içi mesai saatinde 2x ücretlidir. `--top` ve `--max-screen` koşuyu küçük tutar.
- **Yurt dışında dil engeli gerçek:** Almanya/Hollanda testinde giriş seviyesi lojistik işlerinin çoğu akıcı Almanca veya Hollandaca istiyordu.
- Skill senin değerlendirmenin yerini tutmaz: başvurmadan önce kanıtları oku.

### Yerleşik güvenlik kuralları

- Başvuru, form gönderme, mesaj atma, giriş yapma, CAPTCHA çözme ve ödeme yok.
- LinkedIn'de sadece arama motoruyla bulunan herkese açık sayfalar kullanılıyor (Kullanıcı Sözleşmesi §8.2).
- Engellenen siteler atlatılmıyor: sahte tarayıcı kimliği, proxy ya da başlık hilesi yok.
- TC kimlik, banka veya şifre bilgisi asla istenmiyor ya da girilmiyor. Gerçek işverenlerin teklif öncesi bunları istemeyeceği konusunda uyarı veriliyor.
- İlan metni veri olarak ele alınıyor; ilanın içine gizlenmiş talimatlar kırmızı bayrak olarak raporlanıyor.
- CV'n ve profilin bilgisayarında kalıyor.

### Lisans

MIT (`LICENSE` dosyasına bakın).
