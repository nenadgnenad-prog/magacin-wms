"""Magacin WMS - probna verzija.

Pokretanje:  python app.py   ->  http://localhost:5000
Baza se pravi sama pri prvom pokretanju (python baza.py je pravi iz pocetka).
"""
import os
import random
import threading
import time
from datetime import datetime, timedelta

from flask import Flask, jsonify, render_template, request

import baza

app = Flask(__name__)
brava = threading.Lock()
simulacija = {"ukljucena": os.getenv("MAGACIN_SIMULACIJA", "1").strip().lower() not in ("0", "false", "no", "off")}
_simulacija_nit = None
ciljevi = {}          # viljuskar_id -> (x, y) kuda trenutno vozi
rnd = random.Random()


def db():
    return baza.konekcija()


def sada():
    return datetime.now().replace(microsecond=0)


def zapisi(k, tip, opis, radnik_id=None, viljuskar_id=None, paleta_id=None, lokacija=None):
    k.execute("INSERT INTO dogadjaj (vreme, tip, opis, radnik_id, viljuskar_id, paleta_id, lokacija)"
              " VALUES (?,?,?,?,?,?,?)",
              (sada().isoformat(" "), tip, opis, radnik_id, viljuskar_id, paleta_id, lokacija))


def redovi(k, sql, *args):
    return [dict(r) for r in k.execute(sql, args)]


# ---------------------------------------------------------------- operacije
def prijem_palete(k, artikal_id, kolicina, viljuskar_id=None, radnik_id=None):
    """Nova paleta ide na prvo slobodno mesto (nizi nivoi prvo)."""
    slobodna = k.execute("SELECT kod FROM lokacija WHERE paleta_id IS NULL "
                         "ORDER BY nivo, red, polje, pozicija LIMIT 20").fetchall()
    if not slobodna:
        return None
    kod = rnd.choice(slobodna)["kod"]
    cur = k.execute("INSERT INTO paleta (sscc, artikal_id, kolicina, lokacija, status, primljena)"
                    " VALUES (?,?,?,?,?,?)",
                    (f"3860{rnd.randint(10**13, 10**14 - 1)}", artikal_id, kolicina, kod,
                     "uskladištena", sada().isoformat(" ")))
    pid = cur.lastrowid
    k.execute("UPDATE lokacija SET paleta_id=? WHERE kod=?", (pid, kod))
    art = k.execute("SELECT naziv FROM artikal WHERE id=?", (artikal_id,)).fetchone()
    zapisi(k, "prijem", f"Paleta {art['naziv']} ({kolicina} kom) → {kod}",
           radnik_id, viljuskar_id, pid, kod)
    return kod


def otprema_palete(k, kod=None, viljuskar_id=None, radnik_id=None):
    if kod is None:
        red = k.execute("SELECT kod FROM lokacija WHERE paleta_id IS NOT NULL "
                        "ORDER BY RANDOM() LIMIT 1").fetchone()
        if not red:
            return None
        kod = red["kod"]
    lok = k.execute("SELECT l.kod, l.paleta_id, a.naziv FROM lokacija l "
                    "JOIN paleta p ON p.id=l.paleta_id JOIN artikal a ON a.id=p.artikal_id "
                    "WHERE l.kod=?", (kod,)).fetchone()
    if not lok:
        return None
    k.execute("UPDATE paleta SET status='otpremljena', lokacija=NULL WHERE id=?", (lok["paleta_id"],))
    k.execute("UPDATE lokacija SET paleta_id=NULL WHERE kod=?", (kod,))
    zapisi(k, "otprema", f"Paleta {lok['naziv']} sa {kod} → otprema",
           radnik_id, viljuskar_id, lok["paleta_id"], kod)
    return kod


def postavi_na_rampu(k, kamion_id):
    slobodna = k.execute("SELECT broj FROM rampa WHERE kamion_id IS NULL ORDER BY broj").fetchone()
    if not slobodna:
        return None
    k.execute("UPDATE rampa SET kamion_id=? WHERE broj=?", (kamion_id, slobodna["broj"]))
    k.execute("UPDATE kamion SET status='na rampi', rampa=?, dolazak=COALESCE(dolazak, ?) WHERE id=?",
              (slobodna["broj"], sada().isoformat(" "), kamion_id))
    kam = k.execute("SELECT registracija, vrsta FROM kamion WHERE id=?", (kamion_id,)).fetchone()
    zapisi(k, "kamion", f"Kamion {kam['registracija']} ({kam['vrsta']}) na rampi {slobodna['broj']}")
    return slobodna["broj"]


def ispracaj_kamion(k, kamion_id):
    kam = k.execute("SELECT registracija, rampa FROM kamion WHERE id=?", (kamion_id,)).fetchone()
    k.execute("UPDATE rampa SET kamion_id=NULL WHERE kamion_id=?", (kamion_id,))
    k.execute("UPDATE kamion SET status='otišao', odlazak=?, rampa=NULL WHERE id=?",
              (sada().isoformat(" "), kamion_id))
    zapisi(k, "kamion", f"Kamion {kam['registracija']} otišao sa rampe {kam['rampa']}")


# ---------------------------------------------------------------- simulacija
def korak_simulacije():
    with brava:
        k = db()
        # viljuskari voze ka cilju
        for v in redovi(k, "SELECT * FROM viljuskar"):
            if v["status"] == "na punjenju":
                bat = min(100, v["baterija"] + 2)
                status = "slobodan" if bat >= 95 else "na punjenju"
                k.execute("UPDATE viljuskar SET baterija=?, status=? WHERE id=?", (bat, status, v["id"]))
                continue
            if v["vozac_id"] is None:
                continue
            if v["baterija"] < 20:
                k.execute("UPDATE viljuskar SET status='na punjenju', x=57, y=46 WHERE id=?", (v["id"],))
                zapisi(k, "viljuškar", f"{v['oznaka']} otišao na punjenje (baterija {v['baterija']} %)",
                       viljuskar_id=v["id"])
                ciljevi.pop(v["id"], None)
                continue
            cx, cy = ciljevi.get(v["id"], (v["x"], v["y"]))
            dx, dy = cx - v["x"], cy - v["y"]
            dist = (dx * dx + dy * dy) ** 0.5
            if dist < 1.5:
                # novi cilj: rampa ili prolaz izmedju regala
                if rnd.random() < 0.5:
                    cilj = (rnd.choice([5, 15, 25, 35, 45, 55]) + rnd.uniform(-1, 1), rnd.uniform(3, 8))
                    status = rnd.choice(["utovar", "istovar"])
                else:
                    prolaz = rnd.choice([16.6, 22.8, 29.0, 35.2, 41.4, 47.6, 53.8])
                    cilj = (prolaz, rnd.uniform(13, 37))
                    status = "u vožnji"
                ciljevi[v["id"]] = cilj
                k.execute("UPDATE viljuskar SET status=? WHERE id=?", (status, v["id"]))
            else:
                korak = min(dist, 2.5)
                k.execute("UPDATE viljuskar SET x=?, y=?, baterija=MAX(0, baterija - ?),"
                          " sati_rada = sati_rada + 0.001 WHERE id=?",
                          (v["x"] + dx / dist * korak, v["y"] + dy / dist * korak,
                           1 if rnd.random() < 0.15 else 0, v["id"]))

        # kamioni na rampama: utovar / istovar paleta
        aktivni = [v["id"] for v in redovi(k, "SELECT id FROM viljuskar WHERE vozac_id IS NOT NULL "
                                              "AND status!='na punjenju'")]
        vozaci = [r["id"] for r in k.execute("SELECT id FROM radnik WHERE u_smeni=1 "
                                             "AND uloga='vozač viljuškara'")]
        for kam in redovi(k, "SELECT * FROM kamion WHERE status='na rampi'"):
            if kam["palete_gotovo"] >= kam["palete_plan"]:
                ispracaj_kamion(k, kam["id"])
                continue
            if rnd.random() < 0.45 and aktivni:
                vid = rnd.choice(aktivni)
                rid = rnd.choice(vozaci) if vozaci else None
                if kam["vrsta"] == "utovar":
                    ok = otprema_palete(k, viljuskar_id=vid, radnik_id=rid)
                else:
                    ok = prijem_palete(k, rnd.randint(1, 10), rnd.randint(20, 120), vid, rid)
                if ok:
                    k.execute("UPDATE kamion SET palete_gotovo=palete_gotovo+1 WHERE id=?", (kam["id"],))
                    if rid:
                        k.execute("UPDATE radnik SET obradjeno_danas=obradjeno_danas+1 WHERE id=?", (rid,))

        # kamioni koji cekaju idu na slobodnu rampu, najavljeni stizu
        for kam in redovi(k, "SELECT id FROM kamion WHERE status='čeka' ORDER BY dolazak"):
            if postavi_na_rampu(k, kam["id"]) is None:
                break
        for kam in redovi(k, "SELECT id, registracija FROM kamion WHERE status='najavljen' AND dolazak<=?",
                          sada().isoformat(" ")):
            k.execute("UPDATE kamion SET status='čeka' WHERE id=?", (kam["id"],))
            zapisi(k, "kamion", f"Kamion {kam['registracija']} stigao, čeka rampu")
        if k.execute("SELECT COUNT(*) FROM kamion WHERE status IN ('najavljen','čeka')").fetchone()[0] < 3:
            dolazak = sada() + timedelta(minutes=rnd.randint(1, 4))
            k.execute("INSERT INTO kamion (registracija, prevoznik, vrsta, palete_plan, palete_gotovo,"
                      " status, dolazak, rok) VALUES (?,?,?,?,0,'najavljen',?,?)",
                      (baza.registracija(rnd), rnd.choice(baza.PREVOZNICI),
                       rnd.choice(["utovar", "istovar"]), rnd.randint(8, 20),
                       dolazak.isoformat(" "), (dolazak + timedelta(minutes=90)).isoformat(" ")))
        k.commit()
        k.close()


def petlja_simulacije():
    while True:
        time.sleep(2)
        if simulacija["ukljucena"]:
            try:
                korak_simulacije()
            except Exception as e:   # simulacija ne sme da obori server
                print("Greška u simulaciji:", e)


@app.get("/api/health")
def health():
    """Jednostavna provera dostupnosti aplikacije i baze."""
    try:
        k = db()
        k.execute("SELECT 1").fetchone()
        k.close()
        return jsonify(ok=True, database="connected", simulation=simulacija["ukljucena"])
    except Exception:
        app.logger.exception("Health check failed")
        return jsonify(ok=False, database="unavailable"), 503


@app.route("/digital-twin")
def digital_twin():
    return render_template("digital_twin.html")


@app.route("/enterprise")
def enterprise():
    return render_template("enterprise.html")


# ---------------------------------------------------------------- API
@app.route("/")
def pocetna():
    return render_template("index.html")


@app.route("/api/stanje")
def stanje():
    with brava:
        k = db()
        danas = sada().replace(hour=0, minute=0, second=0).isoformat(" ")
        mesta = k.execute("SELECT COUNT(*) FROM lokacija").fetchone()[0]
        zauzeto = k.execute("SELECT COUNT(*) FROM lokacija WHERE paleta_id IS NOT NULL").fetchone()[0]
        po_tipu = {r["tip"]: r["n"] for r in k.execute(
            "SELECT tip, COUNT(*) n FROM dogadjaj WHERE vreme>=? GROUP BY tip", (danas,))}
        po_satu = redovi(k, "SELECT CAST(substr(vreme, 12, 2) AS INTEGER) sat, tip, COUNT(*) n "
                            "FROM dogadjaj WHERE vreme>=? AND tip IN ('prijem','otprema') "
                            "GROUP BY sat, tip ORDER BY sat", danas)
        odgovor = {
            "vreme": sada().isoformat(" "),
            "simulacija": simulacija["ukljucena"],
            "firma": dict(k.execute("SELECT * FROM firma").fetchone()),
            "kpi": {
                "mesta": mesta, "zauzeto": zauzeto,
                "radnika_u_smeni": k.execute("SELECT COUNT(*) FROM radnik WHERE u_smeni=1").fetchone()[0],
                "radnika_ukupno": k.execute("SELECT COUNT(*) FROM radnik").fetchone()[0],
                "viljuskara_aktivno": k.execute("SELECT COUNT(*) FROM viljuskar WHERE status IN "
                                                "('u vožnji','utovar','istovar')").fetchone()[0],
                "viljuskara_ukupno": k.execute("SELECT COUNT(*) FROM viljuskar").fetchone()[0],
                "prijem_danas": po_tipu.get("prijem", 0),
                "otprema_danas": po_tipu.get("otprema", 0),
                "kamiona_danas": k.execute("SELECT COUNT(*) FROM kamion WHERE status='otišao' "
                                           "AND odlazak>=?", (danas,)).fetchone()[0],
                "kamiona_ceka": k.execute("SELECT COUNT(*) FROM kamion WHERE status='čeka'").fetchone()[0],
            },
            "po_satu": po_satu,
            "radnici": redovi(k, "SELECT * FROM radnik ORDER BY u_smeni DESC, uloga, ime"),
            "viljuskari": redovi(k, "SELECT v.*, r.ime vozac FROM viljuskar v "
                                    "LEFT JOIN radnik r ON r.id=v.vozac_id ORDER BY v.id"),
            "rampe": redovi(k, "SELECT r.broj, r.x, k.id kamion_id, k.registracija, k.vrsta, "
                               "k.palete_plan, k.palete_gotovo, k.prevoznik, k.dolazak "
                               "FROM rampa r LEFT JOIN kamion k ON k.id=r.kamion_id ORDER BY r.broj"),
            "kamioni": redovi(k, "SELECT * FROM kamion WHERE status!='otišao' OR odlazak>=? "
                                 "ORDER BY CASE status WHEN 'na rampi' THEN 0 WHEN 'čeka' THEN 1 "
                                 "WHEN 'najavljen' THEN 2 ELSE 3 END, dolazak DESC", danas),
            "dogadjaji": redovi(k, "SELECT d.*, r.ime radnik, v.oznaka viljuskar FROM dogadjaj d "
                                   "LEFT JOIN radnik r ON r.id=d.radnik_id "
                                   "LEFT JOIN viljuskar v ON v.id=d.viljuskar_id "
                                   "ORDER BY d.id DESC LIMIT 25"),
            "redovi": redovi(k, "SELECT red, COUNT(*) mesta, COUNT(paleta_id) zauzeto, AVG(x) x "
                                "FROM lokacija GROUP BY red ORDER BY red"),
            "polja": redovi(k, "SELECT red, polje, AVG(x) x, AVG(y) y, COUNT(*) mesta, "
                               "COUNT(paleta_id) zauzeto FROM lokacija GROUP BY red, polje"),
            "artikli": redovi(k, "SELECT * FROM artikal ORDER BY naziv"),
        }
        k.close()
    return jsonify(odgovor)


@app.route("/api/polje/<red>/<int:polje>")
def polje(red, polje):
    with brava:
        k = db()
        lok = redovi(k, "SELECT l.kod, l.nivo, l.pozicija, p.sscc, p.kolicina, p.primljena, "
                    "a.naziv, a.kupac FROM lokacija l LEFT JOIN paleta p ON p.id=l.paleta_id "
                    "LEFT JOIN artikal a ON a.id=p.artikal_id WHERE l.red=? AND l.polje=? "
                    "ORDER BY l.nivo DESC, l.pozicija", red, polje)
    k.close()
    return jsonify(lok)


@app.post("/api/radnik/<int:rid>/smena")
def smena(rid):
    with brava:
        k = db()
        r = k.execute("SELECT * FROM radnik WHERE id=?", (rid,)).fetchone()
        if r["u_smeni"]:
            k.execute("UPDATE radnik SET u_smeni=0 WHERE id=?", (rid,))
            k.execute("UPDATE viljuskar SET vozac_id=NULL, status='slobodan' WHERE vozac_id=?", (rid,))
            zapisi(k, "smena", f"{r['ime']} se odjavio/la", rid)
        else:
            k.execute("UPDATE radnik SET u_smeni=1, prijava=? WHERE id=?", (sada().isoformat(" "), rid))
            zapisi(k, "smena", f"{r['ime']} se prijavio/la", rid)
            if r["uloga"] == "vozač viljuškara":
                v = k.execute("SELECT id FROM viljuskar WHERE vozac_id IS NULL "
                              "AND status='slobodan' LIMIT 1").fetchone()
                if v:
                    k.execute("UPDATE viljuskar SET vozac_id=? WHERE id=?", (rid, v["id"]))
        k.commit()
        k.close()
    return jsonify(ok=True)


@app.post("/api/prijem")
def api_prijem():
    d = request.get_json()
    with brava:
        k = db()
        kod = prijem_palete(k, int(d["artikal_id"]), int(d["kolicina"]))
        k.commit()
        k.close()
    return jsonify(ok=kod is not None, lokacija=kod)


@app.post("/api/otprema")
def api_otprema():
    d = request.get_json() or {}
    with brava:
        k = db()
        kod = otprema_palete(k, d.get("lokacija") or None)
        k.commit()
        k.close()
    return jsonify(ok=kod is not None, lokacija=kod)


@app.post("/api/kamion")
def api_novi_kamion():
    d = request.get_json()
    with brava:
        k = db()
        k.execute("INSERT INTO kamion (registracija, prevoznik, vrsta, palete_plan, palete_gotovo, "
                  "status, dolazak, rok) VALUES (?,?,?,?,0,'čeka',?,?)",
                  (d["registracija"].upper(), d.get("prevoznik") or "-", d["vrsta"],
                   int(d["palete"]), sada().isoformat(" "),
                   (sada() + timedelta(minutes=90)).isoformat(" ")))
        zapisi(k, "kamion", f"Kamion {d['registracija'].upper()} prijavljen ({d['vrsta']})")
        k.commit()
        k.close()
    return jsonify(ok=True)


@app.post("/api/kamion/<int:kid>/rampa")
def api_rampa(kid):
    with brava:
        k = db()
        broj = postavi_na_rampu(k, kid)
        k.commit()
        k.close()
    return jsonify(ok=broj is not None, rampa=broj)


@app.post("/api/kamion/<int:kid>/odlazak")
def api_odlazak(kid):
    with brava:
        k = db()
        ispracaj_kamion(k, kid)
        k.commit()
        k.close()
    return jsonify(ok=True)


@app.post("/api/simulacija")
def api_simulacija():
    simulacija["ukljucena"] = not simulacija["ukljucena"]
    return jsonify(ukljucena=simulacija["ukljucena"])


@app.post("/api/reset")
def api_reset():
    with brava:
        baza.napravi(seme=rnd.randint(1, 10**6))
        ciljevi.clear()
    return jsonify(ok=True)


def pokreni_servise():
    """Inicijalizuje bazu i pokreće jednu pozadinsku simulaciju po procesu."""
    global _simulacija_nit
    os.makedirs(os.path.dirname(baza.PUTANJA), exist_ok=True)
    if not os.path.exists(baza.PUTANJA):
        baza.napravi()
    if _simulacija_nit is None or not _simulacija_nit.is_alive():
        _simulacija_nit = threading.Thread(target=petlja_simulacije, name="wms-simulation", daemon=True)
        _simulacija_nit.start()


if __name__ == "__main__":
    pokreni_servise()
    print("Magacin WMS radi na http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=False)
