"""SQLite baza za Magacin WMS: sema i probni podaci.

Raspored magacina prati Blender model (Virtuelni_magacin/magacin.py):
hala 60 x 50 m, 14 redova regala (A..N), u svakom redu 2 bloka po 4 polja,
5 nivoa, 2 palete po polju = 80 mesta po redu, 1.120 mesta ukupno.
6 rampi na juznom zidu (Y = 0).
"""
import os
import random
import sqlite3
from datetime import datetime, timedelta

PUTANJA = os.path.abspath(os.getenv("MAGACIN_DB_PATH", os.path.join(os.path.dirname(os.path.abspath(__file__)), "magacin.db")))

# ---------------------------------------------------------------- raspored
DUZINA, SIRINA = 60.0, 50.0
REDOVI_X = [14.05, 19.15, 20.25, 25.35, 26.45, 31.55, 32.65,
            37.75, 38.85, 43.95, 45.05, 50.15, 51.25, 56.35]   # centar reda po X
SLOVA = "ABCDEFGHIJKLMN"
DUBINA = 1.1
POLJE = 2.7
POLJA_Y = ([23.0 - (4 - i) * POLJE for i in range(4)] +      # juzni blok (uz pozarni put)
           [27.0 + i * POLJE for i in range(4)])              # severni blok
NIVOA = 5
BROJ_RAMPI = 6

SEMA = """
CREATE TABLE IF NOT EXISTS firma (
    id INTEGER PRIMARY KEY, naziv TEXT, magacin TEXT, povrsina REAL);
CREATE TABLE IF NOT EXISTS radnik (
    id INTEGER PRIMARY KEY, ime TEXT, uloga TEXT,
    u_smeni INTEGER DEFAULT 0, prijava TEXT, obradjeno_danas INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS viljuskar (
    id INTEGER PRIMARY KEY, oznaka TEXT, tip TEXT, status TEXT,
    baterija INTEGER, x REAL, y REAL, vozac_id INTEGER, sati_rada REAL);
CREATE TABLE IF NOT EXISTS lokacija (
    kod TEXT PRIMARY KEY, red TEXT, polje INTEGER, nivo INTEGER, pozicija INTEGER,
    x REAL, y REAL, paleta_id INTEGER);
CREATE TABLE IF NOT EXISTS artikal (
    id INTEGER PRIMARY KEY, sifra TEXT, naziv TEXT, kupac TEXT);
CREATE TABLE IF NOT EXISTS paleta (
    id INTEGER PRIMARY KEY, sscc TEXT, artikal_id INTEGER, kolicina INTEGER,
    lokacija TEXT, status TEXT, primljena TEXT);
CREATE TABLE IF NOT EXISTS rampa (
    id INTEGER PRIMARY KEY, broj INTEGER, x REAL, kamion_id INTEGER);
CREATE TABLE IF NOT EXISTS kamion (
    id INTEGER PRIMARY KEY, registracija TEXT, prevoznik TEXT, vrsta TEXT,
    palete_plan INTEGER, palete_gotovo INTEGER DEFAULT 0,
    status TEXT, rampa INTEGER, dolazak TEXT, odlazak TEXT, rok TEXT);
CREATE TABLE IF NOT EXISTS dogadjaj (
    id INTEGER PRIMARY KEY, vreme TEXT, tip TEXT, opis TEXT,
    radnik_id INTEGER, viljuskar_id INTEGER, paleta_id INTEGER, lokacija TEXT);
"""

IMENA = ["Marko Petrović", "Nikola Jovanović", "Stefan Nikolić", "Milan Ilić",
         "Dragan Marković", "Jelena Đorđević", "Ivana Stojanović", "Petar Pavlović",
         "Miloš Kostić", "Aleksandar Lazić", "Vladimir Todorović", "Ana Ristić",
         "Dejan Mitić", "Bojan Savić", "Nemanja Popović", "Sanja Milosavljević",
         "Zoran Stanković", "Ljubiša Pešić"]
ULOGE = (["vozač viljuškara"] * 8 + ["magacioner"] * 6 + ["kontrolor"] * 2 +
         ["šef smene", "administrator"])
ARTIKLI = [("A-1001", "Mineralna voda 1,5 l", "Vodovod Plus"),
           ("A-1002", "Sok od jabuke 1 l", "Voćko d.o.o."),
           ("A-2001", "Brašno T-400 25 kg", "Žitomlin"),
           ("A-2002", "Šećer 1 kg", "Slatko a.d."),
           ("A-3001", "Deterdžent 3 kg", "Čistoća d.o.o."),
           ("A-3002", "Papirni ubrusi 8/1", "Čistoća d.o.o."),
           ("A-4001", "Keramičke pločice 60x60", "Gradnja Trade"),
           ("A-4002", "Cement 25 kg", "Gradnja Trade"),
           ("A-5001", "Televizor 55\"", "Elektro Centar"),
           ("A-5002", "Mašina za veš", "Elektro Centar")]
PREVOZNICI = ["Trans Logistik", "Brzi Kamion", "Euro Cargo", "Balkan Express", "Milšped"]
GRADOVI = ["BG", "NS", "NI", "KG", "SU", "ČA", "ŠA", "VA"]


def konekcija():
    k = sqlite3.connect(PUTANJA, check_same_thread=False, timeout=30)
    k.execute("PRAGMA busy_timeout=30000")
    k.execute("PRAGMA foreign_keys=ON")
    k.row_factory = sqlite3.Row
    return k


def registracija(rnd):
    return f"{rnd.choice(GRADOVI)} {rnd.randint(100, 9999)}-{rnd.choice('ABCDEFGHJKLM')}{rnd.choice('ABCDEFGHJKLM')}"


def napravi(seme=7):
    """Brise staru bazu i puni je probnim podacima."""
    if os.path.exists(PUTANJA):
        os.remove(PUTANJA)
    rnd = random.Random(seme)
    k = konekcija()
    k.executescript(SEMA)
    sada = datetime.now().replace(second=0, microsecond=0)
    smena_pocetak = sada.replace(hour=6, minute=0) if sada.hour >= 6 else sada - timedelta(hours=2)

    k.execute("INSERT INTO firma VALUES (1, 'Demo Logistika d.o.o.', 'Magacin Šimanovci', 3000)")

    # radnici: vecina je u smeni
    for i, (ime, uloga) in enumerate(zip(IMENA, ULOGE), 1):
        u_smeni = 1 if rnd.random() < 0.8 or uloga == "šef smene" else 0
        prijava = (smena_pocetak + timedelta(minutes=rnd.randint(-10, 15))).isoformat(" ") if u_smeni else None
        k.execute("INSERT INTO radnik VALUES (?,?,?,?,?,?)",
                  (i, ime, uloga, u_smeni, prijava, rnd.randint(5, 60) if u_smeni else 0))

    # viljuskari
    vozaci = [r["id"] for r in k.execute(
        "SELECT id FROM radnik WHERE uloga='vozač viljuškara' AND u_smeni=1")]
    tipovi = ["čeoni 2,5 t"] * 4 + ["retrak 1,6 t"] * 3 + ["ručni viljuškar"]
    for i, tip in enumerate(tipovi, 1):
        if i == 8:
            status, x, y = "na punjenju", 57.0, 46.0
        elif i <= len(vozaci):
            status = rnd.choice(["u vožnji", "utovar", "istovar", "slobodan"])
            x, y = rnd.uniform(8, 58), rnd.uniform(3, 11)
        else:
            status, x, y = "slobodan", 54.0 + (i % 3) * 1.5, 46.0
        k.execute("INSERT INTO viljuskar VALUES (?,?,?,?,?,?,?,?,?)",
                  (i, f"V-{i:02d}", tip, status, rnd.randint(25, 100), x, y,
                   vozaci[i - 1] if i <= len(vozaci) and status != "na punjenju" else None,
                   round(rnd.uniform(800, 6000), 1)))

    for a in ARTIKLI:
        k.execute("INSERT INTO artikal (sifra, naziv, kupac) VALUES (?,?,?)", a)

    # lokacije i palete (~75 % popunjeno)
    paleta_id = 0
    for ri, (slovo, rx) in enumerate(zip(SLOVA, REDOVI_X)):
        for p, py in enumerate(POLJA_Y, 1):
            for nivo in range(1, NIVOA + 1):
                for poz in (1, 2):
                    kod = f"{slovo}-{p:02d}-{nivo}-{poz}"
                    pid = None
                    if rnd.random() < 0.75:
                        paleta_id += 1
                        pid = paleta_id
                        k.execute("INSERT INTO paleta VALUES (?,?,?,?,?,?,?)",
                                  (pid, f"3860{rnd.randint(10**13, 10**14 - 1)}",
                                   rnd.randint(1, len(ARTIKLI)), rnd.randint(20, 120), kod,
                                   "uskladištena",
                                   (sada - timedelta(days=rnd.randint(0, 60))).isoformat(" ")))
                    k.execute("INSERT INTO lokacija VALUES (?,?,?,?,?,?,?,?)",
                              (kod, slovo, p, nivo, poz, rx, py + POLJE / 2, pid))

    # rampe i kamioni
    for i in range(BROJ_RAMPI):
        k.execute("INSERT INTO rampa VALUES (?,?,?,NULL)",
                  (i + 1, i + 1, (DUZINA / BROJ_RAMPI) * (i + 0.5)))
    kamioni = []
    # 3 na rampama (kao u Blender sceni: rampe 2, 3 i 5)
    for rampa, vrsta in ((2, "utovar"), (3, "istovar"), (5, "utovar")):
        plan = rnd.randint(18, 33)
        kamioni.append((vrsta, plan, rnd.randint(3, plan - 3), "na rampi", rampa,
                        sada - timedelta(minutes=rnd.randint(15, 70)), None))
    # zavrseni danas
    for _ in range(7):
        plan = rnd.randint(12, 33)
        dolazak = smena_pocetak + timedelta(minutes=rnd.randint(0, max(30, int((sada - smena_pocetak).total_seconds() // 60) - 60)))
        kamioni.append((rnd.choice(["utovar", "istovar"]), plan, plan, "otišao", None,
                        dolazak, dolazak + timedelta(minutes=rnd.randint(35, 80))))
    # najavljeni / cekaju
    for j in range(5):
        kamioni.append((rnd.choice(["utovar", "istovar"]), rnd.randint(12, 33), 0,
                        "čeka" if j < 2 else "najavljen", None,
                        sada - timedelta(minutes=rnd.randint(5, 20)) if j < 2 else sada + timedelta(minutes=40 * j),
                        None))
    for kid, (vrsta, plan, gotovo, status, rampa, dolazak, odlazak) in enumerate(kamioni, 1):
        k.execute("INSERT INTO kamion VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                  (kid, registracija(rnd), rnd.choice(PREVOZNICI), vrsta, plan, gotovo, status,
                   rampa, dolazak.isoformat(" "), odlazak.isoformat(" ") if odlazak else None,
                   (dolazak + timedelta(minutes=90)).isoformat(" ")))
        if rampa:
            k.execute("UPDATE rampa SET kamion_id=? WHERE broj=?", (kid, rampa))

    # istorija dogadjaja za danasnji dan (za grafikon po satima)
    t = smena_pocetak
    while t < sada:
        tip = rnd.choices(["prijem", "otprema", "premeštanje", "popis"], [4, 5, 2, 1])[0]
        k.execute("INSERT INTO dogadjaj (vreme, tip, opis, radnik_id, viljuskar_id) VALUES (?,?,?,?,?)",
                  (t.isoformat(" "), tip, f"{tip} palete", rnd.choice(vozaci or [1]),
                   rnd.randint(1, 7)))
        t += timedelta(minutes=rnd.randint(1, 6))
    k.commit()
    k.close()


if __name__ == "__main__":
    napravi()
    print("Baza napravljena:", PUTANJA)
