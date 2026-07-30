

import csv
import random
from datetime import datetime, timedelta

random.seed(42)  


# 1. Multilingual operational feedback / incident notes

FEEDBACK = [
    # (language, source_channel, raw_text)
    ("en", "field_report",  "Transformer T-14 at the Bavaria substation tripped twice overnight. Suspected insulation fault. Crew dispatched, no customer outage but load was shed to the backup feeder."),
    ("de", "field_report",  "Die Umspannstation in Nürnberg meldet wiederholt Überlast an Sammelschiene 3. Die Schutzrelais lösen korrekt aus, aber die Ursache ist noch unklar. Dringende Inspektion empfohlen."),
    ("fr", "field_report",  "Le parc éolien offshore a perdu 40% de sa production pendant six heures à cause d'une panne du convertisseur. Le fournisseur a été contacté, réparation prévue jeudi."),
    ("en", "customer",      "Third power cut this month in our district. Extremely frustrating for a business that relies on refrigeration. We need a clear timeline for the grid upgrade you promised."),
    ("de", "customer",      "Sehr zufrieden mit dem neuen Smart-Meter-Portal. Die Verbrauchsdaten sind endlich transparent und die App funktioniert einwandfrei. Weiter so!"),
    ("fr", "customer",      "La facturation est incompréhensible depuis le changement de tarif. J'ai appelé trois fois sans obtenir d'explication claire. Service client décevant."),
    ("en", "field_report",  "Solar inverter firmware update rolled out to 220 sites. 12 sites reported communication timeouts and had to be rolled back. Monitoring for the next 48 hours."),
    ("de", "field_report",  "Wartung an Turbine 7 abgeschlossen. Vibrationswerte wieder im Normbereich. Empfehlung: Sensorik in sechs Monaten erneut prüfen."),
    ("fr", "customer",      "Excellent accompagnement lors de l'installation de la borne de recharge. Le technicien était compétent et ponctuel. Je recommande vivement."),
    ("en", "customer",      "Voltage fluctuations are damaging my equipment. This has been ongoing for weeks and support keeps closing my tickets without a fix."),
    ("de", "field_report",  "Netzfrequenz kurzzeitig auf 49,82 Hz gefallen nach Ausfall eines Gaskraftwerks. Reserveleistung automatisch aktiviert, Stabilität innerhalb von Sekunden wiederhergestellt."),
    ("fr", "field_report",  "Ligne haute tension endommagée par la tempête dans le secteur sud. Deux pylônes à remplacer. Rétablissement estimé sous 72 heures."),
    ("en", "customer",      "Switching to your green tariff was seamless and the savings are real. The dashboard showing my carbon footprint is a genuinely nice touch."),
    ("de", "customer",      "Die Störungshotline ist nie erreichbar. Wenn der Strom ausfällt, braucht man sofort Hilfe, nicht 40 Minuten Warteschleife."),
    ("fr", "field_report",  "Batterie de stockage à Lyon opérationnelle. Capacité de 20 MWh confirmée lors des tests de charge. Intégration au réseau réussie."),
    ("en", "field_report",  "Wind curtailment event on the northern grid due to congestion. Estimated 850 MWh of generation lost. Recommend reviewing dispatch priority rules."),
    ("de", "field_report",  "Photovoltaik-Einspeisung übertrifft Prognose um 18% bei klarem Wetter. Netzbetreiber musste konventionelle Erzeugung kurzfristig zurückfahren."),
    ("fr", "customer",      "Panne totale pendant la canicule, exactement quand la climatisation était vitale. Inacceptable pour un service essentiel."),
    ("en", "customer",      "Your engineers restored power in under two hours during the storm. Impressive response, thank you to the whole crew."),
    ("de", "field_report",  "Ladeinfrastruktur an Autobahnraststätte A9 zu 95% ausgelastet. Erweiterung um vier Schnellladepunkte in Planung."),
]

with open("energy_feedback.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["feedback_id", "received_at", "language", "source_channel", "raw_text"])
    start = datetime(2026, 1, 5, 8, 0, 0)
    for i, (lang, channel, text) in enumerate(FEEDBACK, start=1):
        ts = start + timedelta(hours=i * 7, minutes=random.randint(0, 59))
        w.writerow([f"FB{i:04d}", ts.strftime("%Y-%m-%d %H:%M:%S"), lang, channel, text])

print(f"energy_feedback.csv  -> {len(FEEDBACK)} rows")


# 2. Hourly grid data (structured, for Cortex Analyst)


COUNTRIES = ["DE", "FR", "ES", "IT", "PL"]
SOURCES = ["solar", "wind", "hydro", "nuclear", "gas", "coal"]

# rough per-country capacity mix (MW) to make numbers plausible, not accurate
MIX = {
    "DE": {"solar": 70000, "wind": 60000, "hydro": 5000,  "nuclear": 0,     "gas": 30000, "coal": 35000},
    "FR": {"solar": 15000, "wind": 20000, "hydro": 25000, "nuclear": 61000, "gas": 12000, "coal": 3000},
    "ES": {"solar": 25000, "wind": 30000, "hydro": 17000, "nuclear": 7000,  "gas": 26000, "coal": 4000},
    "IT": {"solar": 25000, "wind": 12000, "hydro": 22000, "nuclear": 0,     "gas": 40000, "coal": 6000},
    "PL": {"solar": 12000, "wind": 9000,  "hydro": 2000,  "nuclear": 0,     "gas": 3000,  "coal": 30000},
}


def solar_factor(hour):
    # daylight bell curve, peak at 13:00
    if 6 <= hour <= 20:
        return max(0.0, 1 - abs(hour - 13) / 7.0)
    return 0.0


def demand_factor(hour):
    # two daily peaks (morning + evening)
    base = 0.6
    base += 0.25 * max(0.0, 1 - abs(hour - 9) / 4.0)
    base += 0.35 * max(0.0, 1 - abs(hour - 19) / 4.0)
    return min(1.0, base)


rows = []
start_day = datetime(2026, 6, 1)  
for day in range(7):
    for hour in range(24):
        ts = start_day + timedelta(days=day, hours=hour)
        for country in COUNTRIES:
            demand = 0
            gen_total = 0
            for src in SOURCES:
                cap = MIX[country][src]
                if cap == 0:
                    continue
                if src == "solar":
                    util = solar_factor(hour) * random.uniform(0.7, 1.0)
                elif src == "wind":
                    util = random.uniform(0.15, 0.75)
                elif src in ("nuclear", "hydro"):
                    util = random.uniform(0.7, 0.95)
                else:  # gas, coal -> dispatchable, follow demand
                    util = demand_factor(hour) * random.uniform(0.4, 0.8)
                gen = round(cap * util)
                gen_total += gen
                rows.append([
                    ts.strftime("%Y-%m-%d %H:%M:%S"),
                    country, src, gen,
                ])

            demand = round(gen_total * random.uniform(0.9, 1.05)) # store demand
            rows.append([ts.strftime("%Y-%m-%d %H:%M:%S"), country, "demand", demand])

with open("grid_data.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["ts", "country", "source", "value_mw"])
    w.writerows(rows)

print(f"grid_data.csv        -> {len(rows)} rows")
print("done.")
