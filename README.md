# Αναφορά

https://github.com/michaelmits1/wsn-project

Η εργασία υλοποιεί ένα ολοκληρωμένο pipeline για ένα Wireless Sensor Network
(WSN) με κόμβους TelosB: από τη συλλογή των μετρήσεων στους motes, μέχρι την
αποθήκευση, οπτικοποίηση και στατιστική ανάλυση/πρόβλεψη. Η αρχιτεκτονική
χωρίζεται σε δύο μηχανήματα - ένα Linux PC που διαχειρίζεται τους motes και
ένα άλλο laptop που φιλοξενεί το backend (ingest API, MongoDB, Grafana, Jupyter).

## 1ο μέρος

Για τον προγραμματισμό των motes χρησιμοποιηθηκε εικονική μηχανή με **Ubuntu 16.04 μέσω KVM / Virtual Machine Manager**,καθώς η συγκεκριμένη έκδοση είναι συμβατή με τα εργαλεία του TinyOS και τα απαραίτητα πακέτα:
```
python2.7,python-minimal,openjdk-8-jdk,nescc,gcc-msp430,git,python-serial,tinyos-tools 
```

Επειτα επιβεβαιώθηκε η σωστή λειτουργία των αισθητήρων μέσω του παραδείγματος Blink. 

Η θύρα USB εντοπιζόταν κάθε φορά με την εντολή:
```
ls /dev | grep ttyUSB
```

Στη συνέχεια για την υλοποίηση του δικτύου τοπολογίας αστέρα χρησιμοποιήθηκε το παράδειγμα examples/Sensing,.Στην υλοποίηση αυτή ο κεντρικός κόμβος, δηλαδή ο κόμβος πατέρας, είναι το mote με TOS_NODE_ID = 0 και είναι συνδεδεμένος στον υπολογιστή μέσω USB. Ο κόμβος φύλλο είναι το mote με TOS_NODE_ID = 1, το οποίο λαμβάνει μετρήσεις και τις στέλνει προς τον κεντρικό κόμβο.

Το αρχικό παράδειγμα Sensing τροποποιήθηκε ώστε οι μετρήσεις να γίνονται κάθε 20sec και  να έχουν πιο κατάλληλη μορφή για επεξεργασία. Για να λαμβάνονται μετρήσεις κάθε 20 δευτερόλεπτα, τροποποιήθηκε το αρχείο:
```
examples/Sensing/SensingConstants.h
```

Η αρχική τιμή: `SAMPLING_INTERVAL = 3000`, αντικαταστάθηκε με: `SAMPLING_INTERVAL = 20480`, (20 sec × 1024 )

Το `SensingApp.java` τροποποιήθηκε ώστε κάθε εισερχόμενο μήνυμα να εκτυπώνεται σε μία μόνο γραμμή, με σταθερή μορφή κατάλληλη για parsing στο επόμενο ερώτημα. Η μορφή της εξόδου ήταν:

```
timestamp=...,node=1,count=...,humidity=...,temp=...,photo=...,solar=...
```

#### Προγραμματισμός του κόμβου πατέρα για την 

Ο κόμβος πατέρας προγραμματίστηκε από τον φάκελο:
`examples/Sensing/Base` με `TOS_NODE_ID = 0`

Οι εντολές ήταν:
```
cd ~/End-to-end-WSN-Project-2026/examples/Sensing/Base
make clean
make telosb
sudo make TINYOS_ROOT_DIR=$HOME/tinyos-main telosb install.0 bsl,/dev/ttyUSB0
```
Ο κόμβος αυτός παραμένει συνδεδεμένος στον υπολογιστή και  o ρόλος του είναι να λαμβάνει τις μετρήσεις από τον κόμβο φύλλο μέσω radio και να τις προωθεί στον υπολογιστή μέσω serial επικοινωνίας.

#### Προγραμματισμός του κόμβου φύλλου
Ο κόμβος φύλλο προγραμματίστηκε από τον φάκελο:
`examples/Sensing/Sampler` με `TOS_NODE_ID = 1`
Οι εντολές ήταν:
```
cd ~/End-to-end-WSN-Project-2026/examples/Sensing/Sampler
make clean
make telosb
sudo make TINYOS_ROOT_DIR=$HOME/tinyos-main telosb install.1 bsl,/dev/ttyUSB0
```
Ο κόμβος αυτός παίρνει τις μετρήσεις από τους αισθητήρες του TelosB κάθε 20 δευτερόλεπτα και τις στέλνει ασύρματα προς τον κόμβο πατέρα.

#### Εμφάνιση των μετρήσεων στο terminal
Για να εμφανιστούν οι μετρήσεις στον υπολογιστή, ο κομβος πατερας συνδέθηκε στο VM μέσω USB και χρησιμοποιήθηκε το `SerialForwarder`:
```
cd ~/End-to-end-WSN-Project-2026/examples/Sensing/java
sudo java -Djava.library.path=/usr/local/lib/tinyos net.tinyos.sf.SerialForwarder -comm serial@/dev/ttyUSB0:telosb
```

Σε δεύτερο terminal εκτελέστηκε το Java πρόγραμμα `SensingApp`, το οποίο λαμβάνει τα δεδομένα από τον κομβο πατέρας και τα εμφανίζει στο terminal:
```
cd ~/End-to-end-WSN-Project-2026/examples/Sensing/java
java -Djava.library.path=/usr/local/lib/tinyos -cp .:SensingApp.jar:$TINYOS_ROOT_DIR/support/sdk/java/tinyos.jar SensingApp
```

Τελος, χρησιμοποιήθηκε κατάλληλο script για την αυτοματοποίηση της λειτουργίας της τοπολογίας αστέρα. Ο κόμβος πατέρας παρέμενε συνδεδεμένος στον υπολογιστή και λάμβανε τις μετρήσεις από τον κόμβο φύλλο μέσω radio επικοινωνίας. Οι μετρήσεις συλλέγονταν ανά 20 δευτερόλεπτα για χρονικό διάστημα δύο ημερών. Κάθε εισερχόμενο μήνυμα εκτυπωνόταν σε μία γραμμή, ώστε να είναι εύκολο να γίνει parsing, και στη συνέχεια τα δεδομένα αποθηκεύονταν αυτόματα σε αρχείο CSV. Το αρχείο CSV χρησιμοποιήθηκε για στατιστική ανάλυση και εκπαίδευση μοντέλων προβλεψης χρονοσειρων.


## 2ο μέρος

Το 2ο μέρος αφορά το ingestion και την αποθήκευση των μετρήσεων στο άλλο laptop.
Σηκώνεται μια στοίβα containers μέσω `docker compose`:

- **MongoDB** (port 27017, μόνο στο loopback (127.0.0.1)) αποθηκεύει τις μετρήσεις.
- **Mongo Express** (port 8081) γραφικό περιβάλλον για επιθεώρηση της βάσης.
- **Ingest API** (FastAPI, port 8000) δέχεται `POST /api/readings` από το
  Linux PC με raw ADC μετρήσεις των αισθητήρων (`node_id`, `count`, `temp_raw`,
  `humidity_raw`, `photo_active_raw`, `total_solar_raw`, `timestamp`).
  Επικυρώνει τύπους, μετατρέπει τα raw counts σε φυσικές μονάδες και 
  αποθηκεύει στη Mongo μόνο τις μετατρεπμένες τιμές
  (`temp_c`, `humidity_pct`). Διαθέτει επίσης `GET /api/readings` με
  φίλτρα (`node_id`, `minutes`, `since`, `until`, `limit`) και
  `GET /health` για health check.

### Μετατροπή raw → φυσικές μονάδες (αισθητήρας SHT11)

Η μετατροπή γίνεται στο laptop που δέχεται τις μετρήσεις μέσω POST request στο `ingest/app/sht11.py` με τους
συντελεστές του datasheet της Sensirion για TelosB (14-bit θερμοκρασία,
12-bit υγρασία, τροφοδοσία 3 V).

**Θερμοκρασία** - γραμμικός τύπος:

```
T (°C) = d1 + d2 · temp_raw
       = -39.7 + 0.01 · temp_raw
```

**Υγρασία** - τετραγωνικός τύπος με διόρθωση θερμοκρασίας:

```
RH_linear = c1 + c2 · humidity_raw + c3 · humidity_raw²
          = -2.0468 + 0.0367 · humidity_raw − 1.5955e-6 · humidity_raw²

RH_true   = (T − 25) · (t1 + t2 · humidity_raw) + RH_linear
          = (T − 25) · (0.01 + 0.00008 · humidity_raw) + RH_linear
```

Το τελικό `RH_true` clamp-άρεται στο διάστημα `[0, 100]` ώστε να μην
εμφανίζονται μη φυσικές τιμές από θόρυβο του ADC. Οι μετρήσεις φωτός
(`photo_active_raw`, `total_solar_raw`) αποθηκεύονται όπως είναι, χωρίς
μετατροπή, καθώς απαιτείται ξεχωριστή βαθμονόμηση ανά αισθητήρα.

Εκκίνηση:

```bash
docker compose up --build -d
```

Για να στείλει το Linux μηχάνημα δεδομένα: `ipconfig getifaddr en0` για την
IP του άλλου laptop, και POST στο `http://<IP>:8000/api/readings`
## 3ο μέρος

Το 3ο μέρος αφορά την οπτικοποίηση των δεδομένων και επιλέξαμε να γίνει μέσω Grafana (port 3000).
Το dashboard `WSN - Sensor Readings` φορτώνεται αυτόματα μέσω
provisioning (`grafana/provisioning/`), χρησιμοποιεί το πρόσθετο
infinity datasource για να καλεί το ingest API ως πηγή JSON, και
περιλαμβάνει τέσσερα panels:

- Θερμοκρασία (°C) 
- Υγρασία (%)
- Αισθητήρες φωτός (τιμές απτον αισθητήρα χωρίς μετατροπή) `photo_active_raw` & `total_solar_raw`
- Πίνακας όλων των μετρήσεων του παραθύρου, για όλους τους κόμβους

## 4ο μέρος

Στατιστική ανάλυση + πρόβλεψη σε Jupyter notebook (`notebooks/intelligence.ipynb`).

**Pipeline:**

1. Φόρτωση `measurements_2days.csv` (~48 h, 8640 readings) με μετατροπή των σημάτων εξόδου.
2. Εξερεύνηση: timeseries plots + correlation matrix.
3. **ADF test** για στασιμότητα → η σειρά είναι ήδη στάσιμη (p ≈ 0).
4. **Seasonal decomposition** (trend / seasonal / residual) για επιβεβαίωση ημερήσιου κύκλου.
5. Resampling ανα 5 λεπτά + linear interpolation + 80/20 train/test split.
6. **Linear Regression** με features `lag1, lag2, lag3, humidity, hour_sin, hour_cos`. Αξιολογείται ως one-step-ahead (βλέπει πραγματικά lags σε κάθε βήμα).
7. **SARIMA(2,0,2)(1,1,1,288)** - `s=288` = ένας ημερήσιος κύκλος στα 5 λεπτά. Αξιολογείται ως **multi-step recursive** (προβλέπει όλο το test window χωρίς νέες παρατηρήσεις).
8. Σύγκριση με **MAE**, **RMSE**, **MASE**
### Γιατί η LR φαίνεται καλύτερη

Η σύγκριση είναι δομικά άνιση και τα δεδομένα είναι "εύκολα" για τον αφελή baseline:

- **One-step vs multi-step**: η LR ξαναπαίρνει αληθινό context κάθε 5 λεπτά, το SARIMA τρέφει τις προβλέψεις του πίσω και η αβεβαιότητα συσσωρεύεται.
- **Πολύ μικρό σήμα**: η εσωτερική θερμοκρασία ταλαντώνεται μόλις ~1 °C σε 48 ώρες - ο "ίδια ώρα χθες" είναι ήδη σχεδόν τέλειος.
- **Πολύ λίγοι κύκλοι**: 2 μέρες ≈ 1.6 ημερήσιοι κύκλοι στο training, όχι αρκετοί για να σταθεροποιηθούν οι εποχικοί συντελεστές `Φ₁, Θ₁`.

Σε rolling one-step mode (`fitted.append(...)` μεταξύ προβλέψεων) το SARIMA φτάνει την LR. Το assignment hint *«μας ενδιαφέρει η διαδικασία, όχι η ακρίβεια»* καλύπτει ακριβώς αυτό.

### Εκτέλεση

```bash
python3 -m venv .venv
.venv/bin/pip install -r notebooks/requirements.txt
run all
```