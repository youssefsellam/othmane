# 🚗 Auto Deal Finder

Sistema automatico per la ricerca di auto usate e in asta con l'obiettivo di individuare i migliori opportunità di acquisto e rivendita.

## ⚠️ Avviso Legale ed Etico

Questo software è progettato esclusivamente per:
- **Monitoraggio**: Lettura e raccolta di annunci pubblici
- **Intelligence commerciale**: Analisi di mercato e confronto prezzi
- **Notifiche**: Avvisi su potenziali opportunità

**Il sistema NON:**
- Effettua offerte o bid
- Completa acquisti automatici
- Interagisce operativamente con le aste
- Aggira protezioni o termini di servizio

> ⚖️ Utilizzare sempre nel rispetto dei termini di servizio dei siti web target.

## 📋 Caratteristiche

### Fonti Supportate

| Sito | Tipo | Note |
|------|------|------|
| Clickar | Asta | Richiede login |
| AUTO1 | Wholesale | Richiede login |
| BCA | Asta B2B | Richiede login |
| Fallco Aste | Aste giudiziarie | Pubblico |

### Comparazione di Mercato

| Sito | Utilizzo |
|------|----------|
| AutoScout24 | Valore di rivendita |
| Subito | Valore di rivendita |

### Funzionalità

- [x] Raccolta automatica annunci
- [x] Parsing robusto di dati eterogenei
- [x] Comparazione prezzi di mercato
- [x] Calcolo margine potenziale (ROI)
- [x] Scoring intelligente (0-100)
- [x] Filtri personalizzabili
- [x] Notifiche Telegram
- [x] Database con storico
- [x] Scheduler automatico
- [x] Logging completo
- [x] Deduplicazione annunci

## 🏗️ Architettura

```
auto_deal_finder/
├── config/           # Configurazione e settings
├── scrapers/         # Scrapers per le 4 fonti
├── market_comparison/ # Comparazione mercato
├── deal_scoring/     # Scoring e valutazione
├── notifications/    # Notifiche Telegram
├── storage/          # Modelli database
├── scheduler/        # Scheduler automatico
├── logs/             # Logging
└── engine.py         # Motore principale
```

## 🚀 Installazione

### 1. Prerequisiti

```bash
# Python 3.9+
python --version

# Clone o scarica il progetto
cd auto_deal_finder
```

### 2. Installa dipendenze

```bash
pip install -r requirements.txt
```

### 3. Configura le variabili ambiente

```bash
cp .env.example .env
# Modifica .env con le tue configurazioni
```

### 4. Configura Telegram

1. Crea un bot: [@BotFather](https://t.me/BotFather)
2. Copia il token
3. Avvia il bot e ottieni il tuo chat_id
4. Aggiorna `.env` con i valori

### 5. Esegui il programma

```bash
# Una singola esecuzione
python -m auto_deal_finder.engine

# Oppure usa lo script di avvio
bash run.sh
```

## ⚙️ Configurazione

### Filtri Principali

Nel file `.env`:

```env
# Marche preferite
FILTERS__PREFERRED_BRANDS=Audi,BMW,Mercedes

# Prezzo massimo
FILTERS__MAX_PRICE=50000

# Chilometraggio massimo
FILTERS__MAX_MILEAGE=150000

# Margine minimo atteso
FILTERS__MIN_EXPECTED_MARGIN=1000
FILTERS__MIN_EXPECTED_ROI=10.0
```

### Pesi dello Scoring

Puoi personalizzare i pesi dei fattori di scoring:

```env
SCORING__PRICE_DIFF_WEIGHT=30
SCORING__MARKET_DEMAND_WEIGHT=15
SCORING__RELIABILITY_WEIGHT=15
SCORING__MILEAGE_WEIGHT=10
SCORING__YEAR_WEIGHT=10
SCORING__COMPARABLES_WEIGHT=10
SCORING__DATA_QUALITY_WEIGHT=5
SCORING__AUCTION_EXPIRY_WEIGHT=5
```

## 📖 Utilizzo

### Esecuzione Singola

```python
from auto_deal_finder import run

result = run()

print(f"Deals trovati: {result.good_deals_found}")
print(f"Notifiche inviate: {result.notifications_sent}")
```

### Esecuzione Continua

```python
from auto_deal_finder import AutoDealFinder

finder = AutoDealFinder()
finder.initialize()

# Esegui ogni 30 minuti
finder.run_continuous(interval_minutes=30)
```

### Utilizzo con Scheduler

```python
from auto_deal_finder.scheduler import DealFinderScheduler
from auto_deal_finder import run

scheduler = DealFinderScheduler()
scheduler.start(run, interval_minutes=30)

# Per fermare
# scheduler.stop()
```

## 📱 Notifiche Telegram

Formato messaggio:

```
🔥 POSSIBILE AFFARE

📍 Fonte: BCA
🚗 2019 BMW Serie 1 118d
📊 KM: 94.000
💰 Prezzo attuale: €10.200
📈 Valore stimato: €13.700
💵 Margine stimato: €2.300
📊 ROI: 18%
🎯 Score: 91/100
⚡ Rischio: medio-basso

🔗 [Vedi annuncio](url)
```

## 🗄️ Database

### SQLite (Default)

Il database viene creato automaticamente in `data/auto_deal_finder.db`

### PostgreSQL (Produzione)

Per usare PostgreSQL:

```env
DATABASE__TYPE=postgresql
DATABASE__HOST=localhost
DATABASE__PORT=5432
DATABASE__USERNAME=user
DATABASE__PASSWORD=pass
DATABASE__DATABASE=auto_deal_finder
```

### Schema Principale

- `car_ads`: Annunci raccolti
- `market_comparisons`: Dati comparazione mercato
- `price_history`: Storico prezzi
- `deal_scores`: Score assegnati
- `notification_log`: Log notifiche
- `scraper_log`: Log esecuzioni scraper

## 📊 Classificazione Deals

| Score | Classificazione | Descrizione |
|-------|-----------------|--------------|
| 90-100 | 🔥 Eccellente | Opportunità eccezionale |
| 75-89 | 💎 Ottimo | Buon affare |
| 60-74 | ⚠️ Da valutare | Richiede analisi |
| <60 | ❌ Scartare | Non consigliato |

## 🔧 Manutenzione

### Log

I log vengono salvati in `logs/app.log` con rotazione automatica.

### Problematiche Comuni

1. **Sito non accessibile**: Controlla connettività e termini di servizio
2. **Parsing fallito**: Alcuni siti potrebbero aver cambiato struttura
3. **Rate limiting**: Il sistema implementa retry automatici

## 📝 Licenza

MIT License - Utilizzare a proprio rischio.

## ⚠️ Disclaimer

Questo software è fornito "così com'è" senza garanzie. L'utilizzo è responsabilità dell'utente. Verificare sempre i termini di servizio dei siti target prima dell'utilizzo.

---

Sviluppato per uso personale e didattico. Non affiliato con nessuno dei siti menzionati.