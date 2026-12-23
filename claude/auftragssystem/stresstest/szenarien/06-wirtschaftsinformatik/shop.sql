CREATE TABLE kunde (id INTEGER PRIMARY KEY, name TEXT NOT NULL, ort TEXT NOT NULL);
CREATE TABLE artikel (id INTEGER PRIMARY KEY, name TEXT NOT NULL, kategorie TEXT NOT NULL, preis REAL NOT NULL);
CREATE TABLE bestellung (id INTEGER PRIMARY KEY, kunde_id INTEGER NOT NULL REFERENCES kunde(id), datum TEXT NOT NULL);
CREATE TABLE position (bestellung_id INTEGER NOT NULL REFERENCES bestellung(id), artikel_id INTEGER NOT NULL REFERENCES artikel(id), menge INTEGER NOT NULL, PRIMARY KEY (bestellung_id, artikel_id));
INSERT INTO kunde VALUES (1,'Adler','Augsburg'),(2,'Berg','Ulm'),(3,'Cramer','Augsburg'),(4,'Dietz','Ulm');
INSERT INTO artikel VALUES (1,'Maus','Zubehör',20),(2,'Monitor','Hardware',200),(3,'Kabel','Zubehör',5);
INSERT INTO bestellung VALUES (1,1,'2026-10-01'),(2,2,'2026-10-02'),(3,1,'2026-11-05');
INSERT INTO position VALUES (1,1,2),(1,3,4),(2,2,1),(3,2,1);
