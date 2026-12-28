# Datasets and licences

TradeDesk AI Pro is designed around licensed Kaggle dataset schemas:

1. **Customer IT Support - Ticket Dataset** — Tobias Bueck — **CC BY 4.0**
   https://www.kaggle.com/datasets/tobiasbueck/multilingual-customer-support-tickets
   Attribution: dataset by Tobias Bueck, used under CC BY 4.0; schema adapted for queue/priority/type/tags.
2. **ITSM Dataset** — swapniljadhav96 — **CC0: Public Domain**
   https://www.kaggle.com/datasets/swapniljadhav96/itsm-dataset
3. **Incident Response Log (ServiceNow)** — Vipul Shinde — **CC0: Public Domain**
   https://www.kaggle.com/datasets/vipulshinde/incident-response-log

`sample_tickets.csv` contains original synthetic sample rows in those schemas,
labelled `synthetic sample`. No Kaggle rows, real customers or personal data are
bundled. To train on full data, download from Kaggle with your own account,
keep the licence/attribution, remove personal data, and retrain before real use.
