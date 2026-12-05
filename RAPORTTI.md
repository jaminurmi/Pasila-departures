# Pasilan lähdöt — harjoitustyön raportti

**Sovellus:** Pasilan aseman lähtevät lähijunat (reaaliaikainen taulu)  
**Kurssi:** Python-harjoitustyö (Haaga-Helia)  
**Tekijä:** _lisää nimesi ja opiskelijanumerosi_  
**Repositorio:** tämä Git-repositorio  
**Python:** 3.11+

Tämä dokumentti on harjoitustyön kirjallinen palautus. Käyttöohjeet (asennus, ajo, testit) ovat tiedostossa [README.md](README.md).

---

## 1. Tavoitteet

Tavoitteena oli rakentaa **käytännön Python-sovellus**, joka näyttää Pasilan (asemakoodi `PSL`) seuraavat lähtevät lähijunat avoimesta **Digitraffic Rail API** -rajapinnasta. Työ eteni kolmessa vaiheessa:

1. **Konsoli:** Rich-taulukko seuraavista 15 lähdöstä.
2. **Web:** Streamlit-näkymä, joka päivittyy automaattisesti, korostaa myöhässä/perutut junat ja tallentaa paikallisen käyttäjäprofiilin.
3. **Tallennus ja matka-aika:** SQLite-historia myöhästymistilastoille sekä kotoa-lähtöaika Digitransit-kävelyreitin perusteella.

Sovellus on rajattu Pasilaan (ei asemavalitsinta). Käyttöliittymä ja kommentit ovat suomeksi, tunnisteet koodissa englanniksi. Asetukset pidetään `config.py`-tiedostossa, ei hajallaan koodissa.

### 1.1 Toiminnalliset vaatimukset (toteutettu)

| Vaatimus | Toteutus |
| --- | --- |
| Seuraavat 15 lähtevää lähijunaa Pasilasta | `display_limit` + suodatus `train_categories=Commuter` |
| Aika Europe/Helsinki-vyöhykkeellä | UTC → `zoneinfo` + Windowsissa `tzdata` |
| Myöhässä / peruttu erottuu | Punainen rivi, lähtöajassa `+minuutit` |
| Suunta kohti päärautatieasemaa | Kytkin; pois päältä = kaikki junat |
| Profiili (nimi, osoite) | Popover-lomake; nimi ei lähde ulkoisiin API-kutsuihin |
| Lähtöaika kotoa | Kävelyaika + 3 min puskuri |
| Myöhästymistilastot | SQLite, avain junanumero + `departureDate` + asema |
| Virheet ja timeout | Omia poikkeuksia, taulu ei kaadu jos osoitetta ei löydy |
| Lähdemerkintä | Digitraffic CC 4.0 BY + Digitransit/HSL |

---

## 2. Toteutus

### 2.1 Kerrosjako

Haku, käsittely ja esitys on erotettu toisistaan. HTTP-kutsut eivät laske lähtöaikoja, eivätkä Streamlit- tai Rich-moduulit kutsu rajapintaa suoraan.

```mermaid
flowchart TB
  subgraph esitys
    ST[streamlit_app.py / layout.py / web_table.py]
    CO[console.py]
  end
  subgraph orkestrointi
    BO[board.py]
  end
  subgraph data
    CL[client.py Digitraffic]
    TR[travel.py Digitransit]
    PR[processing.py]
    STN[stations.py]
    STO[storage.py SQLite]
    CFG[config.py]
  end
  ST --> BO
  CO --> BO
  BO --> CL
  BO --> PR
  BO --> STN
  BO --> STO
  ST --> TR
  ST --> STO
  CL --> CFG
  TR --> CFG
```

| Moduuli | Vastuu |
| --- | --- |
| `client.py` | Digitraffic HTTP (`Digitraffic-User`, gzip, timeout) |
| `processing.py` | JSON → `Departure`, P/I-junien silmukat, suunta, kotoa-lähtö |
| `stations.py` | Asemanimet metadatan välimuistista + näyttönimet |
| `storage.py` | SQLite: lähdöt, profiili, geokoodaus- ja matka-aikavälimuisti |
| `travel.py` | Digitransit geokoodaus + kävelyreitti |
| `board.py` | Haku + tallennus + listan kokoaminen |
| `console.py` | Rich-taulukko |
| `streamlit_app.py`, `layout.py`, `web_table.py` | Web-näkymä |
| `config.py` | Asema, aikavyöhyke, puskurit, URL:t |

Käynnistykset: `python -m pasila_board` (konsoli) ja `streamlit run app.py` (web).

### 2.2 Junadatan kulku

```mermaid
sequenceDiagram
  participant U as Käyttäjä
  participant S as Streamlit
  participant B as board.py
  participant D as Digitraffic
  participant P as processing.py
  participant Q as SQLite
  participant H as Digitransit

  U->>S: Avaa taulu / 30 s fragment-päivitys
  S->>B: load_departure_board(PSL, suunta?)
  B->>D: GET /live-trains/station/PSL
  D-->>B: JSON (timeTableRows)
  B->>P: build_departures
  P-->>B: 15 Departure-riviä
  B->>Q: upsert (junanumero + departureDate + asema)
  S->>Q: profiilin osoite
  alt osoite tallennettu
    S->>H: geokoodaus + planConnection WALK
    H-->>S: kävelyaika
    S->>Q: välimuisti
  end
  S-->>U: taulu, lähtö kotoa, tilastot
```

Digitraffic palauttaa junien aikataulurivit UTC-muodossa (`…Z`). Sovellus muuntaa ne `Europe/Helsinki`-aikaan. Live-ennustetta käytetään, jos se on olemassa; muuten aikataulua.

**P- ja I-junat** pysähtyvät Pasilassa kahdesti (lentoasemalle ja takaisin Helsinkiin). Päämäärää ei oteta junan viimeisestä asemasta, vaan **tämän Pasilan lähdön jälkeisestä silmukasta**. Hub-asemat `LEN` ja `HKI` voittavat, jotta lentoaseman suunta ei katoa. Suodatin “Päärautatieasema” käyttää samaa logiikkaa: juna jää listaan vain, jos se pysähtyy HKI:ssä tämän lähdön jälkeen.

Jos suodatin jättäisi alle 15 riviä, `board.py` hakee tarvittaessa lisää junia (enintään `max_departing_trains`).

### 2.3 Web-käyttöliittymä

- Yläpalkki: sovelluksen nimi, asema, käyttäjän nimi/osoite, **Profiili**-popover.
- **Päärautatieasema**-kytkin (junaikoni): päällä vain HKI-suunta, pois kaikki lähdöt.
- Taulu: linja, määränpää, lähtö (`HH:MM` tai `HH:MM +3`), raide, tarvittaessa “Lähde viimeistään”.
- Väritys tummalle teemalle: myöhässä/peruttu tummanpunainen, “ei ehdi” himmeä harmaa.
- Streamlitin oma yläpalkki on piilotettu (`.streamlit/config.toml` + CSS).
- Taulu päivittyy `st.fragment(run_every=30)` -osiossa, jotta koko sivu ei lataudu uudelleen.

Lähtö kotoa:

\[
t_{\text{lähde}} = t_{\text{juna}} - t_{\text{kävely}} - 3\,\text{min}
\]

Jos osoitetta ei ole tai sitä ei löydy, sarake piilotetaan eikä sivu kaadu.

### 2.4 Tietokanta

Tiedosto `data/departures.sqlite` (gitissä ohitettu).

```mermaid
erDiagram
  DEPARTURES {
    int train_number PK
    text departure_date PK
    text station_code PK
    text line_id
    int hour_local
    int delay_minutes
    int cancelled
    int delayed
    text recorded_at
  }
  USER_PROFILE {
    int id PK
    text given_name
    text family_name
    text address
    text direction_code
  }
  GEOCODE_CACHE {
    text address_key PK
    real latitude
    real longitude
  }
  TRAVEL_CACHE {
    text address_key PK
    text travel_mode PK
    int duration_seconds
  }
```

Sama juna samana päivänä samalta asemalta päivitetään (`UPSERT`). Tilastoista jätetään perutut pois. Nimeä ei lähetetä Digitransitiin; geokoodaukseen menee vain osoite.

### 2.5 Testaus

Yksikkötestit (`pytest`) eivät kutsu verkkoa. Niissä testataan muun muassa:

- UTC → talviaika Helsingissä
- P-junan kaksi Pasilan lähtöä ja LEN/HKI-päämäärät
- suodatin HKI/LEN
- SQLite-avain ja tilastot
- kotoa-lähtö (ennuste vs. aikataulu, “ei ehdi”)
- geokoodaus- ja reititysvastauksen jäsentäminen

Ajo: `python -m pytest`.

---

## 3. Teknologiat ja perustelut

Riippuvuudet on perusteltu `requirements.txt`-kommenteissa. Tarkoitus oli pitää lista lyhyenä.

| Tekniikka | Miksi |
| --- | --- |
| **Python 3.11+** | Kurssin vaatimus; `zoneinfo` vakiona |
| **requests** | Timeout, otsikot, JSON; `urllib` ilman gzip-neuvottelua tuotti Digitrafficilta HTTP 406 |
| **Rich** | Vaiheen 1 konsolitaulukko |
| **Streamlit** | Vaiheen 2 web; `st.fragment(run_every=…)` 30 s päivitykseen |
| **pandas** | Taulun rivit (myöhemmin HTML-taulu Streamlitin ruudukon sijaan, jotta viivat ja sarakkeet ovat hallinnassa) |
| **pytest** | Pyydetyt yksikkötestit |
| **SQLite** | Paikallinen, ei erillistä palvelinta |
| **tzdata** | Windows ei sisällä IANA-vyöhykkeitä |
| **Digitraffic Rail API** | Virallinen avoin junadata, CC 4.0 BY, vaadittu `Digitraffic-User` |
| **Digitransit** (HSL) | Suomenkieliset osoitteet + kävelyreitti pääkaupunkiseudulla. OpenRouteServicessä ei joukkoliikennettä (eikä sitä enää tarvittu kävelyn jälkeen). Nominatim on vain geokoodaus ja 1 pyyntö/s |

Asetukset ja salaisuudet: avain `.env`-tiedostossa (`DIGITRANSIT_SUBSCRIPTION_KEY`), ei koodissa. `.env` on `.gitignore`-listassa.

---

## 4. Ongelmat ja oppiminen

**Digitraffic ja gzip.** Ilman `Accept-Encoding: gzip` rajapinta vastasi 406. Opin lukemaan API-ohjeen otsikkovaatimukset (`Digitraffic-User`) ja testaamaan pyynnön oikeilla headereilla.

**P-junan reitti.** Ensimmäinen toteutus otti päämääräksi junan viimeisen aseman, jolloin lentoaseman suunta näytti Helsinkiin. Ratkaisu: silmukka *tämän* Pasilan lähdön jälkeen ja hub-koodit `LEN`/`HKI`. Tämä opetti, ettei avoin data ole aina “yksi rivi = yksi matka”.

**Aikavyöhykkeet.** UTC-leimat pitää tulkita talvi- ja kesäajassa. `zoneinfo` + `tzdata` Windowsilla.

**Streamlit.** `st.dataframe` piirtää ruudukon canvasille, jolloin CSS-reunat eivät näy. Taulu rakennetaan HTML:ksi (`st.html`) ja vaakaviivat `box-shadow`-tyylillä. Streamlitin Deploy-yläpalkki piilotettiin, jotta näkymä on taulu eikä työkalupalkki. `st.fragment` erottaa live-päivityksen profiilista.

**Virheensieto.** Puuttuva tai tuntematon osoite ei saa kaataa sivua: matka-aikasarake piilotetaan.

**Tietosuoja.** Profiilin nimeä ei lähetetä ulos; vain osoite geokoodaukseen.

Työskentelin Cursor-editorissa tekoälyavusteisesti (koodin runko, refaktoroinnit, testit). Rajapintojen käyttäytyminen, P-junalogiikka ja käyttöliittymän iterointi vaativat omia päätöksiä ja kokeiluja.

---

## 5. Jatkokehitys

- **Lentokenttä-suodatin takaisin** erillisenä kytkimenä, jos molempia suuntia tarvitaan samalla.
- **Pyörä / joukkoliikenne** kotoa, jos Digitransit-reititys otetaan uudelleen käyttöön.
- **Häiriötiedotteet** Digitrafficin muun rajapinnan kautta.
- **Julkinen hostaus** (esim. Streamlit Community Cloud) ilman että `.env` vuotaa; avain palvelimen ympäristömuuttujana.
- **Esteettömyys:** näppäimistö ja ruudunlukija HTML-taulussa.
- **Laajempi historia:** päivittäinen yhteenveto ja yksinkertainen kaavio linjoittain.

---

## 6. Palautuksen muut osat

### 6.1 Lähdekoodi

Palauta Git-repositorion URL (tämä projekti). Älä commitoi `.env`-tiedostoa tai `data/*.sqlite`-kantaa.

### 6.2 Ruuduntallennusvideo (ehdotus rakenteeksi)

Noin 3–5 minuuttia riittää. Esimerkki:

1. Näytä README ja `python -m pytest` (testit vihreinä).
2. Käynnistä `streamlit run app.py`, näytä taulu ja 30 s päivitysidea.
3. Avaa Profiili, tallenna osoite, näytä “Lähde viimeistään”.
4. Kytke Päärautatieasema pois/päälle ja selitä P-junan suunta lyhyesti koodista (`processing.py`).
5. Näytä SQLite-avain `storage.py`:ssä ja Digitraffic-otsikot `client.py`:ssä.

---

## 7. Lähteet

Fintraffic. (n.d.). *Rautatieliikenne — Digitraffic*. https://www.digitraffic.fi/rautatieliikenne/

Fintraffic. (n.d.). *Käyttöehdot* (CC 4.0 BY). https://www.digitraffic.fi/kayttoehdot/

Fintraffic. (n.d.). *Ohjeita: Digitraffic-User*. https://www.digitraffic.fi/ohjeita/

Fintraffic. (n.d.). *Rail API, live-trains station* [HTTP-rajapinta]. https://rata.digitraffic.fi/api/v1/live-trains/station/{station}

Digitransit / HSL. (n.d.). *Developer instructions & API registration*. https://digitransit.fi/en/developers/

Digitransit / HSL. (n.d.). *Geocoding API*. https://api.digitransit.fi/geocoding/v1/search

Digitransit / HSL. (n.d.). *Routing GraphQL, `planConnection`*. https://api.digitransit.fi/routing/v2/hsl/gtfs/v1

Streamlit Inc. (n.d.). *Streamlit documentation* (`st.fragment`, `st.popover`, `toolbarMode`). https://docs.streamlit.io/

Python Software Foundation. (n.d.). *zoneinfo — IANA time zone support*. https://docs.python.org/3/library/zoneinfo.html

Koodissa ei ole kopioitu ulkopuolisia katkelmia sellaisenaan. Rajapintojen polut, otsikot ja GraphQL-kentät noudattavat yllä olevaa dokumentaatiota (viittaukset myös `README.md`-tiedostossa ja UI:n lähdemerkinnässä).

---

## Liite A. Kuvakaappaukset

Lisää tähän 2–3 kuvaa palautusta varten (GitHub/GitLab näyttää ne Markdownissa):

1. Taulu, jossa myöhässä oleva lähtö (`+n`) ja mahdollinen “Lähde viimeistään”.
2. Profiili-popover.
3. Suuntakytkin päällä ja pois.

Tiedostot voi tallentaa kansioon `docs/` ja upottaa näin:

```markdown
![Lähtötaulu](docs/taulu.png)
```
