# Magacin WMS (probna verzija)

Web aplikacija za praćenje magacina: popunjenost, radnici, viljuškari, rampe, utovar i istovar.
Raspored magacina (60 × 50 m, 14 redova regala, 1.120 paletnih mesta, 6 rampi) isti je kao u
Blender modelu iz projekta `Virtuelni_magacin`.

## Pokretanje

Dupli klik na `pokreni.bat`, ili:

```
pip install flask
python app.py
```

Pa otvori http://localhost:5000

`python baza.py` briše bazu i pravi nove probne podatke (isto radi dugme **Novi podaci**).

## Šta ima

| Stranica | Opis |
|---|---|
| Pregled | brojke (popunjenost, radnici u smeni, viljuškari, prijem/otprema danas), rampe, grafikon po satu, događaji |
| Tlocrt magacina | 2D mapa: polja regala obojena po popunjenosti, viljuškari uživo, kamioni na rampama; klik na polje prikazuje palete |
| Utovar / istovar | prijava kamiona, postavljanje na rampu, ispraćaj, spisak kamiona za danas |
| Radnici | prijava/odjava sa smene, broj obrađenih paleta |
| Viljuškari | status, vozač, baterija, moto-sati |
| Prijem / otprema | ručni prijem palete (sistem bira mesto) i otprema sa lokacije |

**Simulacija** (uključena po defaultu) na svake 2 s pomera viljuškare, utovara/istovara kamione
i dovodi nove, da bi prikaz izgledao kao pravi magacin u radu.

## Fajlovi

- `baza.py` – SQLite šema i probni podaci (`magacin.db`)
- `app.py` – Flask server, API i simulacija
- `templates/index.html` – ceo korisnički interfejs
